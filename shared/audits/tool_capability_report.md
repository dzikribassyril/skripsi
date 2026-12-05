# Tool Capability Report

**Tanggal:** 2026-11-25
**Metode verifikasi:** Shell commands, Python import tests, direktori inspeksi.

---

## 1. Python Environment

| Item | Nilai | Status |
|------|-------|--------|
| Interpreter | `.venv/Scripts/python.exe` | ✅ |
| Versi Python | 3.12.16 | ✅ |
| pip | Tidak tersedia sebagai executable terpisah di .venv | ⚠️ |
| `python -m pip` | Gagal (No module named pip) | ❌ |

**Catatan:** Virtual environment tidak memiliki pip yang dapat digunakan untuk instalasi paket baru. Untuk menginstal paket baru, gunakan `uv pip install` atau pip dari interpreter sistem (jika tersedia) ke dalam .venv.

---

## 2. Paket Python Terinstal (di .venv)

| Paket | Versi | Kapabilitas | Status |
|-------|-------|-------------|--------|
| `pymupdf` (fitz) | 2.1 | Ekstraksi PDF; konversi ke markdown | ✅ Terverifikasi |
| `pymupdf4llm` | 2.1 | Konversi PDF ke markdown untuk LLM | ✅ |
| `python-docx` | 1.2.0 | Baca/tulis file DOCX | ✅ Terverifikasi |
| `pandas` | 3.1.1 | Manipulasi data tabular | ✅ Terverifikasi |
| `numpy` | 2.5.5 | Komputasi numerik | ✅ Terverifikasi |
| `onnxruntime` | 1.32.0 | Inference model ONNX (embedding lokal mungkin) | ✅ |
| `ipython` | 9.18.1 | REPL interaktif | ✅ |
| `tabulate` | 0.10.0 | Format tabel teks | ✅ |
| `lxml` | 6.1.3 | XML/HTML parsing | ✅ |
| `pyyaml` | 6.0.3 | Parsing YAML | ✅ |
| `networkx` | 3.7 | Graf dan jaringan | ✅ |
| `protobuf` | 7.36.2 | Protocol Buffers (diperlukan ONNX) | ✅ |
| `sentence-transformers` | — | Sentence embedding | ❌ TIDAK TERSEDIA |
| `torch` | — | Deep learning framework | ❌ TIDAK TERSEDIA |
| `scikit-learn` | — | ML klasik, metrik evaluasi | ❌ TIDAK TERSEDIA |
| `matplotlib` | — | Visualisasi | ❌ TIDAK TERSEDIA |
| `seaborn` | — | Visualisasi statistik | ❌ TIDAK TERSEDIA |
| `kaggle` | — | Kaggle API CLI | ❌ TIDAK TERSEDIA di .venv |
| `transformers` | — | Hugging Face Transformers | ❌ TIDAK TERSEDIA |

---

## 3. Tools Sistem

| Tool | Versi | Status | Catatan |
|------|-------|--------|---------|
| Git | 2.56.0 | ✅ Tersedia | Di PATH |
| Node.js | v26.13.0 | ✅ Tersedia | Di PATH |
| Python (sistem) | — | ❌ Tidak di PATH | Hanya via .venv |
| Jupyter | — | ❌ Tidak di PATH | Gunakan IPython atau Kaggle |
| OpenCode/Antigravity | v2.3.0 | ✅ | Aplikasi aktif |

---

## 4. MCP Servers

