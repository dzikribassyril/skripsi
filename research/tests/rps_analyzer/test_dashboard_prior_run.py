"""Verify failed-run display with synthetic records and no external requests."""
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from rps_analyzer.run_store import RunStore
from rps_analyzer.storage import SnapshotStore


def main():
    payload = {"mata_kuliah": [{"id": "course", "nama": "Synthetic", "universitas": "Test", "program_studi": None, "kode": None, "sks": None, "semester": None, "dokumen": {"judul": "Synthetic", "uri": None, "tanggal": None, "catatan": None}, "cpmk": [{"id": "c1", "teks": "Synthetic outcome", "sub_cpmk": []}]}]}
    with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"RPS_ANALYZER_DB": str(Path(directory) / "test.sqlite3")}):
        db = Path(os.environ["RPS_ANALYZER_DB"])
        revision = SnapshotStore(db).save(payload)
        store = RunStore(db)
        class Adapter:
            model = "mock"
        prior_id = store.register(revision, Adapter())
        with store._connection() as connection:
            connection.execute("UPDATE l1_runs SET status='SUCCEEDED', processed=total, compatibility_key='verified-test-key', model_revision='rev' WHERE run_id=?", (prior_id,))
            connection.execute("INSERT INTO l1_item_results VALUES (?,0,'c1','cpmk','OK',1,'[]',NULL)", (prior_id,))
        current_id = store.register(revision, Adapter())
        with store._connection() as connection:
            connection.execute("UPDATE l1_runs SET status='FAILED', compatibility_key='verified-test-key', model_revision='rev' WHERE run_id=?", (current_id,))
        prior = store.get_run(prior_id)
        with patch("rps_analyzer.openai_compatible_adapter.OpenAICompatibleAdapter.generate_json", side_effect=AssertionError("unexpected API call")):
            app = AppTest.from_file(str(ROOT / "src/rps_analyzer/dashboard.py"), default_timeout=20).run()
            app.get("segmented_control")[0].set_value("Standards-Based Quality Assessment").run()
            assert not app.exception, [str(error.value) for error in app.exception]
            warnings = [element.value for element in app.warning]
            assert any(current_id in value and "FAILED" in value for value in warnings)
            assert any(prior_id in value and "Bukan hasil run terbaru" in value for value in warnings)
    print("Dashboard prior-run display checks passed")


if __name__ == "__main__":
    main()
