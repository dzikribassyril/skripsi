# Decision Log

Mencatat keputusan penelitian yang telah dikonfirmasi, beserta justifikasi dan sumber bukti.

**Format:**
- **Keputusan terverifikasi:** Dikonfirmasi dari kode, output eksperimen, atau manuskrip.
- **Keputusan diusulkan:** Tercantum di manuskrip tetapi belum ada bukti implementasi.
- **Keputusan terbuka:** Belum ditentukan.

---

## DEC-001: Komponen RPS yang Dianalisis
**Status:** ✅ Terverifikasi
**Keputusan:** Empat komponen: CPMK, Sub-CPMK, bahan kajian, metode pembelajaran.
**Justifikasi:** Ditetapkan di Bab II manuskrip; konsisten dengan output `components.csv` dan kolom `component_type` di dataset.
**Sumber:** Manuskrip Tabel 2.1; `data/processed/rps_entitas.csv`

---

## DEC-002: Metode Pengukuran Kesamaan
**Status:** ✅ Terverifikasi (untuk tahap eksploratif)
**Keputusan:** Cosine similarity antara sentence embedding.
**Justifikasi:** Digunakan di eksperimen Kaggle; formula tercantum di Bab III manuskrip.
**Sumber:** Manuskrip §3.4.1; `outputs/kaggle/5mk/komparasi_cpmk_5_mk.csv`

---

## DEC-003: Model Embedding Utama
**Status:** ⚠️ Digunakan di eksperimen; belum dikonfirmasi sebagai pilihan final
**Keputusan:** Qwen3-Embedding-0.6B (dijalankan via Kaggle GPU).
**Catatan:** Manuskrip menyebutkan perlunya perbandingan dengan TF-IDF dan IndoBERT. Perbandingan formal belum selesai.
**Sumber:** `research/README.md` baris 44–46; `archive/kaggle_push/Uji_Model_Skripsi.ipynb`

---

## DEC-004: Platform Eksperimen Embedding
**Status:** ✅ Terverifikasi
**Keputusan:** Kaggle GPU (karena model besar tidak bisa dijalankan lokal — sentence-transformers & torch tidak terinstal di .venv lokal).
**Sumber:** `.venv` package list; `src/kaggle/push_and_wait_kaggle.py`

---

## DEC-005: Analisis Kognitif Bloom's Taxonomy
**Status:** ⚠️ Diusulkan — belum diimplementasi
**Keputusan:** Pemetaan kata kerja operasional CPMK/Sub-CPMK ke C1–C6; jarak kognitif `Dcog(A,B) = |LA − LB|`.
**Sumber:** Manuskrip Bab III paragraf 282–285.

---

## DEC-006: Prototype Web
**Status:** ⚠️ Diusulkan — belum diimplementasi
**Keputusan:** Web prototype berbasis Python untuk ekstraksi, analisis, dan penyajian hasil.
**Sumber:** Manuskrip Bab III paragraf 296–297.

---

## DEC-007: Istilah "Kualitas" RPS
**Status:** ✅ Terverifikasi (definisi operasional)
**Keputusan:** "Kualitas" digunakan secara deskriptif-komparatif, bukan menentukan superioritas absolut satu RPS.
**Sumber:** Manuskrip Bab III paragraf 249; Bab II paragraf 188–189.

---

## DEC-008: Perbandingan Antar Komponen
**Status:** ✅ Terverifikasi
**Keputusan:** Perbandingan dilakukan antar-komponen sejenis (CPMK vs CPMK), bukan berdasarkan urutan item.
**Justifikasi:** Jumlah dan urutan item berbeda antar RPS.
**Sumber:** Manuskrip Bab III paragraf 265, 280.

---

## DEC-009: Rancangan analyzer v1 untuk pengembangan saat ini
**Status:** ✅ Dikonfirmasi untuk arah implementasi; metodologi skripsi masih perlu penyesuaian.
**Keputusan:** Simpan desain `RPS_System_Design_v1` sebagai kandidat metodologi utama masa depan. Implementasi saat ini dimulai dari fondasi dan Layer 1 saja, memakai input JSON terstruktur yang disiapkan manual. Ekstraksi PDF/identifikasi komponen, metode pembelajaran dan asesmen tidak termasuk analyzer saat ini; validasi/annotasi pakar ditunda; Layer 2 dan 3 belum diaktifkan.
**Model rencana:** `Qwen/Qwen3-8B`; runtime smoke test dan model revision belum diverifikasi. Jangan samakan dengan eksperimen embedding lama `Qwen3-Embedding-0.6B`.
**Batas:** Keputusan ini tidak mengubah manuskrip atau membatalkan eksperimen sebelumnya. Manuskrip dan `research_context.md` masih mencerminkan lingkup lama dan belum direkonsiliasi.
**Sumber:** `research/docs/system-design/v1/README.md`, `CHANGELOG.md`, `workspace-mapping.md`; konfirmasi peneliti 2026-11-28.

---

## Keputusan Terbuka (Belum Ditentukan)

| ID | Topik | Deskripsi |
|----|-------|-----------|
| OPEN-001 | Threshold similarity | Nilai cutoff cosine similarity untuk "setara" vs "berbeda" |
| OPEN-002 | Ground truth coverage | Cakupan `ground_truth_komponen_contoh.json` cukup untuk evaluasi? |
| OPEN-003 | Bloom classifier | Rule-based kata kerja vs ML classifier |
| OPEN-004 | Model final | Konfirmasi Qwen3 vs IndoBERT setelah benchmark |
| OPEN-005 | Framework prototype | Flask / FastAPI / Streamlit untuk prototype web |
| OPEN-006 | Dataset evaluasi | SemRel2024 vs IndoLEM — mana yang dipakai? |
