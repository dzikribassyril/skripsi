"""Headless repository tests against an isolated database."""
import json
import os
import sys
import tempfile
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from rps_analyzer.storage import SnapshotStore


def main():
    with tempfile.TemporaryDirectory() as directory:
        os.environ["RPS_ANALYZER_DB"] = str(Path(directory) / "test.sqlite3")
        store = SnapshotStore(Path(os.environ["RPS_ANALYZER_DB"]))
        payload = json.loads((ROOT / "data/fixtures/rps-perancangan-basis-data.json").read_text(encoding="utf-8"))
        store.save(payload)
        app = AppTest.from_file(str(ROOT / "src/rps_analyzer/dashboard.py"), default_timeout=20).run()
        assert not app.exception, [str(x.value) for x in app.exception]
        assert [tab.label for tab in app.tabs] == ["Kelola RPS", "Impor JSON", "PDF atau DOCX (eksperimental)"]
        assert len(app.data_editor) == 3
        revision = store.list_revisions()[0]["revision_id"]
        app.selectbox(key="crud-choice").select(revision).run()
        assert not app.exception, [str(x.value) for x in app.exception]
        editor = app.data_editor[0]
        old = payload["mata_kuliah"][0]["cpmk"][0]["teks"]
        app.session_state[editor.key] = {"edited_rows": {0: {"teks": old + " uji"}}, "added_rows": [], "deleted_rows": []}
        app.run()
        next(button for button in app.button if button.label == "Simpan sebagai revisi baru").click().run()
        assert not app.exception, [str(x.value) for x in app.exception]
        saved = store.load(store.list_revisions()[0]["revision_id"])
        assert saved["mata_kuliah"][0]["cpmk"][0]["teks"] == old + " uji"
        assert saved["mata_kuliah"][0]["cpmk"][0]["sub_cpmk"] == payload["mata_kuliah"][0]["cpmk"][0]["sub_cpmk"]
        assert any("Unggah dokumen" in item.value for item in app.info)

        os.environ.pop("RPS_ANALYZER_DB", None)
    print("Dashboard AppTest passed")


if __name__ == "__main__":
    main()
