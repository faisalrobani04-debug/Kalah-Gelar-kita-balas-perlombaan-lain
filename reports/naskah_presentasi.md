# Naskah Presentasi — Peta Risiko Kualitas Udara Antarpulau Indonesia: Dashboard ISPU 16 Kota 2023–2026 untuk Prioritas Intervensi

> Semua angka di naskah ini dibuat otomatis dari `data/processed/insights.json` oleh `reports/buat_dokumen.py`.

## A. Presentasi 5 menit

**[0:00–0:40] Pembuka dan masalah**
"Kualitas udara di Indonesia tidak seragam. Di kota besar Jawa, polusinya cenderung kronis sepanjang tahun. Di Sumatera dan Kalimantan, polusi datang dalam bentuk episode saat kemarau, yang umumnya dikaitkan dengan asap karhutla. Masalahnya, data stasiun belum terbuka di semua provinsi, sehingga sulit membandingkan wilayah dan menentukan prioritas. Dashboard kami menjawab pertanyaan: wilayah mana yang paling berisiko, kapan, karena polutan apa, dan apa yang harus dilakukan."

**[0:40–1:30] Data dan kejujuran data**
"Kami memakai 22.400 data harian ISPU dari 16 kota di 6 wilayah pulau, 1 Januari 2023 sampai 31 Oktober 2026. Datanya berasal dari estimasi model CAMS, karena itulah satu-satunya sumber yang konsisten untuk semua kota. Karena ini estimasi, kami memvalidasinya dengan 5 stasiun resmi DLH Jakarta. Hasilnya: polanya cocok, dengan korelasi bulanan 0,81, tetapi angkanya +38,9% lebih tinggi. CAMS menghitung 517 hari tidak sehat di Jakarta, sedangkan stasiun hanya 62. Karena itu, kami menyajikan semua insight sebagai perbandingan relatif, dan setiap insight diberi status keyakinan: Kuat, Sedang, atau Indikatif."

**[1:30–3:30] Insight utama**
1. "Jawa: polusi kronis sepanjang tahun. Pada 2023–2025, rata-rata ISPU Jawa 2,21× median nasional (1,85× jika 2026 disertakan)." — status Kuat.
2. "Sumatera–Kalimantan: risiko musiman di musim kemarau. Pada 2023–2025, rata-rata ISPU saat kemarau 1,17× musim hujan di Sumatera dan 1,18× di Kalimantan (efek sedang dan kecil), dan kedua pulau ini menyumbang 100,0% hari episode ISPU > 200 di luar Jawa pada 2023–2025 (99,1% pada 2026)." — status Kuat. Efek musim ini konsisten di Sumatera, Kalimantan dan Sulawesi.
3. "PM2.5 adalah target utama pengendalian. PM2.5 menjadi parameter kritis pada 63,9%–83,7% hari di setiap pulau (2023–2025), dan dominasinya terkonfirmasi di stasiun DLH Jakarta (82,3%)." — status Kuat.
4. "Lima kota prioritas tertinggi: Jakarta, Bandung, Palangka Raya, Surabaya dan Jambi." — status Sedang.
5. "Lonjakan 2026: serentak di hampir semua kota (perlu konfirmasi). Pada Okt 2026, 13 dari 16 kota memiliki rata-rata ISPU ≥ 1,2× Okt 2023–2025, termasuk 6 dari 7 kota di wilayah yang biasanya bersih. Karena itu, kami memberinya status Indikatif dan tidak mengklaim penyebabnya."

**[3:30–4:30] Rekomendasi**
- **Jawa:** Kendalikan PM2.5 perkotaan sepanjang tahun, diawali inventarisasi sumber emisi. Lakukan inventarisasi emisi/analisis sumber PM2.5 di kota prioritas Tinggi. Dataset ini tidak memuat sumber emisi, jadi transportasi dan industri baru merupakan dugaan yang perlu dipastikan. Pelaksana: DLH provinsi/kota, Dinas Perhubungan, dinas kesehatan.
- **Sumatera–Kalimantan:** Aktifkan siaga karhutla satu bulan sebelum bulan puncak setiap kota (Pekanbaru: Jun; Jambi: Jul; Pontianak: Jul; Banjarmasin: Agu; Palembang: Agu; Palangka Raya: Agu). Pelaksana: BPBD, Satgas Karhutla, DLH provinsi, dinas kesehatan.
- **Sulawesi, Bali & Nusa Tenggara, Papua:** Jaga kualitas udara yang masih baik dan tambah stasiun pemantau. Pelaksana: DLH provinsi/kota, KLHK.
- **Nasional:** Buka dan standarkan data SPKU nasional untuk mengkalibrasi estimasi model. Pelaksana: KLHK, DLH daerah, Satu Data Indonesia.

