# Intent-Based Chatbot for BINUS Student Support Services

Proyek Assessment of Learning (AOL) mata kuliah **Deep Learning (COSC6051001)** yang mengembangkan chatbot berbasis klasifikasi *intent* untuk membantu mahasiswa BINUS mengakses informasi dan panduan layanan kampus secara cepat dan konsisten.

## Batasan Cakupan
Chatbot ini berfokus pada **informasi dan panduan umum layanan mahasiswa BINUS** (seperti prosedur administrasi umum, fasilitas, dan layanan kemahasiswaan). Sistem **tidak** mengakses data pribadi yang memerlukan autentikasi seperti nilai, jadwal kuliah pribadi, atau tagihan individu.

## Arsitektur MVP (Single-App Streamlit)
Untuk menjaga stabilitas memori (RAM) dan memudahkan *deployment*, MVP dibangun sebagai satu aplikasi Streamlit yang memanggil modul engine Python secara langsung tanpa server API terpisah:

```text
Pengguna
   |
   v
Streamlit UI (app.py)                      [Anggota 6]
   |  (memanggil fungsi Python langsung + @st.cache_resource)
   v
Chatbot Engine (backend/chatbot_engine.py) [Anggota 5]
   |- preprocessing / tokenizer sesuai model terpilih
   |- pemuatan model terpilih + prediksi intent
   |- confidence threshold (dari val set) & mekanisme fallback
   |- response lookup -> Datasets/binus_cs_responses.json
```

## Pembagian Peran Tim (6 Orang)

| Anggota | Nama | Peran Utama | File / Folder Utama |
| :--- | :--- | :--- | :--- |
| Anggota 1 | Evan Febrian Atmadja | MLP Development, Unit Test, PM & Docs Coordinator | `Models/train-mlp.ipynb`, `tests/test_preprocessing.py`, `README.md`, `docs/` |
| Anggota 2 | Dillend | Data Engineering, NLP Preprocessing & Data Quality | `Datasets/`, `helper.py` |
| Anggota 3 | Gibran | LSTM Development, Baseline & Evaluation Script | `Models/train-LSTM.ipynb`, `Models/eval_compare.py` |
| Anggota 4 | TBD (Konfirmasi Tim) | IndoBERT Development, Research Foundation & Comparison | `Models/train-transformer.ipynb` |
| Anggota 5 | Kenzen | Chatbot Engine, Thresholding, Fallback & Integration Test | `backend/chatbot_engine.py`, `tests/test_integration.py` |
| Anggota 6 | Russel | Streamlit UI, System Testing, UAT & Deployment | `app.py`, `tests/uat_checklist.md` |

## Struktur Repositori

```text
LagiBeengung/
├── Datasets/                  # Generator dataset, CSV 21 intent, dan response JSON
├── Models/                    # Notebook training (MLP, LSTM, IndoBERT) & eval_compare.py
├── backend/                   # Modul chatbot_engine.py (MVP)
├── docs/                      # Problem formulation, risk register, template laporan
├── tests/                     # Unit test, integration test, dan UAT checklist
├── helper.py                  # Fungsi preprocessing teks untuk pipeline MLP/LSTM
├── app.py                     # Aplikasi utama Streamlit (MVP)
├── requirements.txt           # Daftar dependensi Python
└── README.md                  # Dokumentasi utama repositori
```

## Panduan Instalasi & Pengujian Lokal

1. Clone repositori dan masuk ke direktori proyek:
   ```bash
   git clone https://github.com/Chris-Nathaniel/LagiBeengung.git
   cd LagiBeengung
   ```
2. Buat dan aktifkan *virtual environment*:
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```
3. Instal dependensi proyek:
   ```bash
   pip install -r requirements.txt
   ```
4. Jalankan pengujian otomatis (*Unit Test* dan *Integration Test*):
   ```bash
   pytest -v
   ```
5. Jalankan aplikasi Streamlit (setelah `app.py` dan artefak model tersedia):
   ```bash
   streamlit run app.py
   ```

## Aturan Kolaborasi GitHub
1. Dilarang melakukan *push* langsung ke branch `main`.
2. Gunakan *feature branch* sesuai peran (misalnya `feat/mlp-docs`, `feat/dataset-eda`, `fix/lstm-eval`, `feat/indobert`, `feat/chatbot-engine`, `feat/streamlit-deploy`).
3. Tulis pesan *commit* yang deskriptif dan jelas.
4. Lakukan *Pull Request* dengan minimal satu *peer review* sebelum melakukan *merge* ke `main`.
5. Catat seluruh penggunaan alat bantu AI pada *AI Use Declaration Form*.