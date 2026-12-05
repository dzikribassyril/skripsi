"""Jalankan: python tests/test_text_components.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "extraction"))

from rps_components import extract_components


def paragraph(index, text):
    return {"file": "uji.docx", "format": "docx", "page": None, "type": "paragraph",
            "block_index": index, "table_index": None, "row_index": None,
            "col_index": None, "bbox": None, "text": text}


def cell(index, row, col, text):
    return {"file": "uji.docx", "format": "docx", "page": None, "type": "table_cell",
            "block_index": index, "table_index": 1, "row_index": row,
            "col_index": col, "bbox": None, "text": text}


blocks = [paragraph(1, "Bahan Kajian"), paragraph(2, "Konsep dasar algoritma dan struktur data"),
          paragraph(3, "Metode Pembelajaran: Diskusi kelompok; Praktik laboratorium; Studi kasus"),
          paragraph(4, "CPMK"), paragraph(5, "1. Menjelaskan konsep algoritma secara tepat"),
          paragraph(6, "Sub-CPMK"), paragraph(7, "Mahasiswa mampu merancang algoritma sederhana"),
          cell(8, 0, 0, "Bahan Kajian"), cell(8, 0, 1, "Struktur data linear; Graf dan pohon; Algoritma pencarian"),
          cell(8, 1, 0, "Metode Pembelajaran"), cell(8, 1, 1, "Pembelajaran berbasis proyek"),
          cell(8, 2, 0, "CPMK"), cell(8, 3, 0, "CPMK-2"),
          cell(8, 3, 1, "Mahasiswa mampu menguji program dengan tepat"),
          cell(8, 4, 0, "Sub-CPMK"), cell(8, 5, 0, "1. Mahasiswa mampu membuat program sederhana")]
records, _ = extract_components(blocks)
for component, text in [("Bahan Kajian", "Konsep dasar algoritma dan struktur data"),
                        ("Bahan Kajian", "Graf dan pohon"),
                        ("Metode Pembelajaran", "Praktik laboratorium"),
                        ("Metode Pembelajaran", "Pembelajaran berbasis proyek"),
                        ("CPMK", "Menjelaskan konsep algoritma secara tepat"),
                        ("CPMK", "Mahasiswa mampu menguji program dengan tepat"),
                        ("Sub-CPMK", "Mahasiswa mampu merancang algoritma sederhana"),
                        ("Sub-CPMK", "Mahasiswa mampu membuat program sederhana")]:
    assert any(r["component"] == component and r["text"] == text for r in records), (component, text, records)
paired = next(r for r in records if r["code"] == "CPMK-2")
assert paired["col_index"] == 1 and len(paired["sources"]) == 2
assert not any(r["text"] in ("Bahan Kajian", "Metode Pembelajaran", "CPMK", "Sub-CPMK") for r in records)
print("Tes ekstraksi teks DOCX lulus")
