"""Deterministic structural checks and score aggregation for Layer 1."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from .schema import validate_payload


RUBRIC_PATH = Path(__file__).resolve().parents[2] / "configs" / "rubric_v1.json"
RUBRIC = json.loads(RUBRIC_PATH.read_text(encoding="utf-8"))


def structural_checks(payload: dict[str, Any]) -> list[dict[str, str]]:
    """Evaluate only structure represented in the supplied nested JSON."""
    validate_payload(payload)
    courses = payload["mata_kuliah"]
    cpmks = [item for course in courses for item in course["cpmk"]]
    subs = [item for cpmk in cpmks for item in cpmk["sub_cpmk"]]
    materials = [text for sub in subs for text in sub["materi"]]
    has_subs = any(cpmk["sub_cpmk"] for cpmk in cpmks)
    return [
        _check("ST01", bool(cpmks)),
        _check("ST02", has_subs),
        _check("ST03", bool(materials)),
        _check("ST04", True),
        _check("ST05", True),
    ]


def aggregate(cells: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate criterion records without treating NE/ERROR as scores."""
    by_type: dict[str, Any] = {}
    for cell in cells:
        if not isinstance(cell, dict):
            raise ValueError("cell: expected object")
        if cell.get("item_type") not in {"cpmk", "sub_cpmk", "materi"}:
            raise ValueError("item_type: expected cpmk, sub_cpmk, or materi")
        if cell.get("status") not in {"SCORED", "NE", "ERROR"}:
            raise ValueError("status: expected SCORED, NE, or ERROR")
        score = cell.get("score")
        if cell["status"] == "SCORED":
            if isinstance(score, bool) or not isinstance(score, int) or score not in (0, 1, 2):
                raise ValueError("score: SCORED cells require an integer from 0 to 2")
            if not isinstance(cell.get("criterion_id"), str) or not cell["criterion_id"]:
                raise ValueError("criterion_id: required for scored cells")
        elif score is not None:
            raise ValueError("score: NE and ERROR cells must have null score")
    for item_type in ("cpmk", "sub_cpmk", "materi"):
        selected = [cell for cell in cells if cell["item_type"] == item_type]
        statuses = Counter(cell["status"] for cell in selected)
        scored = [cell for cell in selected if cell["status"] == "SCORED"]
        criteria = sorted({cell["criterion_id"] for cell in selected})
        per_criterion = {}
        for criterion_id in criteria:
            values = [cell["score"] for cell in scored if cell["criterion_id"] == criterion_id]
            per_criterion[criterion_id] = _score(values)
        by_type[item_type] = {
            "score": _score([cell["score"] for cell in scored]),
            "scored_cells": len(scored),
            "status_counts": {status: statuses[status] for status in ("SCORED", "NE", "ERROR") if statuses[status]},
            "evaluability": len(scored) / len(selected) if selected else None,
            "criteria": per_criterion,
        }
    return by_type


def plan(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Build deterministic model tasks; does not execute a model."""
    validate_payload(payload)
    tasks: list[dict[str, Any]] = []
    for course in payload["mata_kuliah"]:
        for cpmk in course["cpmk"]:
            context = {"course_name": course["nama"], "university": course["universitas"]}
            tasks.append({"item_id": cpmk["id"], "item_type": "cpmk", "original_text": cpmk["teks"], "criteria": _criterion_ids("cpmk"), "context": context})
            for sub in cpmk["sub_cpmk"]:
                tasks.append({"item_id": sub["id"], "item_type": "sub_cpmk", "original_text": sub["teks"], "criteria": _criterion_ids("sub_cpmk"), "context": {**context, "parent_cpmk": cpmk["teks"]}})
                for material_index, material in enumerate(sub["materi"]):
                    tasks.append({"item_id": f"{sub['id']}:materi:{material_index}", "item_type": "materi", "original_text": material, "criteria": _criterion_ids("materi"), "context": {**context, "parent_sub_cpmk": sub["teks"], "sibling_materials": sub["materi"]}})
    return tasks


def validate_result(task: dict[str, Any], response: Any) -> list[dict[str, Any]]:
    """Validate model-shaped output strictly against task IDs, criteria, and source quotes."""
    if not isinstance(task, dict) or not isinstance(task.get("item_id"), str) or not isinstance(task.get("criteria"), list) or not isinstance(task.get("original_text"), str) or task.get("item_type") not in {"cpmk", "sub_cpmk", "materi"}:
        raise ValueError("task: invalid task contract")
    if not isinstance(response, dict) or set(response) != {"item_id", "criteria"}:
        raise ValueError("$: expected exactly item_id and criteria")
    if response["item_id"] != task["item_id"]:
        raise ValueError("item_id: does not match task")
    expected = set(task["criteria"])
    records = response["criteria"]
    if not isinstance(records, list) or len(records) != len(expected):
        raise ValueError("criteria: expected one result per required criterion")
    seen: set[str] = set()
    validated = []
    for index, record in enumerate(records):
        path = f"criteria[{index}]"
        if not isinstance(record, dict) or set(record) not in ({"criterion_id", "status", "score", "evidence", "reason"}, {"criterion_id", "status", "score", "evidence", "reason", "recommendation"}):
            raise ValueError(f"{path}: invalid result fields")
        if "recommendation" in record and (not isinstance(record["recommendation"], str) or len(record["recommendation"]) > 1800):
            raise ValueError(f"{path}.recommendation: expected string of at most 1800 characters")
        criterion_id = record["criterion_id"]
        if not isinstance(criterion_id, str) or criterion_id not in expected or criterion_id in seen:
            raise ValueError(f"{path}.criterion_id: unexpected or duplicate criterion")
        seen.add(criterion_id)
        status, score = record["status"], record["score"]
        if status == "SCORED":
            if isinstance(score, bool) or not isinstance(score, int) or score not in (0, 1, 2):
                raise ValueError(f"{path}.score: expected integer 0, 1, or 2")
        elif status == "NE":
            if score is not None:
                raise ValueError(f"{path}.score: NE requires null")
        else:
            raise ValueError(f"{path}.status: expected SCORED or NE")
        reason = record["reason"]
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError(f"{path}.reason: expected nonblank string")
        evidence = record["evidence"]
        if not isinstance(evidence, list):
            raise ValueError(f"{path}.evidence: expected array")
        for evidence_index, citation in enumerate(evidence):
            evidence_path = f"{path}.evidence[{evidence_index}]"
            if not isinstance(citation, dict) or set(citation) != {"item_id", "quote"}:
                raise ValueError(f"{evidence_path}: expected item_id and quote")
            if citation["item_id"] != task["item_id"]:
                raise ValueError(f"{evidence_path}.item_id: not present in task")
            quote = citation["quote"]
            if not isinstance(quote, str) or not quote or quote not in task["original_text"]:
                raise ValueError(f"{evidence_path}.quote: must be a nonempty literal source substring")
        validated.append({**record, "item_type": task["item_type"]})
    if seen != expected:
        raise ValueError("criteria: missing required criterion")
    return validated


def _criterion_ids(item_type: str) -> list[str]:
    return [criterion["id"] for criterion in RUBRIC["rubrics"][item_type]]


def _check(criterion_id: str, passed: bool) -> dict[str, str]:
    return {"criterion_id": criterion_id, "status": "PASS" if passed else "FAIL"}


def _score(values: list[int]) -> float | None:
    return round(100 * sum(values) / (2 * len(values)), 2) if values else None
