#!/usr/bin/env python3
"""
Generator dataset chatbot customer service mahasiswa BINUS (Bahasa Indonesia).

Hasil:
  binus_cs_dataset.csv    -> text, intent, kategori_umum, seed_id, sumber, jenis_augmentasi, split
  binus_cs_responses.json -> intent -> kategori + template respons

Cara pakai:
  python generate_dataset.py                 # tulis ke folder saat ini
  OUT_DIR=./data python generate_dataset.py  # tulis ke folder lain

Cara menambah data: tambahkan kalimat baru ke SEEDS (idealnya dari chat/pertanyaan
mahasiswa asli), lalu jalankan ulang. Split dibuat per-seed supaya variasi dari satu
kalimat dasar tidak bocor antara train, validation, dan test.
"""
import csv
import json
import os
import random
import re

SEED = 42
OUT_DIR = os.environ.get("OUT_DIR", ".")
VARIAN_PER_SEED = 4      # jumlah variasi augmentasi per kalimat dasar (intent konten)
VARIAN_RINGAN = 2        # untuk intent percakapan umum (sapaan, terima kasih, perpisahan)
RINGAN = {"sapaan", "terima_kasih", "perpisahan"}
RASIO_VAL, RASIO_TEST = 0.15, 0.15

random.seed(SEED)

# ---------------------------------------------------------------------------
# Kategori umum (dipetakan ke kategori pada deskripsi proyek)
# ---------------------------------------------------------------------------
KATEGORI = {
    "sapaan": "Percakapan Umum",
    "terima_kasih": "Percakapan Umum",
    "perpisahan": "Percakapan Umum",
    "krs_enrollment": "Informasi Akademik & Layanan",
    "jadwal_akademik": "Informasi Akademik & Layanan",
    "nilai_transkrip": "Informasi Akademik & Layanan",
    "cuti_administrasi": "Informasi Akademik & Layanan",
    "beasiswa": "Informasi Akademik & Layanan",
    "magang_karier": "Informasi Akademik & Layanan",
    "fasilitas_kampus": "Informasi Akademik & Layanan",
    "info_biaya_kuliah": "Pembayaran",
    "masalah_pembayaran": "Pembayaran",
    "refund_dana": "Refund & Pengembalian",
    "status_dokumen": "Pelacakan & Permohonan",
    "permohonan_surat": "Pelacakan & Permohonan",
    "akun_login_password": "Manajemen Akun",
    "akun_ubah_data": "Manajemen Akun",
    "masalah_teknis": "Komplain & Dukungan Teknis",
    "komplain_layanan": "Komplain & Dukungan Teknis",
    "hubungi_staf": "Komplain & Dukungan Teknis",
    "di_luar_topik": "Di Luar Topik",
}

