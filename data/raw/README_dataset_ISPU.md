# Dataset ISPU – AI & Coding Dashboard Challenge 2026
Subtema: **Lingkungan** (kualitas udara antarpulau di Indonesia)

## File 1 – `ispu_16kota_6pulau_2023-2026.csv` (dataset utama)
- **Isi:** ISPU harian untuk 16 kota di 16 provinsi dan 6 wilayah pulau
- **Periode:** 1 Jan 2023 – 31 Okt 2026 (1.400 hari × 16 kota = 22.400 baris)
- **Sumber data mentah:** Copernicus Atmosphere Monitoring Service (CAMS) Global, data reanalisis/model kualitas udara per jam, diakses lewat Open-Meteo Air Quality API (https://open-meteo.com/en/docs/air-quality-api). Resolusi grid sekitar 40 km. Koordinat yang dipakai adalah titik pusat kota.
- **Metode ISPU:** dihitung sendiri memakai rumus interpolasi linear dan tabel batas di **Permen LHK No. P.14/MENLHK/SETJEN/KUM.1/7/2020**
  - PM10, PM2.5, SO2 → rata-rata 24 jam
  - CO → nilai maksimum rata-rata 8 jam bergulir
  - O3, NO2 → nilai maksimum 1 jam
  - `ispu_max` = nilai sub-indeks tertinggi; `parameter_kritis` = polutan penyumbang nilai tertinggi itu
  - Nilai di atas batas tertinggi tabel diekstrapolasi linear (misalnya saat karhutla)
  - Hari dengan data per jam kurang dari 18 jam dibuang (tidak ada yang terbuang)
- **HC tidak tersedia** di CAMS, jadi ISPU di file ini dihitung dari 6 parameter, bukan 7.

| Pulau | Provinsi → Kota |
|---|---|
| Sumatera | Sumatera Selatan → Palembang · Riau → Pekanbaru · Jambi → Jambi |
| Jawa | DKI Jakarta → Jakarta · Jawa Timur → Surabaya · Jawa Barat → Bandung |
| Kalimantan | Kalimantan Tengah → Palangka Raya · Kalimantan Barat → Pontianak · Kalimantan Selatan → Banjarmasin |
| Sulawesi | Sulawesi Selatan → Makassar · Sulawesi Tengah → Palu · Sulawesi Utara → Manado |
| Bali & Nusa Tenggara | Bali → Denpasar |
| Papua | Papua → Jayapura · Papua Tengah → Timika · Papua Barat Daya → Sorong |

**Kolom:** pulau, provinsi, kota, lat, lon, tanggal, pm10_ugm3, pm25_ugm3, so2_ugm3, co_ugm3, o3_ugm3, no2_ugm3 (konsentrasi µg/m³), ispu_pm10 … ispu_no2 (sub-indeks), ispu_max, parameter_kritis, kategori (BAIK / SEDANG / TIDAK SEHAT / SANGAT TIDAK SEHAT / BERBAHAYA).

### ⚠️ Keterbatasan (wajib ditulis di dashboard dan ringkasan proyek)
1. Ini **estimasi model satelit/reanalisis**, bukan hasil ukur stasiun SPKU. Fungsinya untuk perbandingan antarwilayah yang konsisten, karena data stasiun KLHK tidak tersedia dalam bentuk unduhan terbuka untuk semua provinsi.
<!-- VALIDASI:MULAI -->
2. **Validasi (dihitung ulang pada proyek ini, notebooks/04_eda.ipynb & 05_insights.ipynb):** estimasi CAMS Jakarta dibandingkan dengan rata-rata ISPU SPKU DLH Jakarta (File 2) yang tersedia pada 1.033 hari (2023-01-01 s.d. 2025-11-30). Korelasinya **0,81 untuk rata-rata bulanan** dan **0,53 untuk data harian**. Model **lebih tinggi rata-rata +38,9%** dibanding stasiun (MAE 30,4 poin ISPU), sehingga CAMS menandai **517 hari tidak sehat** sedangkan stasiun hanya **62 hari**. Jadi dataset ini cocok untuk membaca tren, pola musiman, dan perbandingan relatif antarwilayah, bukan untuk angka harian atau jumlah hari tidak sehat yang absolut. *(Versi awal README ini menyebut bias "sekitar 20–30%"; angka tersebut diganti dengan hasil hitung ulang di atas.)*
<!-- VALIDASI:SELESAI -->
3. Satu titik grid mewakili satu kota, sehingga variasi di dalam kota tidak tertangkap.

## File 2 – `ispu_jakarta_stasiun_DLH_2022-2025.csv` (data ukur resmi, validasi dan studi kasus)
- **Sumber:** Satu Data Jakarta – Dinas Lingkungan Hidup Provinsi DKI Jakarta
  - "Data Indeks Standar Pencemar Udara (ISPU) di Provinsi DKI Jakarta" (2024–2025)
  - "Data Indeks Standar Pencemar Udara (ISPU) di Provinsi DKI Jakarta 2023"
  - https://satudata.jakarta.go.id (cari "ISPU")
- **Periode:** 1 Des 2022 – 30 Nov 2025, harian, 5 SPKU (DKI1 Bundaran HI, DKI2 Kelapa Gading, DKI3 Jagakarsa, DKI4 Lubang Buaya, DKI5 Kebon Jeruk), 5.218 baris
- **Kolom:** tanggal, provinsi, stasiun, ispu_pm10, ispu_pm25, ispu_so2, ispu_co, ispu_o3, ispu_no2 (sudah dalam bentuk sub-indeks ISPU dari DLH), ispu_max, parameter_pencemar_kritis, kategori
- **Pembersihan yang dilakukan:** penulisan nama stasiun diseragamkan, nilai "-"/"NULL" diubah jadi kosong, duplikat tanggal-stasiun dibuang.

## Contoh kalimat sumber untuk dashboard
> Sumber: Copernicus Atmosphere Monitoring Service (CAMS) via Open-Meteo Air Quality API, diolah menjadi ISPU berdasarkan Permen LHK P.14/2020; Satu Data Jakarta – DLH Provinsi DKI Jakarta.
