# 01 — System architecture & requirements

## 1. Problem statement

RPS sejenis dapat berbeda dalam rumusan capaian, granularitas materi, struktur pemetaan, dan tingkat kognitif. Similarity tidak identik dengan kualitas. Sistem memisahkan tiga konstruk: kualitas rumusan menurut rubrik, koherensi internal, dan kesetaraan/cakupan terhadap pembanding.

## 2. Scope

| Item | Keputusan |
|---|---|
| Populasi awal | RPS S1 Informatika/serumpun, berbahasa Indonesia (istilah teknis Inggris diperbolehkan) |
| Unit analisis | CPMK, Sub-CPMK, dan materi dalam struktur nested; pasangan RPS sejenis |
| Input | JSON nested mengikuti bentuk `mata_kuliah → cpmk → sub_cpmk → materi/metode` |
| Metadata | Institusi, prodi, kode MK, SKS, semester, dan metadata dokumen; nilai tidak diketahui disimpan null |
| CPL | Belum tersedia pada schema minimum; penambahan menunggu kebutuhan Layer dan keputusan schema |
| Out of scope | OCR, extraction, component identification, NLP terhadap metode/asesmen, ketercapaian mahasiswa, penilaian seluruh CPL, ranking kampus, sertifikasi AUN-QA, rekomendasi kurikulum otomatis, integrasi OBE langsung |

Kelompok mata kuliah untuk perbandingan dikurasi manusia berdasarkan nama/deskripsi dan konteks yang tersedia; data minimum belum memuat kelompok, jenjang, prasyarat atau posisi kurikulum. Perbedaan SKS/semester diberi warning bila diketahui. Kelayakan perbandingan dikonfirmasi kurator, bukan diputuskan otomatis dari field yang tidak tersedia. Penyusunan data manual tidak boleh melengkapi materi/pemetaan yang tidak terdapat di sumber.

## 3. Arsitektur logis

```mermaid
flowchart TD
 A[Nested structured RPS JSON] --> B[Schema validator + curator confirmation]
 B --> C[(Immutable RPS revisions)]
 C --> L1[Layer 1: standards assessment]
 C --> L2[Layer 2: internal alignment]
 C --> L3[Layer 3: external comparison]
 M[Shared Qwen3-8B adapter] --> L1
 M --> L2
 M --> L3
 M --> BL[Bloom classifier]
 BL --> L2
 BL --> L3
 L1 --> R[(Versioned analysis results)]
 L2 --> R
 L3 --> R
 R --> UI[Streamlit dashboard and exports]
```

Layer 2 dan 3 tidak memerlukan skor Layer 1 sebagai input. Urutan pengembangan L1→L2→L3 adalah roadmap, bukan ketergantungan matematis. Layer 3 membutuhkan dua revisi data yang valid dan modul Bloom; boleh dijalankan meskipun RPS tidak memenuhi rubrik L1.

## 4. Architecture decision record

| ADR | Keputusan | Alasan / trade-off |
|---|---|---|
| ADR-01 | Structured input only | Mengurangi scope dan isolasi error ekstraksi; biaya kurasi manual |
| ADR-02 | Rubrik adaptasi KPT/AUN-QA/QM, skor ordinal 0–2 | Transparan, operasional; bukan skala resmi |
| ADR-03 | Qwen3-8B satu model untuk semua tugas, non-thinking, greedy | Model tetap, dapat di-host sendiri; kualitas Bahasa Indonesia domain RPS belum teruji |
| ADR-04 | Tidak memakai cosine untuk keputusan utama | Hubungan dukungan/coverage tidak identik dengan kesamaan kalimat; inferensi lebih mahal |
| ADR-05 | Full cross-product untuk pasangan dalam jenis sama; group coverage tahap kedua | Tidak kehilangan kandidat karena threshold; O(n×m), batasi pekerjaan per run |
| ADR-06 | Python modular monolith + SQLite + Streamlit | Cocok untuk skripsi single-user; bukan sistem produksi multi-tenant |
| ADR-07 | Immutable revision dan run versioning | Hasil dapat direproduksi; kebutuhan storage sedikit lebih tinggi |
| ADR-08 | Profil terpisah, bukan overall score | Menghindari bobot arbitrer dan klaim kualitas absolut |
| ADR-09 | Bukti sumber + abstention; output mesin ditandai belum tervalidasi | Menjaga keterlacakan dan mencegah klaim validasi yang tidak dilakukan |

## 5. Functional requirements

| ID | Fungsi | Fase |
|---|---|---|
| FR-01 | Impor JSON, validasi schema, preview dan simpan revisi | P1 |
| FR-02 | Kelola daftar RPS; pengelompokan mata kuliah untuk perbandingan dikelola terpisah dari JSON minimum | P1 |
| FR-03 | Jalankan L1; tampilkan structural checks dan matriks rubrik | P1 |
| FR-04 | Drill down skor, kutipan bukti, referensi kriteria, alasan | P1 |
| FR-05 | Riwayat run dan ekspor JSON/CSV | P1 |
| FR-06 | Jalankan L2 pada pasangan yang termuat dalam hierarki nested; tampilkan batas cakupan data | P2 |
| FR-07 | Profil Bloom dengan multi-action dan non-cognitive/unknown | P2 |
| FR-08 | Pilih dua RPS sejenis, perbandingan komponen, coverage dua arah, gap | P3 |
| FR-09 | Dashboard gabungan tiga layer (profil, bukan ranking) | P3 |

## 6. NFR (target implementasi, belum terukur)

- Metadata CRUD/preview lokal target <2 detik untuk dataset awal hingga 100 RPS; tidak termasuk inferensi GPU.
- Inference asynchronous terhadap UI menggunakan worker tunggal lokal; tampilkan progress jumlah unit, bukan estimasi waktu. Batas satu job aktif. Cancel kooperatif di antara panggilan model.
- Input maksimum 2 MiB JSON per RPS; 100 item CPMK, Sub-CPMK, dan materi per RPS, 10.000 pasangan total per run L3; bila lebih besar, tolak run dan minta subset eksplisit (jangan diam-diam memangkas).
- Rekam seed, model revision, prompt/rubrik version, hash data, backend dan konfigurasi. Hasil berformat JSON tervalidasi.
- Single-user lokal; bind localhost, tidak menyimpan informasi mahasiswa, tidak memanggil API eksternal secara default. Backup file SQLite dengan mekanisme backup SQLite saat tidak ada job aktif. Jika dipublikasikan, autentikasi/RBAC/TLS harus ditambahkan (di luar v1).

## 7. Struktur repo yang diimplementasikan

```text
rps-analyzer/
  docs/                     # paket spesifikasi ini
  data/fixtures/            # JSON contoh dan pengujian
  data/annotations/         # reserved for a separately authorized future validation study; not used by current analyzer
  configs/rubric_v1.yaml    # implementasi deskriptor dokumen 03
  configs/prompts/          # versioned prompt templates
  src/rps_analyzer/
    schemas/                # Pydantic models
    domain/                 # enums, aggregators, evidence
    repositories/           # SQLite/SQLAlchemy
    nlp/                    # model adapter, bloom
    layers/layer1.py
    layers/layer2.py
    layers/layer3.py
    services/               # use cases & job worker
    ui/                     # pages, state, components
  tests/unit/
  tests/integration/
  notebooks/                # smoke run tiap layer, bukan benchmark model
  app.py
  pyproject.toml
  README.md
```

Hindari business logic di Streamlit page. Notebook mengimpor modul produksi, bukan menduplikasi logika. Tambahkan FastAPI hanya jika diperlukan integrasi eksternal pada versi berikutnya.
