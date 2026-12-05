"""Hierarchical Layer 3 pair execution; no coverage or absence inference."""
from __future__ import annotations

from typing import Any, Callable

from .layer3 import plan, validate_pair

VERSION = "hierarchical-pairs-v1"


def _tree(course: dict[str, Any]) -> list[dict[str, Any]]:
    roots = []
    for cpmk in course["cpmk"]:
        children = []
        for sub in cpmk["sub_cpmk"]:
            materials = [
                {"id": f"{course['id']}:{sub['id']}:M{i + 1}", "text": text, "children": []}
                for i, text in enumerate(sub["materi"]) if text.strip()
            ]
            children.append({"id": f"{course['id']}:{sub['id']}", "text": sub["teks"], "children": materials})
        roots.append({"id": f"{course['id']}:{cpmk['id']}", "text": cpmk["teks"], "children": children})
    return roots


def execute(left: dict[str, Any], right: dict[str, Any], adapter: Any, *, authorized: bool = False,
            max_pairs: int = 10_000, progress: Callable[[int, int], None] | None = None,
            override_different: bool = False, on_record: Callable[[dict[str, Any]], None] | None = None) -> dict[str, Any]:
    """Run pair-only hierarchy. NE conservatively continues; ERROR never continues."""
    if authorized is not True:
        raise PermissionError("Layer 3 needs explicit data-transfer authorization")
    preview = plan(left, right, max_pairs=max_pairs)
    roots_a, roots_b = _tree(preview["left_course"]), _tree(preview["right_course"])
    records: list[dict[str, Any]] = []
    completed = 0
    levels = ("cpmk", "sub_cpmk", "materi")

    def skip(a: dict[str, Any], b: dict[str, Any], level: int, parent: str | None, reason: str) -> None:
        records.append({"left_id": a["id"], "right_id": b["id"], "component": levels[level],
                        "label": "SKIPPED", "reason": reason, "evidence": [], "parent": parent,
                        "children_status": "not_applicable" if level == 2 else "not_examined"})
        if on_record:
            on_record(records[-1])
        if level < 2:
            for child_a in a["children"]:
                for child_b in b["children"]:
                    skip(child_a, child_b, level + 1, f"{a['id']}|{b['id']}", reason)

    def visit(a: dict[str, Any], b: dict[str, Any], level: int, parent: str | None = None) -> None:
        if not a["text"].strip() or not b["text"].strip():
            skip(a, b, level, parent, "blank_parent_or_item")
            return
        nonlocal completed
        task = {"kind": "pair", "component": levels[level], "left_id": a["id"], "right_id": b["id"], "left_text": a["text"], "right_text": b["text"]}
        failure = None
        result = None
        for _ in range(2):
            try:
                result = validate_pair(task, adapter.generate_json("layer3_pair", task, config={"authorized": True, "enable_thinking": False, "do_sample": False}))
                break
            except Exception as error:
                failure = f"{type(error).__name__}: {str(error)[:300]}"
        if result is None:
            result = {"left_id": a["id"], "right_id": b["id"], "component": levels[level], "label": "ERROR", "reason": failure, "evidence": []}
        record = {**result, "parent": parent, "children_status": "not_applicable" if level == 2 else "not_examined"}
        records.append(record)
        if level < 2 and (result["label"] in {"SETARA", "BERKAITAN", "NE"} or (override_different and result["label"] == "BERBEDA")):
            record["children_status"] = "examined" if a["children"] and b["children"] else "no_recorded_pairs"
        if on_record:
            on_record(record)
        completed += 1
        if progress:
            progress(completed, preview["total_pairs"])
        if level < 2:
            descend = result["label"] in {"SETARA", "BERKAITAN", "NE"} or (override_different and result["label"] == "BERBEDA")
            if descend:
                record["children_status"] = "examined" if a["children"] and b["children"] else "no_recorded_pairs"
            for child_a in a["children"]:
                for child_b in b["children"]:
                    parent_id = f"{a['id']}|{b['id']}"
                    if descend:
                        visit(child_a, child_b, level + 1, parent_id)
                    else:
                        skip(child_a, child_b, level + 1, parent_id, f"parent_{result['label']}")

    for a in roots_a:
        for b in roots_b:
            visit(a, b, 0)
    return {"method_version": VERSION, "pairs": records, "planned_upper_bound": preview["total_pairs"],
            "calls_upper_bound": 2 * preview["total_pairs"], "coverage": "not_examined"}
