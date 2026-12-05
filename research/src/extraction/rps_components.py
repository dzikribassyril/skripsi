"""Pemetaan komponen RPS dari hasil ekstraksi blok (blocks.csv).

Komponen: Identitas, CPL, CPMK, Sub-CPMK, Bahan Kajian, Metode Pembelajaran,
Penilaian, Pustaka, dan Pertemuan (meetings). Setiap baris menyimpan lokasi
sumber (page, table_index, row_index, col_index) supaya bisa ditelusuri.

    python src/extraction/rps_components.py data/extracted/blocks.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

COMPONENT_FIELDS = [
    "file", "component", "code", "text", "parent_code", "week",
    "page", "table_index", "row_index", "col_index", "block_index", "bbox", "sources", "rule", "confidence",
]
MEETING_FIELDS = [
    "file", "week", "sub_cpmk", "bahan_kajian", "metode", "penilaian",
    "bobot", "page", "table_index", "row_index",
]

# ---------------------------------------------------------------------------
# Utilitas
# ---------------------------------------------------------------------------

def clean(value) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def squash(text: str) -> str:
    return re.sub(r"[^0-9a-z]+", "", (text or "").lower())


def norm_code(code: str) -> str:
    return re.sub(r"[\s\-–:.]", "", (code or "").upper())


# ---------------------------------------------------------------------------
# Blok -> unit baca (paragraf dan baris tabel) dalam urutan baca
# ---------------------------------------------------------------------------

def load_blocks(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    for row in rows:
        for key in ("page", "block_index", "table_index", "row_index", "col_index"):
            row[key] = int(row[key]) if row[key] not in ("", None) else None
        row["bbox"] = json.loads(row["bbox"]) if row["bbox"] else None
    return rows


def build_units(blocks: list[dict]) -> list[dict]:
    by_file: dict[str, list[dict]] = {}
    for block in blocks:
        by_file.setdefault(block["file"], []).append(block)

    units: list[dict] = []
    for name, items in by_file.items():
        fmt = items[0]["format"]
        rows: dict[tuple, dict] = {}
        for block in items:
            if block["type"] != "table_cell":
                continue
            key = (block["page"], block["table_index"], block["row_index"])
            rows.setdefault(key, {})[block["col_index"]] = block

        file_units = []
        for block in items:
            if block["type"] != "paragraph":
                continue
            bbox = block["bbox"] or [0, 0, 0, 0]
            file_units.append({
                "kind": "paragraph", "page": block["page"],
                "table_index": None, "row_index": None, "cells": None,
                "text": block["text"], "y0": bbox[1], "x0": bbox[0],
                "block_index": block["block_index"], "bbox": block["bbox"],
            })
        for (page, table_no, row_no), cols in rows.items():
            texts = {col: cols[col]["text"] for col in sorted(cols)}
            boxes = [cols[col]["bbox"] or [0, 0, 0, 0] for col in sorted(cols)]
            file_units.append({
                "kind": "row", "page": page, "table_index": table_no,
                "row_index": row_no, "cells": texts,
                "text": " | ".join(texts.values()),
                "y0": min(b[1] for b in boxes), "x0": min(b[0] for b in boxes),
                "block_index": min((cols[c]["block_index"] or 0) for c in cols),
                "cell_boxes": {col: cols[col]["bbox"] for col in cols},
            })

        if fmt == "docx":
            key = lambda u: (u["block_index"] or 0,
                             0 if u["kind"] == "paragraph" else 1,
                             u["row_index"] or 0)
        else:
            key = lambda u: (u["page"] or 0, round((u["y0"] or 0) / 6),
                             u["x0"] or 0,
                             0 if u["kind"] == "paragraph" else 1,
                             u["row_index"] or 0)
        units.extend(sorted(file_units, key=key))
    return units


# ---------------------------------------------------------------------------
# Deteksi bagian dan kode
# ---------------------------------------------------------------------------

SECTION_PATTERNS = [
    ("Sub-CPMK", r"sub[\s\-–]*cpmk|sub\s*cp\s*mk|kemampuan\s+(?:pada\s+)?akhir|target\s+belajar"),
    ("CPMK", r"capaian\s+pembelajaran\s+mata\s?kuliah|\bcpmk\b|\bcp\s+mata\s+kuliah\b|course\s+learning\s+outcomes|\bclo\b|hasil\s+belajar\s+mata\s+kuliah"),
    ("CPL", r"capaian\s+pembelajaran\s*\(cp\)|capaian\s+pembelajaran\s+lulusan|\bcpl\b|kompetensi\s+lulusan"),
    ("Bahan Kajian", r"bahan\s+kajian|materi\s+(?:pembelajaran|ajar|pokok)|pokok\s+bahasan|ringkasan\s+materi|topik\s+bahasan"),
    ("Metode Pembelajaran", r"bentuk\s*(?:dan|&)?\s*metode|metode\s+pembelajaran|bentuk\s+pembelajaran|strategi\s+belajar|model\s+pembelajaran"),
    ("Penilaian", r"penilaian|kriteria\s+penilaian|informasi\s+evaluasi"),
    ("Pustaka", r"daftar\s+pustaka|pustaka|referensi"),
]
LIST_COMPONENTS = {"CPL", "CPMK", "Sub-CPMK", "Bahan Kajian",
                   "Metode Pembelajaran", "Penilaian", "Pustaka"}

CODE_RE = re.compile(
    r"(?P<code>(?:SUB[\s\-–]*CPMK|CPMK|CPL|CLO|CPPS|KEMAMPUAN\s+AKHIR)\s*[-–.]?\s*\d+(?:\.\d+)*)",
    re.I,
)
CPL_LIST_RE = re.compile(
    r"(?<![A-Za-z0-9])(?P<code>(?:CPL|CPPS|KK|KU|S|P)\s*[-.]?\s*\d+(?:\.\d+)*)"
    r"(?![A-Za-z0-9])")
MULTI_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9])(?P<code>(?:SUB[\s\-–]*CPMK|CPMK|CPL|CLO|CPPS|KEMAMPUAN\s+AKHIR)"
    r"\s*[-–.]?\s*\d+(?:\.\d+)*)(?![A-Za-z0-9])", re.I)
CODE_SECTION_RE = re.compile(
    r"(?P<mark>CPMK\s*\(Kode\s*M\)|SUB-?\s*CPMK\s*\(Kode\s*L\))", re.I)
LETTER_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9])(?P<code>(?:CPL|CPPS|KK|KU|S|P|M|L)\s*[-.]?\s*\d+(?:\.\d+)*)"
    r"(?![A-Za-z0-9])")
WEEK_TEXT_RE = re.compile(r"\(?\s*(?:minggu|mg)\s*(?:ke)?[-\s]*([\d\s,&-]+)\)?", re.I)
MINDMAP_WEEK_RE = re.compile(r"\((?:mg|minggu)\s*ke?[-\s]*([\d\s,&-]+)\)", re.I)
NUMBER_MARK_RE = re.compile(r"(?:^|\s)(\d{1,2})[.)]\s+")
PAGE_MARK_RE = re.compile(r"^(\d+\s*(of|dari)\s*\d+|halaman\s+\d+)", re.I)
DOC_HEADER_RE = re.compile(
    r"^(universitas|fakultas|program\s+studi|rencana\s+pembelajaran|sekolah\s+tinggi)",
    re.I)


def split_items(text: str) -> list[str]:
    """Pecah teks berisi poin-poin (bullet, nomor, huruf, atau titik koma)."""
    text = clean(text)
    if not text:
        return []
    if re.search(r"(?:^|\s)[•*–-]\s+", text):
        items = [clean(s) for s in re.split(r"(?:^|\s)[•*–-]\s+", text) if clean(s)]
        if len(items) > 1:
            return items
    num_marks = [(m.start(), m.group(1)) for m in re.finditer(r"(?:^|\s)(\d{1,2})[.)]\s+", text)]
    if len(num_marks) >= 2:
        out = []
        for i, (pos, _) in enumerate(num_marks):
            end = num_marks[i+1][0] if i+1 < len(num_marks) else len(text)
            it = clean(re.sub(r"^\s*\d{1,2}[.)]\s*", "", text[pos:end]))
            if it:
                out.append(it)
        return out
    let_marks = [(m.start(), m.group(1)) for m in re.finditer(r"(?:^|\s)([a-h])[.)]\s+", text, re.I)]
    if len(let_marks) >= 2:
        out = []
        for i, (pos, _) in enumerate(let_marks):
            end = let_marks[i+1][0] if i+1 < len(let_marks) else len(text)
            it = clean(re.sub(r"^\s*[a-h][.)]\s*", "", text[pos:end], flags=re.I))
            if it:
                out.append(it)
        return out
    if ";" in text and len(text.split(";")) >= 3:
        items = [clean(s) for s in text.split(";") if clean(s)]
        if len(items) >= 2:
            return items
    text = re.sub(r"^\s*(?:[•*–-]|(?:\d{1,2}|[a-z])[.)])\s*", "", text, flags=re.I)
    return [clean(text)] if clean(text) else []


def detect_section(text: str) -> str | None:
    """Judul bagian harus pendek dan bukan baris tabel gabungan."""
    text = clean(text)
    if not text or "|" in text or len(text) > 90:
        return None
    low = text.lower()
    for name, pattern in SECTION_PATTERNS:
        if re.search(pattern, low):
            return name
    return None


def split_numbered(text: str) -> list[tuple[str, str]]:
    marks = [(m.start(1), m.group(1)) for m in NUMBER_MARK_RE.finditer(text)]
    if not marks:
        return []
    out = []
    for i, (pos, num) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(text)
        item = clean(text[pos:end])
        if item:
            out.append((num, item))
    return out


def parse_inline(text: str) -> tuple[str, str, str] | None:
    match = CODE_RE.search(text)
    if not match:
        return None
    code = clean(match.group("code"))
    raw = code.upper()
    if "SUB" in raw or raw.startswith("KEMAMPUAN"):
        component = "Sub-CPMK"
    elif "CPMK" in raw:
        component = "CPMK"
    elif raw.startswith("CLO"):
        component = "CPMK"
    else:
        component = "CPL"
    rest = re.sub(r"^[\s:.)\-–]+", "", text[match.end():])
    return component, code, clean(rest)


def parse_cpl_list(text: str) -> list[tuple[str, str]]:
    """Pecah sel berisi beberapa kode CPL, mis. 'P.1 ... P.2 ...'."""
    marks = list(CPL_LIST_RE.finditer(text))
    if not marks or marks[0].start() > 3:
        return []
    out = []
    for i, match in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        rest = re.sub(r"^[\s:.)\-–]+", "", text[match.end():end])
        if len(clean(rest)) >= 8:
            out.append((clean(match.group("code")), clean(rest)))
    return out


def letter_codes(text: str) -> list[tuple[str, str]]:
    """Ambil pasangan (kode, teks) dari segmen berkode huruf (P.1, M2, L3...)."""
    marks = list(LETTER_CODE_RE.finditer(text))
    out = []
    for i, match in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        rest = re.sub(r"^[\s:.)\-–]+", "", text[match.end():end])
        if len(clean(rest)) >= 8:
            out.append((clean(match.group("code")), clean(rest)))
    return out


def code_sections(text: str) -> list[tuple[str, str]]:
    """Pecah sel 'CPMK (Kode M) ... SUB-CPMK (Kode L) ...' jadi segmen."""
    marks = list(CODE_SECTION_RE.finditer(text))
    if not marks:
        return []
    parts = []
    head = text[:marks[0].start()]
    if clean(head):
        parts.append(("CPL", head))
    for i, match in enumerate(marks):
        component = "CPMK" if "M)" in clean(match.group("mark")).upper() else "Sub-CPMK"
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        body = text[match.end():end]
        body = re.sub(r"^[\s:.)\-–]+", "", body)
        parts.append((component, body))
    return parts




def parent_of(code: str, component: str) -> str:
    if component != "Sub-CPMK":
        return ""
    numbers = re.findall(r"\d+", code)
    if len(numbers) >= 3:
        return "CPMK-" + ".".join(numbers[:-1])
    if len(numbers) == 2:
        return "CPMK-" + numbers[0]
    return ""


# ---------------------------------------------------------------------------
# Aturan per bagian
# ---------------------------------------------------------------------------

RULE_RANK = {
    "inline_code": 0, "code_pair": 1, "numbered": 2,
    "week_paragraph": 3, "mindmap": 3, "weekly_table": 4, "fallback": 5,
}


def record(file, component, code, text, prov, rule, confidence, week=""):
    return {
        "file": file, "component": component, "code": code, "text": text,
        "parent_code": parent_of(code, component), "week": week,
        "page": prov.get("page"), "table_index": prov.get("table_index"),
        "row_index": prov.get("row_index"), "col_index": prov.get("col_index"),
        "block_index": prov.get("block_index"), "bbox": prov.get("bbox"), "sources": [prov],
        "rule": rule, "confidence": confidence,
    }


def atom_prov(unit, col=None):
    return {"page": unit["page"], "table_index": unit["table_index"],
            "row_index": unit["row_index"], "col_index": col,
            "block_index": unit.get("block_index"), "bbox": (unit.get("cell_boxes", {}).get(col) if col is not None
                     else unit.get("bbox"))}


def iter_atoms(unit):
    if unit["kind"] == "paragraph":
        yield unit["text"], None
    else:
        for col, text in unit["cells"].items():
            yield text, col


def text_section_heading(text: str):
    text = re.sub(r"^[A-Z][.)]\s+", "", clean(text))
    aliases = [("Sub-CPMK", r"sub-capaian pembelajaran mata kuliah\s*\(sub-cpmk\)|kemampuan akhir yang diharapkan|kemampuan pada akhir tahapan pembelajaran"),
               ("CPMK", r"capaian pembelajaran mata kuliah\s*\(cpmk\)"),
               ("Bahan Kajian", r"bahan kajian\s*/\s*materi pembelajaran"),
               ("Penilaian", r"rencana kegiatan mingguan|rencana per minggu\s*\(ringkas\)|rencana perkuliahan per tahap")]
    for component, pattern in aliases + SECTION_PATTERNS:
        match = re.fullmatch(r"(?:" + pattern + r")(?:\s*[:：]\s*(.*))?", text, re.I)
        if match:
            return component, clean(match.group(1))
    return None, ""


def extract_text_components(name: str, units: list[dict]) -> list[dict]:
    records: list[dict] = []
    section = None
    left = 0
    pending = None  # (component, code, prov)
    counter: dict[str, int] = {}
    section_table = None
    summary_table = None
    summary_columns = {}

    def next_code(component):
        counter[component] = counter.get(component, 0) + 1
        return f"{component} {counter[component]}"

    for unit in units:
        if unit["kind"] == "row":
            table_key = (unit["page"], unit["table_index"])
            if table_key != section_table:
                section, left = None, 0
            cells = [(text, col) for text, col in iter_atoms(unit) if clean(text)]
            if table_key != summary_table:
                summary_table, summary_columns = None, {}
            if cells and len(cells) == 2:
                labels = [clean(text).lower() for text, _ in cells]
                if (re.fullmatch(r"materi\s*/\s*topik", labels[0])
                        and re.fullmatch(r"(?:bentuk|metode)\s+pembelajaran", labels[1])):
                    summary_table = table_key
                    summary_columns = {cells[0][1]: "Bahan Kajian", cells[1][1]: "Metode Pembelajaran"}
                    continue
            if summary_table == table_key:
                for value, col in cells:
                    if col in summary_columns:
                        records.append(record(name, summary_columns[col], "", clean(value),
                                              atom_prov(unit, col), "section_cell", 0.8))
                continue
            if cells:
                component, inline = text_section_heading(cells[0][0])
                if component and len(cells) == 1 and not inline:
                    section, section_table, left, pending = component, table_key, 15, None
                    continue
                if component in ("Bahan Kajian", "Metode Pembelajaran", "Penilaian", "Pustaka"):
                    section, section_table = None, None
                    values = ([(inline, cells[0][1])] if inline else []) + cells[1:]
                    for value, col in values:
                        for item in split_items(value):
                            if len(squash(item)) >= 8:
                                records.append(record(name, component, "", item,
                                                      atom_prov(unit, col), "section_cell", 0.8))
                    continue
        if unit["kind"] == "paragraph":
            if PAGE_MARK_RE.match(unit["text"]) or DOC_HEADER_RE.match(unit["text"]):
                section, pending, left = None, None, 0
                continue
            found, inline = text_section_heading(unit["text"])
            if found:
                section, pending, left = found, None, 15
                if inline:
                    for item in split_items(inline):
                        if len(squash(item)) >= 8:
                            records.append(record(name, section, "", item, atom_prov(unit),
                                                  "section_cell", 0.8))
                continue
            left -= 1
            if left <= 0:
                section = None

        filled = unit["cells"] if unit["kind"] == "row" else None
        cell_count = sum(1 for v in filled.values() if clean(v)) if filled else 1
        single = unit["kind"] == "paragraph" or cell_count <= 2

        for text, col in iter_atoms(unit):
            text = clean(text)
            if not text or text == "#N/A" or len(text) < 3:
                continue
            prov = atom_prov(unit, col)

            # 1. Peta pikiran: '[CPPS 5 CPMK 10]: <Sub-CPMK> (mg ke-4)'.
            mindmap = MINDMAP_WEEK_RE.search(text)
            starts_student = re.match(
                r"^(\[|mahasiswa|maha\s*s\w+|setelah|peserta|mampu)", text, re.I)
            if mindmap and starts_student:
                body = re.sub(r"^\[[^\]]*\][\s:.-]*", "", text)
                week = ", ".join(mindmap.group(1).split())
                records.append(record(name, "Sub-CPMK", next_code("Sub-CPMK"),
                                      body, prov, "mindmap", 0.7, week))
                continue

            # 2. Sel dengan penanda 'CPMK (Kode M)' / 'SUB-CPMK (Kode L)'.
            sections = code_sections(text)
            if sections:
                for component, body in sections:
                    for code, item in letter_codes(body):
                        records.append(record(name, component, code, item, prov,
                                              "inline_code", 0.9))
                pending = None
                continue

            # 3. Sel berisi beberapa kode CPMK/Sub-CPMK sekaligus.
            marks = list(MULTI_CODE_RE.finditer(text))
            if len(marks) > 1:
                for i, match in enumerate(marks):
                    end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
                    parsed = parse_inline(text[match.start():end])
                    if parsed and len(parsed[2]) >= 12:
                        records.append(record(name, parsed[0], parsed[1], parsed[2],
                                              prov, "inline_code", 0.9))
                pending = None
                continue

            # 4. Sel berisi beberapa kode CPL huruf (mis. P.1 ... P.2 ...).
            cpl_items = parse_cpl_list(text)
            if len(cpl_items) > 1:
                for code, item in cpl_items:
                    records.append(record(name, "CPL", code, item, prov,
                                          "inline_code", 0.8))
                pending = None
                continue

            # 5. Satu kode eksplisit di dalam teks.
            parsed = parse_inline(text)
            if parsed:
                component, code, rest = parsed
                if rest.startswith("(") or rest in ("", ":"):
                    pending = (component, code, prov)
                elif len(rest) >= 8 and re.search(r"[A-Za-z]{3}", rest):
                    records.append(record(name, component, code, rest, prov,
                                          "inline_code", 0.95))
                    pending = None
                else:
                    pending = (component, code, prov)
                continue

            # 6. Teks yang menempel pada kode di sel/paragraf sebelumnya.
            if pending:
                component, code, code_prov = pending
                if len(text) >= 12 and len(squash(text)) >= 8:
                    records.append(record(name, component, code, text,
                                          prov, "code_pair", 0.9))
                    records[-1]["sources"].insert(0, code_prov)
                    pending = None
                    continue
                pending = None

            # 7. Sub-CPMK bernomor minggu tanpa kode (mis. UMA).
            week_match = WEEK_TEXT_RE.search(text)
            if (week_match and starts_student
                    and section in (None, "CPMK", "Sub-CPMK")):
                code = next_code("Sub-CPMK")
                week = ", ".join(week_match.group(1).split())
                records.append(record(name, "Sub-CPMK", code, text, prov,
                                      "week_paragraph", 0.7, week))
                continue

            # 8. Daftar bernomor di bawah judul bagian (paragraf / sel tunggal).
            if section in LIST_COMPONENTS and single:
                items = split_numbered(text)
                if items:
                    for num, item in items:
                        component = section
                        if component in ("CPMK", "Sub-CPMK", "CPL"):
                            code = f"{component} {num}"
                            item = re.sub(r"^\d{1,2}[.)]\s*", "", item)
                        else:
                            code = ""
                        if len(item) >= 12 and len(squash(item)) >= 8:
                            records.append(record(name, component, code, item,
                                                  prov, "numbered", 0.85))
                    continue
                if section in ("Bahan Kajian", "Metode Pembelajaran"):
                    for item in split_items(text):
                        if len(squash(item)) >= 8:
                            records.append(record(name, section, "", item, prov, "fallback", 0.7))
                    continue
                statement = re.sub(r"^[a-z][.)]\s+", "", text, flags=re.I)
                if (section in ("CPMK", "Sub-CPMK", "CPL")
                        and re.match(r"^(mahasiswa|mampu|kemampuan|setelah|peserta)\b", statement, re.I)
                        and len(squash(statement)) >= 8):
                    text = statement
                    component = section
                    code = next_code(component) if component in (
                        "CPMK", "Sub-CPMK", "CPL") else ""
                    records.append(record(name, component, code, text, prov,
                                          "fallback", 0.55))
                    continue

        if unit["kind"] == "row":
            pending = None

    return records


# ---------------------------------------------------------------------------
# Tabel mingguan -> Sub-CPMK + meetings
# ---------------------------------------------------------------------------

ROLE_PATTERNS = {
    "week": r"minggu|pertemuan|perte\s*muan",
    "sub_cpmk": r"sub[\s\-–]*cpmk|kemampuan\s+akhir",
    "bahan": r"bahan\s+kajian|materi",
    "metode": r"metode|bentuk",
    "penilaian": r"penilaian|indikator|kriteria",
    "bobot": r"bobot",
}
ROLE_KEYS = {
    "week": ("minggu", "pertemuan", "mgke"),
    "sub_cpmk": ("subcpmk", "subcp", "kemampuanakhir", "kemampuankhir"),
    "bahan": ("bahan", "materi", "topik"),
    "metode": ("metode", "bentuk"),
    "penilaian": ("penilaian", "indikator", "kriteria", "assesment", "assessment"),
    "bobot": ("bobot",),
}
ROLE_RE = {role: re.compile(p, re.I) for role, p in ROLE_PATTERNS.items()}
WEEK_CELL_RE = re.compile(r"^\s*(?:(?:minggu|mg|pertemuan)\s*(?:ke)?[-:\s]*)?(\d{1,2}(?:\s*(?:,|dan|&|-|s\.d\.)\s*\d{1,2})*)(?:\s+minggu\s*ke[-\s]*\d{1,2})?\s*$", re.I)
SUB_WEEKLY_CODE_RE = re.compile(r"(?<![A-Za-z0-9])SUB[\s\-–]*CP[\s\-–]*MK\s*[-–.]?\s*\d+(?:\.\d+)*(?![A-Za-z0-9])", re.I)


def role_of(text: str) -> str | None:
    key = squash(text)
    for role in ("bobot", "week", "sub_cpmk", "bahan", "penilaian", "metode"):
        keys = ROLE_KEYS[role]
        if any(squash(k) in key for k in keys):
            return role
    return None


def detect_header(rows: list[dict[int, str]]) -> tuple[dict[str, int], int] | None:
    for index, cells in enumerate(rows):
        roles: dict[str, int] = {}
        for col, text in cells.items():
            if len(clean(text)) > 250:
                continue
            role = role_of(text)
            if role:
                roles.setdefault(role, col)
        if "week" in roles and "sub_cpmk" in roles:
            return roles, index + 1
    return None


def extract_weekly(name: str, units: list[dict]) -> tuple[list[dict], list[dict]]:
    tables: dict[tuple, list[dict]] = {}
    for unit in units:
        if unit["kind"] != "row":
            continue
        key = (unit["page"], unit["table_index"])
        tables.setdefault(key, []).append(unit)

    components, meetings = [], []
    previous = None
    counter = 0
    current = current_meeting = None
    last_week = ""
    for key in sorted(tables, key=lambda k: (k[0] or 0, k[1] or 0)):
        rows = sorted(tables[key], key=lambda u: u["row_index"] or 0)
        ncols = max((max(r["cells"]) + 1 for r in rows if r["cells"]), default=0)
        header = detect_header([r["cells"] for r in rows])
        if header:
            roles, skip = header
            current = current_meeting = None
            last_week = ""
        else:
            roles, skip = None, 0
            if previous and key[0] is not None and previous[0][0] is not None:
                prev_key, prev_roles, prev_cols = previous
                # ponytail: kesinambungan memakai halaman dan kolom sama; gunakan geometri untuk layout bergeser.
                if key[0] == prev_key[0] + 1 and ncols == prev_cols and any(
                    WEEK_CELL_RE.fullmatch(clean(row["cells"].get(prev_roles["week"], "")))
                    and re.match(r"^(?:mahasiswa|mampu|sub[\s\-–]*cp|cpl\s*\d+)",
                                 clean(row["cells"].get(prev_roles["sub_cpmk"], "")), re.I)
                    for row in rows
                ):
                    roles = prev_roles
        if not roles:
            previous = None
            current = current_meeting = None
            continue
        previous = (key, roles, ncols)
        for unit in rows[skip:]:
            cells = unit["cells"]
            week_raw = clean(cells.get(roles.get("week"), ""))
            match = WEEK_CELL_RE.match(week_raw)
            if match:
                last_week = match.group(1)

            def get(role):
                col = roles.get(role)
                return clean(cells.get(col, "")) if col is not None else ""

            sub = get("sub_cpmk")
            has_week = bool(match)
            if not has_week and current_meeting is None:
                continue
            # Kolom mingguan menyimpan sumber sel masing-masing, termasuk baris lanjutan.
            for role, component in (("bahan", "Bahan Kajian"),
                                    ("metode", "Metode Pembelajaran")):
                value = get(role)
                if value:
                    components.append(record(name, component, "", value,
                                             atom_prov(unit, roles[role]),
                                             "weekly_table", 0.75, last_week))
                    if not has_week and current_meeting is not None:
                        field = "bahan_kajian" if role == "bahan" else "metode"
                        meetings[current_meeting][field] = clean(
                            meetings[current_meeting][field] + " " + value)
            if not sub and not has_week:
                continue

            # Baris lanjutan (tanpa nomor minggu) menempel ke catatan sebelumnya.
            if sub and not has_week and current is not None:
                components[current]["text"] = clean(
                    components[current]["text"] + " " + sub)
                components[current]["sources"].append(atom_prov(unit, roles["sub_cpmk"]))
                if current_meeting is not None:
                    field = "sub_cpmk"
                    meetings[current_meeting][field] = clean(
                        meetings[current_meeting][field] + " " + sub)
                continue

            prov = atom_prov(unit, roles.get("sub_cpmk"))
            if sub and not re.fullmatch(r"(?:UTS|UAS|UJIAN\s+(?:TENGAH|AKHIR)\s+SEMESTER)", sub, re.I):
                match_code = SUB_WEEKLY_CODE_RE.search(sub)
                code = clean(match_code.group()) if match_code else ""
                text = sub
                if match_code:
                    text = clean(sub[:match_code.start()] + " " + sub[match_code.end():]).strip(" :.-–()")
                    text = re.sub(r"^CPL\s*[-.]?\s*\d+\s*:\s*", "", text, flags=re.I)
                if text:
                    counter += 1
                    components.append(record(name, "Sub-CPMK", code or f"Sub-CPMK {counter}",
                                             text, prov, "weekly_table", 0.75, last_week))
                    current = len(components) - 1
                else:
                    current = None
            else:
                current = None

            meetings.append({
                "file": name, "week": last_week, "sub_cpmk": sub,
                "bahan_kajian": get("bahan"), "metode": get("metode"),
                "penilaian": get("penilaian"), "bobot": get("bobot"),
                "page": unit["page"], "table_index": unit["table_index"],
                "row_index": unit["row_index"],
            })
            current_meeting = len(meetings) - 1
    return components, meetings


# ---------------------------------------------------------------------------
# Identitas
# ---------------------------------------------------------------------------

IDENTITY_ROWS = {
    "nama_mk": r"^(nama\s+)?mata\s?kuliah(\s*\(mk\))?$",
    "kode_mk": r"^kode(\s+mata\s?kuliah|\s+mk)?$",
    "sks": r"^bobot\s*\(sks\)$|^sks$|^bobot$",
    "semester": r"^semester$",
    "tgl_penyusunan": r"^tgl\.?\s*penyusunan$",
    "prodi": r"^program\s+studi",
    "fakultas": r"^fakultas",
    "universitas": r"^universitas",
}
IDENTITY_PARAGRAPH = {
    "nama_mk": r"^nama\s+(mata\s?kuliah|mk)\s*[:\-]\s*(.+)$",
    "kode_mk": r"^kode\s*(mk|mata\s?kuliah)?\s*[:\-]\s*(.+)$",
    "sks": r"^(bobot\s*)?sks\s*[:\-]\s*(.+)$",
    "semester": r"^semester\s*[:\-]\s*(.+)$",
    "prodi": r"^(program\s+studi|prodi)\s*[:\-]\s*(.+)$",
    "dosen": r"^dosen\s+(pengampu|pengembang|penanggungjawab)\s*[:\-]\s*(.+)$",
}


def extract_identity(name: str, units: list[dict]) -> list[dict]:
    records: list[dict] = []
    seen: set[str] = set()

    def add(field, value, prov):
        value = clean(value)
        if not value or field in seen or len(value) > 250:
            return
        if field == "semester" and not re.search(r"\d|\b(?:ganjil|genap)\b", value, re.I):
            return
        seen.add(field)
        records.append(record(name, "Identitas", field, value, prov, "identity", 0.8))

    for unit in units:
        if unit["kind"] == "paragraph":
            parts = [clean(part) for part in unit["text"].split("|")]
            if (len(parts) == 5 and re.fullmatch(r"[A-Za-z]+-\d+", parts[2])
                    and re.fullmatch(r"\d+\s*SKS", parts[3], re.I)
                    and re.fullmatch(r"Semester\s+\d+", parts[4], re.I)):
                for field, value in zip(("prodi", "nama_mk", "kode_mk", "sks", "semester"), parts):
                    add(field, value, atom_prov(unit))
            for field, pattern in IDENTITY_PARAGRAPH.items():
                match = re.match(pattern, unit["text"], re.I)
                if match:
                    add(field, match.group(match.lastindex), atom_prov(unit))
            for field, pattern in (("universitas", r"\b(?:UNIVERSITAS|INSTITUT|POLITEKNIK)\s+.+?(?=\s+(?:FAKULTAS|PROGRAM STUDI|RENCANA PEMBELAJARAN)\b|$)"),
                                   ("prodi", r"\bPROGRAM\s+STUDI\s+.+?(?=\s+(?:FAKULTAS|UNIVERSITAS|RENCANA PEMBELAJARAN)\b|$)")):
                match = re.search(pattern, unit["text"], re.I)
                if match:
                    add(field, match.group(), atom_prov(unit))
            match = re.match(r"^MATA\s+KULIAH\s+(.+)$", unit["text"], re.I)
            if match and "KODE" not in match.group(1).upper():
                add("nama_mk", match.group(1), atom_prov(unit))
            continue

        cells = unit["cells"]
        for col, text in cells.items():
            for field, pattern in (("universitas", r"\b(?:UNIVERSITAS|INSTITUT|POLITEKNIK)\s+.+?(?=\s+(?:FAKULTAS|PROGRAM STUDI|RENCANA PEMBELAJARAN)\b|$)"),
                                   ("prodi", r"\bPROGRAM\s+STUDI\s+.+?(?=\s+(?:FAKULTAS|UNIVERSITAS|RENCANA PEMBELAJARAN)\b|$)")):
                match = re.search(pattern, text, re.I)
                if match:
                    add(field, match.group(), atom_prov(unit, col))
            low = clean(text).lower()
            for field, pattern in IDENTITY_ROWS.items():
                if not re.fullmatch(pattern, low):
                    continue
                following = [cells[c] for c in sorted(cells) if c > col and clean(cells[c])]
                next_rows = [u for u in units if u["kind"] == "row"
                             and u["page"] == unit["page"]
                             and u["table_index"] == unit["table_index"]
                             and u["row_index"] == unit["row_index"] + 1]
                header_count = sum(any(re.fullmatch(p, clean(v).lower())
                                           for p in IDENTITY_ROWS.values())
                                   for v in cells.values())
                if (header_count > 1 and next_rows
                        and clean(next_rows[0]["cells"].get(col, ""))):
                    value_row = next_rows[0]
                    add(field, value_row["cells"][col], atom_prov(value_row, col))
                elif following and not any(re.fullmatch(p, clean(following[0]).lower())
                                           for p in IDENTITY_ROWS.values()):
                    value_col = next(c for c in sorted(cells) if c > col and clean(cells[c]))
                    add(field, cells[value_col], atom_prov(unit, value_col))
    return records


# ---------------------------------------------------------------------------
# Dedupe
# ---------------------------------------------------------------------------

def dedupe(records: list[dict]) -> list[dict]:
    ordered = sorted(records, key=lambda r: (
        RULE_RANK.get(r["rule"], 9), -len(r["text"])))
    keys: dict[tuple, int] = {}
    kept: dict[int, dict] = {}
    for rec in ordered:
        if not rec["text"]:
            continue
        text_key = (rec["file"], rec["component"],
                    rec["code"] if rec["component"] == "Identitas" else "",
                    squash(rec["text"]))
        hit = keys.get(text_key)
        if hit is not None:
            for source in rec.get("sources", []):
                if source not in kept[hit]["sources"]:
                    kept[hit]["sources"].append(source)
            continue
        ident = id(rec)
        kept[ident] = rec
        keys[text_key] = ident
    return sorted(kept.values(), key=lambda r: (
        r["file"], r["component"], r["page"] or 0, r["row_index"] or 0))


# ---------------------------------------------------------------------------
# Batch
# ---------------------------------------------------------------------------

def extract_components(blocks: list[dict]) -> tuple[list[dict], list[dict]]:
    by_file: dict[str, list[dict]] = {}
    for block in blocks:
        by_file.setdefault(block["file"], []).append(block)

    records, meetings = [], []
    for name, items in by_file.items():
        units = build_units(items)
        records.extend(extract_text_components(name, units))
        weekly_records, weekly_meetings = extract_weekly(name, units)
        records.extend(weekly_records)
        records.extend(extract_identity(name, units))
        meetings.extend(weekly_meetings)
    priority = {"Identitas", "CPMK", "Sub-CPMK", "Bahan Kajian", "Metode Pembelajaran"}
    return dedupe([rec for rec in records if rec["component"] in priority]), meetings


# ---------------------------------------------------------------------------
# Simpan + laporan
# ---------------------------------------------------------------------------

def write_csv(path: Path, rows: list[dict], fields: list[str]):
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: json.dumps(row[field], ensure_ascii=False)
                             if isinstance(row.get(field), (list, dict))
                             else row.get(field, "") for field in fields})


def report(records: list[dict], meetings: list[dict]) -> dict:
    files: dict[str, dict] = {}
    for rec in records:
        entry = files.setdefault(rec["file"], {})
        entry[rec["component"]] = entry.get(rec["component"], 0) + 1
    for meet in meetings:
        entry = files.setdefault(meet["file"], {})
        entry["Pertemuan"] = entry.get("Pertemuan", 0) + 1
    return {
        "files": len(files),
        "components": len(records),
        "per_file": {name: dict(sorted(counts.items()))
                     for name, counts in sorted(files.items())},
    }


# ---------------------------------------------------------------------------
# Evaluasi terhadap dataset acuan
# ---------------------------------------------------------------------------

DOC_MAP = {
    "pbo_unhas.pdf": ("PBO", "univ_a"),
    "pbo_uma.pdf": ("PBO", "univ_b"),
    "bd_telkom.pdf": ("BASIS_DATA", "univ_a"),
    "bd_unima.pdf": ("BASIS_DATA", "univ_b"),
    "jk_unhas.pdf": ("JARKOM", "univ_a"),
    "jk_telkom.pdf": ("JARKOM", "univ_b"),
    "sd_unhas.pdf": ("STRUKTUR_DATA", "univ_a"),
    "sd_gunadarma.pdf": ("STRUKTUR_DATA", "univ_b"),
    "ai_gunadarma.pdf": ("KECERDASAN_BUATAN", "univ_a"),
    "ai_unesa.pdf": ("KECERDASAN_BUATAN", "univ_b"),
}
def tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


def similarity(expected: str, got: str) -> float:
    a, b = squash(expected), squash(got)
    if not a or not b:
        return 0.0
    if (a in b or b in a) and min(len(a), len(b)) / max(len(a), len(b)) >= 0.8:
        return min(len(a), len(b)) / max(len(a), len(b))
    ta, tb = tokens(expected), tokens(got)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def evaluate(records: list[dict], dataset_path: Path, threshold=0.6) -> dict:
    dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
    per_file = {}
    for name, (course, side) in DOC_MAP.items():
        entry = dataset["mata_kuliah"].get(course, {}).get(side)
        if not entry:
            continue
        extracted = {comp: [r for r in records
                            if r["file"] == name and r["component"] == comp]
                     for comp in ("CPMK", "Sub-CPMK")}
        result = {}
        for comp, key in (("CPMK", "cpmk"), ("Sub-CPMK", "sub_cpmk")):
            expected = entry.get(key, {})
            got = extracted[comp]
            used, matches = set(), []
            for label, text in expected.items():
                best, best_score = None, 0.0
                for index, rec in enumerate(got):
                    if index in used:
                        continue
                    score = similarity(text, rec["text"])
                    if score > best_score:
                        best, best_score = index, score
                if best is not None and best_score >= threshold:
                    used.add(best)
                    matches.append({
                        "expected": label,
                        "text": text,
                        "matched_code": got[best]["code"],
                        "score": round(best_score, 2),
                        "rule": got[best]["rule"],
                    })
                else:
                    matches.append({"expected": label, "text": text,
                                    "matched_code": None,
                                    "score": round(best_score, 2), "rule": None})
            hit = sum(1 for m in matches if m["matched_code"] is not None)
            result[comp] = {
                "expected": len(expected),
                "extracted": len(got),
                "matched": hit,
                "recall": round(hit / len(expected), 3) if expected else None,
                "precision": round(hit / len(got), 3) if got else None,
                "details": matches,
            }
        per_file[name] = result

    total_expected = sum(v[c]["expected"] for v in per_file.values()
                         for c in ("CPMK", "Sub-CPMK"))
    total_matched = sum(v[c]["matched"] for v in per_file.values()
                        for c in ("CPMK", "Sub-CPMK"))
    return {
        "catatan": "Kecocokan teks heuristik, bukan validasi manual; hasil bergantung ambang dan urutan pencocokan.",
        "documents": len(per_file),
        "expected_items": total_expected,
        "matched_items": total_matched,
        "recall": round(total_matched / total_expected, 3) if total_expected else None,
        "per_file": per_file,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Pemetaan komponen RPS")
    parser.add_argument("blocks", type=Path, help="path blocks.csv")
    parser.add_argument("-o", "--output", type=Path, default=None)
    parser.add_argument("--dataset", type=Path, default=None)
    args = parser.parse_args(argv)

    output_dir = (args.output or args.blocks.parent).resolve()
    records, meetings = extract_components(load_blocks(args.blocks.resolve()))
    summary = report(records, meetings)

    dataset = args.dataset
    if dataset is None:
        project_root = Path(__file__).resolve().parents[2]
        candidates = [
            args.blocks.resolve().parent / "rps_web_dataset.json",
            project_root / "data" / "processed" / "rps_web_dataset.json",
            project_root / "rps_web_dataset.json",
        ]
        dataset = next((p for p in candidates if p.exists()), None)
    evaluation = evaluate(records, dataset) if dataset and dataset.exists() else None

    output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(output_dir / "components.csv", records, COMPONENT_FIELDS)
    write_csv(output_dir / "meetings.csv", meetings, MEETING_FIELDS)
    (output_dir / "components.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=1), encoding="utf-8")
    (output_dir / "mapping_report.json").write_text(
        json.dumps({"summary": summary, "evaluation": evaluation},
                   ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"{'file':22s} {'Id':>3s} {'CPMK':>5s} {'Sub':>4s} {'Bahan':>6s} "
          f"{'Metode':>6s} {'Meet':>5s}")
    for name, counts in summary["per_file"].items():
        print(f"{name:22s} {counts.get('Identitas', 0):3d} {counts.get('CPMK', 0):5d} "
              f"{counts.get('Sub-CPMK', 0):4d} {counts.get('Bahan Kajian', 0):6d} "
              f"{counts.get('Metode Pembelajaran', 0):6d} {counts.get('Pertemuan', 0):5d}")
    if evaluation:
        print(f"Evaluasi CPMK/Sub-CPMK: {evaluation['matched_items']}/"
              f"{evaluation['expected_items']} (recall {evaluation['recall']})")
    print("Output:", output_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
