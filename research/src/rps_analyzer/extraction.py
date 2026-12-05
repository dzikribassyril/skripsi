"""Layout-aware RPS extraction.

The engine reads a PDF or DOCX as positioned text (words, lines, table cells) and
derives *candidates* only: identity fields, headings, code-labelled records and
table grids. Every value carries its page, bounding box and verbatim evidence so a
reviewer can check it against the document. Nothing is invented: values come from
the page text, and a value that cannot be located is reported as missing.

No model is involved unless the caller passes an adapter and explicitly authorizes
sending document text.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any, Iterable

import pymupdf

SUBDIR = Path(__file__).resolve().parents[1]

_WS = re.compile(r"\s+")
_PARENS = re.compile(r"\([^)]*\)")
_CODE = re.compile(
    r"^(?P<prefix>CPL|CPMK|SUB\s*[-– ]?\s*CPMK|M|L)\s*[-–—.:]?\s*(?P<num>\d+(?:\.\d+)?[a-z]?)"
    r"(?![0-9])[.:)]?\s*(?P<rest>.*)$",
    re.IGNORECASE,
)
_SKP = re.compile(r"^(?P<prefix>CPL|CPMK|SUB\s*[-– ]?\s*CPMK|M|L)\s*[-–—.:]?\s*\d", re.IGNORECASE)

# Identity labels, most specific first. A unit whose normalized text equals one of
# these tokens is a label; the value is the nearest unit below or to its right.
_LABELS: dict[str, tuple[str, ...]] = {
    "nama": ("nama mata kuliah", "mata kuliah", "matakuliah", "nama mk", "mata kuliah mk", "nama"),
    "kode": ("kode mk", "kode mata kuliah", "kode"),
    "sks": ("bobot sks", "bobot", "sks", "bobot sks"),
    "semester": ("semester", "smt", "semester ke"),
    "prodi": ("program studi", "prodi", "jurusan"),
    "tanggal": ("tgl penyusunan", "tanggal penyusunan", "tgl", "tanggal terbit"),
    "tahun": ("tahun ajaran",),
}
_LABEL_LOOKUP = {alias: field for field, aliases in _LABELS.items() for alias in aliases}

_HEADINGS = (
    "capaian pembelajaran",
    "capaian pembelajaran lulusan",
    "capaian pembelajaran mata kuliah",
    "cpl",
    "cpmk",
    "sub cpmk",
    "subcpmk",
    "deskripsi",
    "deskripsi mata kuliah",
    "bahan kajian",
    "materi pembelajaran",
    "pustaka",
    "referensi",
    "otorisasi",
    "pengesahan",
)
_HEADING_START = re.compile(
    r"^(capaian|deskripsi|bahan kajian|materi|pustaka|referensi|otorisasi|pengesahan|"
    r"cpl|cp[mk]?mk?|sub\s*-?\s*cpmk|minggu|no\b)",
    re.IGNORECASE,
)
_INSTITUTION = re.compile(r"^(universitas|institut|politeknik|sekolah tinggi)\b", re.IGNORECASE)
_PRODI = re.compile(r"^(program studi|jurusan|prodi)\b", re.IGNORECASE)
_TITLE_DOC = re.compile(r"rencana\s+pembelajaran\s+semester", re.IGNORECASE)


def _norm(text: str) -> str:
    text = _PARENS.sub(" ", text.lower())
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return _WS.sub(" ", text).strip()


def _squash(text: str) -> str:
    return _WS.sub(" ", text).strip()


def _rect(value: Any) -> list[float]:
    return [round(float(v), 1) for v in value]


# --------------------------------------------------------------------------- #
# Document reading
# --------------------------------------------------------------------------- #

def _page_lines(page: pymupdf.Page, page_number: int) -> list[dict]:
    found: list[dict] = []
    for block in page.get_text("dict")["blocks"]:
        if block["type"] != 0:
            continue
        for line in block["lines"]:
            text = _squash("".join(span["text"] for span in line["spans"]))
            if text:
                found.append({"page": page_number, "rect": pymupdf.Rect(line["bbox"]), "text": text})
    return found


def _pdf_lines(path: Path, *, table_pages: int = 2) -> tuple[list[dict], list[dict]]:
    """Return table cells and text lines. Cell text is assembled from the lines
    inside the cell rect, so word spacing from the PDF is preserved.

    Table detection is limited to the first pages because cells only serve the
    identity lookups; records are read from lines on every page. Scanning tables on
    every page of a 26-page PDF costs about a minute for no extraction gain.
    """
    cells: list[dict] = []
    lines: list[dict] = []
    with pymupdf.open(path) as document:
        for page_number, page in enumerate(document, start=1):
            page_text = _page_lines(page, page_number)
            lines.extend(page_text)
            if page_number > table_pages:
                continue
            for table_number, table in enumerate(page.find_tables().tables):
                for row_number, row in enumerate(table.rows):
                    for col_number, cell in enumerate(row.cells):
                        if cell is None:
                            continue
                        rect = pymupdf.Rect(cell)
                        if rect.width < 4 or rect.height < 4:
                            continue
                        inside = [line for line in page_text
                                  if rect.contains(pymupdf.Point((line["rect"].x0 + line["rect"].x1) / 2,
                                                                 (line["rect"].y0 + line["rect"].y1) / 2))]
                        text = _squash(" ".join(line["text"] for line in inside))
                        if text:
                            cells.append({
                                "page": page_number, "rect": rect, "text": text,
                                "table": table_number, "row": row_number, "col": col_number,
                            })
    return cells, lines


def _docx_lines(path: Path) -> tuple[list[dict], list[dict]]:
    from docx import Document

    document = Document(str(path))
    cells: list[dict] = []
    lines: list[dict] = []
    # DOCX has no coordinates; synthesize a stable grid from document order so the
    # same label/value lookups apply (paragraphs and table cells become rows).
    position = 0
    for table_number, table in enumerate(document.tables):
        for row_number, row in enumerate(table.rows):
            for col_number, cell in enumerate(row.cells):
                text = _squash(cell.text)
                if not text:
                    continue
                rect = pymupdf.Rect(col_number * 100, position, col_number * 100 + 90, position + 12)
                cells.append({"page": 1, "rect": rect, "text": text, "table": table_number,
                              "row": row_number, "col": col_number})
                lines.append({"page": 1, "rect": rect, "text": text})
            position += 14
    for paragraph in document.paragraphs:
        text = _squash(paragraph.text)
        if text:
            rect = pymupdf.Rect(0, position, 500, position + 12)
            lines.append({"page": 1, "rect": rect, "text": text})
            position += 14
    return cells, lines


def _read(path: Path) -> tuple[list[dict], list[dict]]:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return _pdf_lines(path)
    if suffix == ".docx":
        return _docx_lines(path)
    raise ValueError("Only PDF and DOCX documents are supported")


# --------------------------------------------------------------------------- #
# Geometry helpers
# --------------------------------------------------------------------------- #

def _below(label: dict, units: Iterable[dict], *, max_dy: float = 140.0) -> list[dict]:
    """Units under a label, ordered by column fit then distance."""
    found: list[dict] = []
    label_center = (label["rect"].x0 + label["rect"].x1) / 2
    for unit in units:
        if unit is label or unit["page"] != label["page"]:
            continue
        dy = unit["rect"].y0 - label["rect"].y1
        if dy < -max(3.0, label["rect"].height * 0.6) or dy > max_dy:
            continue
        overlap = min(unit["rect"].x1, label["rect"].x1) - max(unit["rect"].x0, label["rect"].x0)
        span = max(1.0, min(unit["rect"].width, label["rect"].width))
        center = (unit["rect"].x0 + unit["rect"].x1) / 2
        centered = label["rect"].x0 - 80 <= center <= label["rect"].x1 + 80
        if overlap / span < 0.4 and not centered:
            continue
        found.append({**unit, "_key": (dy, -round(overlap / span, 2), abs(center - label_center))})
    found.sort(key=lambda unit: unit["_key"])
    return found


def _right(label: dict, units: Iterable[dict], *, max_dx: float = 420.0) -> list[dict]:
    """Units right of a label on the same visual row, nearest first."""
    found: list[dict] = []
    for unit in units:
        if unit is label or unit["page"] != label["page"]:
            continue
        dy = abs(unit["rect"].y0 - label["rect"].y0)
        dx = unit["rect"].x0 - label["rect"].x1
        if dy > max(6.0, label["rect"].height) or dx < -2 or dx > max_dx:
            continue
        found.append({**unit, "_key": (dx, unit["rect"].y0)})
    found.sort(key=lambda unit: unit["_key"])
    return found


def _row_text(line: dict, units: Iterable[dict]) -> str:
    """Text of everything else on the same visual row, left to right."""
    row = [
        unit for unit in units
        if unit is not line and unit["page"] == line["page"]
        and abs(unit["rect"].y0 - line["rect"].y0) <= max(5.0, line["rect"].height * 0.6)
        and unit["rect"].x0 >= line["rect"].x1 - 4
    ]
    row.sort(key=lambda unit: unit["rect"].x0)
    return _squash(" ".join(unit["text"] for unit in row))


def _is_label(text: str) -> str | None:
    return _LABEL_LOOKUP.get(_norm(text))


_ALIASES_BY_LENGTH = sorted(_LABEL_LOOKUP.items(), key=lambda item: -len(item[0]))


def _label_split(text: str) -> tuple[str | None, str | None]:
    """Return (field, value-from-same-unit) when a unit starts with a known label.

    Handles both `Mata Kuliah` + value in a neighbouring cell and
    `Matakuliah : Pemrograman Berorientasi Objek` in a single cell.
    """
    norm = _norm(text)
    for alias, field in _ALIASES_BY_LENGTH:
        if norm == alias:
            return field, None
        if not norm.startswith(alias + " "):
            continue
        parts = re.split(r"[:：]", text, maxsplit=1)
        if len(parts) == 2 and len(parts[1].strip()) >= 2:
            return field, _squash(parts[1])
        remainder = _squash(" ".join(text.split()[len(alias.split()):]))
        return field, remainder or None
    return None, None


def _dedupe_units(cells: list[dict], lines: list[dict]) -> list[dict]:
    """Cells win; a line is dropped when a cell already holds the same text."""
    units = list(cells)
    for line in lines:
        if any(abs(line["rect"].x0 - cell["rect"].x0) < 2 and abs(line["rect"].y0 - cell["rect"].y0) < 2
               and line["text"] == cell["text"] for cell in cells):
            continue
        units.append(line)
    return units


def _flatten(text: str) -> str:
    """Lowercase token form that keeps parenthesised tokens as words."""
    return _WS.sub(" ", re.sub(r"[^a-z0-9]+", " ", text.lower())).strip()


def _is_heading(text: str) -> bool:
    if _SKP.match(text):
        return False
    for norm in (_norm(text), _flatten(text)):
        if norm in _HEADINGS:
            return True
        if norm and _HEADING_START.match(norm) and len(norm.split()) <= 6:
            return True
    return False


# --------------------------------------------------------------------------- #
# Identity
# --------------------------------------------------------------------------- #

_SKS = re.compile(r"^[TP]?\s*[=:]?\s*\d+(\s*[+/,]\s*[TP]?\s*=?\s*\d+)*$")
_ROMAN = re.compile(r"^(i|ii|iii|iv|v|vi|vii|viii)$", re.IGNORECASE)
_NAME_STOP = {"mata kuliah", "matakuliah", "kuliah", "mk", "mata", "program studi", "prodi"}


def _value_score(field: str, value: str) -> int:
    """Rank a candidate value: 0 = unusable, higher = more plausible."""
    text = _squash(value)
    if not text or _is_label(text) or len(text) > 160:
        return 0
    if field == "kode":
        return 3 if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.\-/]{2,24}", text) and re.search(r"\d", text) else 0
    if field == "sks":
        return 2 if _SKS.fullmatch(text) else 0
    if field == "semester":
        if re.fullmatch(r"\d{1,2}", text):
            return 3
        return 1 if _ROMAN.fullmatch(text) else 0
    if field in {"tanggal", "tahun"}:
        return 2 if re.search(r"\d", text) and len(text) <= 50 else 0
    if field in {"nama", "prodi", "fakultas", "universitas"}:
        if re.fullmatch(r"\([^)]*\)", text) or text.lower() in _NAME_STOP:
            return 0
        return 3 if re.search(r"[A-Za-z]{2}", text) and not _is_heading(text) else 0
    return 1


_FAKULTAS = re.compile(r"^fakultas\b", re.IGNORECASE)
_HEADER_BREAK = re.compile(r"\b(fakultas|program studi|jurusan)\b", re.IGNORECASE)


def _header_fields(lines: list[dict]) -> dict[str, list[dict]]:
    """Standalone header lines carry the institution, faculty and study programme.

    They are preferred over label lookups because a label such as `Mata Kuliah`
    inside a CPMK table would otherwise overwrite the real course name.
    """
    found: dict[str, list[dict]] = {"universitas": [], "fakultas": [], "prodi": []}
    patterns = {"universitas": _INSTITUTION, "fakultas": _FAKULTAS, "prodi": _PRODI}
    for line in lines:
        if line["page"] > 2 or len(line["text"]) > 110:
            continue
        for field, pattern in patterns.items():
            if not pattern.match(line["text"]):
                continue
            value = line["text"]
            parts = re.split(r"[:：]", value, maxsplit=1)
            if len(parts) == 2:
                value = parts[1]
            elif field == "prodi":
                value = re.sub(r"^(program studi|jurusan|prodi)\b", "", value, flags=re.IGNORECASE)
            if field == "universitas":
                value = _HEADER_BREAK.split(value)[0]
            value = _squash(value)
            if len(value) >= 3 and _value_score(field, value):
                found[field].append({"value": value, "page": line["page"],
                                     "rect": _rect(line["rect"]), "source": "header"})
    return found


def _sks_row_total(item: dict, units: list[dict]) -> int | None:
    """Sum `T=3` and `P=1` cells that share the sks row (total credited sks)."""
    page, y = item["page"], item["rect"][1]
    texts = {
        unit["text"] for unit in units
        if unit["page"] == page and abs(unit["rect"].y0 - y) <= 8.0
        and re.fullmatch(r"[TP]\s*=\s*\d+", unit["text"])
    }
    if len(texts) >= 2:
        return sum(int(text.split("=")[1]) for text in sorted(texts))
    return None


def _identity(cells: list[dict], lines: list[dict]) -> dict[str, Any]:
    units = _dedupe_units(cells, lines)
    candidates: dict[str, list[dict]] = {}
    scope = [unit for unit in units if unit["page"] <= 2]
    for unit in scope:
        field, inline = _label_split(unit["text"])
        if field is None:
            continue
        values: list[tuple[dict, int]] = []
        if inline:
            values.append(({**unit, "text": inline}, 0))
        values.extend((value, 0) for value in _below(unit, units))
        values.extend((value, 1) for value in _right(unit, units))
        accepted = 0
        for value, rank in values:
            if not _value_score(field, value["text"]):
                continue
            item = {
                "value": _squash(value["text"]),
                "page": value["page"],
                "rect": _rect(value["rect"]),
                "source": "label",
                "priority": 1,
                "rank": rank,
            }
            bucket = candidates.setdefault(field, [])
            if all(existing["value"] != item["value"] for existing in bucket):
                bucket.append(item)
            accepted += 1
            if accepted >= 3:
                break
    for field, items in _header_fields(lines).items():
        for item in items:
            item["priority"] = 2
            item["rank"] = 0
            candidates.setdefault(field, []).append(item)

    best: dict[str, dict] = {}
    for field, items in candidates.items():
        items.sort(key=lambda item: (-item["priority"], -_value_score(field, item["value"]),
                                     item.get("rank", 1), item["page"], item["rect"][1]))
        if not items:
            continue
        chosen = items[0]
        if field == "sks":
            total = _sks_row_total(chosen, units)
            if total:
                chosen = {**chosen, "total": total}
        best[field] = chosen

    # Free-standing document title.
    for unit in scope:
        if _TITLE_DOC.search(unit["text"]):
            best.setdefault("judul", {"value": "Rencana Pembelajaran Semester",
                                      "page": unit["page"], "rect": _rect(unit["rect"]),
                                      "source": "header", "priority": 2})
            break
    # Some templates print the course code as a parenthesised token under the name.
    if "kode" not in best:
        for unit in scope:
            token = re.fullmatch(r"\(\s*([A-Za-z0-9][A-Za-z0-9.\-/]{3,23})\s*\)", unit["text"])
            if token and re.search(r"\d", token.group(1)):
                best["kode"] = {"value": token.group(1), "page": unit["page"],
                                "rect": _rect(unit["rect"]), "source": "header", "priority": 2}
                break
    gaps = [field for field in ("nama", "universitas") if not best.get(field)]
    return {"candidates": candidates, "best": best, "missing": gaps}


# --------------------------------------------------------------------------- #
# Records
# --------------------------------------------------------------------------- #

def _record_kind(prefix: str) -> str:
    prefix = _norm(prefix)
    if prefix.startswith("cpl"):
        return "CPL"
    if prefix.startswith("cpmk") or prefix == "m":
        return "CPMK"
    return "SUB-CPMK"


def _collect_text(line: dict, lines: list[dict], *, limit: int = 900) -> str:
    """Join a code cell with its right-hand cell or the following wrapped lines."""
    parts = [_squash(line["text"])]
    right = _row_text(line, lines)
    if right:
        parts.append(right)
    if right:
        return _squash(" ".join(parts))[:limit]

    # A new code cell on the same row starts the next record; nothing below it
    # belongs to this one.
    rows = {(unit["page"], round(unit["rect"].y0)) for unit in lines if _SKP.match(unit["text"])}
    for unit in sorted(lines, key=lambda item: (item["page"], item["rect"].y0)):
        if unit["page"] != line["page"] or unit["rect"].y0 <= line["rect"].y1 - 2:
            continue
        dy = unit["rect"].y0 - line["rect"].y1
        if dy > 24:
            break
        if any(page == unit["page"] and abs(y - unit["rect"].y0) <= 7 for page, y in rows):
            break
        overlap = min(unit["rect"].x1, line["rect"].x1) - max(unit["rect"].x0, line["rect"].x0)
        # Wrapped text keeps the same column start; a new paragraph does not.
        if abs(unit["rect"].x0 - line["rect"].x0) > 12:
            continue
        if overlap / max(1.0, min(unit["rect"].width, line["rect"].width)) < 0.4:
            continue
        if _SKP.match(unit["text"]) or _is_heading(unit["text"]) or _is_label(unit["text"]):
            break
        parts.append(unit["text"])
        if sum(len(part) for part in parts) >= limit:
            break
    return _squash(" ".join(parts))[:limit]


_CODE_TOKEN = re.compile(r"\b(?:CPL|CPMK|SUB[-\s]?CPMK)[-\s]?\d+(?:[.\-]\d+)*\b", re.IGNORECASE)


def _is_prose(text: str) -> bool:
    """Reject check-mark matrices, code lists and stray tokens; records need wording."""
    words = re.findall(r"[A-Za-z]{2,}", _CODE_TOKEN.sub(" ", text))
    return len(words) >= 2 and sum(len(word) for word in words) >= 8


def _records(lines: list[dict]) -> list[dict]:
    found: list[dict] = []
    seen: set[tuple[str, str]] = set()
    headings = [line for line in lines if _is_heading(line["text"])]

    def section_context(line: dict) -> str:
        """Section of a line: headings in its row band, else the nearest one above.

        RPS tables are often two-column, so a heading can sit on the same row as
        the numbered items it introduces; document order alone is not reliable.
        """
        same_page = [head for head in headings if head["page"] == line["page"]]
        band = [head for head in same_page if abs(head["rect"].y0 - line["rect"].y0) < 30]
        if not band:
            above = [head for head in same_page if head["rect"].y1 <= line["rect"].y0 + 2]
            band = [max(above, key=lambda head: head["rect"].y1)] if above else []
        return " ".join(_flatten(head["text"]) for head in band)

    def add(kind: str, code: str, text_value: str, line: dict, heading: str | None,
            value_line: dict | None = None) -> None:
        body = _squash(text_value).lstrip(":.-) ")
        body = re.sub(r"^" + re.escape(code) + r"\s*", "", body, flags=re.IGNORECASE)
        # Row assembly can pick up the neighbouring list-number cell.
        body = re.sub(r"^\d{1,3}\s*[:.)]\s+", "", body)
        if len(body) < 4 or not _is_prose(body) or _is_heading(body):
            return
        key = (code, body)
        if key in seen:
            return
        seen.add(key)
        evidence = value_line or line
        found.append({
            "kind": kind,
            "code": code,
            "text": body,
            "heading": heading,
            "page": evidence["page"],
            "rect": _rect(evidence["rect"]),
            "evidence": evidence["text"],
            "parent": None,
        })

    for line in sorted(lines, key=lambda item: (item["page"], item["rect"].y0, item["rect"].x0)):
        text = line["text"]
        context = section_context(line)
        match = _CODE.match(text)
        if match is not None:
            prefix, number, rest = match.group("prefix"), match.group("num"), match.group("rest")
            code = _squash(f"{prefix.upper()}{number}").replace(" ", "")
            # The code sits in its own cell; its value is the cell to the right,
            # and that value may wrap onto further lines.
            value = line
            if not rest:
                right = _right(line, lines)
                value = right[0] if right else line
            add(_record_kind(prefix), code, rest or _collect_text(value, lines), line,
                context or None, value)
            continue
        # Numbered list items only count inside an explicit CPMK section; week
        # tables and reading lists also use numbers and must not become records.
        numbered = re.match(r"^(\d+)\s*[.)]\s+(\S.*)$", text)
        if numbered and "cpmk" in context and "minggu" not in context:
            kind = "SUB-CPMK" if "sub" in context else "CPMK"
            add(kind, f"{kind}-{numbered.group(1)}", numbered.group(2), line, context)
    return found


# --------------------------------------------------------------------------- #
# Public API
# --------------------------------------------------------------------------- #

def extract_document(path: str | Path) -> dict[str, Any]:
    """Extract reviewable candidates from an RPS document."""
    path = Path(path)
    raw = path.read_bytes()
    cells, lines = _read(path)
    identity = _identity(cells, lines)
    headings = [{"page": unit["page"], "rect": _rect(unit["rect"]), "text": unit["text"]}
                for unit in lines if _is_heading(unit["text"])]
    tables = {}
    for cell in cells:
        key = (cell["page"], cell["table"])
        tables.setdefault(key, {})[(cell["row"], cell["col"])] = cell["text"]
    grids = [
        {"page": page, "table": table, "rows": [
            [row.get((r, c), "") for c in range(max(col for rr, col in row) + 1)]
            for r in range(max(rr for rr, _ in row) + 1)
        ]}
        for (page, table), row in sorted(tables.items())
    ]
    draft = {
        "source": path.name,
        "path": str(path),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "pages": max([line["page"] for line in lines], default=0),
        "blocks": [{"page": line["page"], "rect": _rect(line["rect"]), "text": line["text"]}
                   for line in lines],
        "cells": [{"page": cell["page"], "rect": _rect(cell["rect"]), "text": cell["text"],
                   "table": cell["table"], "row": cell["row"], "col": cell["col"]}
                  for cell in cells],
        "tables": grids,
        "headings": headings,
        "identity": identity,
        "records": _records(lines),
        "warnings": [],
        "status": "draft_requires_manual_review",
    }
    # Review UI rows: candidates stay unlinked so a human maps parents explicitly.
    draft["rule_candidates"] = [
        {"component": "Sub-CPMK" if record["kind"] == "SUB-CPMK" else record["kind"],
         "code": record["code"], "text": record["text"], "page": record["page"],
         "heading": record["heading"]}
        for record in draft["records"]
    ]
    draft["model_candidates"] = []
    draft["report"] = {
        "pages": draft["pages"],
        "lines": len(draft["blocks"]),
        "cells": len(draft["cells"]),
        "tables": len(draft["tables"]),
        "records": {kind: sum(1 for record in draft["records"] if record["kind"] == kind)
                    for kind in ("CPL", "CPMK", "SUB-CPMK")},
    }
    if identity["missing"]:
        draft["warnings"].append("Field identitas belum ditemukan: " + ", ".join(identity["missing"]))
    if not draft["records"]:
        draft["warnings"].append("Tidak ada CPMK/Sub-CPMK berkode yang terdeteksi; periksa manual.")
    if not any(record["kind"] == "SUB-CPMK" for record in draft["records"]):
        draft["warnings"].append("Sub-CPMK belum terpetakan; relasi induk harus ditinjau manual.")
    return draft


def _parse_number(text: str | None) -> int | float | None:
    if not text:
        return None
    numbers = [int(value) for value in re.findall(r"\d+", text)]
    if not numbers:
        return None
    total = sum(numbers) if len(numbers) > 1 and re.search(r"[TP]\s*=", text) else numbers[0]
    return total if total > 0 else None


def to_canonical(draft: dict[str, Any]) -> dict[str, Any]:
    """Build a schema-valid canonical payload from extracted candidates."""
    from .schema import validate_payload

    best = draft["identity"]["best"]
    missing = [field for field in ("nama", "universitas") if not best.get(field)]
    if missing:
        raise ValueError("Identitas wajib belum lengkap: " + ", ".join(missing))
    nama = best["nama"]["value"]
    kode = best.get("kode", {}).get("value") if best.get("kode") else None
    course_id = re.sub(r"[^A-Za-z0-9]+", "-", kode or nama).strip("-").lower() or "mata-kuliah"
    cpmk: list[dict] = []
    seen_cpmk: dict[str, dict] = {}
    for record in draft["records"]:
        if record["kind"] != "CPMK" or record["code"] in seen_cpmk:
            continue
        seen_cpmk[record["code"]] = {"id": record["code"], "teks": record["text"], "sub_cpmk": []}
    # The same code often appears in a mapping matrix and again in the weekly
    # table; keep the longest wording for each code.
    for record in draft["records"]:
        existing = seen_cpmk.get(record["code"])
        if record["kind"] == "CPMK" and existing and len(record["text"]) > len(existing["teks"]):
            existing["teks"] = record["text"]
    cpmk = list(seen_cpmk.values())
    if not cpmk:
        raise ValueError("Tidak ada CPMK yang dapat dipetakan; sunting draf secara manual.")
    sks_item = best.get("sks")
    payload = {"mata_kuliah": [{
        "id": course_id,
        "nama": nama,
        "universitas": best["universitas"]["value"],
        "program_studi": best.get("prodi", {}).get("value") if best.get("prodi") else None,
        "kode": kode,
        "sks": sks_item.get("total") if sks_item and sks_item.get("total") else
               _parse_number(sks_item["value"] if sks_item else None),
        "semester": _parse_number(best.get("semester", {}).get("value") if best.get("semester") else None),
        "dokumen": {
            "judul": best.get("judul", {}).get("value") if best.get("judul") else "Rencana Pembelajaran Semester",
            "uri": None,
            "tanggal": best.get("tanggal", {}).get("value") if best.get("tanggal") else None,
            "catatan": draft["source"],
        },
        "cpmk": cpmk,
    }]}
    validate_payload(payload)
    return payload


def extract_draft(path: str | Path, *, adapter: Any = None, authorized: bool = False) -> dict[str, Any]:
    """Extract rule candidates and map them; the model only refines semantic links."""
    if adapter is not None and authorized is not True:
        raise PermissionError("Explicit authorization is required before sending document text to a model")
    draft = extract_document(path)
    from .mapping import propose

    try:
        proposal = propose(draft, adapter=adapter, authorized=True)
    except ValueError as error:
        draft["canonical_error"] = str(error)
        draft["model_candidates"] = []
        return draft
    draft["canonical_proposal"] = proposal["canonical"]
    draft["mapping_report"] = proposal["report"]
    draft["model_candidates"] = proposal["model_items"]
    if proposal["report"]["model_error"]:
        draft["warnings"].append(proposal["report"]["model_error"])
    return draft