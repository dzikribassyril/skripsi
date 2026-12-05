import copy
import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from contextlib import closing
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
from rps_analyzer.storage import SnapshotStore
from rps_analyzer.layer3_hierarchy_store import HierarchyStore

ROOT = Path(__file__).resolve().parents[2]


def fake_generate(self, name, task, schema=None, config=None):
    return {**{k: task[k] for k in ("left_id", "right_id", "component")}, "label": "BERBEDA", "reason": "stub", "evidence": [{"item_id": task["left_id"], "quote": task["left_text"]}, {"item_id": task["right_id"], "quote": task["right_text"]}]}


class DashboardHierarchyTests(unittest.TestCase):
    def test_consent_execution_and_separate_persistence(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"RPS_ANALYZER_DB": str(Path(directory) / "test.sqlite3"), "OPENAI_BASE_URL": "https://example.invalid/v1", "OPENAI_MODEL": "stub"}), patch("rps_analyzer.openai_compatible_adapter.OpenAICompatibleAdapter.generate_json", fake_generate):
            store = SnapshotStore(os.environ["RPS_ANALYZER_DB"])
            payload = json.loads((ROOT / "data/fixtures/rps-perancangan-basis-data.json").read_text(encoding="utf-8"))
            other = copy.deepcopy(payload)
            other["mata_kuliah"][0]["id"] = "other"
            other["mata_kuliah"][0]["universitas"] = "Other University"
            store.save(payload)
            store.save(other)
            app = AppTest.from_file(str(ROOT / "src/rps_analyzer/dashboard.py"), default_timeout=30).run()
            app.segmented_control(key="dashboard_page").set_value("External Comparison").run()
            self.assertFalse(app.exception)
            button = next(x for x in app.button if x.label == "Jalankan perbandingan hierarkis")
            self.assertTrue(button.disabled)
            next(x for x in app.checkbox if "menyetujui pengiriman" in x.label).check().run()
            next(x for x in app.button if x.label == "Jalankan perbandingan hierarkis").click().run(timeout=30)
            self.assertFalse(app.exception, [x.value for x in app.exception])
            with closing(sqlite3.connect(os.environ["RPS_ANALYZER_DB"])) as db, db:
                self.assertEqual(db.execute("SELECT status FROM l3_hierarchy_runs").fetchone()[0], "SUCCEEDED")
                self.assertGreater(db.execute("SELECT count(*) FROM l3_hierarchy_pairs").fetchone()[0], 0)
                self.assertIsNone(db.execute("SELECT name FROM sqlite_master WHERE name='l3_runs'").fetchone())
            self.assertTrue(any("SKIPPED" in x.value for x in app.caption))

    def test_concurrent_run_is_blocked(self):
        with tempfile.TemporaryDirectory() as directory:
            database = str(Path(directory) / "test.sqlite3")
            store = HierarchyStore(database)
            with closing(sqlite3.connect(database)) as db, db:
                db.execute("INSERT INTO l3_hierarchy_runs VALUES ('one','a','b','stub','RUNNING','now',NULL)")
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute("INSERT INTO l3_hierarchy_runs VALUES ('two','c','d','stub','RUNNING','now',NULL)")


if __name__ == "__main__":
    unittest.main()
