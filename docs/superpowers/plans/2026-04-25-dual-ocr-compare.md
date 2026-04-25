# Dual OCR Compare Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a dual OCR paste workflow that compares two parsed OCR outputs, lets the user resolve conflicts, and writes confirmed merged scores to Excel.

**Architecture:** Keep the existing Flask app structure. Add backend helpers for score normalization, comparison, merged-score persistence, and Excel application; then extend the existing `/manage` page with a single/dual mode switch and a conflict-resolution modal.

**Tech Stack:** Python 3, Flask, BeautifulSoup, openpyxl, unittest, HTML/CSS/vanilla JavaScript.

---

### Task 1: Backend Comparison Contract

**Files:**
- Create: `tests/test_dual_ocr.py`
- Modify: `app.py`

- [ ] **Step 1: Write failing comparison tests**

Create `tests/test_dual_ocr.py` with tests for `compare_score_maps()` and parser normalization.

- [ ] **Step 2: Run tests and verify failure**

Run: `python -m unittest tests.test_dual_ocr -v`
Expected: fails because `compare_score_maps` does not exist.

- [ ] **Step 3: Implement backend helpers**

Add helpers in `app.py`: `normalize_room_token`, `normalize_score`, `score_map_to_items`, `compare_score_maps`, and parser tolerance for `td`/`th`, full-width `～`, and numeric scores embedded in text.

- [ ] **Step 4: Run tests and verify pass**

Run: `python -m unittest tests.test_dual_ocr -v`
Expected: all tests pass.

### Task 2: Backend Dual OCR Endpoints

**Files:**
- Modify: `tests/test_dual_ocr.py`
- Modify: `app.py`

- [ ] **Step 1: Write failing endpoint tests**

Add Flask test-client tests for `POST /api/compare-ocr-text` and `POST /api/apply-merged-scores`, with the Excel writer mocked for the apply endpoint.

- [ ] **Step 2: Run tests and verify failure**

Run: `python -m unittest tests.test_dual_ocr -v`
Expected: fails because routes do not exist.

- [ ] **Step 3: Implement endpoints**

Add `/api/compare-ocr-text` and `/api/apply-merged-scores`. The compare endpoint validates inputs, parses A/B, saves no Excel changes, and returns grouped comparison data. The apply endpoint validates selected scores, handles duplicate detection like the existing text flow, saves audit files, and calls `update_excel_scores()`.

- [ ] **Step 4: Run tests and verify pass**

Run: `python -m unittest tests.test_dual_ocr -v`
Expected: all tests pass.

### Task 3: Frontend Dual OCR Workflow

**Files:**
- Modify: `templates/manage.html`

- [ ] **Step 1: Add mode switch and dual input controls**

Add single/dual mode controls, hide/show the existing single textarea and new A/B textareas, and keep single OCR behavior unchanged.

- [ ] **Step 2: Add compare request flow**

In dual mode, the primary button calls `/api/compare-ocr-text`, stores the comparison payload, and opens a comparison modal.

- [ ] **Step 3: Add conflict resolution modal**

Render matched, only-A, only-B, and conflict rows. Default matched and one-sided rows to included. For conflicts, provide A/B/manual/skip controls and require a valid selected score before applying.

- [ ] **Step 4: Add merged apply request flow**

Collect selected rows and call `/api/apply-merged-scores`. On success, update stats/history and clear dual inputs.

### Task 4: Verification

**Files:**
- Modify if needed: `requirements.txt`

- [ ] **Step 1: Ensure dependencies are declared**

Add `flask`, `beautifulsoup4`, and `pytest` only if missing from `requirements.txt`.

- [ ] **Step 2: Run backend tests**

Run: `python -m unittest tests.test_dual_ocr -v`
Expected: all tests pass.

- [ ] **Step 3: Run syntax checks**

Run: `python -m py_compile app.py`
Expected: no output and exit code 0.

- [ ] **Step 4: Smoke test Flask app**

Run: `python -c "from app import app; print(len(app.url_map._rules))"`
Expected: imports successfully and prints a route count.
