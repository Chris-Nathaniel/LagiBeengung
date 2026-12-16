# Template Kontribusi Laporan Teknis (Wajib Diisi Tiap Anggota)



Seluruh anggota menyerahkan draf bagiannya kepada Koordinator Dokumentasi (Anggota 1) menggunakan format 6 poin berikut. Seluruh angka, grafik, tangkapan layar, dan log pengujian **wajib berasal dari eksekusi aktual**.



## Format 6 Poin

1. **Tujuan:** Apa target spesifik dari modul atau eksperimen yang dikerjakan?

2. **Metode / Implementasi:** Jelaskan arsitektur, alur kerja, konfigurasi *hyperparameter*, atau rancangan uji yang diterapkan.

3. **Tools:** Sebutkan library beserta versinya, framework, dan platform yang dipakai.

4. **Hasil & Bukti:** Sertakan tabel metrik aktual, grafik *accuracy/loss*, *confusion matrix*, *screenshot* UI, tautan *commit*, atau log hasil tes.

5. **Kendala & Solusi:** Jelaskan *bug*, error, atau keterbatasan yang ditemui dan cara menyelesaikannya secara konkret.

6. **Kesimpulan:** Ringkas temuan utama berdasarkan data aktual yang diperoleh.



## Checklist Bahan Minimum per Anggota

* **Anggota 1 (Evan):** Problem formulation, objectives, scope, constraints, alasan SDLC, timeline, risk register, hasil tuning MLP, bukti Unit Test (`test_preprocessing.py`), kompilasi akhir & AI Use Declaration Form.

* **Anggota 2 (Dillend):** Tabel distribusi data per split & 21 intent, dokumentasi `helper.py` & augmentasi, bukti bebas *data leakage*, verifikasi `binus_cs_responses.json` tanpa *placeholder*, minimal 3 contoh *error analysis*.

* **Anggota 3 (Gibran):** Konfigurasi & hasil eksperimen LSTM, grafik *accuracy/loss*, output `eval_compare.py` lintas 3 model, serta 2 paragraf analisis *overfitting/underfitting*.

* **Anggota 4 (TBD):** Konfigurasi & hasil fine-tuning IndoBERT, *Research Foundation* (jurnal kredibel), *Confusion Matrix*, serta analisis pemilihan model & *confidence threshold* bersama Anggota 1 dan 3.

* **Anggota 5 (Kenzen):** Alur `backend/chatbot_engine.py`, dokumentasi *loader* artefak model, implementasi *confidence threshold* & *fallback*, serta bukti Integration Test (`test_integration.py`).

* **Anggota 6 (Russel):** *Screenshot* Streamlit UI, alur penggunaan, tabel hasil System Test & UAT responden mahasiswa BINUS (`uat_checklist.md`), catatan uji RAM/deployment atau demo lokal.