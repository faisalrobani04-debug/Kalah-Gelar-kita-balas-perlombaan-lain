# Review Juri (Simulasi) — Dashboard ISPU Antarpulau Indonesia

Tanggal review: 28 November 2026. Review dilakukan seolah-olah oleh juri, secara kritis, sebelum dan sesudah perbaikan Tahap 7.
Panduan resmi (`docs/ringkasan_guidebook.md`) tidak tersedia di folder proyek, sehingga bobot kriteria diambil dari brief tim.

## 1. Skor per kriteria

Skor 1–10. Skor tertimbang = Σ (bobot × skor).

| Kriteria | Bobot | Sebelum | Sesudah | Kelemahan konkret (sebelum) | Perbaikan yang dilakukan | Sisa kelemahan |
|---|---|---|---|---|---|---|
| Relevansi | 10% | 8 | 8 | Pembingkaian masalah menyebut "transportasi dan industri" dan "asap karhutla" sebagai **sumber**, padahal dataset tidak memuat data sumber emisi. Dampak kesehatan tidak dikuantifikasi. | Beranda, ringkasan, dan naskah kini menyebut sumber emisi sebagai dugaan yang tidak tercakup dataset. Ringkasan diberi bagian **Tujuan** yang eksplisit. | Tidak ada data populasi terpapar, jadi dampak kesehatan tetap kualitatif. |
| Kualitas data | 15% | 7 | 7 | Data utama adalah estimasi model; validasi hanya di Jakarta; 2026 belum terkonfirmasi. Istilah "31 baris dibuang" dan "293 stasiun-hari tanpa data" mudah tertukar. Definisi musim seragam tidak disebut sebagai keterbatasan. | Keterbatasan F diperjelas ("tidak tercatat dalam rentang tanggalnya"). Keterbatasan baru **H** menjelaskan bahwa definisi kemarau Mei–Okt seragam untuk semua pulau. | Sifat dasar data (model ±40 km, tanpa HC, validasi satu kota) tidak bisa diperbaiki tanpa data baru. |
| Analisis | 20% | 7 | 7 | Heatmap musiman di ringkasan memasukkan 2026 (Indikatif), sehingga sel Sep–Okt terdongkrak lonjakan yang belum terkonfirmasi. I1 (status Kuat) membuka dengan angka yang memuat 2026. Pangsa episode I3 dihitung dari sampel kecil tanpa disebut n-nya. | Gambar 1 ringkasan dan heatmap dashboard (bawaan) kini memakai 2023–2025; 2026 bisa diaktifkan lewat sakelar. I1 kini dibuka dengan angka 2023–2025. I3 menyebut ukuran sampel (23 hari episode di 3 kota) dan alasan status Sedang. | Skor prioritas utama masih memakai seluruh periode, termasuk 2026, walaupun lima teratas tetap sama tanpa 2026 (ρ = 0,96). Tidak ada interval ketidakpastian untuk rasio. Autokorelasi harian hanya ditangani dengan menekankan ukuran efek. |
| Fungsi produk | 15% | 7 | 8 | Belum dideploy. `requirements.txt` memuat jupyter, kaleido, dan python-docx, yang tidak dipakai app sehingga instalasi di Cloud lebih lama. Cold start halaman pertama 10,3 s. CSV unduhan dibuat ulang setiap halaman dimuat. | `requirements.txt` hanya berisi paket dashboard; paket notebook dan dokumen dipindah ke `requirements-dev.txt`. `scipy` diimpor lazy. CSV unduhan dibuat saat tombol diklik. Cold start turun menjadi 4,8–5,3 s. Ditambahkan `.gitignore`. Path diuji dari direktori kerja lain. | Tautan publik belum ada (harus dideploy tim). Peta memuat topojson dari CDN Plotly, sehingga butuh internet di sisi pengguna. |
| Visualisasi | 15% | 7 | 8 | Tren bulanan tidak menandai 2026 sebagai Indikatif, dan lonjakan Kalimantan memampatkan skala. Peta: titik Jakarta–Bandung bertumpuk; skala warna "% hari tidak sehat" tanpa label "estimasi CAMS" dan tanpa periode. Komposisi kategori dan parameter kritis tanpa label CAMS/caveat O3. Kalender risiko tanpa periode di judul. | Area abu-abu "2026: Indikatif (perlu konfirmasi)" ditambahkan, dan sumbu-y diberi label "(estimasi CAMS)". Ukuran titik peta dikecilkan, colorbar diberi label "estimasi CAMS", dan subjudul memuat periode filter. Label CAMS dan caveat O3 ditambahkan pada grafik kategori dan parameter kritis. Subjudul kalender memuat periode 2023–2025. | Pada filter "semua tahun", lonjakan 2026 tetap memperlebar skala sumbu-y tren (sudah dijelaskan di caption). |
| Insight & rekomendasi | 15% | 7 | 8 | R1 berjudul "dari transportasi dan industri", padahal tidak ada data sumber emisi. Rekomendasi tidak menyebut pelaksana. | R1 diubah: diawali inventarisasi sumber emisi, lalu tindakan berdasarkan hasilnya. Setiap rekomendasi diberi **pelaksana yang disarankan**, yang tampil di dashboard, ringkasan, dan naskah. | Target kuantitatif (mis. % penurunan) tidak ditetapkan, karena angka absolut CAMS bias. Indikator sengaja diarahkan ke SPKU. |
| Presentasi | 10% | 7 | 7 | Ringkasan tidak menjelaskan produk dashboard dan tidak mendefinisikan "median nasional" atau bulan kemarau. Identitas tim masih placeholder. Video belum direkam. | Ringkasan ditambah bagian Produk, definisi median nasional dan kemarau, serta caption gambar yang lebih ringkas; tetap 3 halaman tanpa mengubah font/spasi. Berkas RINGKASAN/DASHBOARD PDF dan template orisinalitas dibuat. | Video demo dan isian identitas harus dikerjakan tim. |
| **Skor tertimbang** | 100% | **7,10** | **7,55** | | | |

