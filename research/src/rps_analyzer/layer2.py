"""One-request-per-CPMK hierarchy alignment contracts."""

from __future__ import annotations

from typing import Any

PATH_LABELS = {"ALIGNED", "PARTIAL", "NOT_ALIGNED", "NE"}
SUMMARY_LABELS = PATH_LABELS


def plan(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Create one complete represented hierarchy task for every CPMK."""
    tasks = []
    for course in payload["mata_kuliah"]:
        context = {key: course[key] for key in ("nama", "universitas")}
        for cpmk in course["cpmk"]:
            tasks.append({
                "kind": "hierarchy",
                "cpmk": {"id": cpmk["id"], "text": cpmk["teks"]},
                "sub_cpmk": [{
                    "id": sub["id"], "text": sub["teks"],
                    "materi": [{"id": f"{sub['id']}:M{index + 1}", "text": text} for index, text in enumerate(sub["materi"])],
                } for sub in cpmk["sub_cpmk"]],
                "context": context,
            })
    return tasks


def validate_hierarchy(task: dict[str, Any], result: Any) -> dict[str, Any]:
    if task.get("kind") != "hierarchy" or not isinstance(result, dict) or set(result) != {"cpmk_id", "label", "reason", "jalur"}:
        raise ValueError("hierarchy: invalid task or response shape")
    cpmk = task["cpmk"]
    if result["cpmk_id"] != cpmk["id"] or result["label"] not in SUMMARY_LABELS:
        raise ValueError("hierarchy: invalid CPMK identity or label")
    if not isinstance(result["reason"], str) or not result["reason"].strip() or len(result["reason"]) > 1200:
        raise ValueError("hierarchy.reason: expected concise nonempty text")
    paths = result["jalur"]
    subs = task["sub_cpmk"]
    if not isinstance(paths, list) or len(paths) != len(subs):
        raise ValueError("hierarchy.jalur: every supplied Sub-CPMK must be represented once")
    sub_labels = []
    for path, sub in zip(paths, subs):
        if not isinstance(path, dict) or set(path) != {"sub_cpmk_id", "sub_cpmk_label", "sub_cpmk_reason", "materi"} or path["sub_cpmk_id"] != sub["id"] or path["sub_cpmk_label"] not in PATH_LABELS:
            raise ValueError("hierarchy.jalur: invalid or reordered Sub-CPMK")
        if not isinstance(path["sub_cpmk_reason"], str) or not path["sub_cpmk_reason"].strip() or len(path["sub_cpmk_reason"]) > 1200:
            raise ValueError("hierarchy.jalur: missing reason")
        materi = path["materi"]
        if not isinstance(materi, list) or len(materi) != len(sub["materi"]):
            raise ValueError("hierarchy.materi: every supplied material must be represented once")
        material_labels = []
        for item, source in zip(materi, sub["materi"]):
            if not isinstance(item, dict) or set(item) != {"materi_id", "label", "reason"} or item["materi_id"] != source["id"] or item["label"] not in PATH_LABELS:
                raise ValueError("hierarchy.materi: invalid or reordered material")
            if not isinstance(item["reason"], str) or not item["reason"].strip() or len(item["reason"]) > 1200:
                raise ValueError("hierarchy.materi: missing reason")
            material_labels.append(item["label"])
        sub_labels.append(path["sub_cpmk_label"])
        sub_labels.extend(material_labels)
    labels = sub_labels
    derived = "NE" if not labels or all(label == "NE" for label in labels) else "NOT_ALIGNED" if all(label == "NOT_ALIGNED" for label in labels) else "ALIGNED" if all(label == "ALIGNED" for label in labels) else "PARTIAL"
    if result["label"] != derived:
        raise ValueError("hierarchy.label: must match deterministic summary of path labels")
    return result
