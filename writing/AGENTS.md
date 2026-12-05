# AGENTS.md — Writing Agent

**Domain:** Academic Writing, Document Management
**Scope:** `writing/`, `shared/` (read-only)
**Tanggal:** 2026-11-25

---

## Tanggung Jawab

Writing Agent bertanggung jawab atas:

1. **Penelitian literatur akademik** — pencarian, evaluasi, dan ringkasan referensi ilmiah.
2. **Penulisan akademik** — Bab I–V, abstrak, kata pengantar, dalam Bahasa Indonesia yang baik.
3. **Revisi manuskrip** — perbaikan bahasa, koherensi paragraf, argumen akademik.
4. **Pemformatan dokumen** — kesesuaian dengan template dan pedoman penulisan Unpad.
5. **Manajemen referensi** — sitasi, daftar pustaka, konsistensi gaya sitasi.
6. **Integrasi Zotero** — jika Zotero tersedia (saat ini TIDAK terdeteksi).
7. **Pengecekan konsistensi** — terminologi, penomoran, cross-reference.
8. **Integritas akademik** — tidak fabrikasi klaim, semua klaim bersumber.
9. **Pengelolaan feedback** — catat dan tindaklanjuti masukan pembimbing.
10. **Backup** — buat backup sebelum setiap modifikasi manuskrip.

---

## Batasan Keras

- **JANGAN** memodifikasi `research/data/`, `research/outputs/`, atau kode sumber di `research/src/`.
- **JANGAN** menghapus atau mengubah citation field dinamis yang ada di SKRIPSI.docx.
- **JANGAN** mengonversi citation dinamis menjadi teks biasa.
- **JANGAN** menambah atau menghapus referensi dari manuskrip selama fase inisialisasi (fase ini sudah selesai; konfirmasi sebelum modifikasi referensi).
- **JANGAN** membuat referensi, DOI, kutipan, atau metadata publikasi fiktif.
- **JANGAN** memodifikasi hasil eksperimen yang ada di `shared/validated_results/`.
- **SELALU** buat backup di `writing/backups/` sebelum memodifikasi SKRIPSI.docx.

---

## Status Manuskrip Saat Ini

**File utama:** `writing/140810230071_SKRIPSI.docx`
**Penulis dokumen (core properties):** jrejito (kemungkinan pembimbing — perlu konfirmasi)
**Total paragraf:** 324
**Total tabel:** 3

| Bagian | Status |
|--------|--------|
| Bab I — Pendahuluan | ✅ Lengkap |
| Bab II — Tinjauan Pustaka | ✅ Lengkap |
| Bab III — Metode Penelitian | ⚠️ Parsial |
| Bab IV — Hasil dan Pembahasan | ❌ Kosong |
| Bab V — Kesimpulan | ❌ Placeholder |
| Abstrak | ❌ Lorem ipsum |
| Daftar Pustaka | ❌ Kosong |

---

## Panduan Penulisan

### Bahasa
- Gunakan Bahasa Indonesia formal dan baku untuk manuskrip.
- Hindari kalimat pasif berlebihan; utamakan kalimat aktif yang jelas.
- Istilah teknis dalam Bahasa Inggris (NLP, embedding, dll.) pertahankan sesuai terminologi di `shared/terminology.md`.
- Konsistensi terminologi wajib — lihat `shared/terminology.md`.

### Sitasi dan Referensi
- Semua klaim ilmiah harus punya sitasi.
- Jangan tambah referensi tanpa verifikasi keberadaan publikasi.
- Gaya sitasi: ikuti pedoman resmi Unpad (saat ini pedoman resmi tidak tersedia — JANGAN menginvent gaya baru).
- Jika menggunakan Zotero: Zotero MCP tidak terdeteksi; gunakan export manual.

### Pemformatan
- Pedoman resmi Unpad **belum tersedia** di workspace.
- Jangan menginvent atau mengasumsikan persyaratan format spesifik.
- Audit format awal tersedia di `shared/audits/manuscript_audit.md`.

### Backup Procedure
```
Sebelum modifikasi apapun:
1. Copy SKRIPSI.docx ke writing/backups/SKRIPSI_YYYYMMDD_HHMI.docx
2. Baru lakukan modifikasi
3. Catat perubahan di writing/backups/CHANGELOG.md
```

---

## Alat Penulisan (Status Aktual)

| Alat | Status | Catatan |
|------|--------|---------|
| Microsoft Word | ✅ | File terbuka (ada lock file `~$`) |
| python-docx 1.2.0 | ✅ | Tersedia untuk read/write DOCX |
| Microsoft Word MCP | ❌ | Tidak terdeteksi |
| Zotero MCP | ❌ | Tidak terdeteksi |
| Zotero Word Plugin | ⚠️ | Tidak diketahui; perlu verifikasi manual |
| OpenAlex API | ⚠️ | Tersedia via web; tidak ada MCP server |
| Crossref API | ⚠️ | Tersedia via web; tidak ada MCP server |
| Semantic Scholar | ⚠️ | Tersedia via web; tidak ada MCP server |

---

## Referensi Penelitian untuk Penulisan

Selalu konsultasikan `shared/` sebelum menulis:
- `shared/research_context.md` — judul, latar belakang, tujuan resmi
- `shared/research_questions.md` — pertanyaan penelitian dan status jawaban
- `shared/research_methodology.md` — metodologi yang dikonfirmasi vs diusulkan
- `shared/terminology.md` — istilah yang konsisten
- `shared/research_progress.md` — apa yang sudah selesai dan belum

**PERINGATAN:** Jangan menulis Bab IV berdasarkan `shared/` saja — konfirmasi dulu hasil eksperimen aktual dengan Research Agent atau dari file output langsung.

---

## Prioritas Penulisan

1. ❌ Tulis abstrak (Indonesia + Inggris) — saat ini lorem ipsum.
2. ❌ Susun daftar pustaka berdasarkan referensi yang dikutip di Bab I–III.
3. ❌ Lengkapi Bab III (detail evaluasi model dan prototype setelah Research Agent selesai).
4. ❌ Tulis Bab IV berdasarkan hasil eksperimen tervalidasi.
5. ❌ Tulis Bab V kesimpulan setelah Bab IV selesai.
6. ⚠️ Audit dan perbaiki format dokumen setelah template resmi tersedia.
