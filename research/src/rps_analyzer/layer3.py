"""Cross-RPS pair planning, exact-evidence validation and coverage rules."""
from __future__ import annotations
from collections import Counter
from typing import Any

PAIR_LABELS = {"SETARA", "BERKAITAN", "BERBEDA", "NE"}
COVERAGE_LABELS = {"FULL", "PARTIAL", "NONE", "NE"}
PAIR_STATUSES = PAIR_LABELS | {"ERROR"}
COVERAGE_STATUSES = COVERAGE_LABELS | {"ERROR"}
COMPONENTS = ("cpmk", "sub_cpmk", "materi")

def _items(course: dict[str, Any], component: str) -> list[dict[str, str]]:
    if component == "cpmk":
        return [{"id": f"{course['id']}:{x['id']}", "text": x["teks"]} for x in course["cpmk"] if x["teks"].strip()]
    if component == "sub_cpmk":
        return [{"id": f"{course['id']}:{s['id']}", "text": s["teks"]} for c in course["cpmk"] for s in c["sub_cpmk"] if s["teks"].strip()]
    return [{"id": f"{course['id']}:{s['id']}:M{i+1}", "text": text} for c in course["cpmk"] for s in c["sub_cpmk"] for i, text in enumerate(s["materi"]) if text.strip()]

def plan(left: dict[str, Any], right: dict[str, Any], *, max_pairs: int = 10_000) -> dict[str, Any]:
    if max_pairs < 0 or len(left.get("mata_kuliah", [])) != 1 or len(right.get("mata_kuliah", [])) != 1:
        raise ValueError("Layer 3 requires one course per snapshot and a nonnegative pair limit")
    a, b = left["mata_kuliah"][0], right["mata_kuliah"][0]
    if a["universitas"].strip().casefold() == b["universitas"].strip().casefold():
        raise ValueError("RPS must be from different universities")
    ia = {c: _items(a, c) for c in COMPONENTS}; ib = {c: _items(b, c) for c in COMPONENTS}
    counts = {c: len(ia[c]) * len(ib[c]) for c in COMPONENTS}; total = sum(counts.values())
    if total > max_pairs: raise ValueError(f"pair limit exceeded: {total} > {max_pairs}")
    pairs = [{"component": c, "left_id": x["id"], "right_id": y["id"], "left_text": x["text"], "right_text": y["text"]} for c in COMPONENTS for x in ia[c] for y in ib[c]]
    max_coverage_calls = sum((len(ib[c]) > 0) * len(ia[c]) + (len(ia[c]) > 0) * len(ib[c]) for c in COMPONENTS)
    return {"left_course": a, "right_course": b, "items_a": ia, "items_b": ib, "pair_counts": counts, "pairs": pairs, "total_pairs": total, "max_coverage_calls": max_coverage_calls, "max_calls_including_retries": 2 * (total + max_coverage_calls)}

def validate_pair(task: dict[str, Any], result: Any) -> dict[str, Any]:
    keys = {"left_id", "right_id", "component", "label", "reason", "evidence"}
    if task.get("kind") != "pair" or not isinstance(result, dict) or set(result) != keys: raise ValueError("pair: response shape mismatch")
    if any(result[k] != task[k] for k in ("left_id", "right_id", "component")) or result["component"] not in COMPONENTS: raise ValueError("pair: source identity mismatch")
    if not isinstance(result["label"], str) or result["label"] not in PAIR_LABELS: raise ValueError("pair.label: unsupported")
    if not isinstance(result["reason"], str) or not result["reason"].strip() or len(result["reason"]) > 1200: raise ValueError("pair.reason: required concise explanation")
    evidence = result["evidence"]
    if not isinstance(evidence, list): raise ValueError("pair.evidence: expected array")
    if result["label"] == "NE":
        if evidence: raise ValueError("NE evidence must be empty")
        return result
    expected = {task["left_id"]: task["left_text"], task["right_id"]: task["right_text"]}
    if len(evidence) != 2: raise ValueError("pair.evidence: cite both source items")
    seen = set()
    for citation in evidence:
        if not isinstance(citation, dict) or set(citation) != {"item_id", "quote"}: raise ValueError("pair.evidence: invalid citation")
        item_id, quote = citation["item_id"], citation["quote"]
        if not isinstance(item_id, str) or item_id not in expected or item_id in seen or not isinstance(quote, str) or not quote.strip() or quote not in expected[item_id]: raise ValueError("pair.evidence: unknown ID or non-exact quote")
        seen.add(item_id)
    if seen != set(expected): raise ValueError("pair.evidence: missing side")
    return result

