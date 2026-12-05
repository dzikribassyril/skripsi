# 02 — Canonical data & persistence design (workspace v1.1)

## 1. Prinsip

Satu JSON mewakili satu mata kuliah pada satu dokumen/revisi RPS. Bentuk mengikuti data yang sudah dipakai di `research/data/processed/rps_database.json`: `mata_kuliah → cpmk → sub_cpmk → materi`. Struktur bertingkat menyatakan hubungan induk-anak tanpa tabel relasi terpisah.

Schema ini hanya merapikan representasi. Teks sumber dipertahankan, tidak dilengkapi atau dinormalisasi secara destruktif. Field `metode` boleh tetap ada sebagai data sumber, tetapi tidak dianalisis pada lingkup sistem saat ini. `materi` dan `metode` berupa daftar string, mengikuti isi lama yang setiap elemennya hanya memiliki `teks`.

## 2. Bentuk JSON kanonis minimum

```json
{
  "mata_kuliah": [
    {
      "id": "db-unpad",
      "nama": "Sistem Database I",
      "universitas": "Universitas Padjadjaran",
      "program_studi": null,
      "kode": null,
      "sks": null,
      "semester": null,
      "dokumen": {
        "judul": "Rencana Pembelajaran Semester Sistem Database I",
        "uri": null,
        "tanggal": null,
        "catatan": null
      },
      "cpmk": [
        {
          "id": "CPMK-01",
          "teks": "Mahasiswa mampu merancang dan memodelkan basis data dalam ERD.",
          "sub_cpmk": [
            {
              "id": "SUB-01",
              "teks": "Mampu merancang dan memodelkan basis data dalam ERD",
              "materi": ["Desain database dan model ERD"],
              "metode": ["Tatap muka", "Diskusi Kelompok", "Praktikum"]
            }
          ]
        }
      ]
    }
  ]
}
```

`sample-rps.json` adalah fixture sintetis schema. `research/data/fixtures/rps-perancangan-basis-data.json` adalah salinan kerja satu mata kuliah yang dipetakan dari data processed; bukan file raw atau transkripsi baru. Metadata yang tidak ada tetap null, kecuali judul dokumen wajib yang diisi dari nama mata kuliah dan dicatat sebagai asumsi.

### Field

| Field | Wajib | Ketentuan |
|---|---:|---|
| `mata_kuliah` | ya | Daftar mata kuliah; format lama multi-course dipertahankan |
| `id` mata kuliah | ya | ID internal stabil; tidak diklaim berasal dari dokumen |
| `nama`, `universitas` | ya | Teks sumber; tidak boleh kosong |
| `program_studi`, `kode`, `sks`, `semester` | tidak | Nilai `null` jika tidak diketahui; jangan menebak |
| `dokumen` | ya | Metadata dokumen sumber; object kosong tidak dipakai |
| `dokumen.judul` | ya | Judul/nama dokumen sebagaimana dikenal |
| `dokumen.uri`, `dokumen.tanggal`, `dokumen.catatan` | tidak | `null` jika tidak tersedia; tanggal ISO `YYYY-MM-DD` jika diketahui |
| `cpmk` | ya | Daftar CPMK; daftar kosong berarti belum ada butir yang dimasukkan, bukan bukti bahwa sumber tidak memilikinya |
| `id` CPMK/Sub-CPMK | ya | ID internal unik dalam jenis item yang sama pada satu mata kuliah; tidak menggantikan kode sumber |
| `teks` CPMK/Sub-CPMK | ya | Teks asli, tidak kosong/whitespace saja |
| `sub_cpmk` | ya | Daftar Sub-CPMK di bawah CPMK terkait |
| `materi`, `metode` | ya | Daftar string; boleh kosong. Kosong tidak menjelaskan apakah sumber tidak memuatnya atau belum ditranskripsi |

ID bersifat teknis. Kode yang tertulis dalam dokumen boleh ditambahkan kemudian sebagai field terpisah hanya jika diperlukan; jangan menyamakan ID internal dengan kode asli.

