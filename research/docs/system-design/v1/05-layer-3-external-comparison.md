# 05 — Layer 3: External Comparative Analysis

**Release:** P3 | **Dependencies:** canonical RPS, Qwen adapter, shared Bloom module. Layer 1/2 profiles can be displayed alongside, but never used to bias matching.

## 1. Objective

Membandingkan kompetensi dan materi yang terdokumentasi pada dua RPS sejenis. Hasil adalah kesetaraan, keterkaitan, cakupan relatif dua arah dan perbedaan tuntutan kognitif. Tidak menilai universitas lebih baik/buruk. Pemilihan kelompok MK dikurasi manual, bukan masalah NLP tambahan.

## 2. Input & eligibility

- Pilih target A dan reference B dari mata kuliah berbeda universitas. Kelompok mata kuliah sejenis ditetapkan kurator di luar JSON minimum; jenjang yang tidak diketahui harus ditinjau sebelum membandingkan. Beda SKS, semester, tahun, atau program studi menjadi konteks warning.
- Bandingkan jenis sama: CPMK↔CPMK, Sub-CPMK↔Sub-CPMK, materi↔materi. Tidak CPL, metode, asesmen, atau kode/urutan item. Granularitas materi tidak tersedia pada schema minimum; interpretasi dibatasi pada teks yang tersimpan.
- Daftar kosong pada schema minimum berarti hanya tidak ada butir yang ditranskripsikan di JSON; tidak membuktikan komponen absen di dokumen sumber. Pair matrix kosong dan coverage NE untuk jenis tersebut. Jelaskan keterbatasan data.
- Materi dibandingkan sebagai string yang berada di bawah Sub-CPMK. Schema minimum tidak mengodekan granularitas atau hierarki materi internal; jangan mengklaim broad/subtopic normalization. Pertahankan duplikat. Tidak melakukan semantic dedup.

## 3. Stage 1 — full cross-product semantic classification

Untuk setiap jenis, semua pasangan A×B diklasifikasikan dengan Qwen3-8B. Tidak ada cosine threshold, embedding retrieval, Hungarian matching, atau pemaksaan 1:1. Di dataset skripsi jumlah item relatif kecil; batasi maksimum 10.000 pasangan per run. Tampilkan estimasi jumlah panggilan sebelum mulai.

| Label | CPMK/Sub-CPMK | Materi |
|---|---|---|
| SETARA | Tindakan, objek, lingkup, dan kondisi material sebanding | Topik dan cakupan substansi sebanding |
| BERKAITAN | Ada overlap substansial tetapi tindakan, lingkup atau tingkat penguasaan berbeda | Topik overlap, tetapi salah satu lebih luas/spesifik atau berbeda aspek |
| BERBEDA | Tidak ada overlap substansial dalam konteks MK | Tidak ada overlap substansial |
| NE | Informasi tidak cukup untuk membedakan | Ambiguitas/granularitas tidak cukup |
| ERROR | Inferensi gagal validasi | Status runtime, bukan label akademik |

Contoh: menjelaskan SQL vs menulis query SQL → BERKAITAN, bukan SETARA; ERD vs entity relationship modeling dapat SETARA jika lingkup sama; basis data vs normalisasi → BERKAITAN; topik unrelated → BERBEDA. Tidak boleh menganggap satu level Bloom yang sama cukup untuk kesetaraan. Label pair bersifat simetris secara konseptual; simpan satu hasil per pasangan dalam urutan canonical `(revision_key, item_id)` dan reuse ketika A/B ditukar; arah coverage disimpan terpisah.

Output pair JSON:

```json
{"left_id":"A:C1","right_id":"B:C2","label":"BERKAITAN","reason":"Objek sama, tindakan yang dituntut berbeda.","evidence":[{"item_id":"A:C1","quote":"menjelaskan SQL"},{"item_id":"B:C2","quote":"mengimplementasikan SQL"}]}
```

IDs model harus memakai ID qualified dalam run. Evidence dari kedua item untuk label yang diputuskan. `NE` boleh evidence kosong dengan alasan. Simpan matriks kategorikal, bukan skor probabilitas buatan.

## 4. Stage 2 — directional group coverage (wajib)

Kesetaraan pasangan tidak cukup untuk menangani one-to-many, many-to-one, dan many-to-many. Untuk tiap target item, ambil semua item pembanding dengan label SETARA/BERKAITAN; lakukan group coverage dengan target dan kandidat sebagai kumpulan. Jalankan A→B dan B→A. Ini mengukur apakah kompetensi/topik target tercakup pada sisi pembanding, bukan apakah kemampuannya telah dicapai.

| Label | Kriteria |
|---|---|
| FULL | Semua aspek material target tercakup secara eksplisit oleh satu atau gabungan item pembanding; untuk outcomes termasuk tindakan, objek, lingkup, kondisi material |
| PARTIAL | Sebagian aspek tercakup, tetapi sebagian belum; jangan memberi FULL hanya karena topik sama |
| NONE | Matriks pair selesai, semua pasangan target BERBEDA, atau group check mengonfirmasi tak ada cakupan material dari kandidat |
| NE | Sumber tidak memadai, ada pair NE/ERROR, kandidat ambigu atau konteks melebihi batas; tidak disimpulkan gap |
| ERROR | Group call gagal validasi |

Konservatif: bila satu pair NE/ERROR pada target → NE, kecuali terdapat minimal satu SETARA yang valid (FULL deterministik, karena ekuivalensi sudah dinilai). Jika SETARA ada → FULL dengan ID semua padanan setara, tidak perlu group call. Jika semua BERBEDA → NONE deterministik. Jika hanya BERKAITAN dan semua pair evaluable → group call. Tidak memotong kandidat. Jika input group melampaui context budget → NE `context_limit`. FULL dengan >1 supporting item dilabeli collective match; bukan klaim pasangan individual setara.

