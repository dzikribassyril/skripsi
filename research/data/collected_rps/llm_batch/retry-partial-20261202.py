import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / 'src'))
from rps_collection.llm_extract import extract_llm, load_api_key

load_api_key()

base = root / 'data' / 'collected_rps'
audit = json.loads((base / 'llm_batch' / 'audit-six-folders-20261202T030353Z.json').read_text(encoding='utf-8'))
run = base / 'llm_batch' / ('retry-partial-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
run.mkdir(exist_ok=False)
rows = [r for r in audit['records'] if r['status'] == 'parsial']
assert len(rows) == 11

def process(row):
    relative = Path(row['file'])
    output = run / (relative.parent.name + '--' + relative.stem + '.json')
    record = {'file': row['file'], 'previous_status': 'parsial', 'output': str(output.relative_to(base)), 'model': 'skripsi', 'timeout_seconds_per_chunk': 120, 'attempts': 1}
    try:
        result = extract_llm(base / relative, output, 'skripsi', timeout=120)
        record.update(status=result['status'], error=result.get('error'), candidate_count=len(result['candidates']), chunks=[{'status': c['status'], 'error': c.get('error'), 'item_errors': c.get('item_errors', [])} for c in result['chunks']])
    except Exception as e:
        record.update(status='failed', error=f'{type(e).__name__}: extraction failed')
    with (run / (output.stem + '.manifest.json')).open('x', encoding='utf-8') as f:
        json.dump(record, f, ensure_ascii=False, indent=2)
    print(json.dumps(record, ensure_ascii=False), flush=True)
    return record

print('RUN ' + str(run), flush=True)
with ThreadPoolExecutor(max_workers=2) as executor:
    futures = [executor.submit(process, row) for row in rows]
    records = [future.result() for future in as_completed(futures)]
manifest = {'purpose': 'exploratory review only; no fine-tuning rights asserted; manual review required', 'source_audit': 'llm_batch/audit-six-folders-20261202T030353Z.json', 'model': 'skripsi', 'endpoint': 'http://localhost:20128/v1/chat/completions', 'finished_at': datetime.now(timezone.utc).isoformat(), 'records': records}
with (run / 'manifest.json').open('x', encoding='utf-8') as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2)
print('COMPLETE ' + str(run / 'manifest.json'), flush=True)