## 3. Status data dan validasi

Pada schema minimum ini, daftar kosong tidak cukup untuk menyimpulkan `absent`, `unknown`, atau `not applicable`. Karena itu sistem tidak memberi label ketersediaan akademik otomatis berdasarkan daftar kosong. Bila status tersebut diperlukan untuk penilaian, tambahkan setelah aturan pengumpulan datanya disepakati, tanpa mengubah teks sumber.

Validasi struktur menolak JSON yang rusak, field wajib yang hilang, ID internal duplikat dalam jenis item yang sama pada satu mata kuliah, teks CPMK/Sub-CPMK kosong, atau tipe data yang salah. Materi/metode kosong tetap valid. Kegagalan validasi adalah kesalahan input, bukan skor kualitas RPS.

Tidak ada deduplikasi otomatis. Butir dan materi berulang dipertahankan, karena pengulangan bisa bermakna. Jangan menyimpulkan relasi di luar hierarki yang memang termuat di JSON.

## 4. Relasi dan batas analisis

Relasi CPMK–Sub-CPMK ditentukan oleh posisi Sub-CPMK di dalam `cpmk`. Materi dan metode ditempatkan di bawah Sub-CPMK sebagaimana format sumber saat ini. Jika sumber mengandung pemetaan many-to-many atau hubungan yang tidak bisa direpresentasikan dengan hierarki ini, jangan membuat pasangan hasil tebakan. Catat kasus itu sebagai keterbatasan dan minta keputusan schema sebelum memasukkan data tersebut.

CPL, pemetaan CPL–CPMK, minggu, granularitas materi, label Bloom, dan referensi halaman tidak diwajibkan dalam schema minimum. Tambahkan hanya saat Layer atau kebutuhan yang disetujui memerlukannya. Label Bloom yang tertulis di materi tetap menjadi bagian teks verbatim, bukan anotasi terverifikasi.

## 5. Revisi dan penyimpanan

JSON sumber tetap berupa snapshot. Saat penyuntingan revisi diaktifkan, simpan revisi baru dan jangan menimpa snapshot lama. Untuk penyimpanan aplikasi, gunakan key revisi internal yang dibuat aplikasi dan SHA-256 atas JSON kanonis (key object terurut, UTF-8, separator konsisten; urutan array dipertahankan). Field versi/revisi internal berada pada record penyimpanan, bukan wajib ditambahkan ke JSON sumber minimum.

P0 menyimpan payload JSON sebagai satu snapshot SQLite dengan application revision ID. Hash dan waktu simpan ditunda hingga riwayat/reproduksibilitas diperlukan. Tabel run/hasil/review terpisah dari data RPS. Hasil analisis tidak ditulis kembali ke snapshot sumber. Koreksi/review disimpan terpisah.

## 6. Pemetaan dari format lama

| Format lama | Schema kanonis | Aturan |
|---|---|---|
| `mata_kuliah[].nama` | sama | Salin apa adanya |
| `mata_kuliah[].universitas` | sama | Salin apa adanya |
| metadata tambahan yang tidak ada | field metadata opsional | Isi `null`, jangan menebak |
| `cpmk[].teks` | `cpmk[].teks` | Salin apa adanya |
| `sub_cpmk[].teks` | `sub_cpmk[].teks` | Salin apa adanya |
| `materi[].teks` | `materi[]` string | Ambil nilai teks apa adanya; item kosong ditandai untuk pemeriksaan, tidak dihapus diam-diam |
| `metode[]` | `metode[]` | Salin apa adanya |
| butir tanpa ID | `id` internal | Buat deterministik berdasarkan posisi, mis. `CPMK-01`, `SUB-01`; bukan kode sumber |

Migrasi tidak mengubah `research/data/processed/rps_database.json`. Konversi data nyata dilakukan sebagai pekerjaan terpisah setelah disetujui dan diuji kesetaraan isi.
