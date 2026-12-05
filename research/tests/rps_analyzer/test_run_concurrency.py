"""Bounded worker, cancellation, progress and rate-limit checks with fake requests."""
import json
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from rps_analyzer.run_store import RunStore
from rps_analyzer.storage import SnapshotStore


class Adapter:
    model = "fake"

    def __init__(self):
        self.lock = threading.Lock()
        self.entered = threading.Event()
        self.release = threading.Event()
        self.calls = []
        self.active = 0
        self.peak = 0

    def generate_json(self, task, payload, config=None):
        with self.lock:
            self.calls.append(payload["item_id"])
            self.active += 1
            self.peak = max(self.peak, self.active)
            if self.active == 2:
                self.entered.set()
        assert self.release.wait(5)
        with self.lock:
            self.active -= 1
        return {"item_id": payload["item_id"], "criteria": [
            {"criterion_id": c["id"], "status": "SCORED", "score": 2,
             "evidence": [{"item_id": payload["item_id"], "quote": payload["original_text"][:12]}],
             "reason": "Teks yang diberikan menunjukkan pemenuhan kriteria"}
            for c in payload["criteria"]]}


def main():
    payload = json.loads((ROOT / "data/fixtures/rps-perancangan-basis-data.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as directory:
        db = Path(directory) / "test.sqlite"
        revision = SnapshotStore(db).save(payload)
        store = RunStore(db)
        adapter = Adapter()
        run_id = store.register(revision, adapter)
        errors = []
        def run():
            try:
                store.execute(revision, adapter, authorized=True, registered=True, run_id=run_id)
            except Exception as error:
                errors.append(error)
        worker = threading.Thread(target=run)
        worker.start()
        assert adapter.entered.wait(5)
        assert adapter.peak == 2
        try:
            store.execute(revision, adapter, authorized=True, registered=True, run_id=run_id)
            raise AssertionError("duplicate claim succeeded")
        except ValueError:
            pass
        store.request_cancel(run_id)
        adapter.release.set()
        worker.join(10)
        assert not worker.is_alive() and not errors, errors
        result = store.get_run(run_id)
        assert result["status"] == "CANCELLED"
        assert result["processed"] == len(result["items"]) == len(adapter.calls) == 2
        assert len(set(adapter.calls)) == 2
        assert all(item["attempts"] == 1 for item in result["items"])

        class Limited:
            model = "fake"
            def generate_json(self, *args, **kwargs):
                raise RuntimeError("HTTP 429 rate limit")
        limited = store.execute(revision, Limited(), authorized=True)
        result = store.get_run(limited)
        assert result["status"] == "FAILED"
        assert 1 <= result["processed"] <= 2
        assert all(item["attempts"] == 1 and "429" in item["error"] for item in result["items"])


if __name__ == "__main__":
    main()
