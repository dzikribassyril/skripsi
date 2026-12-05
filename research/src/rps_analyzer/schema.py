"""Validation for the simplified nested RPS JSON schema."""

from __future__ import annotations

from typing import Any


class ValidationError(ValueError):
    """Raised when a payload violates required RPS structure."""


def validate_payload(payload: Any) -> list[str]:
    """Return warnings for unknown keys; raise ValidationError for invalid data."""
    if not isinstance(payload, dict):
        raise ValidationError("$: expected object")
    warnings: list[str] = []
    _keys(payload, {"mata_kuliah"}, "$", warnings)
    courses = payload.get("mata_kuliah")
    if not isinstance(courses, list) or not courses:
        raise ValidationError("mata_kuliah: expected non-empty array")

    course_ids: set[str] = set()
    for ci, course in enumerate(courses):
        path = f"mata_kuliah[{ci}]"
        _object(course, path)
        _keys(course, {"id", "nama", "universitas", "program_studi", "kode", "sks", "semester", "dokumen", "cpmk"}, path, warnings)
        _nonblank(course, "id", path)
        if course["id"].strip() != course["id"]:
            raise ValidationError(f"{path}.id: leading or trailing whitespace is not allowed")
        if course["id"] in course_ids:
            raise ValidationError(f"{path}.id: duplicate course ID")
        course_ids.add(course["id"])
        _nonblank(course, "nama", path)
        _nonblank(course, "universitas", path)
        for key in ("program_studi", "kode"):
            _optional_string(course, key, path)
        for key in ("sks", "semester"):
            _optional_number(course, key, path, integer=(key == "semester"))

        document = course.get("dokumen")
        doc_path = f"{path}.dokumen"
        _object(document, doc_path)
        _keys(document, {"judul", "uri", "tanggal", "catatan"}, doc_path, warnings)
        _nonblank(document, "judul", doc_path)
        for key in ("uri", "tanggal", "catatan"):
            _optional_string(document, key, doc_path)

        cpmk_list = course.get("cpmk")
        if not isinstance(cpmk_list, list):
            raise ValidationError(f"{path}.cpmk: expected array")
        seen_cpmk: set[str] = set()
        seen_sub: set[str] = set()
        for pi, cpmk in enumerate(cpmk_list):
            item_path = f"{path}.cpmk[{pi}]"
            _object(cpmk, item_path)
            _keys(cpmk, {"id", "teks", "sub_cpmk"}, item_path, warnings)
            _nonblank(cpmk, "id", item_path)
            if cpmk["id"].strip() != cpmk["id"]:
                raise ValidationError(f"{item_path}.id: leading or trailing whitespace is not allowed")
            if cpmk["id"] in seen_cpmk:
                raise ValidationError(f"{item_path}.id: duplicate CPMK ID")
            seen_cpmk.add(cpmk["id"])
            _nonblank(cpmk, "teks", item_path)
            sub_list = cpmk.get("sub_cpmk")
            if not isinstance(sub_list, list):
                raise ValidationError(f"{item_path}.sub_cpmk: expected array")
            for si, sub in enumerate(sub_list):
                sub_path = f"{item_path}.sub_cpmk[{si}]"
                _object(sub, sub_path)
                _keys(sub, {"id", "teks", "materi", "metode"}, sub_path, warnings)
                _nonblank(sub, "id", sub_path)
                if sub["id"].strip() != sub["id"]:
                    raise ValidationError(f"{sub_path}.id: leading or trailing whitespace is not allowed")
                if sub["id"] in seen_sub:
                    raise ValidationError(f"{sub_path}.id: duplicate Sub-CPMK ID")
                seen_sub.add(sub["id"])
                _nonblank(sub, "teks", sub_path)
                for key in ("materi", "metode"):
                    values = sub.get(key)
                    if not isinstance(values, list) or any(not isinstance(v, str) for v in values):
                        raise ValidationError(f"{sub_path}.{key}: expected array of strings")
    return warnings


def _object(value: Any, path: str) -> None:
    if not isinstance(value, dict):
        raise ValidationError(f"{path}: expected object")


def _keys(value: dict[str, Any], allowed: set[str], path: str, warnings: list[str]) -> None:
    missing = allowed - value.keys()
    if missing:
        raise ValidationError(f"{path}: missing required field(s): {', '.join(sorted(missing))}")
    warnings.extend(f"{path}.{key}: unknown field" for key in sorted(value.keys() - allowed))


def _nonblank(value: dict[str, Any], key: str, path: str) -> None:
    item = value.get(key)
    if not isinstance(item, str) or not item.strip():
        raise ValidationError(f"{path}.{key}: expected nonblank string")


def _optional_string(value: dict[str, Any], key: str, path: str) -> None:
    item = value.get(key)
    if item is not None and not isinstance(item, str):
        raise ValidationError(f"{path}.{key}: expected string or null")


def _optional_number(value: dict[str, Any], key: str, path: str, *, integer: bool = False) -> None:
    item = value.get(key)
    invalid_type = isinstance(item, bool) or not isinstance(item, (int, float))
    invalid_value = item is not None and (item <= 0 or (integer and not isinstance(item, int)))
    if item is not None and (invalid_type or invalid_value):
        expected = "positive integer or null" if integer else "positive number or null"
        raise ValidationError(f"{path}.{key}: expected {expected}")