Contoh: A1 "Merancang ERD dan mengimplementasikan SQL"; B1 "Merancang ERD"; B2 "Mengimplementasikan SQL". Pair A1–B1 dan A1–B2 BERKAITAN; coverage A1 oleh {B1,B2} FULL bila seluruh aspek terpenuhi; B1 oleh A1 FULL, B2 oleh A1 FULL. Jika B2 hanya menjelaskan SQL, A1 PARTIAL. Jangan membentuk klaster ekuivalensi dengan transitivitas BERKAITAN.

Group prompt: "A adalah target, B daftar kandidat. Tentukan ketercakupan setiap aspek penting A oleh B secara kolektif. Jangan menganggap verba kognitif lebih tinggi otomatis mencakup verba lebih rendah, jangan mengisi materi yang tidak tertulis. Keluarkan JSON dan kutipan aspek target serta IDs kandidat."

```json
{"target_id":"A:C1","label":"FULL","supporting_ids":["B:C1","B:C2"],"covered_aspects":[{"target_quote":"Merancang ERD","reference_ids":["B:C1"]},{"target_quote":"mengimplementasikan SQL","reference_ids":["B:C2"]}],"missing_aspects":[],"reason":"Dua item secara kolektif mencakup kedua tindakan yang ditargetkan."}
```

Validasi ID, kutipan substring, FULL tanpa missing; PARTIAL wajib covered dan missing; NONE tanpa covered; NE dengan alasan. Untuk FULL deterministik dari SETARA, covered_aspects berisi teks target lengkap dan ID pasangan; tidak membuat alasan AI baru.

## 5. Stage 3 — aggregation and gap report

```mermaid
flowchart TD
 A[RPS A & B same group] --> B[Select comparable units]
 B --> C[Full pair classification per type]
 C --> D[Categorical matrix]
 D --> E[Coverage A by B]
 D --> F[Coverage B by A]
 E --> G[Directional gap profiles]
 F --> G
 H[Shared Bloom module] --> I[Cognitive comparison]
 D --> I
 G --> J[Comparative dashboard]
 I --> J
```

Per jenis dan arah: `full_rate = 100 × FULL/(FULL+PARTIAL+NONE)`. Laporkan PARTIAL rate dan NONE rate dengan denominator yang sama. `evaluability = (FULL+PARTIAL+NONE)/(FULL+PARTIAL+NONE+NE+ERROR)`. Null bila nol. Laporkan jumlah item original dan comparable units. Jangan menjumlahkan CPMK/Sub-CPMK/materi ke satu skor.

Interpretasi `coverage(A by B)` = bagian item A yang tercakup di B; jika 4 item A: 2 FULL, 1 PARTIAL, 1 NONE, hasil 50% FULL, 25% PARTIAL, 25% NONE. Jika B 5 item dan 4 FULL, 1 NE: FULL 100% dari 4 yang evaluable, evaluability 80%; jangan tulis 100% tanpa konteks. Cakupan tidak harus simetris.

Gap report: PARTIAL = aspek target yang belum terwakili secara penuh, NONE = tidak ditemukan padanan substansial pada referensi, NE/ERROR = belum dapat ditentukan. Sebut "potensi perbedaan cakupan yang terdokumentasi", bukan kelemahan akademik. Jangan gunakan mayoritas kampus sebagai standar normatif. Referensi kurikulum ACM/IEEE atau APTIKOM dapat menjadi modul benchmarking standar keilmuan di masa depan, bukan bagian v1.

## 6. Cognitive comparison

Untuk CPMK/Sub-CPMK saja. Ambil Bloom per action dari shared module (doc 06). Tampilkan pasangan SETARA/BERKAITAN yang bertopik terkait, beserta tindakan dan distribusi level di masing-masing RPS. Jika setiap item satu level diketahui, tampilkan `same`, `A_higher`, `B_higher`; jika multi-action, tampilkan himpunan level dan `same_set`/`different_set`, tanpa rata-rata C1–C6. Jika unknown/mixed non-cognitive, status NE. Perbandingan kognitif deskriptif, tidak menilai level tinggi lebih baik, tidak mengubah pair label secara otomatis.

## 7. Output & UX

`Layer3Result`: target_revision, reference_revision, pair_results[], coverage_results[] (direction, target_id, supporting_ids, label, covered/missing_aspects, reason), component_profiles by type and direction, bloom_distributions, cognitive_pairs, eligibility_warnings, excluded_units, findings. Tampilkan matrix filter label, side-by-side text, coverage tabs, grouped matches dan gap table. Ekspor CSV pair & coverage terpisah. Untuk ≥3 RPS, pengguna dapat menjalankan pasangan independen; overview matriks per pasangan hanya jika versi rubric/model dan snapshot kompatibel. Tidak perlu multi-RPS clustering pada v1.

## 8. Acceptance criteria

- AC-L3-01: 4×5 CPMK menghasilkan 20 pair results (termasuk NE/ERROR), no threshold.
- AC-L3-02: fixture one-to-many memberi A1 FULL tanpa mengubah dua pair BERKAITAN menjadi SETARA.
- AC-L3-03: reverse direction memakai pair yang sama, menghitung coverage berbeda sesuai target; hasil tidak diduplikasi.
- AC-L3-04: empty list is not interpreted as source absence or a curriculum gap; NE count visible.
- AC-L3-05: different universities are required; course-group suitability is curator-reviewed, SKS differences are warnings.
- AC-L3-06: coverage 2/4=50%, tidak menghitung related otomatis sebagai full; denominator nol null.
- AC-L3-07: tidak ada ranking atau keputusan kesetaraan kredit otomatis.
