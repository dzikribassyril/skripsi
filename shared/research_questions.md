# Research Questions

**Status:** Kutipan/rumusan lama diverifikasi dari manuskrip Bab I. Usulan desain baru belum direkonsiliasi atau disahkan sebagai pertanyaan penelitian.
**Sumber:** `writing/140810230071_SKRIPSI.docx`, paragraf 113–116.

---

## Pertanyaan Penelitian (Identifikasi Masalah)

**RQ1.** Bagaimana mengekstraksi dan merepresentasikan komponen RPS dari mata kuliah sejenis antarperguruan tinggi agar dapat dibandingkan secara sistematis?

**RQ2.** Bagaimana mengevaluasi kualitas RPS secara komparatif berdasarkan kesamaan dan perbedaan komponen CPMK, Sub-CPMK, bahan kajian, dan metode pembelajaran?

**RQ3.** Bagaimana menganalisis kesesuaian tingkat kognitif CPMK dan Sub-CPMK berdasarkan Revised Bloom's Taxonomy?

---

## Kandidat arah untuk analyzer baru (bukan RQ final)

Desain `research/docs/system-design/v1/` mengarah pada analisis berbasis rubrik kualitas rumusan (Layer 1), kemudian kelak koherensi internal dan perbandingan eksternal. Ini berpotensi menjadi metodologi utama tetapi belum diputuskan untuk manuskrip. Lingkup extraction/metode dalam RQ lama bertentangan dengan keputusan development terbaru; pertahankan sebagai catatan sumber manuskrip sampai revisi akademik disetujui.

## Status Jawaban per RQ lama

| RQ | Status | Bukti |
|----|--------|-------|
| RQ1 | ⚠️ Sebagian dijawab | Pipeline ekstraksi ada (`src/extraction/`); komponen teridentifikasi di `data/extracted/components.csv`. Belum ada evaluasi akurasi identifikasi resmi. |
| RQ2 | ⚠️ Eksperimen berjalan | Komparasi embedding dijalankan via Kaggle (`outputs/kaggle/5mk/`); skor bersifat eksploratif. Profil evaluasi belum disusun final. |
| RQ3 | ❌ Belum dijawab | Analisis tingkat kognitif disebutkan di Bab III sebagai rencana; tidak ada bukti eksperimen Bloom's Taxonomy selesai. |

---

## Pertanyaan Metodologis yang Belum Terselesaikan

1. **Threshold similarity**: Belum ditentukan nilai cutoff cosine similarity untuk "setara" vs "berbeda".
2. **Ground truth**: `data/processed/ground_truth_komponen_contoh.json` ada tetapi cakupannya terbatas.
3. **Evaluasi model**: Metrik evaluasi (SemRel2024, IndoLEM) disebutkan di Bab III tetapi belum ada hasil eksperimen.
4. **Bloom's Taxonomy classifier**: Pendekatan (rule-based kata kerja vs classifier) belum dikonfirmasi dalam eksperimen.
5. **Pemilihan model final**: Qwen3-Embedding-0.6B digunakan di eksperimen Kaggle, tetapi perbandingan dengan IndoBERT dan TF-IDF baseline belum selesai secara formal.

---

## Catatan Traceability

Pertanyaan penelitian di dokumen ini dirumuskan ulang dari "identifikasi masalah" di Bab I. Manuskrip tidak menggunakan framing "RQ1/RQ2/RQ3" secara eksplisit — framing tersebut ditambahkan untuk kemudahan penelusuran di workspace ini.
