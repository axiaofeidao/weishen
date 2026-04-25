import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app import app, compare_score_maps, normalize_score, parse_score_data


class DualOcrComparisonTests(unittest.TestCase):
    def test_compare_score_maps_groups_matched_conflicts_and_one_sided_items(self):
        score_map_a = {
            ("58", "403", "1"): "18",
            ("58", "403", "2"): "19",
            ("58", "403", "3"): "20",
        }
        score_map_b = {
            ("58", "403", "1"): "18.0",
            ("58", "403", "2"): "17",
            ("58", "403", "4"): "16",
        }

        result = compare_score_maps(score_map_a, score_map_b)

        self.assertEqual(result["summary"], {
            "matched": 1,
            "conflicts": 1,
            "only_a": 1,
            "only_b": 1,
        })
        self.assertEqual(result["matched"][0]["key"], "58|403|1")
        self.assertEqual(result["conflicts"][0]["score_a"], "19")
        self.assertEqual(result["conflicts"][0]["score_b"], "17")
        self.assertEqual(result["only_a"][0]["bed"], "3")
        self.assertEqual(result["only_b"][0]["bed"], "4")

    def test_parse_score_data_accepts_th_cells_full_width_tilde_and_score_text(self):
        html = """
        <table>
          <tr>
            <th>58 ～ 403</th><th>姓名</th>
            <th>18分</th><th>19.0</th><th>缺勤</th><th>17</th>
          </tr>
        </table>
        """

        result = parse_score_data(html, "58")

        self.assertEqual(result[("58", "403", "1")], "18")
        self.assertEqual(result[("58", "403", "2")], "19.0")
        self.assertNotIn(("58", "403", "3"), result)
        self.assertEqual(result[("58", "403", "4")], "17")

    def test_normalize_score_extracts_numeric_value_from_ocr_text(self):
        self.assertEqual(normalize_score(" 18分 "), "18")
        self.assertEqual(normalize_score("得分：19.5"), "19.5")
        self.assertIsNone(normalize_score("缺勤"))


class DualOcrEndpointTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_compare_ocr_text_endpoint_returns_grouped_results(self):
        response = self.client.post('/api/compare-ocr-text', json={
            'building': '58',
            'week': '7',
            'time': '1',
            'data_a': '58~403 18 19',
            'data_b': '58~403 18 17 16'
        })

        payload = response.get_json()

        self.assertEqual(response.status_code, 200)
        self.assertTrue(payload['success'])
        self.assertEqual(payload['summary']['matched'], 1)
        self.assertEqual(payload['summary']['conflicts'], 1)
        self.assertEqual(payload['summary']['only_b'], 1)

    def test_apply_merged_scores_endpoint_writes_confirmed_scores(self):
        with TemporaryDirectory() as temp_dir:
            old_data_folder = app.config['DATA_FOLDER']
            app.config['DATA_FOLDER'] = temp_dir
            try:
                with patch('app.find_existing_score_file', return_value=None), \
                     patch('app.update_excel_scores', return_value={
                         'success': True,
                         'updated_count': 2,
                         'details': [],
                         'not_found': []
                     }) as update_excel:
                    response = self.client.post('/api/apply-merged-scores', json={
                        'building': '58',
                        'week': '7',
                        'time': '1',
                        'scores': [
                            {'building': '58', 'room': '403', 'bed': '1', 'score': '18'},
                            {'building': '58', 'room': '403', 'bed': '2', 'score': '19分'},
                        ],
                        'source_a': '58~403 18 20',
                        'source_b': '58~403 18 19'
                    })
            finally:
                app.config['DATA_FOLDER'] = old_data_folder

        payload = response.get_json()

        self.assertEqual(response.status_code, 200)
        self.assertTrue(payload['success'])
        self.assertEqual(payload['updated_count'], 2)
        update_excel.assert_called_once_with({
            ('58', '403', '1'): '18',
            ('58', '403', '2'): '19',
        }, '7', '1')


if __name__ == "__main__":
    unittest.main()
