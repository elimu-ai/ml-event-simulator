from contextlib import contextmanager
import csv
import importlib.util
import io
import json
import os
from pathlib import Path
import random
import tempfile
import unittest
from unittest import mock

import pandas
import requests

SCRIPT_PATH = Path(__file__).resolve().with_name('simulate-numeracy-assessment-events.py')

EXPECTED_COLUMNS = [
    'timestamp',
    'package_name',
    'package_version',
    'mastery_score',
    'time_spent_ms',
    'additional_data',
    'research_experiment',
    'experiment_group',
    'numeracy_skill',
]


def load_simulator():
    spec = importlib.util.spec_from_file_location('simulate_numeracy_assessment_events', SCRIPT_PATH)
    simulator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(simulator)
    return simulator


simulator = load_simulator()


@contextmanager
def change_directory(path):
    original_cwd = os.getcwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(original_cwd)


class SimulateNumeracyAssessmentEventsTest(unittest.TestCase):
    def test_zero_events_returns_empty_list(self):
        with mock.patch.object(simulator.random, 'randint', return_value=0):
            events = simulator.simulate_numeracy_assessment_events('e387e38700000001', 40)

        self.assertEqual(events, [])

    def test_events_match_analytics_csv_format(self):
        random.seed(2026)
        with mock.patch.object(simulator.random, 'randint', return_value=200):
            events = simulator.simulate_numeracy_assessment_events('e387e38700000001', 50)

        self.assertEqual(len(events), 200)
        frame = pandas.DataFrame(events)
        self.assertEqual(list(frame.columns), EXPECTED_COLUMNS)

        start_seconds = simulator.window_start_ms // 1_000
        end_seconds = simulator.window_end_ms // 1_000
        previous_timestamp = None
        for event in events:
            self.assertIsInstance(event['timestamp'], int)
            self.assertGreaterEqual(event['timestamp'], start_seconds)
            self.assertLessEqual(event['timestamp'], end_seconds)
            if previous_timestamp is not None:
                self.assertGreaterEqual(event['timestamp'], previous_timestamp)
            previous_timestamp = event['timestamp']

            self.assertEqual(event['package_name'], 'ai.elimu.launcher')
            self.assertEqual(event['package_version'], 2002004)
            self.assertIn(event['mastery_score'], (0.0, 1.0))
            self.assertGreaterEqual(event['time_spent_ms'], 1_000 * 2)
            self.assertLess(event['time_spent_ms'], 1_000 * 20)

            additional_data = json.loads(event['additional_data'])
            self.assertEqual(list(additional_data.keys()), ['number_values'])
            number_values = additional_data['number_values']
            self.assertGreaterEqual(len(number_values), 2)
            self.assertLessEqual(len(number_values), 20)
            self.assertEqual(number_values, list(range(1, len(number_values) + 1)))

            self.assertEqual(event['research_experiment'], 0)
            self.assertEqual(event['experiment_group'], 0)
            self.assertEqual(event['numeracy_skill'], 2)

        # The CSV export must quote the JSON `additional_data` values so that the
        # webapp's CSV importer can read them back as a single column.
        csv_text = frame.to_csv(index=False)
        rows = list(csv.DictReader(io.StringIO(csv_text)))
        self.assertEqual(len(rows), 200)
        self.assertEqual(list(rows[0].keys()), EXPECTED_COLUMNS)
        for row in rows:
            number_values = json.loads(row['additional_data'])['number_values']
            self.assertEqual(number_values, list(range(1, len(number_values) + 1)))

    def test_average_percentage_correct_matches_student_target(self):
        for target in (40, 50, 60):
            with self.subTest(target=target):
                random.seed(12345 + target)
                with mock.patch.object(simulator.random, 'randint', return_value=5000):
                    events = simulator.simulate_numeracy_assessment_events('e387e38700000001', target)
                average = sum(event['mastery_score'] for event in events) / len(events)
                self.assertAlmostEqual(average, target / 100, delta=0.03)

    def test_main_exports_and_uploads_csv_for_each_language_and_student(self):
        with tempfile.TemporaryDirectory() as temp_dir, change_directory(temp_dir):
            random.seed(2026)
            response = mock.Mock(status_code=200)
            with mock.patch.object(simulator.random, 'randint', return_value=3), \
                    mock.patch.object(simulator.requests, 'post', return_value=response) as post:
                simulator.main()

            expected_uploads = len(simulator.language_codes) * len(simulator.students)
            self.assertEqual(post.call_count, expected_uploads)

            uploaded_endpoints = [call.args[0] for call in post.call_args_list]
            for language_code in simulator.language_codes:
                endpoint = f'http://{language_code.lower()}.elimu.ai/rest/v2/analytics/numeracy-assessment-events/csv'
                self.assertEqual(uploaded_endpoints.count(endpoint), len(simulator.students))

            for language_code in simulator.language_codes:
                for student in simulator.students:
                    android_id = student['android_id']
                    csv_path = os.path.join(
                        temp_dir,
                        f'lang-{language_code}',
                        f'android-id-{android_id}',
                        f'version-code-{simulator.analytics_version_code}',
                        'numeracy-assessment-events',
                        f'{android_id}_{simulator.analytics_version_code}_numeracy-assessment-events_{simulator.date_iso_8601}.csv',
                    )
                    self.assertTrue(os.path.isfile(csv_path), csv_path)
                    exported = pandas.read_csv(csv_path)
                    self.assertEqual(list(exported.columns), EXPECTED_COLUMNS)
                    self.assertEqual(len(exported), 3)
                    self.assertEqual(set(exported['numeracy_skill']), {2})
                    self.assertEqual(set(exported['package_version']), {2002004})
                    for value in exported['additional_data']:
                        number_values = json.loads(value)['number_values']
                        self.assertEqual(number_values, list(range(1, len(number_values) + 1)))

            for call in post.call_args_list:
                uploaded_file = call.kwargs['files']['file']
                self.assertTrue(os.path.isfile(os.path.abspath(uploaded_file.name)))
                self.assertIn('_numeracy-assessment-events_', os.path.basename(uploaded_file.name))

    def test_main_skips_export_and_upload_when_no_events(self):
        with tempfile.TemporaryDirectory() as temp_dir, change_directory(temp_dir):
            with mock.patch.object(simulator.random, 'randint', return_value=0), \
                    mock.patch.object(simulator.requests, 'post') as post:
                simulator.main()

            post.assert_not_called()
            self.assertEqual(os.listdir(temp_dir), [])

    def test_main_raises_when_upload_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir, change_directory(temp_dir):
            response = mock.Mock(status_code=404)
            with mock.patch.object(simulator.random, 'randint', return_value=1), \
                    mock.patch.object(simulator.requests, 'post', return_value=response) as post:
                with self.assertRaises(requests.HTTPError) as raised:
                    simulator.main()

            self.assertEqual(post.call_count, 1)
            self.assertIn('http://eng.elimu.ai/rest/v2/analytics/numeracy-assessment-events/csv', str(raised.exception))
            self.assertIn('404', str(raised.exception))


if __name__ == '__main__':
    unittest.main()
