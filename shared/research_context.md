# Research Context

**Status dokumen:** Aktif — diperbarui berdasarkan bukti yang terverifikasi.
**Sumber utama:** `writing/140810230071_SKRIPSI.docx` (manuskrip Bab I–III)
**Tanggal inisialisasi:** 2026-11-25

---

## Judul Penelitian

**Indonesia:** Analisis Kualitas RPS Mata Kuliah Sejenis Antar Perguruan Tinggi Menggunakan Pendekatan Natural Language Processing

**English:** Quality Analysis of Semester Learning Plans (RPS) of Similar Courses Across Universities Using a Natural Language Processing Approach

> Sumber: Halaman judul manuskrip, paragraf 000 & 022–023.

---

## Peneliti

- **Nama:** Dzikri Bassyril Mu'minin
- **NPM:** 140810230071
- **Program Studi:** S-1 Teknik Informatika
- **Fakultas:** Matematika dan Ilmu Pengetahuan Alam
- **Universitas:** Universitas Padjadjaran
- **Tahun:** 2026

---

## Latar Belakang

Pendidikan tinggi berperan dalam menghasilkan lulusan yang kompeten. RPS (Rencana Pembelajaran Semester) adalah dokumen perencanaan yang mengaitkan capaian pembelajaran dengan materi, metode, dan penilaian. RPS perlu dievaluasi secara berkala agar tetap relevan.

Pendekatan NLP digunakan untuk memproses teks RPS secara komputasional, karena RPS antarperguruan tinggi memiliki variasi istilah dan format yang tinggi.

> Sumber: Bab I, paragraf 107–111.

---

## Komponen RPS yang Dianalisis

| No | Komponen | Deskripsi | Fokus Analisis |
|----|----------|-----------|----------------|
| 1 | CPMK | Rumusan kemampuan yang diharapkan dicapai | Kesamaan semantik dan tingkat kognitif |
| 2 | Sub-CPMK | Penjabaran CPMK menjadi kemampuan lebih spesifik | Kesamaan semantik dan tingkat kognitif |
| 3 | Bahan Kajian | Pengetahuan atau bidang kajian yang digunakan | Kesamaan dan perbedaan materi |
| 4 | Metode Pembelajaran | Pendekatan yang digunakan untuk mendukung capaian | Kesamaan dan perbedaan metode |

> Sumber: Tabel 2.1 manuskrip; Bab II paragraf 177–186.

---

## Identifikasi Masalah

1. Bagaimana mengekstraksi dan merepresentasikan komponen RPS dari mata kuliah sejenis antarperguruan tinggi agar dapat dibandingkan secara sistematis?
2. Bagaimana mengevaluasi kualitas RPS secara komparatif berdasarkan kesamaan dan perbedaan komponen CPMK, Sub-CPMK, bahan kajian, dan metode pembelajaran?
3. Bagaimana menganalisis kesesuaian tingkat kognitif CPMK dan Sub-CPMK berdasarkan Revised Bloom's Taxonomy?

> Sumber: Bab I, paragraf 113–116.

---

## Batasan Masalah

- Penelitian dilakukan pada RPS mata kuliah sejenis dari dua atau lebih perguruan tinggi.
- Komponen yang dianalisis: CPMK, Sub-CPMK, bahan kajian, metode pembelajaran.
- Menggunakan pendekatan NLP dengan pre-trained model yang dipilih berdasarkan hasil eksperimen.
- Hasil evaluasi berupa informasi tingkat kesamaan, perbedaan, cakupan, dan potensi kesenjangan.
- Sistem difokuskan sebagai alat bantu perbandingan dan penyajian hasil evaluasi RPS secara komparatif.

> Sumber: Bab I, paragraf 118–123.

---

## Tujuan Penelitian

1. Mengembangkan metode ekstraksi dan representasi komponen RPS (CPMK, Sub-CPMK, bahan kajian, metode pembelajaran).
2. Menganalisis kesamaan dan perbedaan komponen RPS mata kuliah sejenis menggunakan pendekatan NLP.
3. Menganalisis tingkat kognitif CPMK dan Sub-CPMK berdasarkan Revised Bloom's Taxonomy.
4. Menghasilkan profil evaluasi kualitas RPS secara komparatif berdasarkan hasil analisis masing-masing komponen.

