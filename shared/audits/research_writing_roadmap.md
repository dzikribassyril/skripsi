# Prioritized Research and Writing Roadmap

**Tanggal:** 2026-11-25
**Dasar:** `shared/research_progress.md` + `shared/audits/manuscript_audit.md`

---

## Prinsip Prioritas

- **P1 — Blocking:** Pekerjaan lain tidak bisa dimulai sampai ini selesai.
- **P2 — Tinggi:** Diperlukan sebelum pengajuan sidang.
- **P3 — Sedang:** Penting untuk kualitas tetapi tidak memblokir.
- **P4 — Rendah:** Dapat dilakukan di akhir.

---

## Domain Penelitian (Research Agent)

### P1 — Implementasi Cognitive Level Analysis
**Alasan blocking:** Bab IV tidak bisa ditulis tanpa hasil ini; kata kunci "Bloom's Taxonomy" di manuskrip belum punya implementasi.
- Implementasikan rule-based Bloom's Taxonomy kata kerja operasional (C1–C6).
- Input: `data/extracted/components.csv` (kolom CPMK dan Sub-CPMK).
- Output: kolom tambahan `bloom_level` di CSV; statistik distribusi.
- Simpan hasil ke `shared/validated_results/bloom_analysis/`.
- Dokumentasikan keputusan (rule-based vs ML) di `shared/decision_log.md`.

### P1 — Evaluasi Formal Model Embedding
**Alasan blocking:** Pemilihan model final (Qwen3 vs IndoBERT vs TF-IDF) harus selesai sebelum Bab IV.
- Jalankan benchmark dengan SemRel2024 atau IndoLEM via Kaggle.
- Hitung Spearman/Pearson correlation per model.
- Konfirmasi model final; update `shared/decision_log.md`.
- Simpan hasil ke `shared/validated_results/model_evaluation/`.

### P2 — Tentukan Threshold Similarity
- Tentukan nilai cutoff cosine similarity berdasarkan analisis distribusi skor.
- Dokumentasikan justifikasi di `shared/decision_log.md` (OPEN-001).

### P2 — Perluas Ground Truth
- `ground_truth_komponen_contoh.json` cukup untuk contoh; perlu cakupan lebih untuk evaluasi.
- Tambahkan anotasi manual minimal 2 pasang MK per komponen.

### P3 — Prototype Web
- Setelah metodologi final dikonfirmasi.
- Rekomendasi framework: Streamlit (paling cepat untuk prototype; tidak perlu backend terpisah).
- Simpan kode ke `research/src/prototype/`.

### P3 — Instalasi Paket Lokal (dengan persetujuan)
- `sentence-transformers`, `torch`, `scikit-learn` belum terinstal.
- Jika diperlukan untuk reproduksi lokal: minta persetujuan dan instal.

---

## Domain Penulisan (Writing Agent)

### P1 — Tulis Abstrak dan Abstract
**Alasan blocking:** Abstrak adalah bagian pertama yang dibaca penguji; saat ini lorem ipsum.
- Tulis setelah Bab IV selesai (atau tulis draft berdasarkan metodologi saat ini).
- Referensi: `shared/research_context.md` untuk judul, tujuan, pendekatan.
- Kata kunci harus mencerminkan kontribusi aktual (revisi dari draft saat ini).

### P1 — Susun Daftar Pustaka
**Alasan blocking:** Semua klaim ilmiah Bab I–III tidak bersumber secara formal.
1. Konfirmasi apakah Zotero desktop terpasang.
2. Jika ya: hubungkan Zotero ke dokumen; insert referensi via plugin.
3. Jika tidak: susun secara manual di `writing/references/references_manual.md` dulu.
4. Verifikasi semua referensi yang teridentifikasi di `shared/audits/citation_audit.md`.

### P2 — Tulis Bab IV (Hasil dan Pembahasan)
- **Tunggu:** P1 Research (Cognitive Level Analysis + Model Evaluation) harus selesai.
- Struktur: ikuti tahapan Bab III; sajikan hasil per komponen analisis.
- Jangan tulis hasil yang belum ada buktinya di `shared/validated_results/`.

### P2 — Tulis Bab V (Kesimpulan dan Saran)
- Tulis setelah Bab IV selesai.
- Jawab RQ1, RQ2, RQ3 secara eksplisit.

### P2 — Dapatkan Template Resmi Unpad
- Minta file template .docx dari program studi atau sekretariat.
- Simpan ke `writing/template_unpad.docx` (nama sementara).
- Perbarui `shared/audits/manuscript_audit.md` setelah template tersedia.

### P2 — Perbaiki Heading Style (AUD-006)
- Setelah template tersedia: unifikasi `Head1` dan `Heading 1`.
- Buat backup dulu ke `writing/backups/`.

### P3 — Sisipkan Gambar Aktual (AUD-014)
- 8 gambar placeholder di Bab II–III perlu diganti dengan gambar aktual.
- Ekspor diagram dari notebook atau buat menggunakan matplotlib/draw.io.
- Simpan source gambar ke `writing/figures/`.

### P3 — Perbaiki Caption dan Tabel (AUD-015, AUD-016)
- Konversi caption ke style `Caption` Word.
- Sesuaikan style tabel dengan template.

### P3 — Tambahkan Nama Pembimbing (AUD-012)
- Isi setelah nama pembimbing dikonfirmasi secara resmi.

### P4 — Perbaiki Core Properties (AUD-023)
- Update author property dokumen.

### P4 — Generate TOC dan Daftar Otomatis (AUD-018, AUD-024)
- Lakukan di akhir setelah seluruh konten dan heading final.
- Memerlukan Word GUI atau Word MCP.

---

## Urutan Eksekusi yang Direkomendasikan

```
RESEARCH                           WRITING
   │                                  │
   ▼                                  ▼
[P1] Bloom Analysis             [P1] Susun Daftar Pustaka
[P1] Model Evaluation           [P2] Dapatkan Template Unpad
[P2] Threshold & GT             [P1] Tulis Abstrak (draft)
   │                                  │
   └──────────── keduanya selesai ────┘
                      │
                      ▼
              [P2] Tulis Bab IV
                      │
                      ▼
              [P2] Tulis Bab V
                      │
                      ▼
              [P3] Prototype Web
              [P3] Perbaiki Format
              [P4] Final polish
```

---

## Ketergantungan Kritis

| Pekerjaan | Membutuhkan |
|-----------|-------------|
| Tulis Bab IV | Bloom Analysis + Model Evaluation selesai |
| Tulis Bab V | Bab IV selesai |
| Tulis Abstrak final | Bab IV selesai |
| Perbaiki format | Template resmi Unpad tersedia |
| Daftar Pustaka lengkap | Konfirmasi gaya sitasi Unpad |
| Prototype Web | Metodologi final dikonfirmasi |
