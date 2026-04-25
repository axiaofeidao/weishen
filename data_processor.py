import re
from typing import List, Dict, Any


class DataProcessor:
    def __init__(self):
        pass

    def process_table_data(self, table_data: List[Dict]) -> List[Dict[str, Any]]:
        if not table_data:
            return []

        students = []
        for item in table_data:
            student = self._normalize_student_data(item)
            if student:
                students.append(student)

        return students

    def _normalize_student_data(self, item: Dict) -> Dict[str, Any]:
        student = {}

        for key in ['学号', 'student_id', 'id', '编号']:
            if key in item:
                student['学号'] = self._clean_text(str(item[key]))
                break

        for key in ['姓名', 'name', 'student_name']:
            if key in item:
                student['姓名'] = self._clean_text(str(item[key]))
                break

        week_keys = ['第3周成绩1', '第3周成绩2', '第5周成绩1', '第5周成绩2',
                     '第7周成绩1', '第7周成绩2', '第9周成绩1', '第9周成绩2',
                     '第11周成绩1', '第11周成绩2', '第13周成绩1', '第13周成绩2',
                     '第15周成绩1', '第15周成绩2']

        for key in week_keys:
            if key in item:
                score = self._extract_score(str(item[key]))
                if score is not None:
                    student[key] = score

        for key in ['宿舍楼号', 'dorm_building', '楼号', '宿舍楼']:
            if key in item:
                student['宿舍楼号'] = self._clean_text(str(item[key]))
                break

        for key in ['房间号', 'room', '宿舍号']:
            if key in item:
                student['房间号'] = self._clean_text(str(item[key]))
                break

        for key in ['床位号', 'bed', '床号']:
            if key in item:
                student['床位号'] = self._clean_text(str(item[key]))
                break

        return student

    def _clean_text(self, text: str) -> str:
        if not text:
            return ''
        return text.strip()

    def _extract_score(self, text: str) -> float:
        if not text or text == '无' or text == 'null' or text == 'None':
            return None
        match = re.search(r'(\d+\.?\d*)', text)
        if match:
            try:
                return float(match.group(1))
            except:
                return None
        return None

    def calculate_statistics(self, students: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not students:
            return {}

        stats = {
            '总人数': len(students),
            '有成绩人数': 0,
            '平均分': 0.0
        }

        scores = []
        for student in students:
            for key, value in student.items():
                if '周' in key and value is not None:
                    scores.append(value)

        if scores:
            stats['有成绩人数'] = len(scores)
            stats['平均分'] = round(sum(scores) / len(scores), 2)

        return stats