> Sumber: Bab I, paragraf 125–129.

---

## Manfaat Penelitian

- Kontribusi terhadap penerapan NLP dalam analisis dokumen pembelajaran perguruan tinggi.
- Membantu perbandingan RPS mata kuliah sejenis dari beberapa perguruan tinggi secara terstruktur.
- Membantu mengidentifikasi kesamaan, perbedaan, cakupan, dan potensi kesenjangan antar komponen RPS.
- Referensi bagi penelitian lanjutan tentang evaluasi RPS, curriculum alignment, dan analisis capaian pembelajaran.

> Sumber: Bab I, paragraf 131–135.

---

## Dataset Penelitian

### RPS Utama (Universitas Padjadjaran — basis data)
| File | Mata Kuliah | Halaman |
|------|-------------|---------|
| `2025 RPS - OBE MK Sistem Database I.pdf` | Sistem Database I (D10G.2203, 3 SKS, Sem. 2) | 13 |
| `RPS-OBE-Sistem Database II.pdf` | Sistem Database II | — |
| `RPS-OBE Log_Informatika_Rev2023.pdf` | Log Informatika | — |

### RPS Web (Publik — 13 PDF dari berbagai universitas)
Mencakup mata kuliah: PBO (UNHAS, UMA, Polmed, UNESA, Darmajaya), Basis Data (Telkom, UNIMA, Gunadarma, UNHAS), Jaringan Komputer (UNHAS, Telkom), AI (Gunadarma, UNESA).

> Sumber: `research/data/README.md`; `research/docs/catatan_verifikasi_sementara.md`; `research/docs/ekstraksi_sementara_basis_data.md`

---

## Rancangan Analyzer Baru (v1; belum diimplementasikan)

Rancangan `research/docs/system-design/v1/` berpotensi menjadi metodologi utama skripsi setelah penyesuaian. Arah pengembangan saat ini: input JSON terstruktur manual; target P0 + Layer 1; rencana model `Qwen/Qwen3-8B`. Ekstraksi/identifikasi komponen, metode dan asesmen, anotasi pakar, Layer 2/3 ditunda. Belum ada implementasi atau validasi model. Ini belum mengubah manuskrip atau klaim metodologi terdahulu. Rincian dan changelog di `research/docs/system-design/v1/`.

## Status Penelitian Saat Ini

| Tahap | Status | Catatan |
|-------|--------|---------|
| Bab I — Pendahuluan | ✅ Ditulis | Di manuskrip |
| Bab II — Tinjauan Pustaka | ✅ Ditulis | Di manuskrip; abstrak & daftar isi placeholder |
| Bab III — Metode Penelitian | ✅ Ditulis (parsial) | Prototype disebutkan; detail belum lengkap |
| Bab IV — Hasil dan Pembahasan | ❌ Belum ditulis | Hanya placeholder di manuskrip |
| Bab V — Kesimpulan | ❌ Belum ditulis | Hanya placeholder |
| Daftar Pustaka | ❌ Kosong | Belum ada entri di manuskrip |
| Abstrak | ⚠️ Placeholder | Lorem ipsum — belum ditulis |
| Ekstraksi dokumen | ✅ Eksperimen selesai | `notebooks/01`, output di `data/extracted/` |
| Pemetaan komponen | ✅ Eksperimen selesai | `src/extraction/rps_components.py` |
| Komparasi embedding | ✅ Eksperimen dijalankan | Qwen3-Embedding-0.6B via Kaggle |
| Analisis kognitif Bloom | ⚠️ Diusulkan | Belum ada bukti eksperimen selesai |
| Prototype web | ⚠️ Diusulkan | Disebutkan di Bab III; belum ada kode |
| Evaluasi model (SemRel2024/IndoLEM) | ⚠️ Diusulkan | Disebutkan di Bab III; belum ada hasil |

> CATATAN: Skor komparasi embedding bersifat eksploratif, bukan label kesetaraan terverifikasi (lihat `research/README.md` baris 46).
