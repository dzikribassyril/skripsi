# Panduan validasi kandidat RPS

Berkas: `research/outputs/validasi-manusia-29-rps-20261202.csv`. Ini bahan tinjauan eksploratif, bukan ground truth atau hasil validasi ahli.

## Pemilihan dan cakupan

Audit `research/data/collected_rps/llm_batch/audit-six-folders-20261202T030353Z.json` mencakup 31 dokumen: 29 memiliki output kandidat dan dua terhalang hak, tidak disertakan. Untuk 11 dokumen parsial, gunakan output yang ditunjuk `research/data/collected_rps/llm_batch/retest-partial-20261202T031401Z/manifest.json`; untuk 18 lainnya gunakan satu output berstatus `draft_requires_manual_review` dalam audit. Setiap dokumen dipilih tepat sekali. Kandidat mentah tidak dideduplikasi: 162 CPMK dan 417 SUB-CPMK, total 579 baris.

Satu dokumen terpilih, `grouped/ai/pengantar_kecerdasan_buatan_unikom.pdf`, menghasilkan nol kandidat dan karena itu tidak memiliki baris CSV. Ketiadaan kandidat bukan bukti dokumen tidak memiliki CPMK atau SUB-CPMK. Dua dokumen terhalang hak juga tidak tercakup. Semua output tetap membutuhkan pemeriksaan manusia; status draft tidak menjamin kelengkapan isi.

## Cara mengisi

1. Buka CSV UTF-8 dengan pemisah koma dan pertahankan semua kolom sebagai teks. Simpan salinan kerja, jangan timpa JSON asal.
2. Periksa setiap kandidat terhadap PDF `research/data/collected_rps/<source_file>`. `output_path` relatif terhadap direktori yang sama. `candidate_index` adalah indeks berbasis nol dalam array kandidat output, sehingga posisi kandidat tetap dapat ditelusuri meskipun isinya sama.
3. `evidence_json` mempertahankan urutan bukti, kutipan, ID blok, offset dan lokasi yang tersedia; halaman dan `rect` merujuk pada blok ekstraksi, bukan kepastian ketepatan semantik. `candidate_location_json`, `candidate_block_id` dan `candidate_evidence_quote` mempertahankan bidang kandidat asal bila tersedia. `source_provenance_json` berisi semua kecocokan hash di katalog, termasuk URL dan halaman sumber bila tercatat. Kosong berarti tidak ditemukan di katalog, bukan bukti URL tidak ada.
4. Isi `status_validasi` dengan `diterima`, `ditolak`, atau `perlu_tinjau`; isi `jenis_benar` dengan CPMK atau SUB-CPMK jika diketahui, `teks_benar` dengan teks yang benar menurut PDF, dan `catatan` untuk alasan, bagian hilang, duplikasi atau ketidakpastian. Jangan hapus baris duplikat. Simpan perubahan sebagai CSV UTF-8.

## Keamanan dan pemeriksaan

CSV ditulis dengan UTF-8 BOM dan Python `csv` dengan `newline=''`. Nilai sel yang diawali `=`, `+`, `-`, `@` setelah spasi/kontrol awal, atau diawali tab, CR, LF, diberi prefiks apostrof untuk mengurangi risiko formula saat dibuka di spreadsheet. Kutipan disimpan dalam JSON bukti; bila transformasi terjadi, hapus hanya apostrof pelindung paling awal untuk memulihkan nilai sel asli. Pada ekspor ini tidak ada sel yang memerlukan prefiks tersebut. Tetap gunakan impor sebagai teks dan jangan aktifkan formula dari sumber yang tidak dipercaya; perlindungan ini bukan jaminan untuk semua aplikasi spreadsheet.

Pemeriksaan otomatis: jumlah dan jenis 162/417/579, 29 pasangan dokumen-output unik, hash setiap PDF cocok dengan audit dan output, ID kandidat tersedia, seluruh kutipan bukti ditemukan pada blok output, serta CSV dibaca kembali sama dengan yang ditulis. Halaman dan koordinat tersedia pada seluruh entri bukti. Pemeriksaan substring bukan validasi bahwa kandidat benar, lengkap, atau relevan. Provenance URL berdasarkan hash katalog tidak ditemukan untuk 15 dari 29 dokumen; nama berkas dan grup tetap tersedia. Dokumen nol kandidat tidak bisa dinilai melalui baris CSV dan harus diperiksa langsung.
