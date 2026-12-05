"""Run with python tests/rps_collection/test_catalog_extract.py."""
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from rps_collection.catalog import Catalog, COURSES, queries
from rps_collection.extract import extract


def main():
    assert len(COURSES) == 9 and all(queries(name) for name in COURSES)
    with tempfile.TemporaryDirectory() as directory:
        catalog = Catalog(Path(directory) / 'catalog.sqlite3')
        assert catalog.add('https://example.org/rps.pdf', 'ai', query='test')
        assert not catalog.add('https://example.org/rps.pdf', 'ai')
        assert catalog.get('https://example.org/rps.pdf')['query'] == 'test'
        catalog.update('https://example.org/rps.pdf', 'downloaded', {'sha256': 'test'})
        assert catalog.get('https://example.org/rps.pdf')['metadata']['sha256'] == 'test'
    fake = {'sha256': 'abc', 'blocks': [1], 'warnings': [], 'records': [{'kind': 'CPMK', 'code': 'CPMK1', 'text': 'Teks', 'evidence': 'Teks', 'page': 2, 'rect': [0, 0, 1, 1]}]}
    with patch('rps_collection.extract.extract_document', return_value=fake):
        result = extract('test.pdf')
        assert result['completeness'] == {'cpmk_detected': True, 'sub_cpmk_detected': False}
        assert result['candidates'][0]['location']['page'] == 2
        assert result['candidates'][0]['parent_cpmk_id'] is None
        assert extract('test.docx')['candidates'][0]['location'] is None
    print('Catalog and draft extraction checks passed')


if __name__ == '__main__':
    main()
