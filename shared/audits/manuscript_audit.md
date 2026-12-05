# Manuscript Audit Report

**File:** `writing/140810230071_SKRIPSI.docx`
**Tanggal audit:** 2026-11-25
**Metode:** Analisis programatik via python-docx 1.2.0
**Catatan:** Template resmi Unpad dan pedoman penulisan **tidak tersedia** di workspace. Audit ini berbasis pada temuan aktual dokumen; kolom "Kondisi yang Diharapkan" mencerminkan konvensi umum skripsi Indonesia, bukan aturan Unpad terverifikasi.

---

## Ringkasan Eksekutif

| Kategori | Jumlah Isu |
|----------|------------|
| Kritis | 5 |
| Tinggi | 8 |
| Sedang | 7 |
| Rendah | 4 |
| **Total** | **24** |

---

## A. Struktur Dokumen

### AUD-001 — Abstrak berisi Lorem Ipsum
- **Bagian:** Halaman abstrak (paragraf 70–74)
- **Kondisi saat ini:** Teks abstrak diisi dengan Lorem ipsum placeholder.
- **Kondisi yang diharapkan:** Abstrak berbahasa Indonesia yang mendeskripsikan penelitian, metode, dan hasil.
- **Referensi:** Standar penulisan skripsi; Bab I manuskrip.
- **Severity:** 🔴 Kritis
- **Tindakan:** Tulis abstrak setelah Bab IV selesai.
- **Dapat diotomasi:** Tidak (memerlukan penulisan substantif)
- **Perlu persetujuan:** Ya

### AUD-002 — Abstract (Inggris) berisi Lorem Ipsum
- **Bagian:** Halaman abstract (paragraf 80–84)
- **Kondisi saat ini:** Teks abstract Inggris diisi dengan Lorem ipsum placeholder.
- **Kondisi yang diharapkan:** Abstract bahasa Inggris yang setara dengan abstrak Indonesia.
- **Severity:** 🔴 Kritis
- **Tindakan:** Tulis setelah abstrak Indonesia selesai.
- **Dapat diotomasi:** Tidak
- **Perlu persetujuan:** Ya

### AUD-003 — Daftar Pustaka Kosong
- **Bagian:** Bagian DAFTAR PUSTAKA (paragraf 315–316)
- **Kondisi saat ini:** Heading "DAFTAR PUSTAKA" ada tetapi tidak ada entri referensi.
- **Kondisi yang diharapkan:** Semua referensi yang dikutip di Bab I–III terdaftar.
- **Severity:** 🔴 Kritis
- **Tindakan:** Kumpulkan semua referensi yang dikutip; susun daftar pustaka.
- **Dapat diotomasi:** Parsial (pengumpulan referensi bisa dibantu)
- **Perlu persetujuan:** Ya

### AUD-004 — Bab IV Kosong
- **Bagian:** Bab IV (paragraf 299–300)
- **Kondisi saat ini:** Hanya ada judul "HASIL DAN PEMBAHASAN"; tidak ada konten.
- **Kondisi yang diharapkan:** Hasil eksperimen dan pembahasan lengkap.
- **Severity:** 🔴 Kritis
- **Tindakan:** Tulis setelah eksperimen selesai (Cognitive Level Analysis, evaluasi model).
- **Dapat diotomasi:** Tidak
- **Perlu persetujuan:** Ya

### AUD-005 — Bab V berisi Placeholder
- **Bagian:** Bab V (paragraf 303–313)
- **Kondisi saat ini:** Kesimpulan dan saran berisi teks titik-titik ("………..").
- **Kondisi yang diharapkan:** Kesimpulan substantif berdasarkan hasil penelitian.
- **Severity:** 🔴 Kritis
- **Tindakan:** Tulis setelah Bab IV selesai.
- **Dapat diotomasi:** Tidak
- **Perlu persetujuan:** Ya

---

## B. Pemformatan Dokumen

### AUD-006 — Dua Style Heading Berbeda untuk BAB
- **Bagian:** Seluruh dokumen
- **Kondisi saat ini:** Heading BAB menggunakan dua style berbeda: `Head1` (untuk ABSTRAK, DAFTAR ISI, DAFTAR TABEL, DAFTAR GAMBAR) dan `Heading 1` (untuk BAB I–V, DAFTAR PUSTAKA).
- **Kondisi yang diharapkan:** Satu style heading konsisten untuk seluruh bagian setingkat.
- **Referensi:** Konsistensi pemformatan Word.
- **Severity:** 🟠 Tinggi
- **Tindakan:** Konfirmasi gaya heading yang diinginkan; unifikasi style.
- **Dapat diotomasi:** Ya (dengan python-docx setelah konfirmasi)
- **Perlu persetujuan:** Ya — risiko merusak TOC dan navigasi

