import os
import json
import tempfile
import unittest
from unittest.mock import patch, MagicMock, call

import monitor_pipeline


def make_env(**overrides):
    base = {
        'INPUT_ADO_ORG': 'test-org',
        'INPUT_ADO_PROJECT': 'test-project',
        'INPUT_PIPELINE_ID': '460',
        'INPUT_RUN_ID': '12345',
        'INPUT_ADO_PAT': 'test-pat',
        'INPUT_POLL_INTERVAL': '1',
        'INPUT_TIMEOUT': '5',
        'INPUT_API_VERSION': '7.0',
    }
    base.update(overrides)
    return base


class TestMonitorPipeline(unittest.TestCase):

    @patch('time.sleep')
    @patch('requests.get')
    @patch.dict(os.environ, make_env(), clear=True)
    def test_successful_completion(self, mock_get, mock_sleep):
        in_progress = MagicMock()
        in_progress.status_code = 200
        in_progress.json.return_value = {"state": "inProgress", "result": ""}

        completed = MagicMock()
        completed.status_code = 200
        completed.json.return_value = {"state": "completed", "result": "succeeded"}

        mock_get.side_effect = [in_progress, completed]

        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            output_file = f.name

        try:
            with patch.dict(os.environ, {'GITHUB_OUTPUT': output_file}), \
                 patch('builtins.print'):
                with self.assertRaises(SystemExit) as cm:
                    monitor_pipeline.main()
                self.assertEqual(cm.exception.code, 0)

            with open(output_file, 'r') as f:
                content = f.read()
            self.assertIn("result=succeeded", content)
        finally:
            os.unlink(output_file)

    @patch('time.sleep')
    @patch('requests.get')
    @patch.dict(os.environ, make_env(), clear=True)
    def test_failed_pipeline(self, mock_get, mock_sleep):
        completed = MagicMock()
        completed.status_code = 200
        completed.json.return_value = {"state": "completed", "result": "failed"}

        mock_get.return_value = completed

        with self.assertRaises(SystemExit) as cm, patch('builtins.print'):
            monitor_pipeline.main()
        self.assertEqual(cm.exception.code, 1)

    @patch('time.sleep')
    @patch('requests.get')
    @patch.dict(os.environ, make_env(), clear=True)
    def test_canceled_pipeline(self, mock_get, mock_sleep):
        completed = MagicMock()
        completed.status_code = 200
        completed.json.return_value = {"state": "completed", "result": "canceled"}

        mock_get.return_value = completed

        with self.assertRaises(SystemExit) as cm, patch('builtins.print'):
            monitor_pipeline.main()
        self.assertEqual(cm.exception.code, 1)

    @patch('time.sleep')
    @patch('requests.get')
    @patch.dict(os.environ, make_env(), clear=True)
    def test_timeout(self, mock_get, mock_sleep):
        in_progress = MagicMock()
        in_progress.status_code = 200
        in_progress.json.return_value = {"state": "inProgress", "result": ""}

        mock_get.return_value = in_progress

        with self.assertRaises(SystemExit) as cm, \
             patch('builtins.print') as mock_print:
            monitor_pipeline.main()
        self.assertEqual(cm.exception.code, 1)
        mock_print.assert_any_call("Timeout after 5s waiting for pipeline to complete")

    @patch.dict(os.environ, {}, clear=True)
    def test_missing_required_inputs(self):
        with self.assertRaises(SystemExit) as cm, patch('builtins.print') as mock_print:
            monitor_pipeline.main()
        self.assertEqual(cm.exception.code, 1)
        mock_print.assert_any_call(
            "Missing required inputs: ADO_ORG, ADO_PROJECT, PIPELINE_ID, RUN_ID, ADO_PAT"
        )

    @patch('time.sleep')
    @patch('requests.get')
    @patch.dict(os.environ, make_env(), clear=True)
    def test_api_error(self, mock_get, mock_sleep):
        error_response = MagicMock()
        error_response.status_code = 401
        error_response.text = "Unauthorized"

        mock_get.return_value = error_response

        with self.assertRaises(SystemExit) as cm, patch('builtins.print'):
            monitor_pipeline.main()
        self.assertEqual(cm.exception.code, 1)


if __name__ == "__main__":
    unittest.main()
