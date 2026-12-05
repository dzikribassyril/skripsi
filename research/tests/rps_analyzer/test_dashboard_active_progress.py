"""Exercise active Layer 1 rendering with synthetic data and no model requests."""
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from rps_analyzer.layer1 import plan
from rps_analyzer.run_store import RunStore
from rps_analyzer.storage import SnapshotStore


def main():
    payload = {"mata_kuliah": [{"id": "course", "nama": "Synthetic", "universitas": "Test", "program_studi": None, "kode": None, "sks": None, "semester": None, "dokumen": {"judul": "Synthetic", "uri": None, "tanggal": None, "catatan": None}, "cpmk": [{"id": "c1", "teks": "Synthetic outcome", "sub_cpmk": [{"id": "s1", "teks": "Synthetic sub outcome", "materi": ["Synthetic material"], "metode": []}]}]}]}
    with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"RPS_ANALYZER_DB": str(Path(directory) / "test.sqlite3")}):
        db = Path(os.environ["RPS_ANALYZER_DB"])
        revision = SnapshotStore(db).save(payload)
        store = RunStore(db)
        class Adapter:
            model = "mock"
        run_id = store.register(revision, Adapter())
        task = plan(payload)[0]
        cells = [{"criterion_id": criterion, "status": "SCORED", "score": 2, "reason": "Teks yang diberikan sesuai", "evidence": [], "item_type": "cpmk"} for criterion in task["criteria"]]
        import json
        with store._connection() as connection:
            connection.execute("UPDATE l1_runs SET status='RUNNING', processed=2 WHERE run_id=?", (run_id,))
            connection.execute("INSERT INTO l1_item_results VALUES (?,?,?,?,?,?,?,?)", (run_id, 0, "c1", "cpmk", "OK", 1, json.dumps(cells), None))
            connection.execute("INSERT INTO l1_item_results VALUES (?,?,?,?,?,?,?,?)", (run_id, 1, "s1", "sub_cpmk", "ERROR", 2, None, "synthetic failure"))
        with patch("rps_analyzer.openai_compatible_adapter.OpenAICompatibleAdapter.generate_json", side_effect=AssertionError("unexpected API call")):
            app = AppTest.from_file(str(ROOT / "src/rps_analyzer/dashboard.py"), default_timeout=20).run()
            app.get("segmented_control")[0].set_value("Standards-Based Quality Assessment").run()
            assert not app.exception, [str(error.value) for error in app.exception]
            assert app.progress[0].value == 66
            assert any("synthetic failure" in element.value for element in app.error)
            assert any("belum selesai diproses" in element.value for element in app.info)
            assert not any("Tidak ada item pada snapshot" in element.value for element in app.info)
            assert any("CPMK 01" in element.label for element in app.expander)
            assert any("100%" in element.value for element in app.markdown)
    print("Active dashboard progress checks passed")


if __name__ == "__main__":
    main()
