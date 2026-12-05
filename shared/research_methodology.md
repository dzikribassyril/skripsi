# Research Methodology

**Status:** Manuscript-derived legacy method plus separately tracked proposed analyzer. The two are not yet reconciled; see `research/docs/system-design/v1/`.
**Sumber:** `writing/140810230071_SKRIPSI.docx`, paragraf 246–298.

---

## Desain Penelitian

Pendekatan eksperimental komparatif untuk membandingkan RPS mata kuliah sejenis antarperguruan tinggi.

> PENTING: Penelitian tidak bertujuan menentukan bahwa salah satu RPS memiliki kualitas absolut lebih tinggi. Istilah "kualitas" digunakan dalam konteks deskriptif-komparatif.

---

## Tahapan Penelitian

Urutan berikut diambil dari Bab III (paragraf 254–298):

### A. Data Collection ✅ (selesai)
- Pengumpulan dokumen RPS PDF dari berbagai perguruan tinggi.
- Dataset utama: 3 RPS basis data Unpad; dataset web: 13 RPS publik.
- Kriteria: mata kuliah sejenis, berbeda universitas.

### B. Document Extraction ✅ (eksperimen selesai)
- Dokumen PDF/DOCX diekstraksi menggunakan PyMuPDF (`python-docx` untuk DOCX).
- Output: `data/extracted/blocks.csv`, `tables.json`, `components.csv`, `meetings.csv`.
- Implementasi: `src/extraction/rps_extract.py`, `src/extraction/rps_components.py`.
- Notebook: `notebooks/01_ekstraksi_dokumen_rps.ipynb`.
- Text preprocessing: normalisasi whitespace, pembersihan karakter.

**Struktur data hasil ekstraksi** (Tabel 3.1 manuskrip):

| Field | Keterangan |
|-------|------------|
| `document_id` | Identitas dokumen RPS |
| `university` | Perguruan tinggi asal |
| `course_name` | Nama mata kuliah |
| `component_type` | CPMK / Sub-CPMK / bahan kajian / metode |

### C. Component Identification ✅ (eksperimen selesai)
- Pemetaan blok teks ke komponen CPMK, Sub-CPMK, bahan kajian, metode pembelajaran.
- Implementasi: `src/extraction/rps_components.py` (43 KB).
- Output: `data/extracted/components.csv`, `data/extracted/components.json`.

### D. Text Preprocessing ✅ (bagian dari ekstraksi)
- Normalisasi whitespace, pembersihan artefak PDF.
- Dilakukan dalam pipeline ekstraksi.

### E. Semantic Analysis ⚠️ (eksperimen berjalan, hasil eksploratif)
- Representasi teks dengan model Transformer (sentence embedding).
- Pengukuran kemiripan menggunakan cosine similarity.
- Formula: `Cosine Similarity(A, B) = (A·B) / (‖A‖₂ ‖B‖₂)`
- Perbandingan dilakukan antar-komponen sejenis (CPMK vs CPMK, dst.), bukan berdasarkan urutan.
- Model digunakan: Qwen3-Embedding-0.6B (via Kaggle GPU).
- Notebook: `notebooks/04_komparasi_5mk_embedding.ipynb`.
- Output eksploratif: `outputs/kaggle/5mk/`.

**CATATAN:** Skor embedding bersifat eksploratif. Belum ada evaluasi resmi dengan ground truth.

### F. Cognitive Level Analysis ❌ (diusulkan, belum dieksperimen)
- Memetakan CPMK dan Sub-CPMK ke kategori C1–C6 Revised Bloom's Taxonomy.
- Identifikasi melalui konteks kalimat dan pencocokan kata kerja.
- Formula jarak kognitif: `Dcog(A, B) = |LA − LB|`
- Representasi numerik: C1=1, C2=2, C3=3, C4=4, C5=5, C6=6.
- **Status:** Hanya diuraikan sebagai rencana di Bab III; tidak ada notebook atau kode implementasi yang ditemukan.

### G. Profil Evaluasi ❌ (diusulkan)
- Menyusun profil analisis per pasangan RPS dari hasil semantic + cognitive analysis.
- Indikator spesifik per komponen, bukan satu overall score.
- **Status:** Belum ada implementasi.

### H. Eksperimen dan Pemilihan Model ⚠️ (parsial)
- Perbandingan baseline TF-IDF, IndoBERT, dan model lain dengan Qwen3-Embedding-0.6B.
- Evaluasi menggunakan dataset eksternal Bahasa Indonesia (SemRel2024 atau IndoLEM).
- Metrik: Spearman/Pearson correlation.
- **Status:** Disebutkan di Bab III; belum ada bukti eksperimen selesai secara formal di workspace.

### I. Prototype Web ❌ (diusulkan)
- Implementasi metode ke dalam web prototype berbasis Python.
- Fitur: ekstraksi, analisis, penyajian hasil per komponen.
- **Status:** Hanya disebutkan di Bab III; belum ada kode prototype.

---

## Proposed Analyzer v1 (confirmed development direction; methodology pending)

Design package: `research/docs/system-design/v1/`. For current system development, use manually prepared canonical JSON and planned fixed `Qwen/Qwen3-8B`; implement P0/P1 Layer 1 first. Defer extraction/component identification, methods/assessment, expert review/annotation, Bloom, Layers 2/3, and manuscript changes. No P0/P1 implementation or Qwen runtime smoke test is currently claimed. The older extraction and Qwen3-Embedding-0.6B experiments remain separate exploratory work, not evidence for the proposed analyzer. This direction may become the thesis's primary methodology after further adaptation; the manuscript has not been reconciled.

## Model dan Teknologi

| Komponen | Teknologi | Status |
|----------|-----------|--------|
| PDF extraction | PyMuPDF 2.1 | ✅ Terinstal dan digunakan |
| DOCX extraction | python-docx 1.2.0 | ✅ Terinstal |
| Data processing | pandas 3.1.1, numpy 2.5.5 | ✅ Terinstal |
| Sentence embedding | Qwen3-Embedding-0.6B (via Kaggle) | ⚠️ Digunakan via cloud; tidak terinstal lokal |
| sentence-transformers | — | ❌ Tidak terinstal di .venv |
| torch | — | ❌ Tidak terinstal di .venv |
| scikit-learn | — | ❌ Tidak terinstal di .venv |
| ONNX Runtime | onnxruntime 1.32.0 | ✅ Terinstal (mungkin untuk inference lokal) |
| Notebook runtime | IPython 9.18.1 | ✅ Terinstal; Jupyter tidak ditemukan di PATH |
| Kognitif Bloom | Belum ditentukan | ❌ Belum ada implementasi |

---

## Notebook Eksperimen

| Notebook | Deskripsi | Status |
|----------|-----------|--------|
| `01_ekstraksi_dokumen_rps.ipynb` | Ekstraksi PDF ke blok/tabel | ✅ Ada output |
| `02_komparasi_rps_database.ipynb` | Komparasi RPS basis data | ✅ Ada |
| `03_audit_kurikulum_entitas.ipynb` | Audit entitas kurikulum | ✅ Ada |
| `04_komparasi_5mk_embedding.ipynb` | Komparasi 5 MK dengan embedding | ✅ Ada output Kaggle |
