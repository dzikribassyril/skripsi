# Research — RPS Experiments and Analyzer

Workspace ini menampung dua hal yang sengaja dipisahkan:

1. **Eksperimen terdahulu**: ekstraksi PDF, identifikasi komponen, dan komparasi embedding (`notebooks/`, `src/extraction/`, `src/kaggle/`, data serta output terkait). Hasil embedding bersifat eksploratif.
2. **Rancangan analyzer baru**: spesifikasi `docs/system-design/v1/`, berpotensi menjadi metodologi utama setelah penyesuaian. Implementasi dimulai dari fondasi dan Layer 1; belum ada hasil Layer 1.

Rancangan baru memakai input JSON terstruktur yang disiapkan manual, model rencana `Qwen/Qwen3-8B`, dan tidak mencakup ekstraksi dokumen, metode pembelajaran, atau penilaian. Peninjauan pakar ditunda; jangan menyebut rancangan/tes stub sebagai validasi ilmiah. Manuskrip belum diselaraskan.

## Struktur

```text
research/
├── notebooks/                 # notebook eksperimen (dijalankan dari mana saja)
│   ├── 01_ekstraksi_dokumen_rps.ipynb
│   ├── 02_komparasi_rps_database.ipynb
│   ├── 03_audit_kurikulum_entitas.ipynb
│   ├── 04_komparasi_5mk_embedding.ipynb
│   └── archive/               # salinan notebook untuk kernel Kaggle
├── src/
│   ├── rps_analyzer/          # sistem baru (bertahap; Layer 1 target pertama)
│   ├── extraction/            # pipeline eksperimen terdahulu
│   ├── analysis/              # audit eksperimen terdahulu
│   └── kaggle/                # utilitas eksperimen embedding lama
├── tests/                     # pemeriksaan dasar (assert, tanpa pytest)
├── data/
│   ├── fixtures/              # fixture sintetis analyzer, bukan data penelitian
│   ├── raw/rps_web/pdf/       # 13 PDF RPS publik
│   ├── raw/rps_web/txt2/      # teks referensi PyMuPDF untuk verifikasi
│   ├── raw/rps_utama/         # 3 PDF RPS basis data
│   ├── processed/             # dataset terkurasi (JSON/CSV)
│   └── extracted/             # hasil ekstraksi blok, tabel, komponen
├── docs/system-design/v1/     # spesifikasi analyzer baru + changelog
├── outputs/
│   ├── kaggle/5mk/            # output eksperimen 5 mata kuliah
│   ├── kaggle/audit-bootstrap/# output audit kurikulum
│   └── komparasi_rps/         # output notebook komparasi (dibuat saat dijalankan)
├── docs/                      # catatan verifikasi dan audit
├── archive/                   # notebook/script lama dan metadata push Kaggle
├── requirements.txt
└── .gitignore
```

## Status implementasi analyzer baru

Lihat `docs/system-design/v1/README.md`, `CHANGELOG.md`, `WORKSPACE-DECISIONS.md`, dan `workspace-mapping.md`. Paket desain sudah dipetakan, fixture sintetis tersedia; validator dan penyimpanan snapshot P0 sudah diimplementasikan. P1 belum dimulai. Model final penelitian belum diuji; `Qwen/Qwen3-8B` adalah pilihan desain saat ini. Layer 2/3, expert review/annotation, dan perubahan manuskrip ditunda.

## Alur kerja eksperimen terdahulu

1. **Ekstraksi** — `notebooks/01_ekstraksi_dokumen_rps.ipynb`
   membaca PDF di `data/raw/rps_web/pdf/`, memverifikasi kelengkapan teks terhadap
   `data/raw/rps_web/txt2/`, lalu menyimpan hasil ke `data/extracted/`.
2. **Pemetaan komponen** — modul `src/extraction/rps_components.py` mengubah blok
   hasil ekstraksi menjadi CPMK, Sub-CPMK, Bahan Kajian, Metode, dan pertemuan mingguan.
3. **Komparasi** — notebook 02/03/04 memakai embedding kalimat (Qwen3-Embedding-0.6B)
   untuk menghasilkan kandidat kesetaraan dan gap. Skor bersifat eksploratif, bukan
   label kesetaraan terverifikasi.

## Menjalankan

Aktifkan virtual environment yang sudah ada:

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Jalankan tes dasar:

```powershell
python tests\test_rps_components.py
python tests\test_text_components.py
python tests\test_weekly_mapping.py
```

Jalankan ekstraksi dari CLI (opsional):

```powershell
python src\extraction\rps_extract.py data\raw\rps_web\pdf -o data\extracted
python src\extraction\rps_components.py data\extracted\blocks.csv
```

Jalankan notebook dari folder `notebooks/` atau dari root `research/`; setiap notebook
mencari root proyek secara otomatis melalui keberadaan `data/processed/`.

## Catatan data

- `data/processed/rps_entitas.csv` dihasilkan oleh `src/kaggle/buat_csv_rps.js`
  dari `rps_web_dataset.json` dan `bahan_metode_terverifikasi.csv`:

  ```powershell
  node src\kaggle\buat_csv_rps.js
  ```
- Dokumen simulasi `RPS_Simulasi_A/B/C.docx` tidak disertakan dalam repositori ini.
  `src/analysis/audit_simulasi.py` akan berhenti dengan pesan yang jelas bila
  dokumen tersebut tidak ada di `data/raw/simulasi/`.
- `archive/scripts/audit_results_legacy.py` disimpan hanya sebagai riwayat; skrip itu
  merujuk nama output eksperimen lama yang sudah tidak dipakai.
- File di `archive/` dan `outputs/` dipertahankan sebagai bukti eksperimen, bukan
  sampah. Jangan hapus tanpa memeriksa ulang kebutuhan reproduksi.
