"""SQLite fallback selection for legacy and incomplete runs, without network access."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))
from rps_analyzer.run_store import RunStore


def main():
    with tempfile.TemporaryDirectory() as directory:
        store = RunStore(Path(directory) / 'runs.sqlite3')
        with store._connection() as db:
            for run_id, revision, status, started, processed in [
                ('old', 'r', 'SUCCEEDED', '2026-01-01', 1),
                ('legacy', 'r', 'SUCCEEDED', '2026-01-02', 1),
                ('other', 'other', 'SUCCEEDED', '2026-01-03', 1),
                ('incomplete', 'r', 'SUCCEEDED', '2026-01-04', 0),
                ('failed', 'r', 'FAILED', '2026-01-05', 1),
                ('new', 'r', 'CANCELLED', '2026-01-06', 1),
            ]:
                db.execute('INSERT INTO l1_runs (run_id,revision_id,model,rubric_version,status,started_at,total,processed) VALUES (?,?,?,?,?,?,1,?)',
                           (run_id, revision, 'unknown', 'legacy', status, started, processed))
                if processed:
                    db.execute("INSERT INTO l1_item_results VALUES (?,0,'x','cpmk','OK',1,'[]',NULL)", (run_id,))
            before = list(db.execute('SELECT * FROM l1_runs ORDER BY run_id'))
            items_before = list(db.execute('SELECT * FROM l1_item_results ORDER BY run_id'))
        assert store.compatible_previous_run('new')['run_id'] == 'legacy'
        with store._connection() as db:
            assert list(db.execute('SELECT * FROM l1_runs ORDER BY run_id')) == before
            assert list(db.execute('SELECT * FROM l1_item_results ORDER BY run_id')) == items_before
            db.execute("UPDATE l1_runs SET revision_id='missing' WHERE run_id='new'")
        assert store.compatible_previous_run('new') is None
    print('SQLite legacy fallback checks passed')


if __name__ == '__main__':
    main()
