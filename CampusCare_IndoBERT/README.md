# CampusCare Bot · IndoBERT

CampusCare membantu mahasiswa BINUS mencari panduan tentang KRS, pembayaran, akun, beasiswa, dan layanan kampus lainnya. IndoBERT mengenali **21 intent** atau maksud pertanyaan. FastAPI mengambil jawaban dari [basis pengetahuan tim](../Datasets/binus_cs_responses.json) dan menampilkan hasilnya di antarmuka web.

Aplikasi berjalan lokal di CPU. Tim cukup mengunduh model yang sudah dilatih satu kali. Tidak perlu menjalankan notebook, memasang TensorFlow, atau menyiapkan server frontend terpisah.

## Menjalankan aplikasi yang sudah terpasang

Buka PowerShell di folder utama `LagiBeengung` yang berisi `CampusCare_IndoBERT`, `Models`, dan `Datasets`. Jika baru pertama kali menggunakan aplikasi, ikuti [instalasi awal](#instalasi-awal).

```powershell
.\.venv\Scripts\python.exe -B -u .\CampusCare_IndoBERT
```

Tunggu pesan `IndoBERT siap | 21 intent | CPU`. Browser akan membuka [halaman chat](http://127.0.0.1:8000/). Biarkan terminal aktif selama aplikasi digunakan. Tekan **Ctrl+C** untuk menghentikan server.

## Instalasi awal

### 1. Siapkan source code dan Python

Panduan ini menggunakan Windows PowerShell dan Python 3.12. Tim menjalankan aplikasi dengan Python 3.12.4. Gunakan salinan [repositori LagiBeengung](https://github.com/Chris-Nathaniel/LagiBeengung) yang memuat folder `CampusCare_IndoBERT`. Jika sudah punya salinannya, buka folder utama di VS Code dan lewati perintah clone.

```powershell
git clone https://github.com/Chris-Nathaniel/LagiBeengung.git
Set-Location -LiteralPath .\LagiBeengung
```

Jika folder aplikasi belum ada di `main` dan tim sudah menerbitkan branch `feat/chatbot-engine`, gunakan `git switch feat/chatbot-engine` pada hasil clone baru.

Jalankan semua perintah berikut dari folder utama repositori. Jika sudah memiliki `.venv` Python 3.12 untuk proyek ini, lewati pembuatan environment.

```powershell
py -3.12 -m venv .venv
```

Pasang dependensi dari [requirements aplikasi](requirements.txt). Perintah ini langsung memakai interpreter di dalam `.venv` sehingga aktivasi manual tidak diperlukan.

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\CampusCare_IndoBERT\requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

Pastikan instalasi selesai tanpa error dan pemeriksaan menampilkan `No broken requirements found.`

### 2. Unduh model dari Google Drive

Buka **[folder model IndoBERT milik tim](https://drive.google.com/drive/folders/10lGTA6AsDem5MQH4BGHsVgDLPJ-zV-L8)** dengan akun yang sudah diberi akses. Jika akses ditolak, hubungi pemilik folder.

Unduh file **`CampusCare_IndoBERT_Model_20261217_041214.zip`** berukuran sekitar **442,17 MiB**. Pilih file ZIP itu sendiri. Mengunduh seluruh folder dapat menghasilkan arsip tambahan dengan nilai SHA256 berbeda.

### 3. Periksa ZIP dan pasang model

Jika model ini sudah tersedia di `Models\indobert_intent_model` dan berfungsi, lewati ekstraksi. Untuk instalasi baru, jalankan blok berikut sekaligus. Saat PowerShell meminta lokasi file, tempel path lengkap ZIP dari **Copy as path** di File Explorer.

```powershell
& {
    $ErrorActionPreference = "Stop"
    $zip = (Read-Host "Tempel path lengkap ZIP model").Trim().Trim('"')
    $expected = "1bff48c1251f9072ee21c229867ffd7dba1cc23d2fb2b051b0b607d8482b5688"
    $target = ".\Models\indobert_intent_model"

    if (-not (Test-Path -LiteralPath ".\CampusCare_IndoBERT\__main__.py" -PathType Leaf)) {
        throw "Buka PowerShell dari folder utama LagiBeengung."
    }
    if (-not (Test-Path -LiteralPath $zip -PathType Leaf)) {
        throw "File ZIP tidak ditemukan. Periksa kembali lokasi unduhan."
    }
    if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) {
        throw "SHA256 berbeda. Ekstraksi dibatalkan. Periksa nama file dan unduh ulang ZIP asli."
    }
    if (Test-Path -LiteralPath $target) {
        throw "Folder model sudah ada. Periksa isinya sebelum mengganti model."
    }

    Expand-Archive -LiteralPath $zip -DestinationPath (Get-Location).Path

    $required = @(
        "config.json",
        "label_mapping.json",
        "model.safetensors",
        "tokenizer.json",
        "tokenizer_config.json"
    )
    foreach ($name in $required) {
        $path = Join-Path $target $name
        if (-not (Test-Path -LiteralPath $path -PathType Leaf) -or (Get-Item -LiteralPath $path).Length -eq 0) {
            throw "File model hilang atau kosong di $path"
        }
    }
    Write-Host "SHA256 cocok. Lima file model siap digunakan."
}
```

ZIP sudah memuat jalur `Models/indobert_intent_model/`. Ekstraksi dilakukan di folder utama repositori agar jalur tersebut tidak terduplikasi. Simpan ZIP di luar repositori. Folder model dikecualikan dari Git melalui `.gitignore`.

### 4. Buka chatbot

```powershell
.\.venv\Scripts\python.exe -B -u .\CampusCare_IndoBERT
```

Ketik **Bagaimana cara mengajukan beasiswa?** di [halaman chat](http://127.0.0.1:8000/). Periksa jawaban serta bagian **Deteksi Terakhir**. Untuk pertanyaan ini, intent yang diharapkan adalah `beasiswa`. Jangan masukkan kata sandi, kode OTP, atau data pribadi.

## Verifikasi dan pengujian

Biarkan server berjalan. Buka terminal PowerShell kedua di folder utama repositori.

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/health"
.\.venv\Scripts\python.exe -B .\CampusCare_IndoBERT\tests\test_api.py -v
```

Saat siap, server melaporkan `status = ok`, `name = IndoBERT`, `num_labels = 21`, dan `device = cpu`. Target pengujian adalah `Ran 3 tests` dan `OK`. [Tes integrasi](tests/test_api.py) memeriksa kesiapan server, format jawaban kedua endpoint prediksi, dan penolakan input yang tidak valid. Akurasi klasifikasi perlu dinilai terpisah dengan data uji berlabel.

## API dan perilaku chatbot

| Metode | Rute                                      | Kegunaan                                    |
| ------ | ----------------------------------------- | ------------------------------------------- |
| GET    | [`/`](http://127.0.0.1:8000/)             | Antarmuka chat                              |
| GET    | [`/health`](http://127.0.0.1:8000/health) | Status model dan ambang confidence          |
| POST   | `/chat`                                   | Prediksi intent dan jawaban untuk antarmuka |
| POST   | `/predict`                                | Fungsi dan format yang sama dengan `/chat`  |
| GET    | [`/docs`](http://127.0.0.1:8000/docs)     | Swagger UI untuk mencoba API                |

Contoh permintaan dari terminal kedua saat server aktif di port 8000

```powershell
$body = @{ text = "Bagaimana cara mengajukan beasiswa?" } | ConvertTo-Json
Invoke-RestMethod -Uri "http://127.0.0.1:8000/chat" -Method Post -ContentType "application/json" -Body $body
```

`text` wajib diisi, maksimal 1.000 karakter, dan harus tetap berisi teks setelah dibersihkan. Kolom opsional `model` menerima `transformer` atau `indobert`. Keduanya memakai IndoBERT yang sama. Respons API menggunakan `model = transformer` dan menyertakan `intent`, `kategori`, `confidence`, `respons`, `fallback`, `reason`, dan `threshold`.

[FastAPI](backend/main.py) memuat satu [mesin inferensi](backend/engine.py) saat server dimulai. Mesin memeriksa kecocokan 21 label dengan basis pengetahuan, memuat model lokal ke CPU, lalu menjalankan satu prediksi untuk memeriksa bentuk keluaran. Setiap pesan diubah ke huruf kecil, dibersihkan dari tag HTML dan spasi berlebih, lalu dibatasi hingga 128 token. Model berjalan dalam mode evaluasi dengan `torch.inference_mode()`.

| Kondisi                                               | Jawaban                                 | Nilai `reason`   |
| ----------------------------------------------------- | --------------------------------------- | ---------------- |
| Confidence di bawah ambang                            | Meminta pengguna memperjelas pertanyaan | `low_confidence` |
| Confidence mencapai ambang dan intent `di_luar_topik` | Menjelaskan cakupan layanan             | `out_of_scope`   |
| Confidence mencapai ambang untuk intent lainnya       | Mengambil jawaban sesuai intent         | `null`           |

Ambang awal **0,50** belum dikalibrasi. Variabel lingkungan `INDOBERT_THRESHOLD` menerima angka 0 sampai 1 sebelum server dimulai. Saat `fallback` aktif, kolom `intent` dan `confidence` tetap menunjukkan prediksi teratas. Skor tinggi masih bisa salah, misalnya ketika model menafsirkan “dadah” sebagai sapaan.

Jawaban berisi panduan umum. Informasi yang belum tersedia, seperti tautan dan kontak, ditampilkan sebagai arahan ke kanal resmi kampus. Chatbot tidak memeriksa akun mahasiswa atau meneruskan percakapan ke petugas.

## Jika aplikasi belum berjalan

| Gejala                        | Tindakan                                                                                                                                                                                                  |
| ----------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `py` tidak dikenali           | Jika `python --version` menunjukkan Python 3.12, gunakan `python -m venv .venv`.                                                                                                                          |
| File model hilang atau kosong | Periksa kelima file di `Models\indobert_intent_model`. Gunakan satu paket model yang sama dan pastikan folder `Models` tidak bertingkat dua.                                                              |
| Label tidak cocok             | Cocokkan versi model dan `Datasets\binus_cs_responses.json`. Keduanya harus memuat 21 nama intent yang sama.                                                                                              |
| Port 8000 sudah digunakan     | Jalankan `.\.venv\Scripts\python.exe -B -u .\CampusCare_IndoBERT --port 8001`. Untuk tes, atur `$env:CAMPUSCARE_TEST_URL = "http://127.0.0.1:8001"` di terminal kedua dan sesuaikan port pada URL manual. |
| Halaman tidak terhubung       | Buka alamat yang dicetak server. FastAPI melayani frontend dan API bersama, sehingga membuka file HTML langsung tidak diperlukan.                                                                         |