| Server | Status | Kapabilitas yang Diklaim | Verifikasi |
|--------|--------|--------------------------|------------|
| Microsoft Word MCP | ❌ Tidak terdeteksi | Baca/tulis Word dinamis, style modification, citation insertion | Tidak tersedia |
| Zotero MCP | ❌ Tidak terdeteksi | Manajemen referensi, sitasi otomatis | Tidak tersedia |
| Supabase MCP | ✅ Terdeteksi (belibiji) | Database operasi | Tersedia tapi tidak relevan untuk penelitian ini |
| Vercel MCP | ✅ Terdeteksi | Deploy web | Tersedia; relevan untuk prototype web |
| GitHub MCP | ✅ Terdeteksi | Repository management | Tersedia |
| Exa MCP | ✅ Terdeteksi | Web search & fetch | Tersedia untuk literatur |
| Firecrawl MCP | ✅ Terdeteksi | Web scraping & search | Tersedia untuk literatur |
| Context7 MCP | ✅ Terdeteksi | Library documentation | Tersedia |
| Browse MCP | ✅ Terdeteksi | Browser automation | Tersedia |

---

## 5. Kapabilitas Akademik Terverifikasi

| Kapabilitas | Status | Metode | Keterbatasan |
|-------------|--------|--------|--------------|
| **Baca DOCX** | ✅ Terverifikasi | python-docx | Tidak akses rendering visual |
| **Tulis DOCX** | ✅ Tersedia | python-docx | Tidak dapat update field TOC/sitasi dinamis |
| **Modifikasi style Word** | ⚠️ Terbatas | python-docx | Tidak sekaya Word GUI; field-field kompleks berisiko |
| **Insert sitasi dinamis** | ❌ Tidak tersedia | — | Memerlukan Word MCP atau Zotero plugin |
| **Generate TOC otomatis** | ❌ Tidak tersedia | — | Hanya bisa via Word GUI atau Word MCP |
| **Update bibliography otomatis** | ❌ Tidak tersedia | — | Memerlukan Zotero MCP atau Zotero Word Plugin |
| **Ekstraksi PDF** | ✅ Terverifikasi | PyMuPDF 2.1 | — |
| **Sentence embedding (lokal)** | ❌ Tidak tersedia | — | sentence-transformers & torch tidak terinstal |
| **Sentence embedding (cloud)** | ✅ Tersedia | Kaggle GPU | Perlu kredensial Kaggle |
| **Pencarian literatur** | ✅ Tersedia | Exa, Firecrawl, websearch | Verifikasi metadata tetap diperlukan |
| **DOI lookup** | ✅ Tersedia | CrossRef API (via web/fetch) | Manual; tidak ada MCP khusus |

---

## 6. Kebutuhan Instalasi

### Untuk penelitian lokal (embedding)
```
# Opsi 1: Install via uv (jika uv tersedia)
uv pip install sentence-transformers torch scikit-learn --python .venv/Scripts/python.exe

# Opsi 2: Gunakan ONNX model lokal (onnxruntime sudah ada)
# Export model ke ONNX format via Kaggle, lalu inference lokal
```
> **Perlu persetujuan sebelum instalasi.**

### Untuk manajemen referensi
- Instal Zotero desktop dari https://www.zotero.org/
- Instal Zotero Word Plugin dari Zotero preferences
- (Opsional) Instal Zotero MCP server

### Untuk notebook interaktif
```
# Jupyter belum tersedia di PATH; opsi:
# 1. Install Jupyter ke .venv (perlu pip)
# 2. Gunakan Kaggle notebooks (sudah ada infrastruktur)
# 3. Gunakan IPython langsung
```

---

## 7. Kesimpulan

**Operasi yang bisa dilakukan sekarang (tanpa instalasi tambahan):**
- Membaca dan menganalisis manuskrip DOCX
- Modifikasi teks DOCX via python-docx (dengan risiko kehilangan formatting kompleks)
- Ekstraksi dan analisis data penelitian (PDF, CSV, JSON)
- Pencarian literatur via web
- Manajemen file dan dokumen workspace

**Operasi yang TIDAK bisa dilakukan tanpa alat tambahan:**
- Sitasi dinamis Word (butuh Word MCP atau Zotero plugin)
- Update TOC/daftar otomatis (butuh Word MCP atau Word GUI)
- Embedding lokal model besar (butuh sentence-transformers + torch)
- Notebook interaktif (butuh Jupyter atau Kaggle)
