# Workspace Inventory

**Tanggal:** 2026-11-25
**Metode:** Rekursif `Get-ChildItem` (mengecualikan `.venv`)

---

## Struktur Root

```
C:\Users\Asani\Documents\Skripsi\
├── research/              ← Domain penelitian
├── writing/               ← Domain penulisan
├── shared/                ← Pengetahuan bersama (BARU dibuat)
├── .opencode/             ← Konfigurasi agent (BARU dibuat)
└── AGENTS.md              ← Instruksi workspace root (BARU dibuat)
```

---

## research/ — File yang Relevan

| File/Folder | Ukuran | Tanggal | Klasifikasi |
|-------------|--------|---------|-------------|
| `README.md` | 3.75 KB | 2026-11-24 | Dokumentasi |
| `requirements.txt` | 164 B | 2026-11-24 | Konfigurasi |
| `.gitignore` | 70 B | 2026-11-24 | Konfigurasi |
| `AGENTS.md` | — | 2026-11-25 | BARU dibuat |
| **data/raw/rps_utama/** | | | |
| `2025 RPS - OBE MK Sistem Database I.pdf` | 550 KB | 2026-11-20 | Dataset utama |
| `RPS-OBE Log_Informatika_Rev2023.pdf` | 518 KB | 2026-11-20 | Dataset utama |
| `RPS-OBE-Sistem Database II.pdf` | 265 KB | 2026-11-20 | Dataset utama |
| **data/raw/rps_web/pdf/** (13 file) | ~4.5 MB | 2026-11-16 | Dataset web |
| **data/raw/rps_web/txt2/** (13 file) | ~215 KB | 2026-11-16 | Referensi verifikasi |
| **data/extracted/** | | | |
| `blocks.csv` | 455 KB | 2026-11-17 | Output ekstraksi |
| `components.csv` | 162 KB | 2026-11-18 | Output komponen |
| `components.json` | 336 KB | 2026-11-18 | Output komponen |
| `mapping_report.json` | 38 KB | 2026-11-18 | Laporan pemetaan |
| `meetings.csv` | 34 KB | 2026-11-18 | Output pertemuan |
| `tables.json` | 229 KB | 2026-11-17 | Output tabel |
| `reports.csv` | 658 B | 2026-11-17 | Laporan ekstraksi |
| `verification.json` | 2.4 KB | 2026-11-17 | Verifikasi kelengkapan |
| **data/processed/** | | | |
| `rps_database.json` | 21 KB | 2026-11-21 | Dataset terstruktur |
| `rps_web_dataset.json` | 18 KB | 2026-11-16 | Dataset web |
| `rps_entitas.csv` | 77 KB | 2026-11-24 | Dataset entitas |
| `bahan_metode_terverifikasi.csv` | 3.8 KB | 2026-11-17 | Terverifikasi manual |
| `ground_truth_komponen_contoh.json` | 4 KB | 2026-11-16 | Ground truth (terbatas) |
| **notebooks/** | | | |
| `01_ekstraksi_dokumen_rps.ipynb` | 74 KB | 2026-11-24 | Eksperimen |
| `02_komparasi_rps_database.ipynb` | 34 KB | 2026-11-24 | Eksperimen |
| `03_audit_kurikulum_entitas.ipynb` | 21 KB | 2026-11-24 | Eksperimen |
| `04_komparasi_5mk_embedding.ipynb` | 32 KB | 2026-11-24 | Eksperimen |
| `archive/02b_komparasi_rps_database_kaggle.ipynb` | 402 KB | 2026-11-21 | Arsip |
| **src/extraction/** | | | |
| `rps_extract.py` | 15.7 KB | 2026-11-24 | Kode ekstraksi |
| `rps_components.py` | 43.5 KB | 2026-11-24 | Kode komponen |
| **src/analysis/** | | | |
| `audit_simulasi.py` | 1.7 KB | 2026-11-24 | Analisis simulasi |
| **src/kaggle/** | | | |
| `buat_csv_rps.js` | 3.8 KB | 2026-11-24 | Pembuat dataset |
| `fetch_kaggle_outputs.py` | 1.8 KB | 2026-11-24 | Fetch Kaggle |
| `push_and_wait_kaggle.py` | 2.5 KB | 2026-11-24 | Push ke Kaggle |
| **tests/** | | | |
| `test_rps_components.py` | 2.4 KB | 2026-11-24 | Test |
| `test_text_components.py` | 2.6 KB | 2026-11-24 | Test |
| `test_weekly_mapping.py` | 2.4 KB | 2026-11-24 | Test |
| **outputs/kaggle/5mk/** (5 file) | ~40 KB | 2026-11-16 | Hasil eksperimen |
| **outputs/kaggle/audit-bootstrap/** (6 file) | ~320 KB | 2026-11-17 | Hasil audit |
| **docs/** | | | |
| `catatan_verifikasi_sementara.md` | 9.1 KB | 2026-11-24 | Verifikasi manual |
| `ekstraksi_sementara_basis_data.md` | 7.5 KB | 2026-11-24 | Ekstraksi manual |
| `ekstraksi_sementara_basis_data_pages.json` | 49 KB | 2026-11-24 | Data halaman |
| `audit_sections.txt` | 2.2 KB | 2026-11-17 | Catatan audit |
| **archive/kaggle_push/** | | | |
| `Uji_Model_Skripsi.ipynb` | 32.7 KB | 2026-11-16 | Notebook Kaggle |
| `kernel-metadata.json` | 253 B | 2026-11-16 | Metadata Kaggle |
| **archive/scripts/** | | | |
| `audit_results_legacy.py` | 2.7 KB | 2026-11-24 | Script lama |

---

## writing/ — File yang Relevan

| File/Folder | Ukuran | Tanggal | Klasifikasi |
|-------------|--------|---------|-------------|
| `140810230071_SKRIPSI.docx` | 977 KB | 2026-11-25 | **Manuskrip utama** |
| `140810230071_Proposal Skripsi.docx` | 6.7 MB | 2026-11-24 | Proposal skripsi |
| `~$0810230071_SKRIPSI.docx` | 162 B | 2026-11-25 | Lock file Word (jangan sentuh) |
| `~$0810230071_Proposal Skripsi.docx` | 162 B | 2026-11-25 | Lock file Word (jangan sentuh) |
| `literature/` | — | 2026-11-25 | BARU dibuat (kosong) |
| `references/` | — | 2026-11-25 | BARU dibuat (kosong) |
| `figures/` | — | 2026-11-25 | BARU dibuat (kosong) |
| `feedback/` | — | 2026-11-25 | BARU dibuat (kosong) |
| `backups/` | — | 2026-11-25 | BARU dibuat (kosong) |
| `AGENTS.md` | — | 2026-11-25 | BARU dibuat |

---

## shared/ — File yang Dibuat (Semua Baru)

| File | Konten |
|------|--------|
| `research_context.md` | Judul, latar belakang, dataset, status penelitian |
| `research_questions.md` | RQ1–RQ3 dan status jawaban |
| `research_methodology.md` | Tahapan metodologi dan status |
| `system_architecture.md` | Arsitektur pipeline dan kode |
| `terminology.md` | Glosarium istilah penelitian |
| `research_progress.md` | Status per fase penelitian |
| `decision_log.md` | Keputusan penelitian terverifikasi dan terbuka |
| `validated_results/` | Folder untuk hasil tervalidasi (kosong) |
| `audits/manuscript_audit.md` | Audit manuskrip (24 isu) |
| `audits/citation_audit.md` | Audit sitasi dan referensi |
| `audits/tool_capability_report.md` | Laporan kapabilitas alat |
| `audits/workspace_inventory.md` | Dokumen ini |

---

## File yang TIDAK Ditemukan (Gap)

| Item | Relevansi | Tindakan |
|------|-----------|---------|
| Template resmi Unpad (.docx/.pdf) | Tinggi — diperlukan untuk audit format | Minta dari program studi |
| Pedoman penulisan skripsi Unpad | Tinggi — acuan format | Minta dari program studi |
| File referensi (.bib, .ris) | Tinggi | Ekspor dari Zotero jika ada |
| PDF literatur yang dikutip | Sedang | Simpan ke `writing/literature/` |
| Catatan feedback pembimbing | Sedang | Simpan ke `writing/feedback/` |
| Dokumen simulasi RPS (A/B/C) | Sedang — untuk `audit_simulasi.py` | Buat atau konfirmasi apakah diperlukan |
| Kode Cognitive Level Analysis | Tinggi — belum ada | Implementasi diperlukan |
| Kode prototype web | Tinggi — belum ada | Implementasi diperlukan |
| Hasil benchmark SemRel2024/IndoLEM | Tinggi — belum ada | Eksperimen diperlukan |
| `.env` / kredensial Kaggle | Sedang | Pastikan tersimpan aman, jangan di repo |
