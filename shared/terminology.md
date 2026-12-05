# Terminology

**Status:** Diverifikasi dari manuskrip Bab I–III dan dokumen penelitian.
**Bahasa:** Istilah resmi dalam Bahasa Indonesia; padanan teknis dalam Bahasa Inggris di kurung.

---

## Istilah Inti Penelitian

| Istilah | Definisi | Sumber |
|---------|----------|--------|
| **RPS** (Rencana Pembelajaran Semester) | Dokumen perencanaan pembelajaran yang mengaitkan capaian pembelajaran dengan materi, metode, dan penilaian. | Manuskrip Bab II §2.1 |
| **CPMK** (Capaian Pembelajaran Mata Kuliah) | Rumusan kemampuan yang diharapkan dicapai mahasiswa setelah menyelesaikan mata kuliah. | Manuskrip Tabel 2.1 |
| **Sub-CPMK** | Penjabaran CPMK menjadi kemampuan yang lebih spesifik dan terukur per pertemuan atau modul. | Manuskrip Tabel 2.1 |
| **Bahan Kajian** | Pengetahuan atau bidang kajian yang digunakan untuk mendukung pencapaian CPMK; mencakup topik atau uraian materi. | Manuskrip Tabel 2.1 |
| **Metode Pembelajaran** | Pendekatan yang digunakan dalam proses pembelajaran untuk mendukung mahasiswa mencapai kemampuan yang ditentukan. | Manuskrip §2.4 |
| **OBE** (Outcome-Based Education) | Pendekatan pendidikan yang berpusat pada capaian pembelajaran yang diharapkan. | Nama file dataset: `RPS-OBE` |
| **Mata kuliah sejenis** | Mata kuliah dengan nama, topik, atau ruang lingkup yang serupa di universitas berbeda (mis. Pemrograman Berorientasi Objek, Basis Data). | Manuskrip Bab I |

---

## Istilah NLP dan Teknis

| Istilah | Definisi | Sumber |
|---------|----------|--------|
| **NLP** (Natural Language Processing) | Bidang ilmu komputer yang berfokus pada pemrosesan bahasa manusia secara komputasional. | Manuskrip §2.5 |
| **Semantic Similarity** | Pengukuran tingkat kedekatan makna antara dua teks; berbeda dari pencocokan kata berbasis leksikal. | Manuskrip §2.9 |
| **Text Embedding** | Proses representasi teks ke dalam bentuk vektor numerik berdimensi tertentu. | Manuskrip §2.11 |
| **Sentence Embedding** | Representasi teks yang mengubah kalimat atau potongan teks menjadi satu vektor. | Manuskrip §2.12 |
| **Cosine Similarity** | Metode pengukuran kesamaan dua vektor berdasarkan kosinus sudut; nilai –1 hingga 1. | Manuskrip §2.10 |
| **Transformer** | Arsitektur jaringan saraf berbasis attention mechanism (Vaswani et al., 2017). | Manuskrip §2.7 |
| **BERT** | Bidirectional Encoder Representations from Transformers; model bahasa pralatih berbasis Transformer encoder. | Manuskrip §2.8 |
| **IndoBERT** | Model bahasa pralatih untuk Bahasa Indonesia (Koto et al., 2020). | Manuskrip §2.9 |
| **Qwen3-Embedding-0.6B** | Model embedding kalimat yang digunakan dalam eksperimen komparasi (via Kaggle GPU). | `research/README.md` |
| **TF-IDF** | Term Frequency–Inverse Document Frequency; baseline representasi teks berbasis statistik. | Manuskrip Bab III |
| **Curriculum Alignment** | Kesesuaian antar komponen kurikulum (capaian, materi, penilaian). | Kata kunci manuskrip |
| **Constructive Alignment** | Konsep bahwa capaian pembelajaran dan aktivitas harus dirancang saling mendukung. | Manuskrip §2.3 |

---

## Revised Bloom's Taxonomy

| Level | Kategori | Deskripsi | Contoh Kata Kerja |
|-------|----------|-----------|-------------------|
| C1 | Remember | Mengingat atau mengenali informasi | menyebutkan, mengidentifikasi |
| C2 | Understand | Memahami dan menjelaskan makna | menjelaskan, merangkum |
| C3 | Apply | Menggunakan pengetahuan pada situasi baru | menerapkan, menggunakan |
| C4 | Analyze | Menguraikan dan menentukan hubungan | menganalisis, membedakan |
| C5 | Evaluate | Membuat penilaian berdasarkan kriteria | mengevaluasi, mengkritisi |
| C6 | Create | Menghasilkan produk atau rancangan baru | merancang, mengembangkan |

> Sumber: Manuskrip Tabel 2.2.

---

## Istilah Dataset dan File

| Singkatan File | Mata Kuliah | Universitas |
|----------------|-------------|-------------|
| `pbo_unhas` | Pemrograman Berorientasi Objek | UNHAS |
| `pbo_uma` | Pemrograman Berorientasi Objek | Universitas Medan Area |
| `pbo_polmed` | Pemrograman Berorientasi Objek | Politeknik Negeri Medan |
| `pbo_unesa` | Pemrograman Berorientasi Objek | UNESA |
| `pbo_darmajaya` | Pemrograman Berorientasi Objek | IBI Darmajaya |
| `bd_telkom` | Perancangan Basis Data | IT Telkom Surabaya |
| `bd_unima` | Database Programming | UNIMA |
| `sd_gunadarma` | Sistem Database | Gunadarma |
| `sd_unhas` | — | UNHAS |
| `jk_unhas` | Jaringan Komputer | UNHAS |
| `jk_telkom` | Jaringan Komputer | IT Telkom Surabaya |
| `ai_gunadarma` | Artificial Intelligence | Gunadarma |
| `ai_unesa` | Artificial Intelligence | UNESA |

> Sumber: `research/data/raw/rps_web/pdf/`.
