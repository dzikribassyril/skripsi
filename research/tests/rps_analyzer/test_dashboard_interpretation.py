"""Evidence-based interpretation tests; imports dashboard helpers without running Streamlit."""

import ast
import json
import os
import sys
import tempfile
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "src" / "rps_analyzer" / "dashboard.py"
sys.path.insert(0, str(ROOT / "src"))

from rps_analyzer.run_store import RunStore
from rps_analyzer.storage import SnapshotStore


class FakeAdapter:
    model = "test-model"

    def generate_json(self, task, payload, config=None):
        return {
            "item_id": payload["item_id"],
            "criteria": [
                {
                    "criterion_id": criterion["id"],
                    "status": "SCORED",
                    "score": 2,
                    "evidence": [{"item_id": payload["item_id"], "quote": payload["original_text"][:12]}],
                    "reason": "Kriteria terpenuhi.",
                }
                for criterion in payload["criteria"]
            ],
        }


def main() -> None:
    source = APP.read_text(encoding="utf-8")
    module = ast.parse(source)
    wanted = {"_interpretation", "_validate_narrative", "_score_label", "_group_cells_by_item"}
    helpers = [node for node in module.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in wanted]
    namespace = {"Any": object}
    exec(compile(ast.Module(body=helpers, type_ignores=[]), str(APP), "exec"), namespace)
    cells = [{"criterion_id": "LO01", "status": "NE", "score": None, "reason": "Konteks tidak cukup", "evidence": [], "item_type": "cpmk"}]
    run = {"items": [{"item_type": "cpmk", "item_id": "CPMK-01", "status": "OK", "error": None, "criteria": cells}], "summary": {"by_type": {"cpmk": {"score": None, "scored_cells": 0, "evaluability": 0, "status_counts": {"NE": 1}, "criteria": {"LO01": None}}}}}
    report = namespace["_interpretation"](run)
    assert report["cells"]["cpmk"][0]["status"] == "NE"
    assert namespace["_score_label"](None) == "Belum dapat dihitung"
    grouped = namespace["_group_cells_by_item"]([
        {"item_id": "CPMK-01", "criterion_id": "LO01"},
        {"item_id": "CPMK-02", "criterion_id": "LO01"},
        {"item_id": "CPMK-01", "criterion_id": "LO02"},
    ])
    assert list(grouped) == ["CPMK-01", "CPMK-02"]
    assert [cell["criterion_id"] for cell in grouped["CPMK-01"]] == ["LO01", "LO02"]
    valid = {"summary": "Cakupan terbatas.", "strengths": "", "improvements": "Belum cukup bukti.", "recommended_actions": ""}
    assert namespace["_validate_narrative"](valid) == valid
    try:
        namespace["_validate_narrative"]({**valid, "strengths": "x" * 1801})
    except ValueError:
        pass
    else:
        raise AssertionError("Narrative length must be bounded")

    with tempfile.TemporaryDirectory() as directory:
        os.environ["RPS_ANALYZER_DB"] = str(Path(directory) / "dashboard.sqlite3")
        try:
            app = AppTest.from_file(str(APP), default_timeout=20).run()
            assert not app.exception, [str(error.value) for error in app.exception]
            assert any(element.value == "Repository RPS" for element in app.header)
            assert "Standards-Based Quality Assessment" in app.get("segmented_control")[0].options
            app.get("segmented_control")[0].set_value("Standards-Based Quality Assessment").run()
            assert not app.exception, [str(error.value) for error in app.exception]
            app.get("segmented_control")[0].set_value("Repository RPS").run()
            assert not app.exception, [str(error.value) for error in app.exception]
            assert any("Belum ada RPS" in element.value for element in app.info)

            payload = json.loads((ROOT / "data" / "fixtures" / "rps-perancangan-basis-data.json").read_text(encoding="utf-8"))
            database = Path(os.environ["RPS_ANALYZER_DB"])
            revision_id = SnapshotStore(database).save(payload)
            RunStore(database).execute(revision_id, FakeAdapter(), authorized=True)
            assessment_app = AppTest.from_file(str(APP), default_timeout=20).run()
            assessment_app.get("segmented_control")[0].set_value("Standards-Based Quality Assessment").run()
            assert not assessment_app.exception, [str(error.value) for error in assessment_app.exception]
            expander_titles = [element.label for element in assessment_app.expander]
            first_component = next(index for index, title in enumerate(expander_titles) if title.startswith("**CPMK 01**"))
            second_component = next(index for index, title in enumerate(expander_titles) if title.startswith("**CPMK 02**"))
            assessments = expander_titles[first_component + 1:second_component]
            assert len(assessments) > 1
            assert all(title.startswith("**Kriteria**:") for title in assessments)
        finally:
            os.environ.pop("RPS_ANALYZER_DB", None)
    print("Dashboard interpretation, nested assessment grouping, and empty navigation checks passed")


if __name__ == "__main__":
    main()
