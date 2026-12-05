"""CLI for manually discovered RPS candidates and review-only extraction."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from .catalog import COURSES, Catalog, queries
from .download import download
from .extract import extract

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'data' / 'collected_rps'


def main() -> None:
    parser = argparse.ArgumentParser(description='Collect public RPS documents and provisional outcome candidates')
    parser.add_argument('--data-dir', type=Path, default=DATA)
    sub = parser.add_subparsers(dest='command', required=True)
    query = sub.add_parser('queries', help='Print search queries for a course')
    query.add_argument('course', choices=COURSES)
    add = sub.add_parser('add', help='Record a discovered direct URL')
    add.add_argument('course', choices=COURSES)
    add.add_argument('url')
    add.add_argument('--source-page')
    add.add_argument('--title')
    add.add_argument('--query')
    fetch = sub.add_parser('fetch', help='Download one cataloged URL, then extract draft candidates')
    fetch.add_argument('url')
    fetch.add_argument('--authorize-download', action='store_true', help='Confirm site terms and permission to download')
    llm = sub.add_parser('extract-llm', help='Extract review-only candidates from a collected PDF using localhost')
    llm.add_argument('pdf', type=Path)
    llm.add_argument('--output', type=Path, required=True)
    llm.add_argument('--model', required=True)
    llm.add_argument('--chunk-size', type=int, default=6000)
    llm.add_argument('--timeout', type=float, default=120)
    show = sub.add_parser('show', help='Show candidate and collection status')
    show.add_argument('url')
    args = parser.parse_args()
    if args.command == 'queries':
        print('\n'.join(queries(args.course)))
        return
    data = args.data_dir.resolve()
    raw = (ROOT / 'data' / 'raw').resolve()
    if data == raw or raw in data.parents:
        parser.error('data directory must be outside immutable raw data')
    if args.command == 'extract-llm':
        from .llm_extract import extract_llm, load_api_key
        load_api_key()
        pdf = args.pdf.resolve()
        output = args.output.resolve()
        originals = (data / 'originals').resolve()
        if originals not in pdf.parents or not pdf.is_file():
            parser.error('PDF must be an existing file in the collection originals directory')
        if output == raw or raw in output.parents or output == originals or originals in output.parents:
            parser.error('output must be outside immutable raw data and collection originals')
        result = extract_llm(pdf, output, args.model, chunk_size=args.chunk_size, timeout=args.timeout)
        print(json.dumps({'output': str(output), 'status': result['status'],
                          'failed_chunks': sum(c['status'] == 'failed' for c in result['chunks'])}, indent=2))
        if result['status'] != 'draft_requires_manual_review':
            sys.exit(1)
        return
    catalog = Catalog(data / 'catalog.sqlite3')
    if args.command == 'add':
        print('added' if catalog.add(args.url, args.course, source_page=args.source_page, title=args.title, query=args.query) else 'already cataloged')
    elif args.command == 'show':
        print(json.dumps(catalog.get(args.url), ensure_ascii=False, indent=2))
    else:
        if not args.authorize_download:
            parser.error('fetch requires --authorize-download after verifying site terms')
        candidate = catalog.get(args.url)
        if candidate['status'] in {'downloaded', 'duplicate'}:
            parser.error('candidate already processed; use show to inspect it')
        try:
            result = download(args.url, data / 'originals', [ROOT / 'data' / 'raw' / 'pdf'])
        except (ValueError, OSError) as error:
            catalog.update(args.url, 'download_failed', {'error': str(error), 'checked_at': datetime.now(timezone.utc).isoformat()})
            raise
        result.update({'downloaded_at': datetime.now(timezone.utc).isoformat(), 'reuse_permission': 'unknown'})
        catalog.update(args.url, 'duplicate' if result['duplicate'] else 'downloaded', result)
        try:
            draft = extract(result['path'])
            draft.update({'source_url': args.url, 'course_group_candidate': candidate['course_group'], 'reuse_permission': 'unknown'})
            import hashlib
            source_id = hashlib.sha256(args.url.encode('utf-8')).hexdigest()[:16]
            destination = data / 'extracted' / (result['sha256'] + '-' + source_id + '.json')
            destination.parent.mkdir(parents=True, exist_ok=True)
            try:
                with destination.open('x', encoding='utf-8') as stream:
                    json.dump(draft, stream, ensure_ascii=False, indent=2)
            except FileExistsError:
                pass
            result['extraction_path'] = str(destination)
            result['extraction_status'] = draft['status']
            result['completeness'] = draft['completeness']
        except Exception as error:
            result['extraction_status'] = 'failed'
            result['extraction_error'] = f'{type(error).__name__}: {error}'
        catalog.update(args.url, 'duplicate' if result['duplicate'] else 'downloaded', result)
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError) as error:
        print(f'Error: {error}', file=sys.stderr)
        sys.exit(1)
