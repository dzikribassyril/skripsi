"""Layer 2 hierarchy planning, validation and persistence checks; stub only."""

import json
import sqlite3
import sys
import tempfile
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from rps_analyzer.layer2 import plan, validate_hierarchy
from rps_analyzer.layer2_store import Layer2Store
from rps_analyzer.storage import SnapshotStore

FIXTURE = ROOT / "data" / "fixtures" / "rps-perancangan-basis-data.json"


class FakeAlignmentAdapter:
    model = "stub-for-software-test"

    def __init__(self):
        self.calls = 0

    def generate_json(self, task, payload, config=None):
        assert task == "layer2_hierarchy" and config["authorized"] is True
        self.calls += 1
        paths = []
        for sub in payload["sub_cpmk"]:
            paths.append({
                "sub_cpmk_id": sub["id"], "sub_cpmk_label": "ALIGNED",
                "sub_cpmk_reason": "Teks Sub-CPMK mendukung CPMK.",
                "materi": [{"materi_id": item["id"], "label": "ALIGNED", "reason": "Materi mendukung Sub-CPMK."} for item in sub["materi"]],
            })
        return {"cpmk_id": payload["cpmk"]["id"], "label": "ALIGNED", "reason": "Semua jalur tercatat mendukung hierarki.", "jalur": paths}


def main():
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    tasks = plan(payload)
    expected = sum(len(course["cpmk"]) for course in payload["mata_kuliah"])
    assert len(tasks) == expected and all(task["kind"] == "hierarchy" for task in tasks)
    fake = FakeAlignmentAdapter()
    for task in tasks:
        validate_hierarchy(task, fake.generate_json("layer2_hierarchy", task, {"authorized": True}))
    assert fake.calls == len(tasks)
    if tasks:
        invalid = fake.generate_json("layer2_hierarchy", tasks[0], {"authorized": True})
        invalid["jalur"] = []
        try:
            validate_hierarchy(tasks[0], invalid)
        except ValueError:
            pass
        else:
            raise AssertionError("Missing represented hierarchy paths must fail validation")
    with tempfile.TemporaryDirectory() as directory:
        db = Path(directory) / "layer2.sqlite"
        revision = SnapshotStore(db).save(payload)
        store = Layer2Store(db)
        adapter = FakeAlignmentAdapter()
        try:
            store.execute(revision, adapter)
        except PermissionError:
            pass
        else:
            raise AssertionError("Layer 2 must require explicit endpoint approval")
        run_id = store.execute(revision, adapter, authorized=True)
        result = store.latest_successful(revision)
        assert result["run_id"] == run_id and result["status"] == "SUCCEEDED"
        assert len(result["results"]) == expected and adapter.calls == expected
        with closing(sqlite3.connect(db)) as connection:
            assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
    print("Layer 2 one-request-per-CPMK hierarchy checks passed; stub only")


if __name__ == "__main__":
    main()
