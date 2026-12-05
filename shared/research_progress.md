# Research Progress

**Terakhir diperbarui:** 2026-11-28
**Metode:** Diverifikasi dari file workspace dan manuskrip; bukan pernyataan peneliti.

---

## Analyzer baru — desain v1 (dipetakan, belum diimplementasikan)

- Paket desain disimpan di `research/docs/system-design/v1/`.
- Keputusan arah: kandidat metodologi utama masa depan, masih perlu penyesuaian; input JSON manual; rencana model `Qwen/Qwen3-8B`; Layer 1 target awal.
- Ekstraksi dokumen, identifikasi komponen, metode/asesmen, anotasi pakar, Layer 2 dan Layer 3 ditunda untuk analyzer ini.
- `research/data/fixtures/sample-rps.json` adalah data sintetis untuk test, bukan data penelitian.
- Belum ada implementasi P0/P1, inferensi Qwen3-8B, validasi pakar, atau hasil Layer 1.
- Manuskrip dan konteks lama `shared/` belum diselaraskan. Eksperimen sebelumnya tetap terpisah dan dipertahankan.

---

## Status per Fase Penelitian

### Fase 1: Data Collection ✅ Selesai
- 13 PDF RPS publik dikumpulkan → `data/raw/rps_web/pdf/`
- 3 PDF RPS Unpad (basis data) → `data/raw/rps_utama/`
- Referensi teks (txt2) tersedia untuk 13 RPS web → `data/raw/rps_web/txt2/`

### Fase 2: Document Extraction ✅ Selesai (tersimpan sebagai cache)
- Output tersimpan di `data/extracted/`:
  - `blocks.csv` (455 KB) — semua blok teks
  - `tables.json` (229 KB) — tabel terstruktur
  - `components.csv` (162 KB) — komponen teridentifikasi
  - `meetings.csv` (34 KB) — pertemuan mingguan
  - `verification.json` — laporan verifikasi kelengkapan teks
- Notebook: `01_ekstraksi_dokumen_rps.ipynb`

### Fase 3: Component Identification ✅ Selesai (tersimpan)
- Output: `data/extracted/components.csv`, `data/extracted/components.json`
- Implementasi: `src/extraction/rps_components.py`
- Test dasar: `tests/test_rps_components.py`, `test_text_components.py`, `test_weekly_mapping.py`

### Fase 4: Data Processed ✅ Tersedia
- `data/processed/rps_database.json` (21 KB) — 3 RPS basis data terstruktur
- `data/processed/rps_web_dataset.json` (18 KB) — 10 RPS web
- `data/processed/rps_entitas.csv` (77 KB) — tabel entitas gabungan
- `data/processed/bahan_metode_terverifikasi.csv` (3.8 KB) — terverifikasi manual
- `data/processed/ground_truth_komponen_contoh.json` (4 KB) — ground truth terbatas

### Fase 5: Semantic Analysis ⚠️ Eksploratif
- Model: Qwen3-Embedding-0.6B (dijalankan via Kaggle GPU)
- Notebook Kaggle: `archive/kaggle_push/Uji_Model_Skripsi.ipynb`
- Output tersimpan di `outputs/kaggle/5mk/`:
  - `komparasi_cpmk_5_mk.csv` — skor CPMK 5 mata kuliah
  - `komparasi_sub_cpmk_5_mk.csv` — skor Sub-CPMK
  - `rekap_gap_5_mk.csv` — ringkasan gap
  - `ringkasan_statistik_5_mk.csv` — statistik
  - `uji-model-skripsi.log` (19 KB) — log eksperimen
- Output audit bootstrap: `outputs/kaggle/audit-bootstrap/` (6 file CSV)
- **PERINGATAN:** Skor bersifat eksploratif, bukan label kesetaraan terverifikasi.

### Fase 6: Cognitive Level Analysis ❌ Belum Dimulai
- Hanya diuraikan sebagai rencana di Bab III manuskrip.
- Tidak ada kode implementasi di workspace.

### Fase 7: Model Evaluation ❌ Belum Selesai
- Disebutkan di Bab III: evaluasi dengan SemRel2024 atau IndoLEM.
- Tidak ada bukti eksperimen di workspace.

### Fase 8: Prototype Web ❌ Belum Dimulai
- Hanya disebutkan di Bab III manuskrip.

---

## Status Penulisan Manuskrip

| Bagian | Status | Catatan |
|--------|--------|---------|
| Halaman judul | ✅ | Lengkap; nama pembimbing belum terisi |
| Lembar pengesahan | ⚠️ | Placeholder (nama penguji belum) |
| Kata pengantar | ⚠️ | Ada teks; placeholder untuk nama pembimbing |
| Abstrak (Indonesia) | ❌ | Lorem ipsum placeholder |
| Abstract (Inggris) | ❌ | Lorem ipsum placeholder |
| Daftar Isi | ⚠️ | Ada; kemungkinan belum dikaitkan dengan heading |
| Daftar Tabel | ⚠️ | Ada style `table of figures` |
| Daftar Gambar | ⚠️ | Ada style `table of figures` |
| Bab I | ✅ | Lengkap |
| Bab II | ✅ | Lengkap; gambar sebagai placeholder teks |
| Bab III | ⚠️ | Tersedia; prototype dan evaluasi model belum detail |
| Bab IV | ❌ | Hanya judul |
| Bab V | ❌ | Placeholder teks titik-titik |
| Daftar Pustaka | ❌ | Kosong — tidak ada entri |
| Lampiran | ❌ | Kosong |

---

## Pekerjaan Prioritas Berikutnya

1. **[RESEARCH]** Implementasi Cognitive Level Analysis (Bloom's Taxonomy) — kode belum ada.
2. **[RESEARCH]** Evaluasi formal model: jalankan benchmark SemRel2024 / IndoLEM.
3. **[RESEARCH]** Tentukan threshold similarity dan dokumentasikan ground truth.
4. **[WRITING]** Tulis abstrak (Indonesia dan Inggris) — saat ini placeholder lorem ipsum.
5. **[WRITING]** Tulis Bab IV berdasarkan hasil eksperimen yang sudah ada.
6. **[WRITING]** Susun daftar pustaka dan pastikan semua klaim ilmiah punya sitasi.
7. **[WRITING]** Sesuaikan format dokumen dengan template resmi Unpad.
