"""SQLite run lifecycle, retry, and summary checks with a fake adapter."""

import json
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from rps_analyzer.layer1 import plan
from rps_analyzer.run_store import RunStore
from rps_analyzer.storage import SnapshotStore

FIXTURE = ROOT / "data" / "fixtures" / "rps-perancangan-basis-data.json"


class FakeAdapter:
    model = "test-model"

    def __init__(self, fail_twice: bool = False):
        self.calls = {}
        self.fail_twice = fail_twice
        self.last_payload = None

    def generate_json(self, task, payload, config=None):
        self.last_payload = payload
        item_id = payload["item_id"]
        count = self.calls.get(item_id, 0) + 1
        self.calls[item_id] = count
        if self.fail_twice and item_id == "CPMK-01":
            raise RuntimeError("synthetic persistent failure")
        if count == 1:
            return {"item_id": item_id, "criteria": "malformed"}
        criteria = [
            {"criterion_id": criterion["id"], "status": "SCORED", "score": 2,
             "evidence": [{"item_id": item_id, "quote": payload["original_text"][:12]}],
             "reason": "Teks yang diberikan menunjukkan pemenuhan kriteria"}
            for criterion in payload["criteria"]
        ]
        return {"item_id": item_id, "criteria": criteria}


def main() -> None:
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as directory:
        database = Path(directory) / "runs.sqlite3"
        SnapshotStore(database).save(payload)
        snapshots = SnapshotStore(database)
        revision_id = snapshots.save(payload)
        store = RunStore(database)
        try:
            store.execute(revision_id, FakeAdapter(), authorized=False)
        except PermissionError:
            pass
        else:
            raise AssertionError("run must require explicit authorization")

        try:
            store.execute("missing-revision", FakeAdapter(), authorized=True)
        except KeyError:
            pass
        else:
            raise AssertionError("unknown revision must be rejected")

        barrier = threading.Barrier(5)
        lock = threading.Lock()
        active_calls = [0, 0, 0]

        class ConcurrentAdapter(FakeAdapter):
            def generate_json(self, task, payload, config=None):
                with lock:
                    active_calls[0] += 1
                    active_calls[1] = max(active_calls[:2])
                    active_calls[2] += 1
                    first_five = active_calls[2] <= 5
                try:
                    if first_five:
                        barrier.wait(timeout=10)
                    return super().generate_json(task, payload, config)
                finally:
                    with lock:
                        active_calls[0] -= 1

        adapter = ConcurrentAdapter()
        run_id = store.execute(revision_id, adapter, authorized=True)
        assert active_calls[1] == 5
        run = store.get_run(run_id)
        assert run["status"] == "SUCCEEDED"
        assert run["total"] == 25
        assert run["progress"] == {"processed": 25, "total": 25, "remaining": 0}
        assert run["summary"]["items_ok"] == 25
        assert run["summary"]["items_error"] == 0
        assert all(cell["status"] == "SCORED" for item in run["items"] for cell in item["criteria"])
        assert all(set(criterion) == {"id", "descriptors"} for criterion in adapter.last_payload["criteria"])
        assert len(run["items"]) == len(plan(payload))
        assert run["summary"]["by_type"]["cpmk"]["score"] == 100.0
        assert all(item["attempts"] == 2 for item in run["items"])
        assert all(adapter.calls[item["item_id"]] == 2 for item in run["items"])

        entered = threading.Event()
        release = threading.Event()

        class PausedAdapter(FakeAdapter):
            def generate_json(self, task, request_payload, config=None):
                entered.set()
                if not release.wait(timeout=10):
                    raise TimeoutError("test release timed out")
                return super().generate_json(task, request_payload, config)

        active = {}
        def run_paused() -> None:
            try:
                active["run_id"] = RunStore(database).execute(revision_id, PausedAdapter(), authorized=True)
            except BaseException as error:
                active["error"] = error

        thread = threading.Thread(target=run_paused)
        thread.start()
        assert entered.wait(timeout=5)
        active_run_id = None
        for _ in range(100):
            with RunStore(database)._connection() as db:
                row = db.execute("SELECT run_id FROM l1_runs WHERE status='RUNNING'").fetchone()
            if row is not None:
                active_run_id = row[0]
                break
            threading.Event().wait(0.01)
        assert active_run_id is not None
        active_run = RunStore(database).get_run(active_run_id)
        assert active_run["status"] == "RUNNING"
        assert active_run["progress"]["processed"] == 0
        release.set()
        thread.join(timeout=20)
        assert not thread.is_alive()
        assert "error" not in active, active.get("error")
        assert RunStore(database).get_run(active["run_id"])["status"] == "SUCCEEDED"
        store = None
        snapshots = None
        del active_run, row, active, release, entered, thread, store, snapshots
        import gc
        gc.collect()

        failed_store = RunStore(database)
        failed_id = failed_store.execute(revision_id, FakeAdapter(fail_twice=True), authorized=True)
        failed = failed_store.get_run(failed_id)
        del failed_store
        gc.collect()
        assert failed["status"] == "PARTIAL"
        first = next(item for item in failed["items"] if item["item_id"] == "CPMK-01")
        assert first["status"] == "ERROR" and first["attempts"] == 2
        assert failed["summary"]["items_error"] == 1
        assert failed["summary"]["items_ok"] == 24
    print("Run persistence and single-retry checks passed")


if __name__ == "__main__":
    main()
