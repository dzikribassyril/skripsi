# AGENTS.md — Workspace Root

**Workspace:** Skripsi Sarjana — Analisis Kualitas RPS Menggunakan NLP
**Peneliti:** Dzikri Bassyril Mu'minin (NPM 140810230071), Teknik Informatika Unpad
**Tanggal inisialisasi:** 2026-11-25
**Versi Antigravity/OpenCode:** v2.3.0

---

## Struktur Workspace

```
Skripsi/
├── research/          # Kode, data, eksperimen, notebook
│   ├── data/          # raw, processed, extracted
│   ├── notebooks/     # 01–04 eksperimen
│   ├── src/           # extraction, analysis, kaggle
│   ├── tests/         # test dasar
│   ├── outputs/       # hasil eksperimen Kaggle
│   ├── docs/          # catatan verifikasi dan audit
│   ├── archive/       # artefak lama (jangan hapus)
│   └── .venv/         # Python 3.12, PyMuPDF, pandas, numpy, onnxruntime
├── writing/           # Manuskrip Word, referensi, figur, feedback
│   ├── 140810230071_SKRIPSI.docx       # MANUSKRIP UTAMA
│   ├── 140810230071_Proposal Skripsi.docx
│   ├── literature/    # PDF literatur
│   ├── references/    # file referensi (BibTeX, Zotero export, dll.)
│   ├── figures/       # gambar untuk manuskrip
│   ├── feedback/      # catatan feedback pembimbing
│   └── backups/       # backup sebelum modifikasi
├── shared/            # Pengetahuan penelitian bersama (read-only untuk agent)
│   ├── research_context.md
│   ├── research_questions.md
│   ├── research_methodology.md
│   ├── system_architecture.md
│   ├── terminology.md
│   ├── research_progress.md
│   ├── decision_log.md
│   ├── validated_results/
│   └── audits/
└── .opencode/         # Konfigurasi agent
    ├── research.json
    └── writing.json
```

---

## Dua Agent Utama

### 1. Research Agent
- **Scope:** `research/` dan `shared/`
- **Instruksi lengkap:** `research/AGENTS.md`
- **Diaktifkan untuk:** kode, eksperimen, data, NLP, evaluasi model.
- **TIDAK boleh:** Memodifikasi file di `writing/` tanpa izin eksplisit.

### 2. Writing Agent
- **Scope:** `writing/` dan `shared/` (read-only untuk `shared/`)
- **Instruksi lengkap:** `writing/AGENTS.md`
- **Diaktifkan untuk:** penulisan akademik, pengecekan format, referensi.
- **TIDAK boleh:** Memodifikasi `research/data/`, `research/outputs/`, atau kode sumber.

---

## Aturan Global

1. **Manuskrip `writing/140810230071_SKRIPSI.docx` adalah sumber kebenaran penulisan.** Jangan overwrite tanpa backup terlebih dahulu ke `writing/backups/`.
2. **File di `research/data/raw/` tidak boleh diubah.** Hanya baca.
3. **Jangan fabrikasi referensi, DOI, atau hasil eksperimen.**
4. **Semua klaim penelitian harus dapat ditelusuri ke sumber** (file, notebook, atau bagian manuskrip).
5. **`shared/` adalah sumber pengetahuan bersama.** Perbarui jika ada keputusan baru yang terverifikasi.
6. **Bahasa Indonesia** untuk konten akademik manuskrip. **Bahasa Inggris** untuk kode, komentar teknis, dan dokumentasi teknis.
7. **Buat backup** sebelum modifikasi apapun pada manuskrip Word.

---

## Alat Tersedia (Terverifikasi)

| Alat | Status | Catatan |
|------|--------|---------|
| Python 3.12 (.venv) | ✅ | `.venv/Scripts/python.exe` |
| PyMuPDF 2.1 | ✅ | Ekstraksi PDF |
| python-docx 1.2.0 | ✅ | Baca/tulis DOCX |
| pandas 3.1.1 | ✅ | |
| numpy 2.5.5 | ✅ | |
| onnxruntime 1.32.0 | ✅ | Inference lokal |
| IPython 9.18.1 | ✅ | |
| Node.js v26.13.0 | ✅ | |
| Git 2.56.0 | ✅ | |
| Kaggle API | ⚠️ | Tersedia via `src/kaggle/`; perlu kredensial |
| sentence-transformers | ❌ | Tidak terinstal di .venv |
| torch | ❌ | Tidak terinstal di .venv |
| scikit-learn | ❌ | Tidak terinstal di .venv |
| Jupyter (sistem) | ❌ | Tidak di PATH; gunakan IPython atau Kaggle |
| Microsoft Word MCP | ❌ | Tidak terdeteksi |
| Zotero MCP | ❌ | Tidak terdeteksi |

---

## Catatan Penting

- File `~$0810230071_SKRIPSI.docx` dan `~$0810230071_Proposal Skripsi.docx` adalah lock file Word (dokumen sedang terbuka). **Jangan dimodifikasi.**
- `.venv` tidak punya `pip` sebagai executable terpisah — gunakan `python -m pip` (bila pip tersedia) atau `.venv/Scripts/python.exe`.
- Model embedding besar (Qwen3, sentence-transformers) harus dijalankan via Kaggle GPU, bukan lokal.