Skor "sesudah" menilai kondisi berkas saat ini. Skor presentasi dan fungsi produk baru bisa naik lagi setelah tautan dashboard aktif dan video direkam.

## 2. Cek konsistensi (dashboard ↔ ringkasan ↔ naskah ↔ insights.json)

Dijalankan dengan `python reports/cek_konsistensi.py` (hasil: **semua cocok**).

| Yang dicek | Cara | Hasil |
|---|---|---|
| Setiap angka di ringkasan, naskah, AI disclosure, README | Dicocokkan dengan kumpulan angka dari insights.json + fakta yang dihitung kode | Cocok |
| 8 kartu KPI Beranda + 8 metrik Validasi di dashboard | AppTest, dibandingkan dengan insights.json | Cocok |
| Status keyakinan setiap insight | Judul + status di ringkasan harus sama persis dengan JSON; status yang disebut di naskah dicocokkan dengan JSON | Cocok (13 pengecekan) |
| Istilah klaim sumber emisi tanpa data | Pencarian frasa terlarang di ringkasan & naskah | Tidak ada |
| Poin wajib (bias, 517 vs 62, r bulanan, Indikatif, HC) | Harus muncul di ringkasan & naskah | Ada |
| Halaman Insight dashboard | Membaca insights.json langsung (tanpa salinan teks) | Konsisten dengan sendirinya |

Istilah yang diseragamkan: "median nasional" kini didefinisikan sebagai median rata-rata ISPU 16 kota; "wilayah pulau" dipakai untuk 6 kelompok (karena Bali & Nusa Tenggara bukan satu pulau); "estimasi CAMS (cenderung lebih tinggi)" dipakai untuk setiap hitungan berbasis ambang absolut.

## 3. Keterbacaan grafik

| Grafik | Judul | Label sumbu & satuan | Legenda | Label "estimasi CAMS" | Label periode / "Jan–Okt" | Status |
|---|---|---|---|---|---|---|
| Sebaran ISPU per pulau | ✔ | ✔ (skala log disebut) | sumbu-x = pulau | catatan sumber | – | OK |
| Komposisi kategori per kota | ✔ | ✔ (% hari) | ✔ warna kategori resmi | **ditambahkan** | – | Diperbaiki |
| Tren bulanan per pulau | ✔ | **diperjelas** "(estimasi CAMS)" | ✔ | ✔ | ✔ + **area 2026 Indikatif** | Diperbaiki |
| Perbandingan antartahun | ✔ | ✔ | ✔ "2023 (Jan–Okt)" … | ✔ untuk jumlah hari | ✔ Jan–Okt di judul, legenda, subjudul | OK |
| Heatmap kota × bulan | ✔ | bulan/kota; colorbar "Rata-rata ISPU" | colorbar | catatan sumber | ✔ cakupan tahun; **bawaan 2023–2025** | Diperbaiki |
| Kalender risiko | ✔ | bulan/kota | ✔ (warna penuh vs garis tepi) | catatan sumber | **periode 2023–2025 ditambahkan** | Diperbaiki |
| Komposisi parameter kritis | ✔ | ✔ (% hari, n per pulau) | ✔ | **ditambahkan + caveat O3** | – | Diperbaiki |
| Korelasi antarpolutan | ✔ | polutan | colorbar ρ | catatan sumber | n hari | OK |
| Peta kota | ✔ | – (peta) | colorbar **"(estimasi CAMS)"** | **ditambahkan** | **periode filter ditambahkan** | Diperbaiki |
| Peringkat rasio kota | ✔ | ✔ (rasio ×) | ✔ warna pulau | – (ukuran relatif) | – | OK |
| Validasi bulanan / harian | ✔ | ✔ | ✔ | ✔ (dua sumber) | ✔ celah bulan tanpa data | OK |

## 4. Kesiapan deploy (hasil uji)

| Uji | Hasil |
|---|---|
| Ukuran file terbesar | `data/processed/ispu_harian_clean.csv` 3,9 MB (batas GitHub 100 MB) |
| venv baru + `pip install -r requirements.txt` (Python 3.13) | Berhasil, ± 4 menit |
| `streamlit run app/app.py` dari venv baru | 7 halaman tanpa exception; stderr hanya "Uvicorn server started" |
| App dijalankan dari direktori kerja lain | 7 halaman tanpa exception |
| Waktu muat halaman pertama (cold start, browser headless) | Sebelum: 10,3 s (28,3 s pada run pertama venv baru, termasuk kompilasi bytecode). Sesudah: 4,8–5,3 s |
| Waktu eksekusi skrip server (cold) | 4,15 s → 2,46 s |
| Tombol unduh CSV (lazy) | File terunduh: 22.400 baris |
| AppTest 7 halaman × 5 skenario filter | Semua OK |