**[4:30–5:00] Penutup**
"Dashboard ini bukan pengganti stasiun pemantau. Fungsinya adalah alat perencanaan yang jujur tentang batas datanya. Dengan data stasiun yang lebih terbuka, peta risiko ini bisa dikalibrasi menjadi lebih akurat. Terima kasih."

## B. Alur demo 3 menit

| Waktu | Halaman | Yang diklik / ditunjukkan | Pesan |
|---|---|---|---|
| 0:00–0:25 | Beranda | Hero (gauge kategori rata-rata ISPU), kartu "Paling tercemar" | Data relatif; bias +38,9% |
| 0:25–0:50 | Beranda | Klik tile pulau **Sumatera**, lalu klik lagi untuk kembali ke semua pulau; kartu "Wilayah paling berisiko"; tautan "Lihat kapan terjadi" | Jakarta, Bandung, Palangka Raya, Surabaya dan Jambi = prioritas Tinggi |
| 0:50–1:35 | Waktu Rawan | Klik sel heatmap (mis. Palembang · Okt) → grafik bulanan & kalender ikut menyorot; sakelar "Sertakan 2026"; kartu Jambi 2026 (Indikatif) | Puncak Sep, Okt dan Nov; bulan siaga per kota |
| 1:35–2:00 | Kondisi Udara & Polutan Kritis | Distribusi kategori per kota; antartahun Jan–Okt; donut parameter kritis; pilih kota **Jakarta** di korelasi | PM2.5 dominan; O3 perlu konfirmasi |
| 2:00–2:30 | Wilayah Prioritas → Tentang & Insight | Daftar & tabel skor, uji sensitivitas; lalu 3 insight utama (badge Kuat) dan 2 rekomendasi | Badge keyakinan; rekomendasi per wilayah |
| 2:30–3:00 | Lokasi & Validasi Data | Tab "Titik kota / Peta panas", tombol "Lihat seluruh Indonesia", kotak "Cara membaca" + kartu validasi | 517 vs 62 hari; faktor 0,72 hanya Jakarta |

*Sebelum demo: klik "Atur ulang filter" di sidebar.*

## C. Perkiraan pertanyaan juri

1. **Mengapa memakai data model CAMS, bukan data stasiun?**
   Data stasiun terbuka hanya kami temukan untuk Jakarta (5 SPKU). CAMS menyediakan data yang konsisten untuk 16 kota, sehingga perbandingan antarwilayah adil. Keterbatasannya kami ukur dan tampilkan.
2. **Seberapa valid data CAMS?**
   Polanya valid: korelasi bulanan 0,81 dan harian 0,53, dari 1.033 hari. Angka absolutnya terlalu tinggi (+38,9%; 517 vs 62 hari tidak sehat), dan kategorinya hanya sama pada 44,7% hari. Karena itu kami memakai peringkat dan rasio, bukan jumlah hari mutlak.
3. **Apakah lonjakan 2026 nyata?**
   Belum bisa dipastikan. Pada Okt 2026, 13 dari 16 kota naik ≥ 1,2× dibanding rata-rata 2023–2025, termasuk 6 kota di wilayah yang biasanya bersih. Kenaikan serentak seperti ini bisa berasal dari episode asap regional, tetapi juga dari perubahan input model. Statusnya Indikatif, dan kami merekomendasikan pengecekan ke ISPU KLHK serta data hotspot (SiPongi/NASA FIRMS).
4. **Mengapa bias Jakarta tidak dipakai untuk mengoreksi semua kota?**
   Faktor 0,72 hanya terukur di Jakarta. Bias di kota lain tidak diketahui, sehingga menerapkannya sama saja dengan mengarang data. Di Jakarta sendiri, penskalaan menurunkan % hari tidak sehat dari 50,0% ke 13,6%, tetapi angkanya masih di atas stasiun (6,0%).
