import io
import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))
from rps_analyzer.gemini_similarity import compare, MAX_ITEMS


def course(identifier, university, text='same'):
    return {'mata_kuliah': [{'id': identifier, 'universitas': university, 'cpmk': [
        {'id': 'C1', 'teks': text, 'sub_cpmk': [
            {'id': 'S1', 'teks': 'sub', 'materi': ['duplicate', 'duplicate']}]}]}]}


class SimilarityTests(unittest.TestCase):
    def setUp(self):
        self.a, self.b = course('A', 'One'), course('B', 'Two')

    def fake(self, request, timeout):
        body = json.loads(request.data)
        self.assertEqual(timeout, 60)
        self.assertTrue(all(x['content']['parts'][0]['text'].startswith('task: sentence similarity | query: ') for x in body['requests']))
        return io.BytesIO(json.dumps({'embeddings': [{'values': [1, 0]} for _ in body['requests']]}).encode())

    @patch.dict(os.environ, {'GEMINI_API_KEY': 'fake'})
    def test_pairs_and_duplicates(self):
        result = compare(self.a, self.b, authorized=True, transport=self.fake)
        self.assertEqual(len(result['pairs']), 6)
        self.assertEqual(len({x['left_id'] for x in result['pairs'] if x['component'] == 'materi'}), 2)
        self.assertTrue(all(x['cosine_similarity'] == 1 for x in result['pairs']))
        self.assertEqual(result['model_requested'], 'gemini-embedding-2')
        self.assertIsNone(result['model_revision'])

    @patch.dict(os.environ, {'GEMINI_API_KEY': 'fake'})
    def test_no_consent_or_invalid_response(self):
        with self.assertRaises(ValueError): compare(self.a, self.b, transport=self.fake)
        with self.assertRaises(RuntimeError): compare(self.a, self.b, authorized=True, transport=lambda *a, **k: io.BytesIO(b'{"embeddings": []}'))
        with self.assertRaises(RuntimeError): compare(self.a, self.b, authorized=True, transport=lambda *a, **k: io.BytesIO(b'not json'))

    @patch.dict(os.environ, {'GEMINI_API_KEY': ''})
    def test_missing_key(self):
        with self.assertRaises(ValueError): compare(self.a, self.b, authorized=True, transport=self.fake)

    @patch.dict(os.environ, {'GEMINI_API_KEY': 'fake'})
    def test_limits_and_university(self):
        self.a['mata_kuliah'][0]['cpmk'][0]['sub_cpmk'][0]['materi'] = ['x'] * MAX_ITEMS
        with self.assertRaises(ValueError): compare(self.a, self.b, authorized=True, transport=self.fake)
        self.b['mata_kuliah'][0]['universitas'] = 'One'
        with self.assertRaises(ValueError): compare(self.a, self.b, authorized=True, transport=self.fake)


if __name__ == '__main__':
    unittest.main()
