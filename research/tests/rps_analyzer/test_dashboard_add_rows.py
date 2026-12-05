"""Regression checks for dynamic dashboard component rows."""
import os
import sys
import tempfile
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))


def main():
    with tempfile.TemporaryDirectory() as directory:
        previous = os.environ.get("RPS_ANALYZER_DB")
        os.environ["RPS_ANALYZER_DB"] = str(Path(directory) / "test.sqlite3")
        try:
            app = AppTest.from_file(str(ROOT / "src/rps_analyzer/dashboard.py"), default_timeout=20).run()
            assert not app.exception, [str(x.value) for x in app.exception]
            for editor in list(app.data_editor):
                key = editor.key
                app.session_state[key] = {"edited_rows": {}, "added_rows": [{}], "deleted_rows": []}
                app.run()
                assert not app.exception, [str(x.value) for x in app.exception]
                app.session_state[key] = {"edited_rows": {}, "added_rows": [{"kode": "K1", "teks": "Rumusan uji"}], "deleted_rows": []}
                app.run()
                assert not app.exception, [str(x.value) for x in app.exception]
                token = key.removeprefix("review-table-")
                kind = next(k for k in ("Sub-CPMK", "CPMK", "Bahan Kajian") if token.endswith("-" + k))
                rows_key = "repository-rows-" + token[:-(len(kind) + 1)]
                assert app.session_state[rows_key][kind][-1]["teks"] == "Rumusan uji"
        finally:
            if previous is None:
                os.environ.pop("RPS_ANALYZER_DB", None)
            else:
                os.environ["RPS_ANALYZER_DB"] = previous
    print("Dashboard dynamic row AppTest passed")


if __name__ == "__main__":
    main()
