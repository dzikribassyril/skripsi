"""Create review-only CPMK/Sub-CPMK candidates with source references."""
from __future__ import annotations

from pathlib import Path

from rps_analyzer.extraction import extract_document


def extract(path: str | Path) -> dict:
    path = Path(path)
    draft = extract_document(path)
    is_pdf = path.suffix.lower() == ".pdf"
    candidates = []
    for index, record in enumerate(draft["records"]):
        if record["kind"] not in {"CPMK", "SUB-CPMK"}:
            continue
        candidates.append({
            "candidate_id": f"{draft['sha256']}:{index}",
            "component_type": record["kind"],
            "source_label": record["code"],
            "text_candidate": record["text"],
            "evidence_quote": record["evidence"],
            "location": {"page": record["page"], "rect": record["rect"]} if is_pdf else None,
            "parent_cpmk_id": None,
            "review_status": "pending",
        })
    types = {candidate["component_type"] for candidate in candidates}
    return {
        "sha256": draft["sha256"],
        "source_file": path.name,
        "status": "draft_requires_manual_review",
        "completeness": {"cpmk_detected": "CPMK" in types, "sub_cpmk_detected": "SUB-CPMK" in types},
        "completeness_note": "Detection only; absent candidates do not establish absence in source.",
        "text_extraction_status": "text_extracted" if draft["blocks"] else "no_text_needs_review",
        "warnings": draft["warnings"] + ["Candidate text may combine or truncate lines; verify against original. DOCX page positions are not provided."],
        "candidates": candidates,
    }
