# Peta Risiko Kualitas Udara Antarpulau Indonesia: Dashboard ISPU 16 Kota 2023–2026 untuk Prioritas Intervensi

**Nama tim:** [NAMA TIM] · **Perguruan tinggi:** [NAMA KAMPUS]
**Subtema:** Lingkungan · **Tautan dashboard:** [TAUTAN DASHBOARD]

## 1. Permasalahan dan tujuan
Polusi udara Indonesia berbeda karakter antarpulau: cenderung kronis di kota besar Jawa dan episodik saat kemarau di Sumatera–Kalimantan (sumber emisinya tidak tercakup dataset). Data stasiun belum terbuka di semua provinsi, sehingga pemda, BPBD, dan DLH sulit menentukan prioritas. **Tujuan:** memetakan ISPU 16 kota di 6 wilayah pulau, mengukur keandalan datanya, lalu menyusun prioritas serta rekomendasi per tipe wilayah.

## 2. Data
- **Utama:** estimasi model CAMS (Copernicus) melalui Open-Meteo, diolah menjadi ISPU menurut Permen LHK P.14/2020; 22.400 baris kota-hari (16 kota, 16 provinsi, 6 pulau), 1 Januari 2023 – 31 Oktober 2026; 6 konsentrasi polutan, 6 sub-indeks, ISPU harian, parameter kritis, dan kategori.
- **Validasi:** ISPU 5 SPKU DLH DKI Jakarta (Satu Data Jakarta), 5.187 baris stasiun-hari, 1 Desember 2022 – 30 November 2025.

## 3. Metode
1. **ISPU:** interpolasi linear tabel Permen LHK P.14/2020; ISPU harian = sub-indeks tertinggi.
2. **Preprocessing tanpa imputasi:** 31 baris stasiun tanpa data dibuang, 21 kategori stasiun dikoreksi (nilai asli disimpan), dan 33 nilai ISPU > 500 ditandai sebagai ekstrapolasi.
3. **EDA dan uji statistik:** Kruskal–Wallis antarpulau (ε² = 0,56, efek besar) dan Mann–Whitney kemarau (Mei–Okt) vs hujan, dengan uji sensitivitas pada data bulanan dan tanpa data 2026. Pembanding relatif: *median nasional* = median rata-rata ISPU 16 kota (50,6).
4. **Validasi:** CAMS vs rata-rata SPKU Jakarta pada 1.033 hari yang sama.
5. **Skor prioritas:** min–max 4 komponen berbobot (% hari tidak sehat 0,35; Rata-rata ISPU 0,25; Jumlah hari ISPU > 200 0,25; ISPU persentil 95 0,15), diuji dengan bobot disamakan dan tanpa data 2026.

**Produk:** dashboard Streamlit 6 halaman dengan filter pulau, kota, tanggal, dan kategori, unduhan CSV, serta badge status keyakinan.

## 4. Visualisasi utama
| ![Heatmap musiman](figures/11_heatmap_musiman_periode_stabil.png) |
|---|
| Gambar 1. Pola musiman: rata-rata ISPU per kota per bulan, 2023–2025 |

| ![Peta kota](figures/07_peta_kota.png) | ![Validasi bulanan](figures/10_validasi_cams_vs_dlh_bulanan.png) |
|---|---|
| Gambar 2. Peta % hari tidak sehat (CAMS) | Gambar 3. Validasi CAMS vs DLH Jakarta |

## 5. Insight utama (status keyakinan: Kuat / Sedang / Indikatif)
1. **Jawa: polusi kronis sepanjang tahun** *(Kuat)* — Pada 2023–2025, rata-rata ISPU Jawa 2,21× median nasional (1,85× jika 2026 disertakan).
2. **Sumatera–Kalimantan: risiko musiman di musim kemarau** *(Kuat)* — Pada 2023–2025, rata-rata ISPU saat kemarau 1,17× musim hujan di Sumatera dan 1,18× di Kalimantan (efek sedang dan kecil).
3. **Episode ekstrem terkonsentrasi di Kalimantan** *(Sedang)* — Pada 2023–2025, Kalimantan menyumbang 52,2% hari episode ISPU > 200 (sampel kecil: 23 hari episode di 3 kota).
4. **PM2.5 adalah target utama pengendalian** *(Kuat)* — PM2.5 menjadi parameter kritis pada 63,9%–83,7% hari di setiap pulau (2023–2025), dan dominasinya terkonfirmasi di stasiun DLH Jakarta (82,3%).
5. **Lima kota prioritas tertinggi** *(Sedang)* — Skor prioritas menempatkan Jakarta, Bandung, Palangka Raya, Surabaya dan Jambi di kelompok Tinggi.
6. **Lonjakan 2026: serentak di hampir semua kota (perlu konfirmasi)** *(Indikatif)* — Pada Okt 2026, 13 dari 16 kota memiliki rata-rata ISPU ≥ 1,2× Okt 2023–2025, termasuk 6 dari 7 kota di wilayah yang biasanya bersih.
7. **CAMS cocok untuk pola, tetapi angka absolutnya terlalu tinggi** *(Kuat)* — Terhadap stasiun DLH Jakarta, korelasi bulanan CAMS r = 0,81, tetapi CAMS lebih tinggi +38,9% dan menandai 517 hari tidak sehat, dibanding 62 hari menurut stasiun.
8. **Tren 2023–2025: Bandung memburuk; di Jakarta, tren CAMS dan stasiun sama-sama relatif datar** *(Sedang)* — Pada Jan–Okt 2023→2025, rata-rata ISPU Bandung berubah +30,3%, kenaikan terbesar di antara 16 kota.

## 6. Rekomendasi
- **Jawa:** Kendalikan PM2.5 perkotaan sepanjang tahun, diawali inventarisasi sumber emisi (Jakarta, Bandung dan Surabaya; pelaksana: DLH provinsi/kota dan Dinas Perhubungan).
- **Sumatera–Kalimantan:** Aktifkan siaga karhutla satu bulan sebelum bulan puncak setiap kota (Palangka Raya, Jambi dan Pontianak, dst.; pelaksana: BPBD dan Satgas Karhutla).
- **Sulawesi, Bali & Nusa Tenggara, Papua:** Jaga kualitas udara yang masih baik dan tambah stasiun pemantau (Makassar, Palu dan Timika, dst.; pelaksana: DLH provinsi/kota dan KLHK).
- **Nasional:** Buka dan standarkan data SPKU nasional untuk mengkalibrasi estimasi model (Semua 16 kota; pelaksana: KLHK dan DLH daerah).

## 7. Keterbatasan
- **Data relatif, bukan absolut:** CAMS lebih tinggi +38,9% daripada stasiun Jakarta (517 vs 62 hari tidak sehat), meskipun polanya cocok (r bulanan 0,81).
- **Data 2026 indikatif:** pada Okt 2026, 13 dari 16 kota naik serentak, termasuk wilayah bersih; perlu konfirmasi ke ISPU KLHK dan data hotspot.
- **Tanpa HC dan resolusi kasar:** ISPU dihitung dari 6 parameter; satu titik grid mewakili satu kota; validasi hanya tersedia di Jakarta.

**Tools dan deklarasi penggunaan AI.** **Tools:** Python (pandas, numpy, plotly, scipy), Jupyter, Streamlit. **AI:** Claude (Anthropic) melalui Claude Code untuk kode, analisis, draf insight, dan bahasa (rincian: `ai_disclosure.md`). Semua angka dihitung oleh kode dari data; keluaran AI diperiksa dan disetujui tim.