### AUD-007 — Style Normal (Web) Digunakan untuk Konten Bab
- **Bagian:** Bab I–III (113 paragraf)
- **Kondisi saat ini:** Konten paragraf menggunakan style `Normal (Web)` yang memiliki spacing bawaan berbeda (space_before=63500, space_after=63500, line_spacing=1.0 di definisi style).
- **Kondisi yang diharapkan:** Konten bab menggunakan style `Normal` atau style kustom yang sesuai template.
- **Severity:** 🟠 Tinggi
- **Tindakan:** Konfirmasi apakah template Unpad menggunakan style ini; bila tidak, ganti ke style sesuai template.
- **Dapat diotomasi:** Ya
- **Perlu persetujuan:** Ya

### AUD-008 — Font Style Normal Berbeda dari Konten Bab
- **Bagian:** Seluruh dokumen
- **Kondisi saat ini:** Style `Normal` mendefinisikan font Arial; paragraf konten Bab I–III (style `Normal (Web)`) menggunakan Times New Roman 12pt pada run-level.
- **Kondisi yang diharapkan:** Font konsisten; umumnya Times New Roman 12pt untuk skripsi Indonesia.
- **Severity:** 🟠 Tinggi
- **Tindakan:** Pastikan font style `Normal` dikonfigurasi ke Times New Roman 12pt sesuai template Unpad.
- **Dapat diotomasi:** Ya
- **Perlu persetujuan:** Ya (butuh template resmi untuk konfirmasi)

### AUD-009 — Margin Dokumen
- **Bagian:** Seluruh dokumen (section properties)
- **Kondisi saat ini:** Top=4.0 cm, Bottom=3.0 cm, Left=4.0 cm, Right=3.0 cm. Ukuran kertas: A4 (21.0 × 29.7 cm).
- **Kondisi yang diharapkan:** Perlu konfirmasi dengan pedoman resmi Unpad. Margin 4-3-4-3 adalah konvensi umum skripsi Indonesia.
- **Severity:** 🟡 Sedang (tidak dapat dikonfirmasi tanpa pedoman resmi)
- **Tindakan:** Verifikasi dengan template resmi Unpad.
- **Dapat diotomasi:** Ya
- **Perlu persetujuan:** Ya

### AUD-010 — Indentasi Paragraf Tidak Konsisten
- **Bagian:** Bab I–III
- **Kondisi saat ini:** Paragraf `Normal` menggunakan `first_line_indent` ~359410 EMU (~0.63 cm). Paragraf `List Paragraph` menggunakan nilai berbeda (negatif di beberapa tempat). Paragraf `Normal (Web)` menggunakan 360045 EMU.
- **Kondisi yang diharapkan:** Indentasi pertama baris konsisten (umumnya 1.27 cm = 1 tab untuk skripsi Indonesia).
- **Severity:** 🟠 Tinggi
- **Tindakan:** Standarisasi indentasi setelah template dikonfirmasi.
- **Dapat diotomasi:** Ya
- **Perlu persetujuan:** Ya

### AUD-011 — Spasi Baris Tidak Konsisten
- **Bagian:** Seluruh dokumen
- **Kondisi saat ini:** `Normal (Web)` mendefinisikan `line_spacing=1.0` tetapi paragraf konten menggunakan `line_spacing=2.0` pada level paragraf (override style). `Normal` mendefinisikan `line_spacing=1.15`.
- **Kondisi yang diharapkan:** Spasi 2.0 (double spacing) konsisten untuk isi bab; spasi berbeda mungkin untuk halaman judul, abstrak.
- **Severity:** 🟡 Sedang
- **Tindakan:** Konfirmasi dan standarisasi melalui style, bukan override per paragraf.
- **Dapat diotomasi:** Parsial
- **Perlu persetujuan:** Ya

### AUD-012 — Nama Pembimbing Belum Terisi
- **Bagian:** Lembar pengesahan, kata pengantar (paragraf 039–048, 057–060)
- **Kondisi saat ini:** Nama pembimbing, co-pembimbing, dan penguji masih berupa placeholder "…………………".
- **Kondisi yang diharapkan:** Nama lengkap, NIP, dan tanda tangan.
- **Severity:** 🟠 Tinggi (untuk pengajuan sidang)
- **Tindakan:** Isi setelah pembimbing dikonfirmasi.
- **Dapat diotomasi:** Tidak
- **Perlu persetujuan:** Ya

### AUD-013 — Tanggal Sidang Belum Terisi
- **Bagian:** Lembar pengesahan (paragraf 032)
- **Kondisi saat ini:** "pada tanggal …………."
- **Kondisi yang diharapkan:** Tanggal sidang aktual.
- **Severity:** 🟡 Sedang
- **Tindakan:** Isi setelah jadwal sidang ditetapkan.
- **Dapat diotomasi:** Tidak
- **Perlu persetujuan:** Ya

