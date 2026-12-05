import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "extraction"))

from rps_components import detect_header, extract_weekly


def row(page, table, index, cells):
    return {"kind": "row", "page": page, "table_index": table, "row_index": index,
            "cells": cells, "block_index": index, "cell_boxes": {}}


units = [
    row(1, 1, 1, {1: "Pustaka", 2: "Referensi"}),
    row(1, 1, 2, {1: "Minggu", 2: "Sub-CPMK", 3: "Bobot Penilaian"}),
    row(1, 1, 3, {1: "1", 2: "CPL 1: Mahasiswa mampu memahami konsep (Sub -CPMK- 1.1.1)", 3: "5%"}),
    row(2, 2, 1, {1: "2 Minggu ke 2", 2: "Mahasiswa mampu menerapkan konsep", 3: "10%"}),
    row(3, 3, 1, {1: "1", 2: "Daftar tugas", 3: "20%"}),
]
assert detect_header([u["cells"] for u in units[:2]])[1] == 2
components, meetings = extract_weekly("uji.pdf", units)
assert len(meetings) == 2
assert components[0]["code"] == "Sub -CPMK- 1.1.1"
assert components[0]["text"] == "Mahasiswa mampu memahami konsep"
assert meetings[0]["bobot"] == "5%"
assert meetings[1]["week"] == "2"

# Struktur kolom mengikuti ai_gunadarma.pdf, halaman 5.
units = [
    row(5, 3, 1, {1: "Minggu Ke-", 2: "Sub-CPMK (Kemampuan akhir yang diharapkan)",
                  3: "Bahan Kajian (Materi Pembelajaran)", 4: "Bentuk & Metode Pembelajaran"}),
    row(5, 3, 2, {3: "(3)", 4: "(4)"}),
    row(5, 3, 3, {1: "1", 2: "Mahasiswa memahami konsep", 3: "Konsep dasar AI",
                  4: "Kuliah dan diskusi"}),
    row(5, 3, 4, {3: "Sejarah AI", 4: "Latihan kelompok"}),
    row(5, 3, 5, {1: "2", 3: "Pencarian", 4: "Praktikum"}),
]
components, meetings = extract_weekly("uji.pdf", units)
bahan = [r for r in components if r["component"] == "Bahan Kajian"]
metode = [r for r in components if r["component"] == "Metode Pembelajaran"]
assert [(r["text"], r["week"], r["col_index"], r["row_index"]) for r in bahan] == [
    ("Konsep dasar AI", "1", 3, 3), ("Sejarah AI", "1", 3, 4), ("Pencarian", "2", 3, 5)]
assert [(r["text"], r["week"], r["col_index"]) for r in metode] == [
    ("Kuliah dan diskusi", "1", 4), ("Latihan kelompok", "1", 4), ("Praktikum", "2", 4)]
assert bahan[1]["sources"][0]["row_index"] == 4
assert meetings[0]["bahan_kajian"] == "Konsep dasar AI Sejarah AI"
assert meetings[0]["metode"] == "Kuliah dan diskusi Latihan kelompok"
assert len(meetings) == 2
print("Uji mingguan lulus")
