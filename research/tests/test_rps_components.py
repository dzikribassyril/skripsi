"""Pemeriksaan dasar pemetaan dan sumber. Jalankan: python tests/test_rps_components.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "extraction"))

from rps_components import extract_components, similarity, dedupe, record


def cell(row, col, text):
    return {"file": "uji.pdf", "format": "pdf", "page": 1, "type": "table_cell",
            "block_index": None, "table_index": 1, "row_index": row,
            "col_index": col, "bbox": [col, row, col + 1, row + 1], "text": text}


blocks = [cell(1, 1, "Nama Mata Kuliah"), cell(1, 2, "Kode Mata Kuliah"),
          cell(2, 1, "Struktur Data"), cell(2, 2, "IT045229"),
          cell(3, 1, "CPMK-1"), cell(3, 2, "Mahasiswa mampu menyusun algoritma dengan benar.")]
records, _ = extract_components(blocks)
identity = {r["code"]: r for r in records if r["component"] == "Identitas"}
assert identity["nama_mk"]["text"] == "Struktur Data"
assert identity["nama_mk"]["row_index"] == 2
assert identity["nama_mk"]["bbox"] == [1, 2, 2, 3]
cpmk = next(r for r in records if r["component"] == "CPMK")
assert cpmk["col_index"] == 2 and len(cpmk["sources"]) == 2
assert similarity("algoritma", "algoritma untuk menyelesaikan masalah komputasi") < 0.6
assert "block_index" in cpmk
paragraph = {"file": "naratif.docx", "format": "docx", "page": None, "type": "paragraph",
             "block_index": 1, "table_index": None, "row_index": None, "col_index": None,
             "bbox": None, "text": "Sarjana Sistem Informasi | Pemrograman Berbasis Objek | SI-203 | 3 SKS | Semester 3"}
records, _ = extract_components([paragraph])
identity = {r["code"]: r for r in records if r["component"] == "Identitas"}
assert identity["nama_mk"]["text"] == "Pemrograman Berbasis Objek"
assert identity["semester"]["text"] == "Semester 3"
assert identity["nama_mk"]["block_index"] == 1
prov = {"page": 1, "block_index": 1}
a = record("uji.pdf", "Metode Pembelajaran", "", "Diskusi", prov, "fallback", 0.8)
b = record("uji.pdf", "Metode Pembelajaran", "", "Diskusi", {"page": 2, "block_index": 2}, "fallback", 0.8)
assert len(dedupe([a, b])[0]["sources"]) == 2
assert len(dedupe([record("uji.pdf", "CPMK", "CPMK-1", text, prov, "inline_code", 0.9)
                   for text in ("Kompetensi pertama", "Kompetensi kedua")])) == 2
print("Pemeriksaan pemetaan lulus")
