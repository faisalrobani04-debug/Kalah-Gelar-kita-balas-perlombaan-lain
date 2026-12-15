# Dashboard ISPU Antarpulau Indonesia

Karya untuk **AI & Coding Dashboard Challenge 2026** — subtema **Lingkungan**.

Dashboard interaktif Streamlit yang membandingkan kualitas udara (Indeks Standar Pencemar Udara, ISPU) antarkota dan antarpulau di Indonesia. Dashboard ini mengidentifikasi wilayah prioritas, bulan rawan, dan polutan kritis, lalu menyajikan insight dan rekomendasi per tipe wilayah. Setiap insight diberi **status keyakinan** (Kuat / Sedang / Indikatif). Keterbatasan data model dijelaskan terbuka melalui validasi terhadap stasiun resmi.

<!-- DATA:MULAI -->
| Ringkasan | Nilai |
|---|---|
| Dataset utama | 22.400 baris kota-hari · 16 kota · 16 provinsi · 6 pulau · 1 Januari 2023 – 31 Oktober 2026 |
| Dataset validasi | 5.187 baris stasiun-hari · 5 SPKU DLH Jakarta · 1 Desember 2022 – 30 November 2025 |
| Validasi CAMS vs stasiun | r bulanan 0,81 · r harian 0,53 · bias +38,9% · 517 vs 62 hari tidak sehat |
| Prioritas Tinggi | Jakarta, Bandung, Palangka Raya, Surabaya dan Jambi |
| Insight / rekomendasi | 8 insight (berstatus keyakinan) · 4 rekomendasi |
<!-- DATA:SELESAI -->

> Tabel di atas dibuat otomatis oleh `python reports/buat_dokumen.py` dari `data/processed/insights.json`.

## Fitur dashboard

| Halaman | Isi |
|---|---|
| Beranda (`/`) | Hero "Bagaimana kualitas udara antarpulau Indonesia?", lalu 3 kolom bertumpuk: paling tercemar · hari Berbahaya + "Lihat kapan terjadi" · tile 6 pulau (klik = filter) │ tren bulanan · episode ekstrem terbaru │ radar sub-indeks · wilayah paling berisiko (skor 0–100 + sparkline) |
| Kondisi Udara (`/kondisi-udara`) | Distribusi kategori per kota, perbandingan antartahun (periode Jan–Okt), sebaran per pulau, tren per pulau |
| Waktu Rawan (`/waktu-rawan`) | Heatmap kota × bulan yang selnya bisa diklik, 12 bulan kota terpilih, rata-rata per bulan (musim kemarau disorot), episode Jambi tahun terakhir (Indikatif), kalender risiko |
| Polutan Kritis (`/polutan-kritis`) | Donut & komposisi parameter kritis per pulau, korelasi di dalam kota, musim kemarau vs hujan |
| Wilayah Prioritas (`/wilayah-prioritas`) | Daftar & tabel Skor Prioritas, uji sensitivitas, peringkat relatif kota |
| Lokasi & Validasi Data (`/lokasi-validasi`) | Peta titik kota / peta panas, kotak "Cara membaca dashboard ini", validasi CAMS vs stasiun DLH Jakarta, sensitivitas, keterbatasan |
| Tentang & Insight (`/tentang-insight`) | Ringkasan ±1,5 layar: permasalahan, tujuan, dataset, 3 insight utama (status Kuat), 2 rekomendasi, sumber data + 64 link API per kota |

Filter bertingkat di sidebar (Periode → Pulau → Provinsi → Kota, plus Kategori ISPU).

Setiap halaman analisis dibuka dengan hero berisi satu pertanyaan kunci, gauge busur, dan satu KPI. Kartu grafik berpola sama: judul = kalimat temuan yang dihitung dari data, ikon ⓘ berisi metode, subjudul + satuan, grafik interaktif; sebagian kartu diakhiri interpretasi singkat. Insight dan rekomendasi utama dirangkum di halaman *Tentang & Insight* (dipilih dari `insights.json` oleh `app/components/konten.py`). Rincian desain, kontras WCAG, dan keterbatasan ada di `reports/redesain_ui.md`. Sistem grid 12 kolom, aturan responsif, dan tabel before/after perapian tata letak ada di `reports/tata_letak_ui.md`; screenshot di `reports/figures/ui/before/` dan `reports/figures/ui/after/`.

