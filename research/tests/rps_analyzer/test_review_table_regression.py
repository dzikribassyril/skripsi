"""Regression checks for the editable review grids."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from streamlit.testing.v1 import AppTest


def test_review_table_roundtrip():
    app = AppTest.from_string('''
import streamlit as st
from rps_analyzer.dashboard import _review_rows
if "rows" not in st.session_state:
    st.session_state.rows = {
        "CPMK": [{"id": "a", "teks": "First", "induk": "", "original": {"extra": "kept"}}, {"id": "b", "teks": "Second", "induk": ""}],
        "Sub-CPMK": [{"id": "s", "teks": "Child", "induk": "a"}],
        "Bahan Kajian": [],
    }
_review_rows(st.session_state.rows, "test")
''').run()
    assert not app.exception and len(app.data_editor) == 3

    def change(kind, version, edited=None, added=None, deleted=None):
        app.session_state[f"review-table-test-{kind}-{version}"] = {
            "edited_rows": edited or {}, "added_rows": added or [], "deleted_rows": deleted or []}
        app.run()
        assert not app.exception

    change("CPMK", 0, edited={0: {"Teks": "Edited"}}, added=[{"Teks": "New"}])
    rows = app.session_state["rows"]
    assert rows["CPMK"][0]["teks"] == "Edited"
    assert rows["CPMK"][0]["original"] == {"extra": "kept"}
    assert len(rows["CPMK"]) == 3 and rows["CPMK"][2]["id"]
    change("CPMK", 1, deleted=[0])
    assert len(rows["CPMK"]) == 3 and app.warning
    change("Sub-CPMK", 0, edited={0: {"Induk": "CPMK-02: Second"}})
    assert rows["Sub-CPMK"][0]["induk"] == "b"
    change("CPMK", 2, deleted=[0])
    assert [row["id"] for row in rows["CPMK"]][:1] == ["b"]
    assert app.data_editor[1].value.iloc[0]["Kode"] == "CPMK-01-SUB-01"


if __name__ == "__main__":
    test_review_table_roundtrip()