def validate_coverage(task: dict[str, Any], result: Any) -> dict[str, Any]:
    keys = {"target_id", "label", "supporting_ids", "covered_aspects", "missing_aspects", "reason"}
    if task.get("kind") != "coverage" or not isinstance(result, dict) or set(result) != keys or result["target_id"] != task["target_id"]: raise ValueError("coverage: response shape or target mismatch")
    label = result["label"]
    if not isinstance(label, str) or label not in COVERAGE_LABELS or not isinstance(result["reason"], str) or not result["reason"].strip() or len(result["reason"]) > 1200: raise ValueError("coverage: invalid label or reason")
    ids = {x["id"] for x in task["candidates"]}; support=result["supporting_ids"]; covered=result["covered_aspects"]; missing=result["missing_aspects"]
    if not isinstance(support,list) or any(not isinstance(x,str) for x in support) or len(set(support)) != len(support) or not set(support) <= ids: raise ValueError("coverage.supporting_ids: invalid reference IDs")
    if not isinstance(covered,list) or not isinstance(missing,list): raise ValueError("coverage aspects must be arrays")
    for aspect in covered:
        if not isinstance(aspect,dict) or set(aspect)!={"target_quote","reference_ids"} or not isinstance(aspect["target_quote"],str) or not aspect["target_quote"] or aspect["target_quote"] not in task["target_text"] or not isinstance(aspect["reference_ids"],list) or not aspect["reference_ids"] or any(not isinstance(x,str) for x in aspect["reference_ids"]) or not set(aspect["reference_ids"]) <= ids: raise ValueError("coverage.covered_aspects: invalid target quote or references")
    if any(not isinstance(x,str) or not x or x not in task["target_text"] for x in missing): raise ValueError("coverage.missing_aspects: must quote target exactly")
    if label == "FULL" and (not covered or missing): raise ValueError("FULL requires covered evidence without missing aspects")
    if label == "PARTIAL" and (not covered or not missing): raise ValueError("PARTIAL requires covered and missing aspects")
    if label == "NONE" and (covered or not missing): raise ValueError("NONE requires missing aspects only")
    if label == "NE" and (covered or missing or support): raise ValueError("NE must not claim coverage evidence")
    return result

def aggregate(records: list[dict[str, Any]], field: str, labels: set[str]) -> dict[str, dict[str, Any]]:
    result={}
    for component in COMPONENTS:
        selected=[r for r in records if r["component"]==component]; counts=Counter(r[field] for r in selected)
        evaluable=sum(counts.get(label,0) for label in labels-{"NE","ERROR"})
        result[component]={"counts":{label:counts.get(label,0) for label in sorted(labels)},"total":len(selected),"evaluable":evaluable,"evaluability":evaluable/len(selected) if selected else None}
    return result

def classify_similarity(score: float, *, setara_threshold: float = 0.65, berkaitan_threshold: float = 0.45) -> str:
    """Map a normalized semantic similarity score (0..1) into Layer 3 PAIR_LABELS."""
    if not (0.0 <= berkaitan_threshold <= setara_threshold <= 1.0):
        raise ValueError("Thresholds must satisfy 0.0 <= berkaitan_threshold <= setara_threshold <= 1.0")
    if score >= setara_threshold:
        return "SETARA"
    if score >= berkaitan_threshold:
        return "BERKAITAN"
    return "BERBEDA"

def filter_pairs_by_similarity(
    preview: dict[str, Any],
    similarity_rows: list[dict[str, Any]],
    *,
    min_score: float = 0.45,
) -> dict[str, Any]:
    """Partition Layer 3 planned pairs into candidate pairs (>= min_score) and pruned BERBEDA pairs."""
    score_map = {
        (row["component"], row["left_id"], row["right_id"]): float(row["cosine_similarity"])
        for row in similarity_rows
    }
    kept, pruned = [], []
    for pair in preview["pairs"]:
        key = (pair["component"], pair["left_id"], pair["right_id"])
        score = score_map.get(key)
        enriched = {**pair, "cosine_similarity": score}
        if score is None or score >= min_score:
            kept.append(enriched)
        else:
            pruned.append({**enriched, "predicted_label": "BERBEDA"})
    return {
        "kept_pairs": kept,
        "pruned_pairs": pruned,
        "kept_count": len(kept),
        "pruned_count": len(pruned),
        "min_score": min_score,
    }