## Struktur folder

```
├── app/
│   ├── app.py              # titik masuk dashboard: konfigurasi, filter global, navigasi
│   ├── umum.py             # muat data (cache), filter, komponen tampilan
│   ├── components/ui.py    # komponen UI: hero, kartu, gauge busur, takeaway, daftar peringkat, kartu pulau
│   ├── components/konten.py # pemilih isi halaman Tentang & Insight dari insights.json & daftar link sumber
│   ├── components/dialog.py # dialog Detail Kota / Detail Bulan (dibuka saat kota/bulan diklik)
│   ├── styles/theme.css    # tema: sidebar gelap, konten krem, kartu putih, efek timbul
│   ├── styles/interaksi.js # efek hover grafik (memudar, titik membesar, sel berbingkai) & sorot baris tabel
│   ├── assets/logo.svg     # logo sidebar
│   ├── halaman/            # 7 halaman dashboard
│   └── konten/             # ai_disclosure.json (sumber tabel reports/ai_disclosure.md)
├── .streamlit/config.toml  # tema: konten terang, sidebar gelap (warna & font)
├── data/
│   ├── raw/                # data asli + README dataset + daftar link sumber (CSV mentah tidak diubah)
│   └── processed/          # data bersih, agregat, episode, kalender risiko, insights.json
├── notebooks/              # 01_business_understanding … 05_insights (jalankan berurutan)
├── src/                    # load_data, preprocessing, plots, analysis (dipakai notebook & dashboard)
├── reports/
│   ├── figures/            # grafik PNG
│   ├── ringkasan_proyek.md / .docx
│   ├── naskah_presentasi.md, ai_disclosure.md, checklist_pengumpulan.md
│   ├── review_juri.md, langkah_manual.md
│   ├── RINGKASAN_/DASHBOARD_[NamaTim]_[NamaKampus].pdf, ORISINALITAS_template.docx
│   ├── buat_dokumen.py     # membuat dokumen dari insights.json
│   ├── md_ke_docx.py       # konversi ringkasan ke DOCX/PDF (A4, TNR 12, spasi 1,5) + cek ≤ 3 halaman
│   ├── buat_berkas_pengumpulan.py  # PDF tautan dashboard + template surat orisinalitas
│   └── cek_konsistensi.py  # cek angka & status keyakinan dokumen/dashboard vs insights.json
├── requirements.txt        # paket untuk dashboard (dipakai Streamlit Community Cloud)
├── requirements-dev.txt    # + jupyter, kaleido, python-docx (notebook, ekspor PNG, dokumen)
└── README.md
```

## Instalasi & menjalankan

Butuh Python 3.11 atau lebih baru (diuji dengan Python 3.13). Semua perintah dijalankan dari folder root proyek.

```bash
pip install -r requirements.txt        # cukup untuk menjalankan dashboard
streamlit run app/app.py
```

Untuk menghasilkan ulang seluruh analisis dan dokumen (butuh `requirements-dev.txt`; konversi PDF memakai Microsoft Word di Windows):

```bash
pip install -r requirements-dev.txt
jupyter nbconvert --to notebook --execute --inplace notebooks/0*.ipynb   # notebook 01–05 berurutan
python reports/buat_dokumen.py                                            # ringkasan, naskah, AI disclosure
python reports/md_ke_docx.py                                              # ringkasan → DOCX/PDF (+ cek jumlah halaman)
python reports/buat_berkas_pengumpulan.py                                 # PDF tautan dashboard + template orisinalitas
python reports/cek_konsistensi.py                                         # verifikasi angka & status keyakinan
```

Semua path di dalam kode dibentuk dari lokasi file (`Path(__file__)`), sehingga aman dijalankan dari folder mana pun.

## Deploy ke Streamlit Community Cloud

