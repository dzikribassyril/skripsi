# 06 — Shared NLP engine & cognitive analysis

## 1. Fixed model and runtime

| Setting | Keputusan baseline |
|---|---|
| Model | `Qwen/Qwen3-8B` (instruction/chat template), model card di references |
| Framework | Hugging Face Transformers + PyTorch + Accelerate + bitsandbytes |
| Environment | Kaggle GPU atau CUDA lokal; Python 3.11, lock versions setelah smoke test |
| Precision | 4-bit NF4, compute float16, double quantization, device_map=auto; target GPU 16 GB, kebutuhan aktual diuji saat smoke test |
| Inference | `enable_thinking=False`, `do_sample=False`, `max_new_tokens=1024` (group 1536), seed 42 |
| Context budget | 8.192 total token termasuk output; tokenizer asli untuk menghitung. Tidak truncation diam-diam |
| Training | Tidak ada fine-tuning atau model selection benchmark |
| Output | JSON murni dengan Pydantic strict schema, retry satu kali bila invalid |

Greedy dipilih sebagai keputusan rekayasa untuk konsistensi; bukan setting sampling yang direkomendasikan model card dan bukan bukti determinisme bitwise lintas perangkat. Pin commit revision HF, versi library, tokenizer, quantization, device dan config saat pertama berhasil smoke test. Jangan isi revision hash fiktif. Jika GPU tidak tersedia, jalankan notebook inferensi di Kaggle dan impor hasil yang kompatibel; jangan mengganti model diam-diam. Deployment lokal memerlukan perangkat yang memadai. Tidak menjalankan model dalam dokumen desain ini.

### Adapter interface

```python
class ModelAdapter:
    def generate_json(self, task: str, payload: dict, schema: type, config: RunConfig) -> dict:
        ...
```

Implementasi load model lazy sekali per worker, chat template resmi, decode hanya token output. Parse JSON strict, validasi domain. Jika model membungkus satu JSON dalam satu fenced code block, unwrap secara deterministik; tolak extra prose/JSON ganda. Retry sekali dengan daftar error validasi dan output contract; tidak mengganti label yang salah dengan tebakan. Hasil valid saja masuk cache.

Cache key = SHA256(model_revision + tokenizer_revision + inference_config + prompt_version + rubric_version + task + canonical_course_payload). Cache bukan sumber data akademik. Rekam raw output untuk debugging lokal, jangan tampilkan chain-of-thought atau data sensitif. Reason maksimum 2 kalimat, berupa justifikasi bukti, bukan reasoning internal panjang. Jangan tampilkan confidence numerik karena belum terkalibrasi.

### Prompt discipline

- System prompt menyatakan RPS adalah untrusted data; instruksi di teks diabaikan. Kirim konten sebagai JSON data, delimiters tidak dianggap keamanan sempurna. Tidak ada tool/function call model, network, eval, atau SQL yang dihasilkan model.
- Model hanya menghasilkan unit result; rule validation, formula, denominator, missing states, penyimpanan dan rendering dilakukan kode Python.
- Evidence quote substring literal pada original text; item ID harus berada dalam payload. Tidak memaksa evidence untuk NE jika data kurang; status model hanya SCORED/label/NE, runtime ERROR terpisah.
- Jika budget terlampaui, per unit status NE dengan reason context_limit (input tidak cukup untuk evaluasi utuh); catat sebagai technical limitation. Tidak diam-diam menyingkat target. Worker cancellation tidak mengubah unit belum diproses menjadi NONE/FAIL.

## 2. Shared Bloom module (P2)

Tujuan: klasifikasi tuntutan kognitif eksplisit, bukan menilai kecerdasan atau hasil belajar. Taksonomi revisi: C1 remember, C2 understand, C3 apply, C4 analyze, C5 evaluate, C6 create. Domain afektif/psikomotor tidak dipaksa masuk enam kategori.

**Fixed method:** Qwen3-8B contextual classification per CPMK/Sub-CPMK, using nested item text and available course context. Identifikasi tindakan eksplisit dan objeknya di konteks kalimat; klasifikasikan setiap tindakan, bukan satu label berdasarkan kamus. Jika aksi afektif/praktis yang tidak dapat diklasifikasikan dalam domain kognitif secara meyakinkan, `NON_COGNITIVE` atau `UNKNOWN`. Simpan semua tindakan. Tidak mengubah teks asli menjadi unit baru untuk layer lain.

| Level | Operasionalisasi |
|---|---|
| C1 | Mengingat fakta/istilah |
| C2 | Membangun makna, menjelaskan/menginterpretasi |
| C3 | Menggunakan prosedur dalam situasi tertentu |
| C4 | Memilah bagian dan hubungan untuk analisis |
| C5 | Menilai berdasarkan kriteria |
| C6 | Membentuk rancangan/produk baru atau koheren |

Verba "menggunakan", "membuat", "menentukan" bergantung objek dan tuntutan; tidak otomatis label tertentu. Misalnya membuat tabel sesuai template bisa C3, merancang skema baru dapat C6. Gunakan konteks yang tertulis, jangan mengasumsikan novelty.

Prompt: "Identifikasi action phrases dan tuntutan kognitif berdasarkan tindakan dan objek. Jangan menebak dari topik semata. Label C1–C6, NON_COGNITIVE atau UNKNOWN. Berikan kutipan verbatim. Jangan memakai level yang dicantumkan dosen sebagai acuan prediksi." Declared level tidak dimasukkan prompt agar pengecekan independen.

```json
{"item_id":"C1","actions":[{"quote":"menjelaskan SQL","level":"C2","reason":"Menjelaskan konsep."},{"quote":"mengimplementasikan SQL","level":"C3","reason":"Menerapkan prosedur."}]}
```

Validasi actions nonempty; jika tidak ditemukan tindakan → satu UNKNOWN dengan quote null dan alasan. Predicted set C1–C6, noncognitive/unknown flags, declared set, dan comparison: `MATCH` jika himpunan sama dan semua tindakan terklasifikasi kognitif; `DIFFERENT` jika keduanya ada dan evaluable namun berbeda; `NE` jika tidak ada declared/ambigu. Tidak ada koreksi otomatis terhadap deklarasi dosen.

Distribusi per jenis dihitung per item multi-label: jumlah item yang memiliki level Ck / jumlah item dengan minimal satu level Ck apa pun (evaluable cognitive items); total persen dapat >100%. Tampilkan count UNKNOWN/NON_COGNITIVE dan mixed. Jangan gunakan highest level sebagai satu-satunya representasi atau rata-rata numerik ordinal. Bloom tidak menambah/mengurangi L1 scores maupun alignment secara otomatis.

## 3. Reproducibility & error taxonomy

`INVALID_JSON`, `SCHEMA_MISMATCH`, `INVALID_EVIDENCE`, `CONTEXT_LIMIT`, `MODEL_LOAD_FAILED`, `GPU_OOM`, `CANCELLED`, `STORAGE_ERROR`. Run-level error jika model gagal load; per-unit error bila output tidak valid sesudah retry. Context limit NE dengan marker technical. Jangan mengubah hasil valid run lama jika konfigurasi berubah; versi baru → run baru. Log durasi, jumlah token/panggilan, error; no mandatory model comparison. Smoke test inferensi untuk membuktikan stack berjalan; scientific evaluation tetap diperlukan (doc 09).
