"""Real SQLite fallback compatibility checks without network access."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))
from rps_analyzer.run_store import RunStore


def main():
    with tempfile.TemporaryDirectory() as directory:
        store = RunStore(Path(directory) / 'test.sqlite3')
        with store._connection() as db:
            db.execute("INSERT INTO l1_runs (run_id,revision_id,model,rubric_version,status,started_at,total,processed,prompt_version,model_revision,compatibility_key) VALUES ('old','r','m','rubric','SUCCEEDED','2026-01-01',1,1,'v1','rev','key')")
            db.execute("INSERT INTO l1_item_results VALUES ('old',0,'x','cpmk','OK',1,'[]',NULL)")
            db.execute("INSERT INTO l1_runs (run_id,revision_id,model,rubric_version,status,started_at,total,processed,prompt_version,model_revision,compatibility_key) VALUES ('new','r','m','rubric','FAILED','2026-01-02',1,0,'v1','rev','key')")
        assert store.compatible_previous_run('new')['run_id'] == 'old'
        for column, value in [('revision_id','other'), ('rubric_version','other'), ('model','other'), ('model_revision','other'), ('prompt_version','other'), ('seed',42), ('compatibility_key',None)]:
            with store._connection() as db:
                original = db.execute(f'SELECT {column} FROM l1_runs WHERE run_id=?', ('new',)).fetchone()[0]
                db.execute(f'UPDATE l1_runs SET {column}=? WHERE run_id=?', (value, 'new'))
            previous = store.compatible_previous_run('new')
            assert (previous is None if column == 'revision_id' else previous['run_id'] == 'old'), column
            with store._connection() as db:
                db.execute(f'UPDATE l1_runs SET {column}=? WHERE run_id=?', (original, 'new'))
        with store._connection() as db:
            db.execute("UPDATE l1_item_results SET status='ERROR' WHERE run_id='old'")
        assert store.compatible_previous_run('new') is None
    print('SQLite fallback checks passed')


if __name__ == '__main__':
    main()