---

## C. Elemen Akademik

### AUD-014 — Gambar Hanya Berupa Placeholder Teks
- **Bagian:** Bab II–III (paragraf 191, 196, 201, 206, 216, 237, 257, 280)
- **Kondisi saat ini:** Gambar dideskripsikan sebagai teks ("Gambar 2.1 Konsep analisis kualitas RPS") tanpa gambar aktual terpasang.
- **Kondisi yang diharapkan:** Gambar aktual disisipkan dengan caption terformat.
- **Severity:** 🟠 Tinggi
- **Tindakan:** Buat/ekspor gambar dari penelitian, sisipkan ke dokumen.
- **Dapat diotomasi:** Tidak (memerlukan gambar aktual)
- **Perlu persetujuan:** Ya

### AUD-015 — Caption Tabel Menggunakan Style Berbeda
- **Bagian:** Bab II (paragraf 174, 241)
- **Kondisi saat ini:** Caption tabel "Tabel 2.1" dan "Tabel 2.2" ditulis sebagai paragraf teks biasa di atas/bawah tabel, bukan menggunakan style `Caption` resmi Word secara konsisten. Hanya 1 paragraf yang menggunakan style `Caption`.
- **Kondisi yang diharapkan:** Semua caption tabel menggunakan style `Caption` untuk auto-numbering dan daftar tabel otomatis.
- **Severity:** 🟡 Sedang
- **Tindakan:** Konversi semua caption ke style `Caption`.
- **Dapat diotomasi:** Ya
- **Perlu persetujuan:** Ya

### AUD-016 — Tabel Menggunakan Style "Normal Table" Default
- **Bagian:** 3 tabel di dokumen
- **Kondisi saat ini:** Semua tabel menggunakan style `Normal Table` (style default Word).
- **Kondisi yang diharapkan:** Style tabel sesuai template Unpad (jika ada style kustom).
- **Severity:** 🟡 Sedang (tidak bisa dikonfirmasi tanpa template)
- **Tindakan:** Verifikasi dengan template resmi.
- **Dapat diotomasi:** Ya
- **Perlu persetujuan:** Ya

### AUD-017 — Persamaan Matematika Ditulis sebagai Teks Unicode
- **Bagian:** Bab II (paragraf 230) dan Bab III (paragraf 271, 285)
- **Kondisi saat ini:** Formula cosine similarity ditulis sebagai teks Unicode biasa (menggunakan karakter ∑, √, subscript). Ada duplikasi formula yang sama di Bab II dan III.
- **Kondisi yang diharapkan:** Persamaan menggunakan Word Equation Editor (OMML) untuk tampilan konsisten dan aksesibel. Duplikasi perlu dihilangkan atau diacu silang.
- **Severity:** 🟡 Sedang
- **Tindakan:** Konversi ke Word Equation; hapus duplikasi.
- **Dapat diotomasi:** Tidak (konversi ke equation memerlukan Word GUI)
- **Perlu persetujuan:** Ya

### AUD-018 — Daftar Isi Belum Terhubung dengan Heading
- **Bagian:** DAFTAR ISI (paragraf 86–89)
- **Kondisi saat ini:** Area daftar isi menggunakan style `Head1` (4 paragraf kosong); kemungkinan belum ada field TOC yang ter-generate atau hanya placeholder manual.
- **Kondisi yang diharapkan:** Daftar isi otomatis Word (field TOC) yang ter-generate dari heading.
- **Severity:** 🟠 Tinggi
- **Tindakan:** Generate/update TOC menggunakan field TOC Word setelah heading distandarisasi.
- **Dapat diotomasi:** Parsial (memerlukan Word untuk update field)
- **Perlu persetujuan:** Ya

---

## D. Kualitas Penulisan Akademik

### AUD-019 — Kata Kunci Mencakup Istilah Belum Terverifikasi
- **Bagian:** Abstrak (paragraf 74, 84)
- **Kondisi saat ini:** Kata kunci menyertakan "Curriculum Alignment" yang ada di latar belakang tetapi bukan fokus metodologi utama; "Bloom's Taxonomy" disebutkan sebagai kata kunci padahal analisis kognitif belum diimplementasi.
- **Kondisi yang diharapkan:** Kata kunci mencerminkan kontribusi aktual penelitian.
- **Severity:** 🟡 Sedang
- **Tindakan:** Revisi kata kunci setelah penelitian selesai.
- **Dapat diotomasi:** Tidak
- **Perlu persetujuan:** Ya