# ---------------------------------------------------------------------------
# Kalimat dasar (seed) per intent
# ---------------------------------------------------------------------------
SEEDS = {
    "sapaan": [
        "halo", "hai", "hai min", "halo kak", "selamat pagi", "selamat siang",
        "selamat sore", "selamat malam", "permisi kak", "assalamualaikum",
        "halo admin, ada orang?", "hello", "hey bot", "pagi kak",
        "halo, boleh nanya sesuatu?", "hai, saya mau tanya-tanya dulu",
        "siang min", "hi kak, lagi online?",
        "halo selamat siang",
        "hai kak, apa kabar?",
        "hi min",
        "hallo",
        "yo min",
        "selamat pagi admin",
        "halo bot, bisa bantu?",
        "permisi min",
    ],
    "terima_kasih": [
        "terima kasih", "makasih ya kak", "thanks min", "makasih banyak bantuannya",
        "terima kasih atas informasinya", "oke makasih", "siap, terima kasih kak",
        "thank you", "makasih udah dibantu", "wah membantu banget, makasih",
        "mantap, thanks", "oke sudah jelas, terima kasih", "terima kasih banyak ya",
        "ok noted, makasih infonya", "sangat membantu, terima kasih",
        "makasih min, jawabannya jelas",
    ],
    "perpisahan": [
        "sampai jumpa", "bye", "dadah", "oke itu saja, sampai nanti",
        "cukup sekian dari saya", "sudah itu saja pertanyaannya", "selamat tinggal",
        "see you", "udah dulu ya min", "saya pamit dulu", "baik, itu saja dari saya",
        "sampai ketemu lagi", "udah cukup kak", "oke saya tutup chatnya ya",
        "bye bye min", "dah, aku off dulu ya",
    ],
    "krs_enrollment": [
        "kapan jadwal pengisian KRS semester depan?",
        "bagaimana cara enrollment mata kuliah?",
        "kelas yang saya mau sudah penuh, ada cara lain?",
        "cara mengganti kelas setelah enrollment",
        "bisa tambah mata kuliah setelah masa enrollment selesai?",
        "kenapa mata kuliah yang saya cari tidak muncul saat enrollment?",
        "berapa maksimal SKS yang boleh saya ambil semester ini?",
        "cara drop mata kuliah gimana ya?",
        "kapan batas akhir perubahan rencana studi?",
        "mau ambil semester pendek, daftarnya gimana?",
        "syarat mengambil mata kuliah pilihan apa saja?",
        "gimana cara cek prasyarat mata kuliah?",
        "kok gue gak bisa enrollment padahal udah bayar?",
        "cara withdraw mata kuliah",
        "SKS maksimal itu dihitung dari IPS semester lalu ya?",
        "enrollment dibuka tanggal berapa?",
        "bisa ubah jadwal kelas yang sudah saya ambil?",
        "bagaimana cara mengulang mata kuliah yang nilainya jelek?",
        "boleh ambil mata kuliah dari jurusan lain nggak?",
        "kuota kelas saya penuh terus, harus nunggu atau gimana?",
    ],
    "jadwal_akademik": [
        "jadwal kuliah semester ini bisa dilihat di mana?",
        "kapan UTS dimulai?",
        "jadwal UAS sudah keluar belum?",
        "bagaimana cara mengajukan ujian susulan?",
        "kelas hari ini tatap muka atau online?",
        "kalender akademik semester genap tanggal berapa saja?",
        "kapan libur semester dimulai?",
        "hari senin kuliah mulai jam berapa?",
        "ruang ujian saya ada di mana?",
        "cara melihat jadwal dosen gimana?",
        "apakah kuliah besok diliburkan?",
        "kapan perkuliahan semester baru dimulai?",
        "jadwal kuliah saya bentrok, harus bagaimana?",
        "UAS nanti online atau offline sih?",
        "jadwal ujian remedial kapan ya?",
        "kapan jadwal wisuda periode ini?",
        "min, jadwal kelas pengganti kapan?",
        "batas akhir pengumpulan tugas akhir tanggal berapa?",
    ],
    "nilai_transkrip": [
        "kapan nilai UAS keluar?",
        "cara melihat nilai semester ini",
        "nilai saya belum muncul di portal",
        "bagaimana cara menghitung IPK?",
        "gimana cara mengajukan banding nilai?",
        "kayaknya nilai tugas saya salah input, lapor ke mana ya?",
        "cara download transkrip nilai",
        "nilai E bisa diperbaiki nggak?",
        "batas minimal IPK untuk lulus berapa?",
        "apa bedanya IPS dan IPK?",
        "nilai satu mata kuliah saya kosong",
        "kapan KHS bisa diunduh?",
        "syarat mengulang mata kuliah dengan nilai D apa saja?",
        "bobot nilai tugas, UTS, dan UAS itu berapa persen?",
        "cara melihat transkrip sementara",
        "nilai saya A tapi di transkrip kok jadi B?",
        "IPK saya turun, apakah ada konsekuensinya?",
        "bisa minta rincian komponen nilai?",
    ],
    "info_biaya_kuliah": [
        "berapa biaya kuliah per semester?",
        "bagaimana cara membayar uang kuliah?",
        "kapan batas akhir pembayaran tuition fee?",
        "bisa bayar dengan cicilan?",
        "metode pembayaran apa saja yang tersedia?",
        "bayar lewat virtual account bank apa saja?",
        "kalau telat bayar ada dendanya nggak?",
        "bisa bayar pakai gopay atau ovo?",
        "rincian biaya per SKS dan biaya lainnya apa saja?",
        "info pembayaran semester pendek dong",
        "nomor virtual account saya di mana ya?",
        "berapa biaya per SKS?",
        "bisa minta perpanjangan waktu pembayaran?",
        "gimana cara bayar uang kuliah dari luar negeri?",
        "tagihan saya semester ini berapa?",
        "ada keringanan biaya kuliah gak?",
        "biaya praktikum dan lab itu terpisah dari uang kuliah?",
        "bayar lewat atm bisa?",
    ],
    "masalah_pembayaran": [
        "saya sudah transfer tapi status pembayaran belum berubah",
        "pembayaran saya gagal terus",
        "saya bayar dua kali, tolong dicek",
        "uang sudah terpotong tapi tagihan masih belum lunas",
        "virtual account saya tidak bisa dipakai",
        "bukti bayar sudah saya kirim tapi belum diverifikasi",
        "salah transfer nominal, bagaimana solusinya?",
        "kok tagihan saya masih muncul padahal udah bayar kemarin?",
        "pembayaran lewat m-banking error terus",
        "saldo kepotong tapi transaksinya gagal",
        "nominal tagihan berbeda dengan yang saya bayar",
        "salah nomor virtual account, gimana ya?",
        "pembayaran sudah 2 hari belum masuk sistem",
        "tagihan saya muncul dobel",
        "kenapa saya masih dianggap menunggak padahal sudah lunas?",
        "bayar lewat minimarket tapi belum terkonfirmasi",
        "sudah bayar uang kuliah tapi di portal masih tertulis belum lunas",
        "transfer saya nyangkut, belum masuk ke virtual account",
        "muncul pesan nomor VA tidak valid saat mau bayar",
        "saya tidak bisa membayar karena tagihan tidak muncul di sistem",
        "salah transfer ke rekening lain, gimana ya?",
        "bukti transfer sudah saya upload tapi status masih pending",
        "pembayaran lewat e-wallet gagal tapi saldo berkurang",
        "kenapa nominal tagihan saya bertambah padahal tidak telat?",
    ],
    "refund_dana": [
        "bagaimana cara mengajukan refund uang kuliah?",
        "saya mengundurkan diri, uang kuliah bisa dikembalikan?",
        "kelebihan bayar bisa dikembalikan ke rekening saya?",
        "berapa lama proses pengembalian dana?",
        "syarat pengajuan refund apa saja?",
        "saya salah bayar dua kali, mau minta uangnya balik",
        "uang pembayaran saya yang gagal belum kembali",
        "uang pendaftaran bisa direfund kalau batal masuk?",
        "bagaimana status pengembalian dana saya?",
        "mau ajukan pengembalian biaya kegiatan yang dibatalkan",
        "biaya praktikum bisa dikembalikan kalau mata kuliahnya di-drop?",
        "kelebihan bayar dikembalikan atau jadi saldo semester depan?",
        "formulir pengembalian dana di mana ya?",
        "minta uangnya dikembalikan dong, saya transfer ke rekening yang salah",
        "apakah ada potongan biaya admin untuk refund?",
        "refund saya sudah sebulan belum cair",
    ],
    "akun_login_password": [
        "saya lupa password binusmaya",
        "tidak bisa login ke akun kampus",
        "akun saya terkunci",
        "cara reset password email kampus",
        "kode OTP tidak masuk-masuk",
        "password sudah benar tapi tetap ditolak",
        "gimana cara ganti password?",
        "akun saya diblokir sistem",
        "lupa username buat login",
        "verifikasi dua langkah tidak bisa",
        "gak bisa login karena akun katanya nonaktif",
        "link reset password gak sampai ke email",
        "udah coba reset password tapi tetap gagal login",
        "akses email student saya hilang",
        "cara mengaktifkan akun mahasiswa baru",
        "aku keluar dari semua perangkat terus gak bisa masuk lagi",
        "sandi saya kedaluwarsa, harus gimana?",
        "akun saya dibobol orang, tidak bisa masuk lagi",
    ],
    "akun_ubah_data": [
        "cara mengubah nomor HP di data akademik",
        "saya mau ganti email pribadi di sistem",
        "nama saya salah ketik di data kampus, cara memperbaikinya?",
        "bagaimana mengganti foto di kartu mahasiswa?",
        "update alamat domisili di mana ya?",
        "tanggal lahir saya salah di sistem",
        "cara mengubah data orang tua di profil",
        "mau ganti nomor WhatsApp yang terdaftar",
        "data NIK saya keliru, bagaimana mengubahnya?",
        "bisa edit profil mahasiswa di portal?",
        "ganti email recovery akun gimana?",
        "cara memperbarui data wali mahasiswa",
        "salah input jenis kelamin di data, minta dikoreksi",
        "min, aku pindah rumah, update alamat gimana?",
    ],
    "status_dokumen": [
        "surat keterangan aktif saya sudah jadi belum?",
        "bagaimana cara cek status pengajuan surat?",
        "kartu mahasiswa saya kapan selesai dicetak?",
        "ijazah saya sudah bisa diambil?",
        "transkrip yang saya ajukan minggu lalu belum ada kabar",
        "kartu flazz saya belum sampai, bisa dilacak?",
        "status pengajuan legalisir ijazah sampai mana?",
        "surat rekomendasi saya sudah ditandatangani belum?",
        "pengajuan cuti saya sudah diproses atau belum?",
        "tolong cek status permohonan saya",
        "dokumen yang aku ajukan kok belum selesai juga?",
        "estimasi surat selesai berapa hari?",
        "kartu mahasiswa saya sudah dikirim belum?",
        "ada notifikasi kalau surat saya sudah siap diambil?",
        "nomor tiket pengajuan saya kok tidak ditemukan?",
        "kapan almamater saya bisa diambil?",
    ],
    "permohonan_surat": [
        "cara mengajukan surat keterangan aktif kuliah",
        "mau minta surat rekomendasi dari kampus",
        "bagaimana mengurus legalisir ijazah dan transkrip?",
        "saya butuh surat pengantar magang",
        "cara request surat keterangan lulus",
        "syarat membuat surat izin penelitian apa saja?",
        "butuh surat keterangan mahasiswa buat urus visa",
        "kartu mahasiswa saya hilang, harus bagaimana?",
        "mau bikin surat keterangan berkelakuan baik",
        "biaya pembuatan surat keterangan berapa?",
        "formulir permohonan surat di mana?",
        "gimana cara minta surat dispensasi ujian?",
        "cara ajukan surat tugas buat lomba",
        "bisa minta surat dalam bahasa inggris untuk keperluan exchange?",
        "butuh surat aktif kuliah untuk BPJS",
        "cara minta duplikat kartu mahasiswa",
        "mau minta surat keterangan mahasiswa aktif untuk beasiswa orang tua",
        "gimana cara bikin surat izin tidak masuk kuliah yang resmi?",
        "prosedur minta surat pengantar penelitian skripsi",
        "saya perlu legalisir dokumen, ke mana ya?",
        "cara request surat keterangan IPK",
        "butuh surat rekomendasi dosen buat daftar S2",
    ],
    "cuti_administrasi": [
        "bagaimana cara mengajukan cuti akademik?",
        "syarat cuti kuliah apa saja?",
        "cuti akademik bisa berapa semester?",
        "mau pindah jurusan, prosedurnya bagaimana?",
        "cara mengundurkan diri dari kampus",
        "selama cuti saya tetap harus bayar uang kuliah?",
        "bisa pindah ke kampus cabang lain nggak?",
        "gimana ngajuin cuti karena sakit?",
        "batas akhir pengajuan cuti kapan?",
        "saya mau transfer SKS dari kampus lain, bisa?",
        "aku mau berhenti kuliah dulu, prosedurnya gimana?",
        "setelah cuti, cara aktif kuliah kembali bagaimana?",
        "program double degree syaratnya apa?",
        "bagaimana ketentuan drop out?",
        "bisa ganti program studi setelah semester 2?",
        "cara mengajukan kembali kuliah setelah nonaktif",
    ],
    "beasiswa": [
        "apa saja beasiswa yang tersedia untuk mahasiswa?",
        "syarat mendaftar beasiswa prestasi apa saja?",
        "kapan pendaftaran beasiswa dibuka?",
        "bagaimana cara daftar beasiswa?",
        "ada beasiswa untuk mahasiswa kurang mampu?",
        "IPK minimal untuk beasiswa berapa?",
        "beasiswa bisa dipertahankan sampai lulus?",
        "gimana kalau beasiswanya dicabut?",
        "dokumen apa yang perlu disiapkan buat daftar beasiswa?",
        "pengumuman hasil seleksi beasiswa kapan?",
        "ada beasiswa pertukaran pelajar ke luar negeri nggak?",
        "beasiswa bisa digabung dengan beasiswa lain?",
        "info beasiswa KIP kuliah dong",
        "cara cek status pendaftaran beasiswa saya",
        "ada beasiswa dari perusahaan nggak?",
        "apakah beasiswa menanggung biaya SKS penuh?",
    ],
    "magang_karier": [
        "cara daftar magang lewat kampus bagaimana?",
        "syarat ikut program magang apa saja?",
        "ada lowongan magang untuk mahasiswa semester 5?",
        "kapan job fair dilaksanakan?",
        "gimana cara konsultasi CV ke career center?",
        "magang boleh dikonversi jadi SKS?",
        "info program magang bersertifikat dong",
        "berapa lama durasi magang yang diwajibkan?",
        "cara cari dosen pembimbing magang",
        "bagaimana mengisi laporan magang?",
        "bisa magang di perusahaan pilihan sendiri?",
        "ada pelatihan persiapan wawancara kerja nggak?",
        "cara daftar sidang magang",
        "career center buka jam berapa?",
        "lowongan kerja untuk fresh graduate di mana lihatnya?",
        "cara mengurus penempatan magang di luar kota",
    ],
    "fasilitas_kampus": [
        "perpustakaan buka jam berapa?",
        "wifi kampus bisa dipakai di semua gedung?",
        "ada ruang diskusi yang bisa dipinjam?",
        "cara meminjam buku di perpustakaan",
        "apakah ada tempat parkir motor untuk mahasiswa?",
        "lab komputer buka sampai jam berapa?",
        "cara booking ruang belajar",
        "ada kantin dan musala di gedung ini?",
        "fasilitas olahraga apa saja yang tersedia?",
        "bisa minjam laptop atau proyektor dari kampus?",
        "kampus buka dari jam berapa sampai jam berapa?",
        "ada layanan konseling untuk mahasiswa?",
        "cara menyewa loker",
        "ada klinik atau layanan kesehatan di kampus?",
        "jam operasional bagian akademik kapan?",
        "di mana lokasi ruang kemahasiswaan?",
        "bagaimana akses shuttle bus kampus?",
        "perpustakaan punya e-book dan jurnal online nggak?",
    ],
    "masalah_teknis": [
        "binusmaya error terus nggak bisa dibuka",
        "video conference putus-putus waktu kuliah online",
        "aplikasi kampus crash pas dibuka",
        "gak bisa upload tugas di LMS",
        "halaman enrollment loading terus",
        "wifi kampus lemot banget",
        "link zoom kelas tidak bisa diakses",
        "muncul error 500 saat membuka portal",
        "file tugas gagal terkirim padahal ukurannya kecil",
        "website kampus tidak bisa diakses dari HP",
        "notifikasi aplikasi tidak muncul",
        "kuis online saya tiba-tiba keluar sendiri",
        "absensi online tidak tercatat padahal sudah scan",
        "QR code absen tidak terbaca",
        "jaringan kampus sering putus di lantai 5",
        "layar putih setelah login aplikasi",
        "ujian online saya ter-submit otomatis padahal belum selesai",
        "materi video tidak bisa diputar",
        "portal mahasiswa tidak bisa dibuka dari tadi pagi",
        "aplikasi kampus force close terus di android",
        "gagal masuk ke kelas online, muncul error",
        "tombol submit tugas tidak berfungsi",
        "sistem enrollment lemot dan sering timeout",
        "video materi buffering terus padahal internet lancar",
        "halaman nilai error tidak bisa ditampilkan",
        "upload file di LMS selalu gagal",
    ],
    "komplain_layanan": [
        "saya mau komplain pelayanan staf akademik yang lambat",
        "dosen sering tidak hadir tanpa pemberitahuan",
        "AC di ruang kelas rusak dan panas sekali",
        "pelayanan bagian keuangan kurang ramah",
        "kenapa pesan saya ke admin tidak pernah dibalas?",
        "saya kecewa dengan penanganan masalah saya",
        "jadwal kuliah sering berubah mendadak, ini sangat mengganggu",
        "toilet di gedung ini kotor dan tidak terawat",
        "ada dosen yang tidak adil dalam menilai",
        "proses pengurusan surat terlalu berbelit-belit",
        "antrean layanan akademik lama banget",
        "saya mau laporkan perilaku tidak sopan dari petugas",
        "kebersihan kantin kampus buruk",
        "informasi dari kampus sering simpang siur",
        "lift kampus sering rusak, tolong diperbaiki",
        "materi kuliah tidak sesuai silabus, saya mau komplain",
        "keluhan saya sudah seminggu tapi belum ada tindak lanjut",
        "saya merasa diperlakukan tidak adil oleh pihak kampus",
        "respon helpdesk lambat banget, sudah 3 hari belum dijawab",
        "saya tidak puas dengan pelayanan di bagian administrasi",
        "proyektor di kelas sering rusak, tolong ditindaklanjuti",
        "ada petugas yang bersikap kasar ke mahasiswa",
        "keluhan saya diabaikan terus oleh pihak kampus",
        "fasilitas ruang kelas kurang memadai, kursinya rusak",
    ],
    "hubungi_staf": [
        "saya mau bicara dengan staf langsung",
        "bisa disambungkan ke customer service manusia?",
        "nomor telepon bagian akademik berapa?",
        "email admin yang bisa dihubungi apa?",
        "tolong hubungkan ke petugas",
        "bisa chat langsung sama admin?",
        "aku nggak mau ngobrol sama bot, mau sama orang",
        "jam layanan helpdesk kapan?",
        "saya ingin bertemu staf akademik, bisa janji temu?",
        "ada whatsapp resmi kampus yang bisa dihubungi?",
        "minta kontak bagian keuangan",
        "bagaimana cara menghubungi helpdesk?",
        "tolong transfer ke agen live chat",
        "ada hotline darurat untuk mahasiswa?",
    ],
    "di_luar_topik": [
        "rekomendasi makanan enak di mal dong",
        "cuaca hari ini hujan nggak?",
        "siapa presiden indonesia sekarang?",
        "tolong kerjakan tugas pemrograman python saya",
        "cara membuat nasi goreng",
        "skor bola semalam berapa?",
        "kamu bisa nyanyi nggak?",
        "rekomendasi film yang bagus dong",
        "harga bitcoin hari ini",
        "ceritakan lelucon lucu",
        "berapa hasil 25 dikali 12?",
        "cara menjadi kaya dengan cepat",
        "tolong buatkan puisi tentang hujan",
        "jadwal kereta ke bandung besok",
        "tiket konser bulan depan masih ada?",
        "tips diet sehat buat anak kost",
        "apa ibu kota australia?",
        "bantu aku nembak gebetan dong",
        "cara menginstal windows di laptop",
        "terjemahkan kalimat ini ke bahasa inggris",
        "lagi bosen nih, ngobrol yuk",
        "kasih tips jualan online dong",
        "asdfgh",
        "tes tes 123",
        "cara daftar CPNS gimana?",
        "update harga bbm hari ini",
    ],
}