1. Buat repositori **publik** di GitHub, lalu push seluruh isi proyek, termasuk `data/processed/`, `data/raw/`, `.streamlit/`, dan `requirements.txt`.
   ```bash
   git init
   git add .
   git commit -m "Dashboard ISPU antarpulau"
   git branch -M main
   git remote add origin https://github.com/<akun>/<repo>.git
   git push -u origin main
   ```
2. Buka **https://share.streamlit.io**, login dengan akun GitHub, lalu klik **Create app → Deploy a public app from GitHub**.
3. Pilih repositori dan branch `main`, lalu isi **Main file path** dengan `app/app.py`.
4. Pada *Advanced settings*, pilih Python 3.13 (versi yang dipakai saat pengujian). Klik **Deploy** dan tunggu instalasi paket selesai.
5. Salin tautan aplikasi (`https://<nama>.streamlit.app`) untuk berkas pengumpulan.

Panduan langkah demi langkah (termasuk unggah tanpa Git, uji incognito, dan rekam video) ada di `reports/langkah_manual.md`.

## Sumber data

- **Copernicus Atmosphere Monitoring Service (CAMS)** melalui **Open-Meteo Air Quality API**: https://open-meteo.com/en/docs/air-quality-api · https://atmosphere.copernicus.eu/
- **Satu Data Jakarta — DLH Provinsi DKI Jakarta** (ISPU SPKU): https://satudata.jakarta.go.id
- **Permen LHK No. P.14/MENLHK/SETJEN/KUM.1/7/2020** tentang Indeks Standar Pencemar Udara
- Daftar tautan lengkap per kota ada di `data/raw/daftar_link_sumber_data.txt`.
- **Batas provinsi untuk peta 3D**: Deny Herianto, repositori `indonesia-geojson-topojson-maps-with-38-provinces` (https://github.com/denyherianto/indonesia-geojson-topojson-maps-with-38-provinces), lisensi Creative Commons Atribusi (CC BY, https://creativecommons.org/licenses/by/4.0/). Perubahan: disederhanakan, digabung per provinsi, dan garis pulau diturunkan oleh `app/static/vinora/data/buat_peta3d.py` → `app/static/vinora/data/peta3d.json`. Hanya batas wilayah; tidak ada nilai ISPU yang berasal dari berkas ini.

## Peta 3D (dashboard Vinora)

Peta di dashboard berupa peta 3D (ECharts + ECharts-GL, versi dikunci di `app/static/vinora/index.html`): 16 provinsi studi ditinggikan dan diwarnai menurut kategori ISPU, ada kerucut Peringatan (jumlah hari ISPU > 300), lapisan *Batang* (tinggi = rata-rata ISPU) dan *Sebaran*, serta tab *Kualitas Udara* | *Episode Ekstrem*. Bila browser tidak mendukung WebGL, dashboard otomatis memakai peta 2D Leaflet. Peta 2D juga bisa dipaksa dengan menambahkan `?peta=2d` pada URL aplikasi. Screenshot ada di `reports/figures/ui/peta3d/`.

## Kategori ISPU (Permen LHK P.14/2020)

| Rentang | Kategori | Warna |
|---|---|---|
| 0–50 | Baik | Hijau |
| 51–100 | Sedang | Biru |
| 101–200 | Tidak Sehat | Kuning |
| 201–300 | Sangat Tidak Sehat | Merah |
| > 300 | Berbahaya | Hitam |

## Keterbatasan

- Data utama adalah **estimasi model reanalisis CAMS**, bukan hasil ukur stasiun. Angka absolutnya cenderung lebih tinggi daripada stasiun (lihat tabel di atas), sehingga insight disajikan sebagai **perbandingan relatif**.
- Parameter **HC tidak tersedia**, sehingga ISPU dihitung dari 6 parameter.
- Data tahun terakhir hanya sampai Oktober, dan lonjakan pada tahun itu berstatus **Indikatif** sampai dikonfirmasi dengan data ISPU KLHK atau data hotspot.
- Validasi hanya bisa dilakukan untuk Jakarta, karena data stasiun terbuka hanya tersedia di sana.

## Penggunaan AI

Lihat `reports/ai_disclosure.md` atau halaman *Lokasi & Validasi Data* di dashboard.
