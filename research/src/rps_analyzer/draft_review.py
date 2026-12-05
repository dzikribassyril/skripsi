"""Prepare an editable canonical draft from a model proposal."""

from __future__ import annotations

import copy
import uuid
from typing import Any


def rows_from_proposal(canonical: dict[str, Any], relations: list[dict[str, Any]]) -> dict[str, list[dict[str, str]]]:
    rows: dict[str, list[dict[str, str]]] = {kind: [] for kind in ("CPMK", "Sub-CPMK", "Bahan Kajian")}
    cpmk_ids: set[str] = set()
    sub_row_ids: set[str] = set()
    sub_text: dict[str, str] = {}
    sub_parents: dict[str, set[str]] = {}

    def unique_id(value: str, seen: set[str]) -> str:
        result = value if value not in seen else str(uuid.uuid4())
        seen.add(result)
        return result

    for course in canonical["mata_kuliah"]:
        for cpmk in course["cpmk"]:
            cpmk_id = unique_id(cpmk["id"], cpmk_ids)
            rows["CPMK"].append({"id": cpmk_id, "kode": cpmk["id"], "teks": cpmk["teks"], "induk": "", "sumber": "model", "original": copy.deepcopy(cpmk)})
            for sub in cpmk["sub_cpmk"]:
                sub_text.setdefault(sub["id"], sub["teks"])
                row_id = unique_id(sub["id"], sub_row_ids)
                sub_parents.setdefault(sub["id"], set()).add(cpmk_id)
                rows["Sub-CPMK"].append({"id": row_id, "kode": sub["id"], "teks": sub["teks"], "induk": cpmk_id, "sumber": "model", "original": copy.deepcopy(sub)})
                rows["Bahan Kajian"].extend({"id": str(uuid.uuid4()), "kode": "", "teks": text, "induk": row_id, "sumber": "model"} for text in sub.get("materi", []))
    # Additional proposed relationships are evidence for review, not canonical rows.
    return rows


def component_codes(rows: dict[str, list[dict[str, Any]]]) -> dict[str, dict[str, str]]:
    codes: dict[str, dict[str, str]] = {kind: {} for kind in ("CPMK", "Sub-CPMK", "Bahan Kajian")}
    for index, row in enumerate(rows["CPMK"], 1):
        codes["CPMK"][row["id"]] = f"CPMK-{index:02d}"
    for kind, parent_kind, suffix in (("Sub-CPMK", "CPMK", "SUB"), ("Bahan Kajian", "Sub-CPMK", "BK")):
        counts: dict[str, int] = {}
        for row in rows[kind]:
            parent = row.get("induk", "")
            prefix = codes[parent_kind].get(parent)
            group = parent if prefix else ""
            counts[group] = counts.get(group, 0) + 1
            codes[kind][row["id"]] = f"{prefix or 'Belum terhubung'}-{suffix}-{counts[group]:02d}"
    return codes


def canonical_from_rows(identity: dict[str, Any], rows: dict[str, list[dict[str, str]]]) -> dict[str, Any]:
    for kind, items in rows.items():
        ids = [row.get("id") for row in items]
        if any(not value for value in ids) or len(ids) != len(set(ids)):
            raise ValueError(f"ID baris {kind} harus unik dan tidak kosong.")
        if any(not isinstance(row.get("teks"), str) or not row["teks"].strip() for row in items):
            raise ValueError(f"Teks {kind} tidak boleh kosong.")
    cpmks = [{**copy.deepcopy(row.get("original", {})), "id": row.get("original", {}).get("id", row["id"]), "teks": row["teks"], "sub_cpmk": []} for row in rows["CPMK"]]
    by_id = {row["id"]: cpmk for row, cpmk in zip(rows["CPMK"], cpmks)}
    subs: dict[str, dict[str, Any]] = {}
    used_sub_ids: set[str] = set()
    for row in rows["Sub-CPMK"]:
        parent = by_id.get(row["induk"])
        if parent is None:
            raise ValueError("Setiap Sub-CPMK harus dipetakan ke CPMK sebelum penyimpanan.")
        sub_id = row.get("original", {}).get("id", row["id"])
        if sub_id in used_sub_ids:
            raise ValueError("ID Sub-CPMK harus unik dalam mata kuliah.")
        used_sub_ids.add(sub_id)
        sub = {**copy.deepcopy(row.get("original", {})), "id": sub_id, "teks": row["teks"], "materi": [], "metode": row.get("original", {}).get("metode", [])}
        parent["sub_cpmk"].append(sub)
        subs[row["id"]] = sub
    for row in rows["Bahan Kajian"]:
        sub = subs.get(row["induk"])
        if sub is None:
            raise ValueError("Setiap bahan kajian harus dipetakan ke Sub-CPMK sebelum penyimpanan.")
        sub["materi"].append(row["teks"])
    return {"mata_kuliah": [{**copy.deepcopy(identity), "cpmk": cpmks}]}
