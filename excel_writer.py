from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from typing import List, Dict, Any
from datetime import datetime


class ExcelWriter:
    def __init__(self):
        pass

    def write_to_excel(self, students: List[Dict[str, Any]], output_path: str, statistics: Dict[str, Any] = None):
        wb = Workbook()
        ws = wb.active
        ws.title = "卫生分统计表"

        if not students:
            wb.save(output_path)
            return

        headers = self._extract_headers(students)
        self._write_header(ws, headers)
        self._write_data(ws, students, headers)

        if statistics:
            self._write_statistics(ws, statistics, len(headers))

        self._apply_formatting(ws)
        wb.save(output_path)

    def _extract_headers(self, students: List[Dict[str, Any]]) -> List[str]:
        all_keys = set()
        for student in students:
            all_keys.update(student.keys())

        ordered_headers = []
        priority_keys = ['学号', '姓名']
        for key in priority_keys:
            if key in all_keys:
                ordered_headers.append(key)
                all_keys.remove(key)

        week_scores = sorted([k for k in all_keys if '周' in k])
        ordered_headers.extend(week_scores)

        remaining = sorted(list(all_keys - set(week_scores)))
        ordered_headers.extend(remaining)

        return ordered_headers

    def _write_header(self, ws, headers: List[str]):
        for col_idx, header in enumerate(headers, start=1):
            cell = ws.cell(row=1, column=col_idx, value=header)
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
            cell.alignment = Alignment(horizontal='center', vertical='center')

    def _write_data(self, ws, students: List[Dict[str, Any]], headers: List[str]):
        for row_idx, student in enumerate(students, start=2):
            for col_idx, header in enumerate(headers, start=1):
                value = student.get(header, '')
                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                cell.alignment = Alignment(horizontal='center', vertical='center')

    def _write_statistics(self, ws, statistics: Dict[str, Any], num_cols: int):
        start_row = ws.max_row + 2
        ws.cell(row=start_row, column=1, value='统计信息：')
        ws.cell(row=start_row, column=1).font = Font(bold=True)

        for i, (key, value) in enumerate(statistics.items(), start=start_row + 1):
            ws.cell(row=i, column=1, value=key)
            ws.cell(row=i, column=2, value=value)

    def _apply_formatting(self, ws):
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 20)
            ws.column_dimensions[column_letter].width = adjusted_width
