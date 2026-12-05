# Citation and Reference Audit

**File:** `writing/140810230071_SKRIPSI.docx`
**Tanggal audit:** 2026-11-25
**Metode:** Analisis programatik via python-docx; inspeksi manual paragraf teks.

---

## Temuan Utama

### REF-001 — Daftar Pustaka Kosong
- **Status:** ❌ Kritis
- **Kondisi:** Bagian DAFTAR PUSTAKA ada (paragraf 315) tetapi tidak ada entri referensi sama sekali.
- **Dampak:** Semua klaim ilmiah di Bab I–III tidak terdukung secara formal.
- **Tindakan:** Kumpulkan semua referensi; susun daftar pustaka.

### REF-002 — Tidak Ada Field Sitasi Dinamis
- **Status:** ⚠️ Tinggi
- **Kondisi:** Pemindaian field code menemukan hanya 1 field (di area daftar gambar). Tidak ada field sitasi Zotero, Mendeley, atau Word Citation terdeteksi.
- **Dampak:** Sitasi kemungkinan ditulis sebagai teks biasa (plain-text in-text citation) atau belum ada sama sekali.
- **Tindakan:** Periksa secara manual apakah ada sitasi plain-text di bab yang sudah ditulis.

### REF-003 — Sitasi Plain-Text di Bab I–III (Tidak Dikonfirmasi)
- **Status:** ⚠️ Perlu verifikasi manual
- **Kondisi:** Pemindaian programatik tidak dapat membedakan plain-text "(Nama, Tahun)" dari konten reguler. Beberapa referensi dapat terbaca dari konten bab, misalnya:
  - Vaswani et al. (2017) — disebutkan di Bab II §2.7 (Transformer)
  - Koto et al. (2020) — disebutkan di Bab II §2.9 (IndoBERT)
  - Reimers & Gurevych — disebutkan di Bab II §2.12 (SBERT)
  - Pawar & Mago (2018) — disebutkan di Bab II §2.9
- **Tindakan:** Verifikasi manual seluruh referensi in-text; konfirmasi metadata lengkap.

### REF-004 — Referensi Ilmiah Belum Diverifikasi
- **Status:** ⚠️ Perlu verifikasi
- **Kondisi:** Referensi yang disebutkan dalam teks bab (Vaswani, Koto, Reimers, Pawar) tidak dapat diverifikasi keberadaannya tanpa melakukan pencarian aktif. Belum ada file referensi (BibTeX, Zotero export) di `writing/references/`.
- **PERINGATAN:** Jangan asumsikan detail publikasi (tahun, penerbit, DOI) tanpa verifikasi.
- **Tindakan:** Verifikasi via Semantic Scholar, CrossRef, atau Google Scholar.

### REF-005 — Tidak Ada File Referensi di Workspace
- **Status:** ⚠️ Sedang
- **Kondisi:** Folder `writing/references/` ada tetapi kosong. Tidak ada file .bib, .ris, atau Zotero export.
- **Tindakan:** Ekspor koleksi referensi dari Zotero/Mendeley (jika ada) ke `writing/references/`.

### REF-006 — Zotero Word Plugin Status Tidak Diketahui
- **Status:** ⚠️ Tidak dapat diverifikasi
- **Kondisi:** Tidak ada field ADDIN ZOTERO_ITEM atau ADDIN Mendeley terdeteksi di dokumen. Zotero MCP tidak terpasang. Tidak diketahui apakah Zotero desktop dan plugin Word terpasang di komputer peneliti.
- **Dampak:** Jika Zotero tidak digunakan, manajemen referensi manual berisiko inkonsistensi.
- **Tindakan:** Konfirmasi apakah Zotero/Mendeley digunakan; jika ya, aktifkan dan hubungkan ke dokumen.

---

## Referensi yang Teridentifikasi dari Teks (Belum Diverifikasi)

Daftar berikut diambil dari membaca konten Bab I–III. Status "belum diverifikasi" berarti belum dicek DOI/metadata resmi.

| # | Penulis | Tahun | Topik | Lokasi di Manuskrip | Status |
|---|---------|-------|-------|---------------------|--------|
| 1 | Vaswani et al. | 2017 | Transformer ("Attention Is All You Need") | Bab II §2.7 | ⚠️ Belum diverifikasi |
| 2 | Koto et al. | 2020 | IndoBERT, IndoLEM | Bab II §2.9 | ⚠️ Belum diverifikasi |
| 3 | Reimers & Gurevych | — | Sentence-BERT (SBERT) | Bab II §2.12 | ⚠️ Belum diverifikasi (tahun tidak disebut) |
| 4 | Pawar & Mago | 2018 | Semantic similarity untuk learning objectives | Bab II §2.9 | ⚠️ Belum diverifikasi |
| 5 | — | — | SemRel2024 (benchmark dataset) | Bab III §3.5 | ⚠️ Referensi tidak eksplisit di teks |
| 6 | — | — | IndoLEM (benchmark) | Bab III §3.5 | ⚠️ Terkait dengan Koto et al. 2020 |

> CATATAN: Daftar ini TIDAK lengkap. Hanya referensi yang terbaca eksplisit dari teks bab yang dianalisis. Kemungkinan ada referensi lain yang dikutip dengan format berbeda.

---

## Strategi Manajemen Referensi yang Direkomendasikan

### Opsi A: Zotero (Direkomendasikan)
1. Verifikasi apakah Zotero desktop terpasang di komputer peneliti.
2. Aktifkan Zotero Word Plugin.
3. Buat koleksi khusus "Skripsi RPS NLP".
4. Tambahkan semua referensi yang dikutip.
5. Ganti plain-text citation dengan field Zotero.
6. Generate daftar pustaka otomatis dengan gaya yang sesuai pedoman Unpad.
7. Ekspor koleksi ke `writing/references/skripsi_references.bib`.

### Opsi B: Tanpa Reference Manager (Manual)
1. Buat file `writing/references/references_manual.md` dengan semua referensi.
2. Verifikasi metadata setiap referensi via DOI/CrossRef.
3. Format manual sesuai pedoman Unpad.
4. Risiko: inkonsistensi lebih tinggi; rentan error saat revisi.

---

## Peringatan

- **Jangan fabrikasi DOI, tahun, atau detail publikasi.**
- **Jangan hapus atau konversi field sitasi dinamis yang ada** (meski saat ini tidak terdeteksi).
- Verifikasi semua referensi sebelum pengajuan sidang.