# ---------------------------------------------------------------------------
# Template respons per intent (isi placeholder [..] sesuai kebijakan resmi kampus)
# ---------------------------------------------------------------------------
RESPONS = {
    "sapaan": "Halo! Aku asisten virtual layanan mahasiswa. Ada yang bisa aku bantu soal KRS, jadwal, pembayaran, akun, atau layanan kampus lainnya?",
    "terima_kasih": "Sama-sama! Kalau masih ada yang ingin ditanyakan, langsung chat aku lagi ya.",
    "perpisahan": "Sampai jumpa! Semangat kuliahnya, dan jangan ragu chat lagi kalau butuh bantuan.",
    "krs_enrollment": "Untuk urusan enrollment/KRS, cek periode dan ketentuannya di kalender akademik pada [LINK_PORTAL_MAHASISWA]. Jika kelas penuh, mata kuliah tidak muncul, atau perlu perubahan rencana studi, ajukan ke bagian akademik program studi kamu sebelum masa perubahan berakhir: [KONTAK_AKADEMIK].",
    "jadwal_akademik": "Jadwal kuliah, ujian, dan kalender akademik bisa kamu lihat di [LINK_PORTAL_MAHASISWA] pada menu jadwal. Kalau ada jadwal bentrok atau perubahan mendadak, hubungi bagian akademik: [KONTAK_AKADEMIK].",
    "nilai_transkrip": "Nilai, KHS, dan transkrip sementara dapat dilihat di [LINK_PORTAL_MAHASISWA] setelah nilai dipublikasikan. Jika ada nilai yang kosong atau menurutmu keliru, ajukan pengecekan/banding melalui [PROSEDUR_BANDING_NILAI] dalam batas waktu yang ditentukan.",
    "info_biaya_kuliah": "Rincian tagihan, nomor virtual account, metode pembayaran, dan batas waktu pembayaran tersedia di [LINK_PORTAL_MAHASISWA] menu keuangan. Untuk cicilan atau keringanan, silakan ajukan ke bagian keuangan: [KONTAK_KEUANGAN].",
    "masalah_pembayaran": "Maaf atas kendalanya. Siapkan bukti pembayaran (nominal, tanggal, bank) dan kirim ke bagian keuangan melalui [KONTAK_KEUANGAN] agar bisa diverifikasi. Pembayaran yang sudah berhasil biasanya perlu waktu untuk tercatat di sistem; jika lewat dari [BATAS_WAKTU_VERIFIKASI], segera hubungi staf.",
    "refund_dana": "Pengajuan pengembalian dana dilakukan melalui [FORMULIR_REFUND] dengan melampirkan bukti pembayaran dan data rekening. Ketentuan, potongan biaya (jika ada), dan lama proses mengikuti kebijakan keuangan kampus: [KONTAK_KEUANGAN].",
    "akun_login_password": "Coba gunakan fitur 'Lupa Password' di halaman login [LINK_LOGIN] untuk mengatur ulang sandi. Jika akun terkunci/nonaktif atau OTP tidak masuk, hubungi helpdesk IT: [KONTAK_HELPDESK_IT] dengan menyertakan NIM dan nama lengkap.",
    "akun_ubah_data": "Perubahan data pribadi (nama, kontak, alamat, dll.) umumnya diajukan melalui [LINK_PORTAL_MAHASISWA] atau formulir perubahan data dengan dokumen pendukung. Untuk koreksi data resmi seperti nama atau tanggal lahir, hubungi bagian akademik: [KONTAK_AKADEMIK].",
    "status_dokumen": "Status pengajuan surat/dokumen bisa kamu cek dengan nomor tiket di [LINK_STATUS_PENGAJUAN]. Jika sudah melewati estimasi waktu [ESTIMASI_PROSES], hubungi bagian layanan mahasiswa: [KONTAK_LAYANAN_MAHASISWA].",
    "permohonan_surat": "Permohonan surat (keterangan aktif, rekomendasi, legalisir, duplikat kartu mahasiswa, dll.) diajukan lewat [LINK_PERMOHONAN_SURAT] dengan melengkapi persyaratan dan formulirnya. Estimasi proses dan biaya (jika ada) tertera pada halaman tersebut.",
    "cuti_administrasi": "Cuti akademik, pindah program studi, dan pengunduran diri memiliki syarat serta batas waktu pengajuan tertentu. Lihat panduan akademik di [LINK_PANDUAN_AKADEMIK] dan konsultasikan dengan dosen wali atau bagian akademik: [KONTAK_AKADEMIK].",
    "beasiswa": "Informasi jenis beasiswa, syarat, jadwal pendaftaran, dan pengumuman tersedia di [LINK_BEASISWA]. Siapkan dokumen pendukung seperti transkrip dan surat keterangan sesuai ketentuan masing-masing beasiswa.",
    "magang_karier": "Informasi program magang, lowongan, job fair, dan konsultasi karier tersedia melalui [LINK_CAREER_CENTER]. Untuk konversi SKS dan laporan magang, ikuti panduan magang program studi kamu.",
    "fasilitas_kampus": "Informasi fasilitas dan jam operasional (perpustakaan, lab, ruang belajar, parkir, dll.) dapat dilihat di [LINK_INFO_FASILITAS]. Jam layanan bisa berbeda tiap kampus dan hari libur.",
    "masalah_teknis": "Maaf atas kendalanya. Coba muat ulang halaman, bersihkan cache/ganti browser, dan cek koneksi internet. Jika masih bermasalah, kirim tangkapan layar error beserta NIM ke helpdesk IT: [KONTAK_HELPDESK_IT].",
    "komplain_layanan": "Terima kasih sudah menyampaikan, dan maaf atas ketidaknyamanannya. Silakan kirim keluhanmu lengkap dengan kronologi dan bukti pendukung melalui [LINK_FORM_KELUHAN] agar bisa ditindaklanjuti oleh pihak terkait.",
    "hubungi_staf": "Baik, kamu bisa menghubungi staf layanan mahasiswa melalui [KONTAK_LAYANAN_MAHASISWA] pada jam layanan [JAM_LAYANAN]. Aku juga bisa meneruskan percakapan ini ke petugas jika tersedia.",
    "di_luar_topik": "Maaf, pertanyaan itu di luar layanan yang bisa aku bantu. Aku fokus membantu urusan mahasiswa seperti KRS, jadwal, nilai, pembayaran, akun, dan layanan kampus. Ada hal lain terkait itu?",
}

