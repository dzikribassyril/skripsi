import json
import io
from email.message import Message
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rps_collection.llm_extract import chunks, extract_llm, request_model, validate_items


class LLMExtractionTests(unittest.TestCase):
    def test_event_stream_transport(self):
        events = [
            {'model': 'actual', 'choices': [{'index': 0, 'delta': {'content': '{"items":'}, 'finish_reason': None}]},
            {'model': 'actual', 'choices': [{'index': 0, 'delta': {'content': '[]}'}, 'finish_reason': 'stop'}]},
        ]
        class Response(io.BytesIO):
            def __init__(self, complete=True):
                super().__init__((''.join('data: ' + json.dumps(e) + '\n\n' for e in events) +
                                  ('data: [DONE]\n' if complete else '')).encode())
                self.headers = Message()
                self.headers['Content-Type'] = 'text/event-stream'
        with patch('rps_collection.llm_extract.build_opener') as opener:
            opener.return_value.open.return_value = Response()
            result = request_model({'model': 'mock'}, 1)
            self.assertEqual(json.loads(result['choices'][0]['message']['content']), {'items': []})
            self.assertEqual(result['model'], 'actual')
            self.assertEqual(result['stream_events'], events)
            opener.return_value.open.return_value = Response(False)
            self.assertEqual(request_model({'model': 'mock'}, 1)['choices'][0]['finish_reason'], 'stop')
            events[-1]['choices'][0]['finish_reason'] = None
            opener.return_value.open.return_value = Response(False)
            with self.assertRaisesRegex(ValueError, 'incomplete event stream'):
                request_model({'model': 'mock'}, 1)

    def test_grounding(self):
        block = {'block_id': 'b0:0', 'text': 'CPMK 1 Menguji sistem', 'page': 1, 'rect': [1, 2, 3, 4]}
        item = {'component_type': 'CPMK', 'block_id': 'b0:0',
                'evidence_quote': 'CPMK 1 Menguji sistem', 'source_label': 'CPMK 1'}
        result = validate_items(json.dumps({'items': [item]}), [block])
        self.assertIsNone(result[0]['parent_cpmk_id'])
        self.assertEqual(validate_items('```json\n' + json.dumps({'items': [item]}) + '\n```', [block]), result)
        with self.assertRaises(ValueError):
            validate_items('prefix ```json\n{}\n```', [block])
        for key, value in [('evidence_quote', 'Menguji perangkat'),
                           ('source_label', 'CPMK 2'), ('component_type', 'CPL')]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_items(json.dumps({'items': [{**item, key: value}]}), [block])

    def test_alias_multiline_and_partial_failures(self):
        blocks = [{'block_id': 'b50:0', 'text': 'Mahasiswa dapat', 'page': 1, 'rect': [1, 2, 3, 4]},
                  {'block_id': 'b51:0', 'text': 'menjelaskan sistem operasi', 'page': 1, 'rect': [1, 5, 3, 6]},
                  {'block_id': 'b52:0', 'text': 'Mahasiswa dapat', 'page': 2, 'rect': [1, 2, 3, 4]}]
        item = {'component_type': 'CPMK', 'source_label': None, 'evidence': [
            {'block_id': 'b50', 'quote': 'Mahasiswa dapat'},
            {'block_id': 'b51', 'quote': 'menjelaskan sistem operasi'}]}
        errors = []
        result = validate_items(json.dumps({'items': [item, {**item, 'evidence': [
            {'block_id': 'missing', 'quote': 'Mahasiswa dapat'}]}]}), blocks, errors=errors)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['text_candidate'], 'Mahasiswa dapat menjelaskan sistem operasi')
        self.assertEqual(result[0]['completeness'], 'unverified')
        self.assertIsNone(result[0]['evidence_quote'])
        self.assertEqual(result[0]['evidence'][1]['location']['rect'], [1, 5, 3, 6])
        self.assertEqual(len(errors), 1)
        tsv = 'CPMK\tb51\tmenjelaskan sistem operasi\tnull'
        self.assertEqual(validate_items(json.dumps({'items': tsv}), blocks)[0]['block_id'], 'b51:0')
        self.assertEqual(len(chunks([{'text': 'long outcome', 'page': 1, 'rect': []}], 3)), 1)

    def test_chunks_and_failures_persist_without_overwrite(self):
        blocks = [{'text': 'CPMK 1 Menguji', 'page': 1, 'rect': [0, 0, 1, 1]},
                  {'text': 'Sub CPMK 2 Menulis', 'page': 2, 'rect': [0, 0, 1, 1]}]
        self.assertEqual(''.join(b['text'] for c in chunks(blocks, 5) for b in c),
                         ''.join(b['text'] for b in blocks))
        calls = []
        def mock_transport(payload, timeout):
            calls.append(payload)
            if len(calls) == 2:
                return {'choices': [{'message': {'content': 'not JSON'}}]}
            batch = json.loads(payload['messages'][1]['content'])
            return {'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps({'items': [
                {'block_id': batch[0]['block_id'], 'component_type': 'CPMK',
                 'evidence_quote': batch[0]['text'], 'source_label': None}]})}}]}
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'result.json'
            with patch('rps_collection.llm_extract.extract_document', return_value={
                    'sha256': 'abc', 'warnings': [], 'blocks': blocks}):
                result = extract_llm(Path('sample.pdf'), output, 'mock', chunk_size=20, transport=mock_transport)
                self.assertEqual(result['status'], 'partial_requires_manual_review')
                self.assertEqual([c['status'] for c in result['chunks']], ['ok', 'failed'])
                self.assertEqual(json.loads(output.read_text(encoding='utf-8')), result)
                with self.assertRaises(FileExistsError):
                    extract_llm(Path('sample.pdf'), output, 'mock', transport=mock_transport)
                self.assertEqual(len(calls), 2)


if __name__ == '__main__':
    unittest.main()
