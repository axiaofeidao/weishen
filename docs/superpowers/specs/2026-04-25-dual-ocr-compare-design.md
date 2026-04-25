# Dual OCR Compare And Merge Design

## Goal

Add a Web workflow for pasting two OCR outputs for the same dorm hygiene score sheet, comparing their parsed results, resolving conflicts, and writing the confirmed merged scores into the existing Excel workbook.

The current single-OCR paste workflow must keep working.

## Current Context

The existing `/manage` page accepts one pasted OCR result plus building, week, and check time. It posts to `/api/upload-score-text`, where `parse_score_data()` parses HTML or simple text into `(building, room, bed) -> score`, then `update_excel_scores()` writes matching rows in `计算机233寝室卫生分.xlsx`.

The new feature should reuse this parser and Excel update path where possible so single-OCR and dual-OCR behavior stay consistent.

## User Flow

1. User opens `/manage`.
2. User selects single OCR or dual OCR mode.
3. In dual OCR mode, the page shows two paste areas: OCR result A and OCR result B.
4. User enters building, week, check time, and both OCR outputs.
5. User clicks `解析并对比`.
6. Backend parses both OCR outputs and returns comparison categories:
   - matched: A and B have the same key and same score.
   - conflicts: A and B have the same key but different scores.
   - only_a: key appears only in OCR result A.
   - only_b: key appears only in OCR result B.
7. Frontend shows a confirmation modal.
8. Matched items and one-sided items are preselected for writing.
9. Conflict rows require the user to choose A, choose B, skip, or enter a manual score.
10. User clicks `确认写入 Excel`.
11. Backend writes the final merged score map to Excel and returns update details.

## Backend Design

Add a score comparison helper that accepts two score maps and returns structured comparison data.

Add `POST /api/compare-ocr-text`.

Request body:

```json
{
  "building": "58",
  "week": "7",
  "time": "1",
  "data_a": "<table>...</table>",
  "data_b": "<table>...</table>"
}
```

Response body:

```json
{
  "success": true,
  "summary": {
    "matched": 20,
    "conflicts": 2,
    "only_a": 1,
    "only_b": 3
  },
  "matched": [],
  "conflicts": [],
  "only_a": [],
  "only_b": []
}
```

Add `POST /api/apply-merged-scores`.

Request body:

```json
{
  "building": "58",
  "week": "7",
  "time": "1",
  "scores": [
    {"building": "58", "room": "403", "bed": "1", "score": "18"},
    {"building": "58", "room": "403", "bed": "2", "score": "19"}
  ]
}
```

The endpoint converts the list into the existing score map shape and calls the Excel update path.

Duplicate submission handling should match the existing text upload flow: detect existing files for the same building, week, and time before writing. In dual mode, save both original OCR inputs and the confirmed merged scores as audit files under the same building folder.

## Frontend Design

The `/manage` page gains a mode switch:

- Single OCR: existing textarea and submit behavior.
- Dual OCR: two textareas and a compare button.

Dual OCR mode shows:

- OCR result A textarea.
- OCR result B textarea.
- Character counts for both inputs.
- `解析并对比` button.
- Comparison result modal with grouped rows.

Conflict rows include controls for:

- Use A.
- Use B.
- Manual score.
- Skip.

The final write request sends only selected rows with confirmed scores.

## Parser Expectations

Initial implementation reuses the current parser behavior. The comparison feature should not require a parser rewrite before it is useful.

Targeted parser hardening can be included if needed while implementing:

- Accept `td` and `th` cells.
- Normalize full-width tildes and spaces in room keys.
- If OCR provides room number without building, use the building entered on the page.
- Extract numeric score from text such as `18分`.

These parser changes are scoped to improving the same `(building, room, bed) -> score` output contract.

## Error Handling

The compare endpoint returns user-facing errors when either OCR input cannot be parsed.

The apply endpoint rejects empty final score lists, invalid week, invalid check time, and invalid numeric scores.

Excel write failures return JSON errors and do not clear the user's pasted text on the frontend.

## Testing

Add focused backend tests for:

- Comparing identical maps.
- Detecting conflicts.
- Detecting only-A and only-B keys.
- Applying merged scores with valid numeric values.
- Parser tolerance for common OCR variations if parser hardening is implemented.

Manual browser verification:

- Single OCR mode still works.
- Dual OCR mode compares two pasted outputs.
- Conflict resolution writes the selected values.
- Duplicate week/time submissions still prompt before overwrite.
