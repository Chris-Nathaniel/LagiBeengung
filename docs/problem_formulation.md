# Problem Formulation, Business Opportunity, Scope & Risk Register



## 1. Problem Statement

Mahasiswa BINUS sering membutuhkan informasi cepat terkait layanan kampus umum, seperti prosedur administrasi, kalender akademik, fasilitas, dan kontak unit terkait. Saat ini, informasi tersebut tersebar di berbagai portal dan kanal komunikasi. Akibatnya, mahasiswa membutuhkan waktu lebih lama untuk mencari jawaban yang valid, sementara staf layanan mahasiswa harus menangani volume pertanyaan dasar yang berulang.



## 2. Business & Service Opportunity (L.Obj 7.2)

Pengembangan chatbot klasifikasi *intent* berbasis Deep Learning memberikan tiga nilai tambah utama:

* **Aksesibilitas 24/7:** Mahasiswa dapat memperoleh panduan umum kapan saja tanpa bergantung pada jam operasional layanan tatap muka atau respons manual staf.

* **Efisiensi Operasional:** Pertanyaan berulang berpola standar dapat ditangani secara otomatis, sehingga staf layanan dapat berfokus pada kasus mahasiswa yang kompleks dan membutuhkan penanganan personal.

* **Konsistensi Informasi:** Respons ditarik dari basis pengetahuan terstruktur (`Datasets/binus_cs_responses.json`) yang telah diverifikasi terhadap sumber resmi BINUS, disertai mekanisme *fallback* jika tingkat keyakinan model berada di bawah ambang batas (*confidence threshold*).



## 3. Project Objectives

1. Membangun dataset bersih untuk 21 kelas *intent* layanan mahasiswa BINUS yang terbebas dari *data leakage* antar split (`train`, `val`, `test`).

2. Mengimplementasikan, melatih, dan membandingkan performa tiga arsitektur model Deep Learning (MLP, LSTM, dan IndoBERT) menggunakan skrip evaluasi dan definisi metrik yang identik (*Accuracy*, *Precision/Recall/F1 per kelas*, *Macro-F1*, *Confusion Matrix*, dan latensi inferensi).

3. Memilih model terbaik dan *confidence threshold* secara objektif berdasarkan **validation set**, lalu melaporkan performa akhir pada **test set**.

4. Mengembangkan MVP aplikasi chatbot berbasis Streamlit (`app.py`) yang terintegrasi langsung dengan `backend/chatbot_engine.py`, lolos 4 level pengujian (Unit, Integration, System, Acceptance), dan terdokumentasi secara menyeluruh.



## 4. Scope & Out of Scope

* **In Scope:** Klasifikasi *intent* teks bahasa Indonesia untuk 21 topik layanan umum mahasiswa BINUS, mekanisme *fallback* (`di_luar_topik` atau arahan hubungi staf), evaluasi komparatif 3 model, antarmuka Streamlit, serta 4 level pengujian.

* **Out of Scope:** Integrasi autentikasi akun BINUS (SSO), akses data akademik/keuangan pribadi mahasiswa, transaksi administratif langsung (seperti pengajuan cuti otomatis), serta pemisahan backend ke FastAPI/SQLite (bersifat opsional hanya setelah MVP stabil).



## 5. Constraints

* **Komputasi & Memori:** Pelatihan IndoBERT membutuhkan GPU/VRAM memadai, sementara target *deployment* gratis memiliki batas RAM yang ketat sehingga pemuatan model wajib dioptimalkan dengan `@st.cache_resource` (atau beralih ke demo lokal terdokumentasi jika memori hosting tidak mencukupi).

* **Kualitas Data:** Ukuran dataset sintetis awal (1.815 baris) relatif kecil untuk 21 kelas, sehingga rentan *overfitting* pada model non-pretrained dan menuntut validasi *seed_id* yang ketat.

* **Kepatuhan Akademik:** Seluruh metrik, hasil pengujian, dan respons UAT harus berbasis bukti aktual; penggunaan AI wajib dideklarasikan pada *AI Use Declaration Form*.



## 6. Metodologi SDLC: Agile Scrum

Tim memilih **Agile Scrum** (dikelola melalui Trello/Jira/Notion) karena pengembangan model Deep Learning bersifat eksperimental dan iteratif. Pembagian kerja ke dalam *sprint* pendek memudahkan tim menyinkronkan *dependency gate* antarperan, meninjau hasil eksperimen lebih dini, serta memantau progres untuk evaluasi Week 7 dan Week 11.



## 7. Risk Register Awal



| ID | Risiko Teridentifikasi | Dampak | Probabilitas | Strategi Mitigasi | PIC |

| :--- | :--- | :--- | :--- | :--- | :--- |

| R1 | Overfitting parah pada model baseline (temuan awal MLP: train acc 100% vs val acc 57,88%) | Tinggi | Tinggi | Evaluasi arsitektur (`GlobalAveragePooling1D`, `Dropout`, L2, `EarlyStopping`) dan audit kualitas/variasi dataset bersama Anggota 2. | Anggota 1 & 2 |

| R2 | Kebocoran data (*data leakage*) antara split `train`, `val`, dan `test` | Tinggi | Sedang | Pastikan split dikunci per `seed_id`, augmentasi hanya di `train`, serta *vectorizer/tokenizer* hanya di-fit pada data `train`. | Anggota 2 & 1 |

| R3 | Konflik dependensi dan bengkaknya ukuran instalasi karena `torch` dan `tensorflow` digabung tanpa versi di `requirements.txt` | Tinggi | Tinggi | Kunci versi paket (*pinned versions*) dan pisahkan `requirements-train.txt` dari `requirements.txt` produksi sesuai framework model terpilih. | Anggota 1, 5, 6 |

| R4 | Kehabisan RAM saat *deployment* model besar (IndoBERT) di Streamlit gratis | Sedang | Tinggi | Gunakan `@st.cache_resource`, uji konsumsi RAM bersama Anggota 5 & 6, dan siapkan rencana cadangan demo lokal terdokumentasi. | Anggota 5 & 6 |

| R5 | Keterlambatan draf laporan atau format yang tidak seragam antar 6 anggota | Sedang | Sedang | Bagikan template laporan 6 poin sejak awal dengan tenggat internal sebelum kompilasi akhir. | Anggota 1 |