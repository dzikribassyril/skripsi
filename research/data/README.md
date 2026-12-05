# Data penelitian

```text
data/
├── raw/
│   ├── rps_web/pdf/     # 13 PDF RPS publik (sumber eksperimen ekstraksi)
│   ├── rps_web/txt2/    # teks referensi untuk pemeriksaan kelengkapan
│   └── rps_utama/       # 3 PDF RPS basis data (Sistem Database I/II, Log Informatika)
├── processed/
│   ├── rps_database.json              # RPS basis data terstruktur (3 dokumen)
│   ├── rps_web_dataset.json           # acuan CPMK/Sub-CPMK 10 dokumen web
│   ├── bahan_metode_terverifikasi.csv # bahan kajian & metode terverifikasi manual
│   ├── rps_entitas.csv                # tabel entitas gabungan (input notebook audit)
│   └── ground_truth_komponen_contoh.json
└── extracted/           # output ekstraksi: blocks, tables, components, meetings
```

- File di `raw/` tidak boleh diubah; nama file dipertahankan agar cocok dengan
  kolom `berkas` pada dataset dan catatan verifikasi.
- File di `processed/` boleh dihasilkan ulang, tetapi simpan versi yang dipakai
  dalam skripsi sebagai bukti.
- `extracted/` dapat dibuat ulang dengan `src/extraction/rps_extract.py`; hasil
  yang ada sekarang adalah cache tervalidasi yang dipakai notebook 01.
