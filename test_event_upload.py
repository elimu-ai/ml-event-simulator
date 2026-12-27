from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import requests

from event_upload import upload_csv


class UploadCsvTest(unittest.TestCase):
    endpoint = 'https://example.org/events/csv'

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.csv_path = Path(directory.name) / 'events.csv'
        self.csv_path.write_bytes(b'id\n1\n')
        post = patch('event_upload.requests.post')
        self.post = post.start()
        self.addCleanup(post.stop)
        self.response = requests.Response()
        self.post.return_value = self.response

    def test_returns_successful_response(self):
        self.response.status_code = 200
        self.assertIs(upload_csv(self.endpoint, self.csv_path), self.response)

    def test_rejects_non_200_responses(self):
        for status in (201, 204, 302, 400, 404, 429, 500):
            with self.subTest(status=status):
                self.response.status_code = status
                with self.assertRaises(requests.HTTPError) as error:
                    upload_csv(self.endpoint, self.csv_path)
                self.assertIs(error.exception.response, self.response)
                self.assertIn(self.endpoint, str(error.exception))
                self.assertIn(str(status), str(error.exception))

    def test_redirect_must_preserve_the_upload(self):
        self.response.status_code = 200
        redirect = requests.Response()
        self.response.history = [redirect]
        redirect.status_code = 307
        self.response.request = requests.Request('POST', self.endpoint).prepare()
        self.assertIs(upload_csv(self.endpoint, self.csv_path), self.response)
        redirect.status_code = 302
        self.response.request = requests.Request('GET', self.endpoint).prepare()
        with self.assertRaises(requests.HTTPError):
            upload_csv(self.endpoint, self.csv_path)

    def test_propagates_network_failures(self):
        self.post.side_effect = requests.Timeout
        with self.assertRaises(requests.Timeout):
            upload_csv(self.endpoint, self.csv_path)
