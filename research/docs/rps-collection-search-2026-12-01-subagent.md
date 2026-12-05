# Pencarian RPS tambahan, 1 Desember 2026

Pencarian Exa mencakup algoritma pemrograman, rekayasa perangkat lunak, sistem operasi, dan pemrograman web. Dokumen sistem operasi ITS tidak disertakan. Tidak menjalankan LLM. Direktori raw tidak diubah.

## Pemeriksaan dan hasil

- `https://sindig.unesa.ac.id/robots.txt` menyatakan `User-agent: *`, `Allow: /`. Beranda menampilkan `Copyright © 2026 Sinau Digital UNESA All Rights Reserved` dan tautan syarat layanan serta privasi; tidak ditemukan izin penggunaan ulang eksplisit pada beranda. Sembilan URL yang ditemukan dicatat melalui collector; semua sembilan percobaan unduh mengembalikan HTTP 500. URL dan status tersimpan di katalog collector; tidak ada dokumen berhasil disimpan dari percobaan ini.
- `https://fikom.umi.ac.id/robots.txt` teramati HTTP 200, `User-agent: *`, `Disallow:` kosong. Dua URL RPS algoritma pemrograman dicatat; collector melaporkan `robots.txt unavailable` untuk keduanya. Tidak dilakukan bypass.
- `https://pmat.fmipa.uny.ac.id/robots.txt` teramati HTTP 200 dan memuat `Crawl-delay: 10`, tanpa larangan pada jalur PDF yang dipilih. Satu URL RPS algoritma pemrograman dicatat; collector melaporkan `robots.txt unavailable`. Tidak dilakukan bypass.
- `https://maths1.fmipa.unand.ac.id/robots.txt` dan `https://rps.gunadarma.ac.id/robots.txt` teramati HTTP 404. Tidak dilakukan fetch melalui collector karena collector mensyaratkan robots yang tersedia dan mengizinkan.
- `https://tekkom.undip.ac.id/robots.txt` menyatakan `ai-train=no,use=reference`. RPS rekayasa perangkat lunak tidak diunduh karena batas penggunaan yang terlihat.

Ketersediaan publik dan perintah `--authorize-download` bukan izin penggunaan ulang. Dedup berbasis hash collector hanya berlaku bila unduhan berhasil; pada percobaan ini tidak ada file baru untuk didedup.
