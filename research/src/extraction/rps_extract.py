"""Ekstraksi dokumen RPS (PDF/DOCX) menjadi blok teks dan tabel terstruktur.

Dipakai oleh 01_Eksperimen_Document_Extraction_RPS.ipynb dan bisa dijalankan
langsung:

    python src/extraction/rps_extract.py "data/raw/rps_web/pdf" -o data/extracted

Hasil: blocks.csv, tables.json, reports.csv, verification.json di folder output.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

import pymupdf
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

SUPPORTED = {".pdf", ".docx"}

BLOCK_FIELDS = [
    "file", "format", "page", "block_index", "type",
    "table_index", "row_index", "col_index", "style", "bbox", "text",
]


def clean_text(value) -> str:
    """Rapatkan spasi/tab/newline jadi satu spasi; kosakata tidak diubah."""
    return re.sub(r"\s+", " ", str(value or "")).strip()


def _tokens(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def _squash(text: str) -> str:
    return re.sub(r"[^0-9a-z]+", "", text.lower())


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------

def _page_lines(page) -> list[dict]:
    """Ambil baris teks dari page dict.

    page.get_text("blocks") bisa menggabungkan potongan glyph yang salah pada
    PDF tertentu, sedangkan spans menyimpan baris apa adanya.
    """
    lines = []
    for block_no, block in enumerate(page.get_text("dict")["blocks"]):
        if block.get("type") != 0:
            continue
        for line_no, line in enumerate(block["lines"]):
            text = clean_text(" ".join(span["text"] for span in line["spans"]))
            if text:
                lines.append({
                    "block": block_no,
                    "line": line_no,
                    "bbox": tuple(float(v) for v in line["bbox"]),
                    "text": text,
                })
    return lines


def _lines_in_rect(lines, key, used):
    x0, y0, x1, y1 = key
    picked = []
    for i, line in enumerate(lines):
        if i in used:
            continue
        bx0, by0, bx1, by1 = line["bbox"]
        if x0 <= (bx0 + bx1) / 2 <= x1 and y0 <= (by0 + by1) / 2 <= y1:
            picked.append(i)
    return picked


def extract_pdf(path: Path) -> tuple[list[dict], list[dict], dict]:
    blocks: list[dict] = []
    tables: list[dict] = []
    table_no = 0
    pages_without_text = 0

    with pymupdf.open(path) as doc:
        page_count = len(doc)
        for page_no, page in enumerate(doc, start=1):
            lines = _page_lines(page)
            if sum(len(line["text"]) for line in lines) < 30:
                pages_without_text += 1

            used: set[int] = set()
            found = page.find_tables(strategy="lines_strict").tables
            if not found:
                found = page.find_tables().tables

            for tab in found:
                table_no += 1
                cells = [[cell for cell in row.cells] for row in tab.rows]
                matrix, seen = [], set()
                for row_no, row in enumerate(cells, start=1):
                    values = []
                    for col_no, rect in enumerate(row, start=1):
                        key = tuple(round(float(v), 1) for v in rect) if rect else None
                        # Sel gabungan muncul berulang di grid; isi sekali saja.
                        if key is None or key in seen:
                            values.append("")
                            continue
                        seen.add(key)
                        picked = _lines_in_rect(lines, key, used)
                        text = clean_text(" ".join(lines[i]["text"] for i in picked))
                        if text:
                            used.update(picked)
                            blocks.append({
                                "file": path.name, "format": "pdf", "page": page_no,
                                "block_index": None, "type": "table_cell",
                                "table_index": table_no, "row_index": row_no,
                                "col_index": col_no, "style": None,
                                "bbox": list(key), "text": text,
                            })
                        values.append(text)
                    matrix.append(values)

                tables.append({
                    "file": path.name, "format": "pdf", "page": page_no,
                    "table_index": table_no,
                    "bbox": [round(float(v), 2) for v in tab.bbox],
                    "rows": matrix,
                })

            # Sisa baris di luar semua sel tabel menjadi paragraf.
            groups: dict[int, list[dict]] = {}
            for i, line in enumerate(lines):
                if i not in used:
                    groups.setdefault(line["block"], []).append(line)
            for block_no in sorted(groups):
                group = groups[block_no]
                blocks.append({
                    "file": path.name, "format": "pdf", "page": page_no,
                    "block_index": block_no + 1, "type": "paragraph",
                    "table_index": None, "row_index": None, "col_index": None,
                    "style": None,
                    "bbox": [
                        round(min(l["bbox"][0] for l in group), 2),
                        round(min(l["bbox"][1] for l in group), 2),
                        round(max(l["bbox"][2] for l in group), 2),
                        round(max(l["bbox"][3] for l in group), 2),
                    ],
                    "text": clean_text(" ".join(l["text"] for l in group)),
                })

    warnings = []
    if pages_without_text:
        warnings.append(f"{pages_without_text} halaman hampir tanpa teks (cek scan/OCR)")
    if not tables:
        warnings.append("tidak ada tabel terdeteksi")
    report = {
        "file": path.name, "format": "pdf", "pages": page_count,
        "text_blocks": sum(b["type"] == "paragraph" for b in blocks),
        "table_cells": sum(b["type"] == "table_cell" for b in blocks),
        "tables": len(tables),
        "pages_without_text": pages_without_text,
        "status": "ok" if not warnings else "periksa",
        "warnings": warnings,
    }
    return blocks, tables, report


# ---------------------------------------------------------------------------
# DOCX
# ---------------------------------------------------------------------------

def _docx_elements(doc):
    """Urutan paragraf/tabel; fallback untuk python-docx lama."""
    if hasattr(doc, "iter_inner_content"):
        yield from doc.iter_inner_content()
        return
    from docx.oxml.ns import qn
    for child in doc.element.body.iterchildren():
        if child.tag == qn("w:p"):
            yield Paragraph(child, doc)
        elif child.tag == qn("w:tbl"):
            yield Table(child, doc)


def extract_docx(path: Path) -> tuple[list[dict], list[dict], dict]:
    doc = Document(path)
    blocks: list[dict] = []
    tables: list[dict] = []
    table_no = 0

    for block_no, element in enumerate(_docx_elements(doc), start=1):
        if isinstance(element, Paragraph):
            text = clean_text(element.text)
            if text:
                blocks.append({
                    "file": path.name, "format": "docx", "page": None,
                    "block_index": block_no, "type": "paragraph",
                    "table_index": None, "row_index": None, "col_index": None,
                    "style": element.style.name if element.style else None,
                    "bbox": None, "text": text,
                })
        elif isinstance(element, Table):
            table_no += 1
            matrix, seen = [], set()
            for row_no, row in enumerate(element.rows, start=1):
                values = []
                for col_no, cell in enumerate(row.cells, start=1):
                    key = cell._tc
                    if key in seen:
                        values.append("")
                        continue
                    seen.add(key)
                    text = clean_text(cell.text)
                    values.append(text)
                    if text:
                        blocks.append({
                            "file": path.name, "format": "docx", "page": None,
                            "block_index": block_no, "type": "table_cell",
                            "table_index": table_no, "row_index": row_no,
                            "col_index": col_no, "style": None,
                            "bbox": None, "text": text,
                        })
                matrix.append(values)
            tables.append({
                "file": path.name, "format": "docx", "page": None,
                "table_index": table_no, "block_index": block_no,
                "bbox": None, "rows": matrix,
            })

    warnings = [] if tables else ["tidak ada tabel terdeteksi"]
    report = {
        "file": path.name, "format": "docx", "pages": None,
        "text_blocks": sum(b["type"] == "paragraph" for b in blocks),
        "table_cells": sum(b["type"] == "table_cell" for b in blocks),
        "tables": len(tables),
        "pages_without_text": None,
        "status": "ok" if not warnings else "periksa",
        "warnings": warnings,
    }
    return blocks, tables, report


# ---------------------------------------------------------------------------
# Batch + verifikasi
# ---------------------------------------------------------------------------

def extract_file(path: Path):
    return extract_pdf(path) if path.suffix.lower() == ".pdf" else extract_docx(path)


def extract_folder(input_dir: Path):
    files = sorted(
        p for p in input_dir.iterdir()
        if p.is_file() and p.suffix.lower() in SUPPORTED and not p.name.startswith("~$")
    )
    all_blocks, all_tables, reports = [], [], []
    for path in files:
        try:
            blocks, tables, report = extract_file(path)
        except Exception as exc:  # satu file rusak tidak boleh menghentikan batch
            blocks, tables = [], []
            report = {
                "file": path.name, "format": path.suffix.lower().lstrip("."),
                "pages": None, "text_blocks": 0, "table_cells": 0, "tables": 0,
                "pages_without_text": None,
                "status": "error",
                "warnings": [f"{type(exc).__name__}: {exc}"],
            }
        all_blocks.extend(blocks)
        all_tables.extend(tables)
        reports.append(report)
    return all_blocks, all_tables, reports


def reference_text(path: Path) -> str | None:
    """Teks pembanding: txt2/<nama>.txt untuk PDF, atau teks utuh DOCX."""
    if path.suffix.lower() == ".pdf":
        # txt2/ bisa berada di samping PDF atau satu tingkat di atasnya
        # (mis. data/raw/rps_web/pdf/ + data/raw/rps_web/txt2/).
        for base in (path.parent, path.parent.parent):
            ref = base / "txt2" / f"{path.stem}.txt"
            if ref.exists():
                return ref.read_text(encoding="utf-8")
        return None
    doc = Document(path)
    parts = []
    for element in _docx_elements(doc):
        if isinstance(element, Paragraph):
            parts.append(element.text)
        elif isinstance(element, Table):
            for row in element.rows:
                parts.extend(cell.text for cell in row.cells)
    return "\n".join(parts)


def verify(blocks, reports, input_dir: Path) -> dict:
    """Cek kelengkapan teks terhadap pembanding dan duplikasi blok."""
    results = []
    for report in reports:
        name = report["file"]
        path = input_dir / name
        file_blocks = [b for b in blocks if b["file"] == name]
        ref = reference_text(path)
        missing, ref_lines = [], []
        if ref:
            got = _squash(" ".join(b["text"] for b in file_blocks))
            ref_lines = [line.strip() for line in ref.splitlines() if line.strip()]
            missing = [line for line in ref_lines if _squash(line) and _squash(line) not in got]

        keys = Counter(
            (b["page"], b["block_index"], b["type"], b["table_index"],
             b["row_index"], b["col_index"], b["text"])
            for b in file_blocks
        )
        duplicates = sum(n - 1 for n in keys.values() if n > 1)
        status = "ok"
        if report["status"] == "error":
            status = "error"
        elif report["status"] != "ok" or missing or duplicates:
            status = "periksa"
        results.append({
            "file": name,
            "reference_lines": len(ref_lines) if ref else None,
            "missing_lines": len(missing),
            "missing_lines_sample": missing[:10],
            "duplicate_blocks": duplicates,
            "status": status,
        })

    summary = {
        "files": len(results),
        "ok": sum(r["status"] == "ok" for r in results),
        "periksa": sum(r["status"] == "periksa" for r in results),
        "error": sum(r["status"] == "error" for r in results),
        "missing_lines": sum(r["missing_lines"] for r in results),
        "duplicate_blocks": sum(r["duplicate_blocks"] for r in results),
    }
    return {"summary": summary, "files": results}


def save_outputs(blocks, tables, reports, verification, output_dir: Path):
    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / "blocks.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=BLOCK_FIELDS)
        writer.writeheader()
        for block in blocks:
            row = dict(block)
            row["bbox"] = json.dumps(row["bbox"]) if row["bbox"] is not None else ""
            writer.writerow(row)

    with (output_dir / "tables.json").open("w", encoding="utf-8") as fh:
        json.dump(tables, fh, ensure_ascii=False, indent=1)

    with (output_dir / "reports.csv").open("w", newline="", encoding="utf-8") as fh:
        fields = ["file", "format", "pages", "text_blocks", "table_cells",
                  "tables", "pages_without_text", "status", "warnings"]
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for report in reports:
            row = dict(report)
            row["warnings"] = "; ".join(row["warnings"])
            writer.writerow(row)

    with (output_dir / "verification.json").open("w", encoding="utf-8") as fh:
        json.dump(verification, fh, ensure_ascii=False, indent=1)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Ekstraksi dokumen RPS PDF/DOCX")
    parser.add_argument("input", type=Path, help="folder berisi dokumen RPS")
    parser.add_argument("-o", "--output", type=Path, default=None)
    args = parser.parse_args(argv)

    input_dir = args.input.resolve()
    output_dir = (args.output or input_dir / "hasil_ekstraksi").resolve()
    blocks, tables, reports = extract_folder(input_dir)
    verification = verify(blocks, reports, input_dir)
    save_outputs(blocks, tables, reports, verification, output_dir)

    for report in reports:
        print(f"{report['file']:24s} {report['status']:8s} "
              f"paragraf={report['text_blocks']:4d} sel={report['table_cells']:4d} "
              f"tabel={report['tables']:3d}")
    print("Verifikasi:", json.dumps(verification["summary"], ensure_ascii=False))
    print("Output:", output_dir)
    failed = (
        verification["summary"]["error"]
        or verification["summary"]["missing_lines"]
        or verification["summary"]["duplicate_blocks"]
    )
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
