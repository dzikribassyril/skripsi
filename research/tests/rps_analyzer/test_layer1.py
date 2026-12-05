"""Deterministic Layer 1 structural and aggregation checks."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from rps_analyzer.layer1 import RUBRIC, aggregate, plan, structural_checks, validate_result

FIXTURE = ROOT / "data" / "fixtures" / "rps-perancangan-basis-data.json"


def main() -> None:
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert len(RUBRIC["structural"]) == 5
    assert [len(RUBRIC["rubrics"][kind]) for kind in ("cpmk", "sub_cpmk", "materi")] == [4, 4, 2]
    assert all(check["status"] == "PASS" for check in structural_checks(payload))
    tasks = plan(payload)
    assert len(tasks) == 25
    assert sum(task["item_type"] == "cpmk" for task in tasks) == 3
    assert sum(task["item_type"] == "sub_cpmk" for task in tasks) == 11
    assert sum(task["item_type"] == "materi" for task in tasks) == 11
    assert all(len(task["criteria"]) == 4 for task in tasks if task["item_type"] in {"cpmk", "sub_cpmk"})
    assert all(len(task["criteria"]) == 2 for task in tasks if task["item_type"] == "materi")
    assert tasks[0]["item_id"] == "CPMK-01"
    assert tasks[-1]["original_text"] == payload["mata_kuliah"][0]["cpmk"][-1]["sub_cpmk"][0]["materi"][0]
    response = {"item_id": tasks[0]["item_id"], "criteria": [
        {"criterion_id": criterion, "status": "SCORED", "score": 2, "evidence": [{"item_id": tasks[0]["item_id"], "quote": "basis data"}], "reason": "Kriteria terpenuhi."}
        for criterion in tasks[0]["criteria"]
    ]}
    assert len(validate_result(tasks[0], response)) == 4
    forged = json.loads(json.dumps(response))
    forged["criteria"][0]["evidence"][0]["quote"] = "kutipan palsu"
    try:
        validate_result(tasks[0], forged)
    except ValueError as error:
        assert "source substring" in str(error)
    else:
        raise AssertionError("Fabricated evidence must be rejected")

    empty = json.loads(json.dumps(payload))
    empty["mata_kuliah"][0]["cpmk"] = []
    checks = structural_checks(empty)
    assert [item["status"] for item in checks] == ["FAIL", "FAIL", "FAIL", "PASS", "PASS"]
    assert "tidak diketahui" in next(item["unknown"] for item in RUBRIC["structural"] if item["id"] == "ST01")

    cells = [
        {"item_type": "cpmk", "criterion_id": "LO01", "status": "SCORED", "score": 2},
        {"item_type": "cpmk", "criterion_id": "LO01", "status": "SCORED", "score": 1},
        {"item_type": "cpmk", "criterion_id": "LO01", "status": "NE", "score": None},
        {"item_type": "cpmk", "criterion_id": "LO02", "status": "ERROR", "score": None},
    ]
    result = aggregate(cells)
    assert result["cpmk"]["score"] == 75.0
    assert result["cpmk"]["evaluability"] == 0.5
    assert result["cpmk"]["status_counts"] == {"SCORED": 2, "NE": 1, "ERROR": 1}
    assert result["materi"]["score"] is None
    assert result["materi"]["evaluability"] is None
    print("Layer 1 deterministic checks passed")


if __name__ == "__main__":
    main()