# ---------------------------------------------------------------------------
# Augmentasi: bahasa santai/singkatan, sapaan & penutup, typo, huruf kecil
# ---------------------------------------------------------------------------
CASUAL = [
    (r"\bsaya\b", ["aku", "gue", "gw"]),
    (r"\btidak\b", ["gak", "nggak", "ga", "tdk"]),
    (r"\bbagaimana\b", ["gimana", "gmn"]),
    (r"\bbisa\b", ["bs", "bisa"]),
    (r"\bsudah\b", ["udah", "udh", "sdh"]),
    (r"\bbelum\b", ["blm", "belom"]),
    (r"\byang\b", ["yg"]),
    (r"\buntuk\b", ["buat", "utk"]),
    (r"\bdengan\b", ["dgn", "sama"]),
    (r"\bkenapa\b", ["knp", "napa"]),
    (r"\btolong\b", ["tlg", "tolong"]),
    (r"\bkalau\b", ["kalo", "klo"]),
    (r"\bdi mana\b", ["dimana", "dmn"]),
    (r"\bapakah\b", [""]),
    (r"\bsemester\b", ["smt", "semester"]),
    (r"\bmahasiswa\b", ["mhs", "mahasiswa"]),
    (r"\bterima kasih\b", ["makasih", "trims", "thx"]),
    (r"\bmata kuliah\b", ["matkul", "mata kuliah"]),
]
PREFIX = [
    "kak, ", "min, ", "halo kak, ", "permisi kak, ", "mau tanya, ", "numpang tanya, ",
    "selamat pagi, ", "halo min, ", "kak mau nanya, ", "admin, ", "hai, ", "maaf mengganggu, ",
]
SUFFIX = [
    " ya kak", " dong", " min", " please", " mohon bantuannya", " tolong dibantu",
    " makasih", " ya", " segera ya", " urgent",
]


