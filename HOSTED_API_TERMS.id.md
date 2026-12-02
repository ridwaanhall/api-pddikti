# Ketentuan Layanan API yang Di-hosting

Dokumen ini menjelaskan ketentuan layanan untuk memakai endpoint API yang di-hosting.
Ketentuan ini terpisah dari lisensi kode sumber di LICENSE.

Versi bahasa Inggris ada di [HOSTED_API_TERMS.md](HOSTED_API_TERMS.md). Jika keduanya
berbeda, versi bahasa Indonesia yang berlaku.

## Independen dan tidak berafiliasi

Sivitas API adalah proyek independen yang dikelola komunitas. Proyek ini tidak berafiliasi
dengan, tidak didukung, tidak disponsori, dan tidak dioperasikan oleh PDDikti, Kementerian
Pendidikan Tinggi, Sains, dan Teknologi, atau badan pemerintah mana pun.

Layanan ini membaca data pendidikan tinggi yang tersedia untuk umum dan menyajikannya
kembali dalam bentuk terstruktur. Data aslinya milik penerbitnya dan seluruh hak tetap ada
pada mereka. Semua merek dagang dan merek jasa yang disebut adalah milik pemiliknya
masing-masing.

## Tanpa jaminan

Data disediakan apa adanya, tanpa jaminan keakuratan, kelengkapan, kemutakhiran, atau
ketersediaan. Periksa kembali hal yang berkonsekuensi ke sumber resminya sebelum
mengandalkannya. Pengelola tidak bertanggung jawab atas keputusan yang diambil berdasarkan
data ini.

## Penghapusan

Jika Anda mewakili sumber data dan ingin sesuatu di layanan ini diubah atau dihapus,
hubungi pengelola dan permintaan itu akan ditindaklanjuti.

## Baris kredit yang wajib

Baris kredit yang persis diterbitkan oleh layanan itu sendiri saat berjalan: dikirim di
kolom `credit` pada setiap respons JSON dan di header respons `X-Project-Credit`. Gunakan
teks itu apa adanya.

Bentuk bawaannya:

```txt
Powered by Sivitas API, data sourced from PDDikti, maintained by <maintainer> / RoneAI
```

## Ketentuan layanan untuk pemakaian API resmi yang di-hosting

1. Jika Anda hanya memanggil API resmi yang di-hosting tanpa menyalin atau menjalankan kode
   sumber ini, proyek Anda boleh tetap tertutup, tetapi Anda wajib menampilkan baris kredit
   yang persis di aplikasi atau dokumentasi Anda.

2. Jika Anda memakai, menyalin, atau mengubah kode sumber ini, kewajiban lisensinya diatur
   oleh LICENSE (GNU AGPL v3.0).

3. Ketentuan layanan ini adalah kebijakan operator untuk API yang di-hosting. Ketentuan ini
   tidak mengubah teks AGPL dan tidak membatasi apa yang diizinkan LICENSE atas kode
   sumbernya, termasuk menjalankan salinan Anda sendiri.

## Pemakaian: gratis, dan bukan untuk mencari untung

API yang di-hosting ini, seperti setiap layanan yang di-hosting RoneAI, gratis, dan tidak
ada proyek RoneAI yang mengharuskan siapa pun membayar. Sebagai gantinya, layanan ini untuk
pemakaian yang tidak mencari untung darinya.

**Boleh tanpa izin**, dengan baris kredit yang wajib ditampilkan:

- proyek pribadi, tugas kuliah dan skripsi, riset, serta pengajaran;
- alat untuk kampus, organisasi mahasiswa, atau komunitas yang tidak memungut biaya;
- donasi atau tip yang hanya menutup biaya jalan sebuah proyek, selama tidak membeli akses,
  fitur, atau imbalan apa pun.

**Perlu izin tertulis dari RoneAI:**

- menjual data, akses ke data, atau produk yang dibangun di atasnya (aplikasi atau bot
  berbayar, langganan, paket berbayar);
- memasang iklan di aplikasi, situs, atau bot yang menampilkan data;
- layanan berbayar yang dibangun di atasnya, misalnya cek ijazah atau rekam data seseorang
  secara berbayar;
- jual beli dalam bentuk apa pun lewat layanan ini.

**Cara meminta izin.** Kirim email ke <hello@rone.dev> berisi nama proyek, apa yang
dilakukannya, bagaimana proyek itu menghasilkan uang, dan perkiraan jumlah permintaan per
hari. Kami menjawab dalam tiga hari kerja, dan meminta izin tidak dipungut biaya. Izin
diberikan secara tertulis, untuk proyek yang disebut, dan bisa disertai syarat. Kami dapat
mencabutnya dengan pemberitahuan 30 hari, atau seketika jika syaratnya dilanggar.

**Jika ketentuan ini dilanggar**, kami dapat memblokir lalu lintasnya atau meminta
pemakaian itu dihentikan atau dihapus. Biasanya kami menulis lebih dulu.

**Rencana 2027.** Paket berbayar yang mengizinkan pemakaian komersial direncanakan untuk
2027. Pemakaian gratis seperti di atas tetap ada, dan setiap perubahan batasnya akan
diumumkan lebih dulu.

## Data pribadi

Data ini memuat nama orang sungguhan: mahasiswa dan dosen. Data itu terbuka di sumbernya,
tetapi tidak setiap pemakaiannya menjadi sah karena itu. Berdasarkan Undang-Undang
Pelindungan Data Pribadi (UU 27/2022), siapa pun yang memakainya di proyeknya sendiri
bertanggung jawab atas pemakaian itu. Apa pun tujuannya, dengan atau tanpa izin:

- jangan memakainya untuk membuat profil, melacak, mengganggu, atau menghubungi perorangan,
  atau untuk mengambil keputusan tentang seseorang hanya berdasarkan data ini;
- jangan mengumpulkannya secara massal, menyimpan salinannya, atau menerbitkan maupun
  menjualnya sebagai dataset;
- tampilkan data seseorang hanya bila orang itu atau tujuan yang sah memerlukannya, dan
  hapus bila orang itu memintanya.

**Jika data itu tentang Anda.** Sivitas API tidak menyimpan salinannya: setiap jawaban
diambil dari PDDikti saat diminta dan tidak disimpan. Untuk memperbaiki atau menghapus data
Anda, hubungi kampus Anda, yang melaporkannya ke PDDikti; layanan ini lalu menampilkan
perubahannya. Anda juga dapat meminta kami berhenti menampilkan data Anda lewat layanan ini:
kirim email ke <founder@rone.dev> beserta tautannya, dan kami menghapusnya dari halamannya,
hasil pencarian, dan daftar dalam tiga hari kerja, tanpa biaya. Untuk pertanyaan lain tentang
cara layanan ini menangani data Anda, kirim email ke alamat yang sama.

## Kontak

- Operator: PT RoneAI Teknologi Internasional (RoneAI), Kabupaten Boyolali, Jawa Tengah, Indonesia
- Pengelola: ridwaanhall
- Pertanyaan umum dan komersial: <hello@rone.dev>
- Laporan keamanan: <founder@rone.dev> — lihat <https://rone.dev/security>
- Situs: <https://rone.dev>

Ketentuan untuk seluruh situs, termasuk soal tidak berafiliasi, penghapusan, tanggung jawab,
hukum yang berlaku (Republik Indonesia), dan cara perubahan dibuat, ada di
<https://rone.dev/id/terms>. Jika dokumen ini lebih spesifik, dokumen inilah yang berlaku.
