# System Architecture

**Status:** Peta berisi dua arsitektur yang berbeda dan belum disatukan: eksperimen legacy terverifikasi; analyzer baru masih rancangan. Manuskrip belum direkonsiliasi.
**Sumber kode:** `research/src/`; **Sumber narasi:** `writing/140810230071_SKRIPSI.docx` Bab III.

---

## Arsitektur Pipeline Saat Ini (Terverifikasi)

```
data/raw/rps_web/pdf/        data/raw/rps_utama/
        │                           │
        └──────────┬────────────────┘
                   ▼
        src/extraction/rps_extract.py
        (PyMuPDF + python-docx)
                   │
                   ▼
        data/extracted/
        ├── blocks.csv       (semua blok teks/tabel)
        ├── tables.json      (tabel terstruktur)
        ├── components.csv   (komponen teridentifikasi)
        ├── meetings.csv     (pertemuan mingguan)
        └── reports.csv
                   │
                   ▼
        src/extraction/rps_components.py
        (pemetaan blok → CPMK/Sub-CPMK/Bahan Kajian/Metode)
                   │
                   ▼
        data/processed/
        ├── rps_database.json
        ├── rps_web_dataset.json
        ├── rps_entitas.csv
        └── bahan_metode_terverifikasi.csv
                   │
                   ▼
        notebooks/04_komparasi_5mk_embedding.ipynb
        (Qwen3-Embedding-0.6B via Kaggle GPU)
                   │
                   ▼
        outputs/kaggle/5mk/
        ├── komparasi_cpmk_5_mk.csv
        ├── komparasi_sub_cpmk_5_mk.csv
        ├── rekap_gap_5_mk.csv
        └── ringkasan_statistik_5_mk.csv
```

---

## Komponen Kode Terverifikasi

### `src/extraction/rps_extract.py` (15.7 KB)
- Ekstraksi PDF menggunakan PyMuPDF `page.get_text("dict")`.
- Ekstraksi DOCX menggunakan `python-docx`.
- Output: `blocks.csv`, `tables.json`, `reports.csv`, `verification.json`.
- Dapat dijalankan via CLI: `python src/extraction/rps_extract.py <folder_pdf> -o <output>`.

### `src/extraction/rps_components.py` (43.5 KB)
- Pemetaan blok teks ke komponen RPS.
- Komponen: CPMK, Sub-CPMK, bahan kajian, metode pembelajaran, pertemuan mingguan.
- Memiliki test coverage di `tests/`.

### `src/analysis/audit_simulasi.py` (1.7 KB)
- Audit heuristik untuk dokumen simulasi.
- Memerlukan file `data/raw/simulasi/RPS_Simulasi_A/B/C.docx` yang tidak ada di workspace.

### `src/kaggle/` 
- `buat_csv_rps.js` — membuat `rps_entitas.csv` dari JSON dataset (Node.js).
- `push_and_wait_kaggle.py` — mengirim notebook ke Kaggle dan menunggu hasil.
- `fetch_kaggle_outputs.py` — mengunduh output dari Kaggle.

---

## Analyzer Baru (Rancangan v1 — Belum Diimplementasi)

Paket desain: `research/docs/system-design/v1/`. Arah implementasi yang dikonfirmasi 2026-11-28: input JSON kanonis manual; P0 + Layer 1 terlebih dahulu; rencana model `Qwen/Qwen3-8B`; tidak ada ekstraksi/identifikasi komponen, metode/asesmen, expert review/annotation, Layer 2/3 pada fase saat ini. Tidak ada implementasi atau validasi model yang diklaim. Lihat `workspace-mapping.md` dalam paket untuk urutan kerja dan batas migrasi.

## Arsitektur lama yang Diusulkan di Manuskrip (Belum Diimplementasi)

### Prototype Web (Bab III, paragraf 296–297)
- Platform: Python-based web framework (belum ditentukan).
- Fitur: upload RPS, ekstraksi otomatis, analisis komparatif, penyajian hasil per komponen.
- **Status:** ❌ Belum ada kode.

### Cognitive Level Analyzer (Bab III, paragraf 282–285)
- Pencocokan kata kerja operasional Bloom's Taxonomy (C1–C6).
- Formula: `Dcog(A, B) = |LA − LB|`
- **Status:** ❌ Belum ada kode.

---

## Dependensi Eksternal

| Dependensi | Versi | Status |
|------------|-------|--------|
| Kaggle GPU (Qwen3-Embedding) | — | ✅ Digunakan sebelumnya |
| Node.js | v26.13.0 | ✅ Tersedia |
| Git | 2.56.0 | ✅ Tersedia |
| Python (sistem) | — | ⚠️ Tidak di PATH; gunakan `.venv` |
| Jupyter | — | ❌ Tidak di PATH sistem |