5. **Bagaimana skor prioritas dihitung, dan apakah stabil?**
   Skor memakai normalisasi min–max 4 komponen (% hari tidak sehat 0,35; Rata-rata ISPU 0,25; Jumlah hari ISPU > 200 0,25; ISPU persentil 95 0,15). Tanpa data 2026, lima teratas sama (ρ = 0,96). Dengan bobot disamakan, ρ = 0,99, dan kota yang bergeser: Jambi dan Pontianak.
6. **Mengapa tidak ada HC, dan apa dampaknya?**
   CAMS tidak menyediakan HC, sehingga ISPU dihitung dari 6 parameter. ISPU bisa sedikit lebih rendah pada hari ketika HC seharusnya menjadi parameter kritis. Data stasiun DLH Jakarta yang kami pakai juga hanya memuat 6 sub-indeks tanpa HC, jadi perbandingan validasinya setara.
7. **Apa bukti bahwa musim kemarau lebih berbahaya?**
   Uji Mann–Whitney menunjukkan kemarau lebih tinggi secara konsisten di Sumatera, Kalimantan dan Sulawesi, dan hasil ini bertahan saat diuji pada data bulanan maupun tanpa data 2026. Karena data harian saling berkorelasi, kami lebih bertumpu pada ukuran efek daripada p-value.
8. **Mengapa O3 tidak dijadikan prioritas?**
   Di Jakarta, CAMS menandai O3 sebagai polutan kritis pada 30,1% hari, sedangkan stasiun hanya 3,0%. Karena itu peran O3 kami beri status Indikatif. PM2.5 dominan di CAMS (64,3%) maupun di stasiun (82,3%).
9. **Tren 2023–2025: Bandung memburuk; di Jakarta, tren CAMS dan stasiun sama-sama relatif datar — apakah ini bisa dipercaya?**
   Status Sedang. Di Jakarta, tren CAMS (perubahan -3,6%) dan tren stasiun (-3,1%) sama-sama relatif datar (perubahan < 5%). Kenaikan di kota lain belum bisa divalidasi, jadi kami menyarankan pengecekan ke SPKU setempat.
10. **Bagaimana dashboard ini dipakai pengambil keputusan?**
   DLH dan pemerintah kota memakai skor prioritas dan peringkat relatif. BPBD dan Satgas Karhutla memakai kalender risiko dan bulan siaga (Pekanbaru: Jun; Jambi: Jul; Pontianak: Jul; Banjarmasin: Agu; Palembang: Agu; Palangka Raya: Agu). Data hasil filter bisa diunduh sebagai CSV.

## D. Skrip video demo (± 4 menit)

| Waktu | Layar | Narasi |
|---|---|---|
| 0:00–0:20 | Beranda (hero) | Perkenalan tim dan pertanyaan kunci: bagaimana kualitas udara antarpulau Indonesia? |
| 0:20–0:50 | Beranda: kartu "Paling tercemar" & hari Berbahaya | Data 16 kota, 22.400 data harian; CAMS dicek terhadap stasiun (+38,9%); semua insight bersifat relatif. |
| 0:50–1:30 | Waktu Rawan (klik sel heatmap) | Kapan udara paling berbahaya; kemarau disorot; kalender risiko (warna penuh vs garis tepi); bulan siaga per kota. Sebut bahwa 2026 berstatus Indikatif. |
| 1:30–2:05 | Kondisi Udara & Polutan Kritis | Seberapa sering tidak sehat (estimasi CAMS); PM2.5 dominan; korelasi di dalam kota rendah–sedang; catatan O3. |
| 2:05–2:45 | Wilayah Prioritas | Rasio terhadap median nasional (50,6); Jawa tertinggi; kelompok prioritas Tinggi: Jakarta, Bandung, Palangka Raya, Surabaya dan Jambi; badge status; rekomendasi per wilayah. |
| 2:45–3:30 | Lokasi & Validasi Data | Peta titik/peta panas; pola bulanan cocok, angka absolut lebih tinggi; 517 vs 62 hari; faktor 0,72 hanya untuk Jakarta. |
| 3:30–4:00 | Lokasi & Validasi Data (bagian bawah) → Tentang & Insight | Keterbatasan; lalu permasalahan, tujuan, dataset, 3 insight utama, 2 rekomendasi, dan sumber data. Penutup. |

*Tips rekam: resolusi 1920×1080, zoom browser 90%, sidebar terbuka, kursor diperbesar; rekam per adegan lalu gabungkan.*