def casualize(t):
    for pola, alt in CASUAL:
        if random.random() < 0.7:
            t = re.sub(pola, lambda m: random.choice(alt), t, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", t).strip()


def bungkus(t):
    akhir_tanya = t.strip().endswith("?")
    inti = t.strip().rstrip("?.! ")
    if random.random() < 0.55:
        inti = random.choice(PREFIX) + inti
    if random.random() < 0.55:
        inti = inti + random.choice(SUFFIX)
    if akhir_tanya and random.random() < 0.7:
        inti += "?"
    return inti


def typo(t):
    kata = t.split(" ")
    idx = [i for i, k in enumerate(kata) if len(k) >= 5 and k.isalpha()]
    if not idx:
        return t
    i = random.choice(idx)
    k = kata[i]
    p = random.randrange(1, len(k) - 1)
    mode = random.choice(["hapus", "tukar", "gandakan"])
    if mode == "hapus":
        k = k[:p] + k[p + 1:]
    elif mode == "tukar":
        k = k[:p] + k[p + 1] + k[p] + k[p + 2:]
    else:
        k = k[:p] + k[p] + k[p:]
    kata[i] = k
    return " ".join(kata)


def augmentasi(t, ringan):
    ops = []
    if random.random() < 0.6:
        t = casualize(t)
        ops.append("slang")
    if not ringan and random.random() < 0.7:
        t = bungkus(t)
        ops.append("sapaan_penutup")
    if random.random() < 0.25:
        t = typo(t)
        ops.append("typo")
    if random.random() < 0.5:
        t = t.lower()
        ops.append("lowercase")
    if random.random() < 0.3:
        t = t.rstrip("?.! ")
        ops.append("tanpa_tanda_baca")
    t = re.sub(r"\s+", " ", t).strip()
    return t, "+".join(ops) if ops else "tidak_ada"


def normalisasi(t):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", "", t.lower())).strip()


def pembagian_seed(n, rng):
    idx = list(range(n))
    rng.shuffle(idx)
    n_test = max(2, round(n * RASIO_TEST))
    n_val = max(2, round(n * RASIO_VAL))
    peta = {}
    for j, i in enumerate(idx):
        peta[i] = "test" if j < n_test else "val" if j < n_test + n_val else "train"
    return peta


def main():
    rng = random.Random(SEED)
    baris, terlihat, konflik = [], {}, 0

    for intent, seeds in SEEDS.items():
        ringan = intent in RINGAN
        n_var = VARIAN_RINGAN if ringan else VARIAN_PER_SEED
        peta = pembagian_seed(len(seeds), rng)

        for i, teks_seed in enumerate(seeds):
            seed_id = f"{intent}-{i + 1:02d}"
            split = peta[i]
            kandidat = [(teks_seed, "asli", "seed")]
            dapat, percobaan = 0, 0
            while dapat < n_var and percobaan < 60:
                percobaan += 1
                t, ops = augmentasi(teks_seed, ringan)
                kandidat.append((t, ops, "augmentasi"))
                if normalisasi(t) != normalisasi(teks_seed):
                    dapat += 1

            for teks, ops, sumber in kandidat:
                kunci = normalisasi(teks)
                if not kunci:
                    continue
                if kunci in terlihat:
                    if terlihat[kunci] != intent:
                        konflik += 1
                    continue
                terlihat[kunci] = intent
                baris.append({
                    "text": teks,
                    "intent": intent,
                    "kategori_umum": KATEGORI[intent],
                    "seed_id": seed_id,
                    "sumber": sumber,
                    "jenis_augmentasi": ops,
                    "split": split,
                })

    rng.shuffle(baris)
    for n, r in enumerate(baris, 1):
        r["id"] = n

    os.makedirs(OUT_DIR, exist_ok=True)
    kolom = ["id", "text", "intent", "kategori_umum", "seed_id", "sumber", "jenis_augmentasi", "split"]
    with open(os.path.join(OUT_DIR, "binus_cs_dataset.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=kolom)
        w.writeheader()
        w.writerows(baris)

    respons = {k: {"kategori": KATEGORI[k], "respons": RESPONS[k]} for k in SEEDS}
    with open(os.path.join(OUT_DIR, "binus_cs_responses.json"), "w", encoding="utf-8") as f:
        json.dump(respons, f, ensure_ascii=False, indent=2)

    # Ringkasan
    from collections import Counter
    per_intent = Counter(r["intent"] for r in baris)
    per_split = Counter(r["split"] for r in baris)
    print(f"Total baris : {len(baris)}  | jumlah intent: {len(SEEDS)}  | konflik label: {konflik}")
    print("Split       :", dict(per_split))
    for k, v in sorted(per_intent.items(), key=lambda x: -x[1]):
        print(f"  {k:22s} {v}")


if __name__ == "__main__":
    main()
