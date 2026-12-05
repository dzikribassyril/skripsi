"""Self-checks for immutable run metadata and conservative rationale gate."""

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from rps_analyzer.run_store import RunStore, _validate_reason_language
from rps_analyzer.storage import SnapshotStore
from test_run_store import FakeAdapter, FIXTURE


def main() -> None:
    valid = [{"reason": "Rumusan yang diberikan menunjukkan tindakan terukur"}]
    _validate_reason_language(valid)
    for value in ("not enough information", "tidak cukup informasi", "kriteria LO01 tidak dijelaskan"):
        try:
            _validate_reason_language([{"reason": value}])
        except ValueError:
            pass
        else:
            raise AssertionError(f"generic/foreign rationale accepted: {value}")

    with tempfile.TemporaryDirectory() as directory:
        database = Path(directory) / "run.sqlite3"
        revision = SnapshotStore(database).save(json.loads(FIXTURE.read_text(encoding="utf-8")))
        run_id = RunStore(database).execute(revision, FakeAdapter(), authorized=True, seed=17)
        run = RunStore(database).get_run(run_id)
        assert run["seed"] == 17 and run["prompt_version"] == "v1"
        assert run["model_revision"] is None
        assert run["status"] == "SUCCEEDED"
        assert RunStore.mark_stale(database, run_id, older_than_hours=1) is False
    print("Run metadata and rationale gate checks passed")


if __name__ == "__main__":
    main()
