import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))
from rps_collection.llm_extract import request_with_retry


class RetryTests(unittest.TestCase):
    def test_retry_transient(self):
        for error in (HTTPError('http://localhost', 429, 'x', {}, None),
                      HTTPError('http://localhost', 503, 'x', {}, None), URLError('offline')):
            with self.subTest(error=type(error).__name__), patch('rps_collection.llm_extract.time.sleep'):
                calls = []
                def transport(payload, timeout):
                    calls.append(1)
                    if len(calls) < 3:
                        raise error
                    return {'model': 'actual'}
                self.assertEqual(request_with_retry({}, 1, transport)['model'], 'actual')
                self.assertEqual(len(calls), 3)

    def test_no_auth_retry_and_bounded_failure(self):
        for code, expected in ((401, 1), (503, 3)):
            calls = []
            def transport(payload, timeout):
                calls.append(1)
                raise HTTPError('http://localhost', code, 'secret', {}, None)
            with patch('rps_collection.llm_extract.time.sleep'), self.assertRaises(HTTPError):
                request_with_retry({}, 1, transport)
            self.assertEqual(len(calls), expected)


if __name__ == '__main__':
    unittest.main()
