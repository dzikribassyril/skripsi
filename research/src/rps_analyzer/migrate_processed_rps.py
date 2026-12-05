"""Map the processed legacy RPS database into one canonical course snapshot."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .schema import validate_payload


def map_course(source: dict[str, Any], *, course_index: int) -> dict[str, Any]:
    """Preserve source text and order; leave invalid blank source rows for review."""
    course_id = f"processed-course-{course_index + 1:03d}"
    cpmks = []
    for p_index, source_cpmk in enumerate(source["cpmk"], 1):
        subs = []
        for s_index, source_sub in enumerate(source_cpmk["sub_cpmk"], 1):
            subs.append({
                "id": f"{course_id}-CPMK-{p_index:02d}-SUB-{s_index:02d}",
                "teks": source_sub["teks"],
                "materi": [item["teks"] if isinstance(item, dict) else item for item in source_sub["materi"]],
                "metode": source_sub["metode"],
            })
        cpmks.append({"id": f"{course_id}-CPMK-{p_index:02d}", "teks": source_cpmk["teks"], "sub_cpmk": subs})
    name = source["nama"]
    return {
        "id": course_id,
        "nama": name,
        "universitas": source["universitas"],
        "program_studi": None,
        "kode": None,
        "sks": None,
        "semester": None,
        "dokumen": {"judul": name, "uri": None, "tanggal": None, "catatan": "Dipetakan dari data processed; metadata yang tidak tersedia dibiarkan null. ID internal dibuat untuk kebutuhan analisis, bukan kode sumber."},
        "cpmk": cpmks,
    }


def map_database(payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict) or not isinstance(payload.get("mata_kuliah"), list):
        raise ValueError("Expected legacy object with mata_kuliah array")
    result = {"mata_kuliah": [map_course(course, course_index=index) for index, course in enumerate(payload["mata_kuliah"])]}
    validate_payload(result)
    return result


def convert_file(source_path: Path, destination_path: Path, *, course_index: int) -> None:
    source = json.loads(source_path.read_text(encoding="utf-8"))
    mapped = {"mata_kuliah": [map_course(source["mata_kuliah"][course_index], course_index=course_index)]}
    validate_payload(mapped)
    destination_path.write_text(json.dumps(mapped, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