### AUD-020 — Duplikasi Definisi Cosine Similarity
- **Bagian:** Bab II §2.10 dan Bab III §3.4.1
- **Kondisi saat ini:** Formula cosine similarity didefinisikan dua kali dengan teks yang hampir identik.
- **Kondisi yang diharapkan:** Definisi di Bab II; Bab III mengacu silang ke Bab II.
- **Severity:** 🟡 Sedang
- **Tindakan:** Hapus duplikasi di Bab III; ganti dengan referensi ke Bab II.
- **Dapat diotomasi:** Tidak (perlu pertimbangan editorial)
- **Perlu persetujuan:** Ya

### AUD-021 — Sub-judul "Eksperimen dan Analisis Model" Tanpa Nomor Subbab
- **Bagian:** Bab III (paragraf 290–291)
- **Kondisi saat ini:** "Eksperimen dan Analisis Model" muncul sebagai paragraf biasa dengan style `Normal` dan `Heading 1` kosong, tidak diformat sebagai subbab bernomor.
- **Kondisi yang diharapkan:** Sub-subbab bernomor konsisten (mis. 3.4, 3.5).
- **Severity:** 🟡 Sedang
- **Tindakan:** Format ulang sebagai heading subbab yang tepat.
- **Dapat diotomasi:** Parsial
- **Perlu persetujuan:** Ya

### AUD-022 — Prototype Web Disebutkan di Bab III Tanpa Implementasi
- **Bagian:** Bab III (paragraf 296–297)
- **Kondisi saat ini:** Prototype web disebutkan sebagai bagian metodologi tetapi tidak ada kode implementasi di workspace.
- **Kondisi yang diharapkan:** Implementasi ada sebelum Bab IV ditulis, atau bagian ini direvisi sebagai rencana.
- **Severity:** 🟠 Tinggi (inkonsistensi metodologi–implementasi)
- **Tindakan:** Implementasikan prototype ATAU revisi narasi menjadi "akan dikembangkan".
- **Dapat diotomasi:** Tidak
- **Perlu persetujuan:** Ya

### AUD-023 — Core Property Author Menunjukkan "jrejito"
- **Bagian:** Core properties dokumen
- **Kondisi saat ini:** `author` properti dokumen Word adalah "jrejito" (kemungkinan pembimbing).
- **Kondisi yang diharapkan:** Author seharusnya peneliti atau kosong sesuai konvensi.
- **Severity:** 🔵 Rendah
- **Tindakan:** Update core properties dokumen.
- **Dapat diotomasi:** Ya
- **Perlu persetujuan:** Konfirmasi terlebih dahulu

### AUD-024 — Field Code Minimal (1 Field)
- **Bagian:** Paragraf 99 (table of figures) dan 101
- **Kondisi saat ini:** Hanya 1 field code terdeteksi. Daftar Gambar, Daftar Tabel, TOC belum menggunakan field otomatis Word.
- **Kondisi yang diharapkan:** Daftar isi, daftar tabel, daftar gambar menggunakan field otomatis.
- **Severity:** 🔵 Rendah (saat ini bab masih belum lengkap)
- **Tindakan:** Generate field otomatis setelah seluruh konten selesai.
- **Dapat diotomasi:** Parsial
- **Perlu persetujuan:** Ya

---

## Ringkasan per Komponen

| Komponen | Status | Catatan |
|----------|--------|---------|
| Ukuran kertas (A4) | ✅ | 21.0 × 29.7 cm |
| Margin | ✅ Kemungkinan | 4-3-4-3 cm (perlu konfirmasi template) |
| Font Times New Roman 12pt | ⚠️ | Digunakan di run-level; style `Normal` mendefinisikan Arial |
| Spasi 2.0 | ✅ Sebagian | Diterapkan di level paragraf; inkonsistensi dengan definisi style |
| Heading BAB | ⚠️ | Dua style berbeda (Head1 & Heading 1) |
| Judul penelitian | ✅ | Lengkap |
| Abstrak | ❌ | Lorem ipsum |
| Daftar Isi | ⚠️ | Belum ada field TOC otomatis |
| Daftar Tabel/Gambar | ⚠️ | Minimal field |
| Nomor halaman | ⚠️ | Tidak diperiksa (butuh Word GUI) |
| Caption tabel/gambar | ⚠️ | Inkonsisten |
| Gambar | ❌ | Hanya placeholder teks |
| Persamaan | ⚠️ | Teks Unicode, bukan Word Equation |
| Sitasi in-text | ⚠️ | Tidak ada field sitasi dinamis yang terdeteksi |
| Daftar Pustaka | ❌ | Kosong |
| Bab IV | ❌ | Belum ada konten |
| Bab V | ❌ | Placeholder |
