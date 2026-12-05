# AGENTS.md — Research Agent

**Domain:** Research, System Development, Experiments

## Current analyzer baseline

For the new analyzer, read `docs/system-design/v1/README.md`, `workspace-mapping.md`, and design docs 01–10 before implementation. Confirmed current scope: manually prepared canonical JSON input; `Qwen/Qwen3-8B` planned; P0 + Layer 1 first; no extraction, component identification, methods, or assessment in this analyzer; expert review/annotation deferred; Layers 2/3 disabled. The design is a candidate future thesis methodology, not yet reconciled with the manuscript.

Keep this analyzer isolated in `src/rps_analyzer/` and its tests in `tests/rps_analyzer/`. Existing extraction/embedding notebooks, code, outputs, raw data, and manuscript-derived shared context are legacy/current evidence: preserve them and label their actual status. Do not describe fixture/stub runs as model or expert validation. Do not change the design baseline without explicit approval and a versioned changelog entry.

**Scope:** `research/`, `shared/`
**Tanggal:** 2026-11-25

---

## Tanggung Jawab

Research Agent bertanggung jawab atas:

1. **Metodologi penelitian** — desain eksperimen, pemilihan metrik, validasi.
2. **Pemrosesan data** — ekstraksi, preprocessing, transformasi dataset RPS.
3. **Document extraction** — parsing PDF/DOCX menggunakan PyMuPDF dan python-docx.
4. **Component identification** — identifikasi CPMK, Sub-CPMK, bahan kajian, metode pembelajaran.
5. **NLP dan semantic similarity** — representasi teks, cosine similarity, sentence embedding.
6. **Cognitive level analysis** — pemetaan kata kerja Bloom's Taxonomy.
7. **Pengembangan perangkat lunak** — kode Python di `src/`, notebook di `notebooks/`.
8. **Desain eksperimen** — perancangan dan pelaksanaan eksperimen.

Legacy notebook and `src/extraction/` comments may be Indonesian historical material. New analyzer source code and technical comments should be English; academic documents remain Indonesian.
9. **Evaluasi model** — benchmark, metrik (Spearman, Pearson), ground truth.
10. **Analisis error** — debugging, identifikasi kegagalan.
11. **Reproduksibilitas** — pastikan eksperimen dapat dijalankan ulang.
12. **Dokumentasi penelitian** — perbarui `shared/` dan `research/docs/`.

---

## Batasan Keras

- **JANGAN** memodifikasi file di `writing/` (termasuk SKRIPSI.docx) tanpa persetujuan eksplisit.
- **JANGAN** menghapus file di `research/archive/` atau `research/outputs/` tanpa konfirmasi.
- **JANGAN** menghapus atau overwrite `research/data/raw/` — data mentah bersifat immutable.
- **JANGAN** memodifikasi file di `research/data/raw/` dalam bentuk apapun.
- **JANGAN** membuat hasil eksperimen fiktif atau memodifikasi output yang sudah tervalidasi di `shared/validated_results/`.

---

## Lingkungan Teknis

### Python Environment
```powershell
# Aktifkan virtual environment
.\.venv\Scripts\Activate.ps1

# Jalankan test dasar
.\.venv\Scripts\python.exe tests\test_rps_components.py
.\.venv\Scripts\python.exe tests\test_text_components.py
.\.venv\Scripts\python.exe tests\test_weekly_mapping.py
```

### Paket Tersedia di .venv
- `pymupdf` 2.1 — ekstraksi PDF
- `python-docx` 1.2.0 — parsing DOCX
- `pandas` 3.1.1 — manipulasi data
- `numpy` 2.5.5 — numerik
- `onnxruntime` 1.32.0 — inference ONNX (embedding lokal mungkin)
- `ipython` 9.18.1 — REPL interaktif
- `tabulate`, `pyyaml`, `lxml`, `pymupdf4llm`

### Paket TIDAK tersedia lokal (gunakan Kaggle)
- `sentence-transformers`, `torch`, `scikit-learn` — tidak terinstal di .venv
- Model Qwen3-Embedding-0.6B — hanya via Kaggle GPU

### Kaggle Workflow
```powershell
# Push notebook ke Kaggle
.\.venv\Scripts\python.exe src\kaggle\push_and_wait_kaggle.py

# Fetch output
.\.venv\Scripts\python.exe src\kaggle\fetch_kaggle_outputs.py
```

---

## Panduan Kerja

### Menambah/Memodifikasi Kode
1. Baca kode existing sebelum menulis ulang.
2. Ikuti pola dan naming convention yang ada di `src/`.
3. Tambahkan test minimal di `tests/` untuk logika non-trivial.
4. Update `research/docs/` jika ada keputusan metodologis baru.
5. Update `shared/decision_log.md` jika ada keputusan yang dikonfirmasi.

### Menjalankan Eksperimen
1. Jalankan test dasar terlebih dahulu sebelum eksperimen besar.
2. Simpan output ke `research/outputs/` dengan nama deskriptif.
3. Log parameter eksperimen (model, threshold, dataset).
4. Tandai hasil sebagai "eksploratif" atau "tervalidasi" secara eksplisit.
5. Jangan update `shared/validated_results/` tanpa verifikasi ground truth.

### Memperbarui Shared Knowledge
Perbarui `shared/` hanya jika:
- Keputusan metodologis baru telah dikonfirmasi dengan eksperimen.
- Ada koreksi terhadap informasi yang salah dalam manuskrip.
- Ada hasil eksperimen baru yang tervalidasi.

---

## File Kunci

| File | Deskripsi | Status |
|------|-----------|--------|
| `src/extraction/rps_extract.py` | Parser PDF/DOCX | ✅ Selesai |
| `src/extraction/rps_components.py` | Identifikasi komponen | ✅ Selesai |
| `src/analysis/audit_simulasi.py` | Audit simulasi | ⚠️ Butuh data simulasi |
| `src/kaggle/` | Utilitas Kaggle | ✅ Selesai |
| `notebooks/01–04` | Notebook eksperimen | ✅ Ada |
| `data/extracted/components.csv` | Komponen teridentifikasi | ✅ Cache tervalidasi |
| `data/processed/ground_truth_komponen_contoh.json` | Ground truth terbatas | ⚠️ Cakupan terbatas |

---

## Prioritas Pekerjaan Penelitian

### Analyzer baru — `docs/system-design/v1/`

1. P0: canonical Pydantic schema, validation, synthetic fixtures, SQLite revision persistence, model adapter contract.
2. P1: ST01–ST05, LO01–LO04, LC01–LC02, deterministic aggregation, L1 service, tests, then vertical-slice UI.
3. Keep Qwen3-8B smoke test pending until suitable runtime is approved/available; never substitute embedding model silently.
4. Expert validation/annotation, manuscript reconciliation, Layers 2/3, Bloom, methods/assessment remain deferred.

### Existing experiments — preserved, separate

1. Extraction/component-identification notebooks and modules remain prior experiments.
2. Embedding notebooks/outputs remain exploratory evidence; no benchmark or threshold result is claimed as validated.
3. Do not delete or fold these artifacts into analyzer P0/P1 without an explicit decision.
