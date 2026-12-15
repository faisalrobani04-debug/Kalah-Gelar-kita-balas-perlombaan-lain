# Redesain UI Dashboard — Gaya Kartu Terang (mengikuti struktur dashboard referensi tim)

Redesain ini menggantikan tema gelap "glass" sebelumnya. Yang berubah hanya **tampilan dan interaksi**. Data, perhitungan, angka, insight, dan status keyakinan tidak berubah.

**Verifikasi angka.** Semua label angka (47) dan isi tabel (21) yang tampil sebelum redesain dicari lagi di seluruh halaman baru pada dua skenario filter. Hasilnya: **semuanya identik**. `reports/cek_konsistensi.py` juga tetap cocok dengan `insights.json`.

## Struktur halaman

| Menu (ikon) | URL | Pertanyaan kunci di hero | Gauge | KPI hero |
|---|---|---|---|---|
| Beranda (home) | `/` | Bagaimana kualitas udara antarpulau Indonesia? | Kategori ISPU dari rata-rata data terfilter | Rata-rata ISPU |
| Kondisi Udara (air) | `/kondisi-udara` | Seberapa sering udara tidak sehat? | % hari tidak sehat (estimasi CAMS) | Kota-hari terpilih |
| Waktu Rawan (schedule) | `/waktu-rawan` | Kapan udara paling berbahaya? | Bulan puncak | Jumlah episode |
| Polutan Kritis (science) | `/polutan-kritis` | Polutan apa yang paling berpengaruh? | % hari polutan dominan | Polutan kritis dominan |
| Wilayah Prioritas (crisis_alert) | `/wilayah-prioritas` | Wilayah mana yang perlu ditangani dulu? | Skor prioritas tertinggi di lokasi terpilih | Prioritas tertinggi |
| Lokasi & Validasi Data (location_on) | `/lokasi-validasi` | Seberapa bisa dipercaya datanya? | Korelasi bulanan CAMS vs stasiun | Bias rata-rata CAMS |

Setiap kartu grafik berpola sama:
- (a) judul berupa kalimat temuan yang dihitung dari data terfilter;
- (b) ikon ⓘ dengan tooltip metode;
- (c) subjudul dan satuan;
- (d) grafik interaktif;
- (e) interpretasi dengan **kalimat aksi tebal**, yang diambil dari rekomendasi atau insight di `insights.json`.

Tata letak kartu (grid 12 kolom, tinggi sejajar, responsif) dirapikan pada tahap berikutnya; lihat `reports/tata_letak_ui.md`.

## Interaksi

- **Filter bertingkat di sidebar:** Periode → Pulau → Provinsi → Kota, ditambah Kategori ISPU. Setiap filter punya ikon bantuan. Pilihan provinsi dan kota menyesuaikan pulau yang dipilih.
- **Kartu pulau di Beranda:** klik untuk memfilter pulau; "Semua" mengembalikan semua pulau.
- **Tombol "Lihat kapan terjadi":** pindah ke halaman Waktu Rawan.
- **Heatmap kota × bulan di Waktu Rawan bisa diklik** (`on_select="rerun"`). Sel yang diklik menyorot baris kota dan kolom bulan. Grafik rata-rata per bulan dan kalender 12 bulan di bawahnya ikut berganti ke kota itu. Tombol "Hapus sorotan" mengembalikan tampilan semula.
- **Peta di Lokasi & Validasi:** tab "Titik kota / Peta panas", bisa di-zoom dengan scroll atau cubit, dan tombol "Lihat seluruh Indonesia" mereset zoom.
- **Data kosong:** jika hasil filter kosong, halaman menampilkan pesan ramah, bukan error. Delapan skenario filter diuji di semua halaman (48 kombinasi), termasuk pulau kosong, satu provinsi, dan Papua 2023–2025.

## Warna dan kontras (WCAG AA)

Semua pasangan warna yang dipakai lolos (tabel lengkap: `reports/figures/ui/kontras_wcag.md`, dibuat oleh `reports/cek_kontras.py`). Ada tiga penyimpangan dari palet yang diminta, semuanya karena kontras:

| Warna diminta | Masalah | Pengganti |
|---|---|---|
| `#5BC0DE` untuk garis tren | Hanya 2,09:1 di atas putih (syarat objek grafis 3:1) | Garis `#2A9BC4` (3,19:1); `#5BC0DE` tetap dipakai sebagai isian area |
| `#D97706` sebagai `primaryColor` Streamlit | Streamlit memakainya sebagai warna **teks** pilihan aktif (segmented control, pills) → 3,19:1 | `primaryColor = #B45309` (5,02:1). Grafik, sorotan, dan tombol unduh tetap `#D97706` |
| Tag filter oranye bawaan | Teks putih di atas `#D97706` hanya 3,19:1 | Tag krem `#F4D6B0` dengan teks navy (13:1) |

Warna kategori ISPU tetap standar dan hanya dipakai untuk informasi kategori. Teks di atasnya dipilih supaya ≥ 4,5:1.

## Elemen referensi yang tidak bisa ditiru persis

| Elemen referensi | Kendala | Alternatif yang dipakai |
|---|---|---|
| Heatmap jam × bulan | Data per jam tidak tersedia. Data per jam tidak boleh dibuat dari data harian, dan pengunduhan ulang lewat `src/scripts_data/ambil_data_cams.py` tidak dilakukan (skrip itu tidak ada di proyek) | Heatmap kota × bulan yang bisa diklik |
| Tab menu aktif yang benar-benar "keluar" dari sidebar ke area konten | Sidebar Streamlit punya kontainer sendiri dan tidak bisa menumpuk ke area konten | Tab aktif berwarna latar konten, menempel ke tepi kanan sidebar dengan sudut membulat di kiri |
| Judul grafik yang membungkus baris di kartu sempit | Judul Plotly tidak bisa membungkus baris otomatis | Judul grafik diganti header kartu; subjudul dan sumber (termasuk label "Jan–Okt" dan "estimasi CAMS") tampil sebagai keterangan di bawah grafik |
| Klik langsung pada sel heatmap | Seleksi Streamlit tidak bekerja pada trace heatmap Plotly | Lapisan titik transparan di atas setiap sel menangkap klik dan sekaligus menampilkan tooltip |
| Sorotan hasil klik pada peta | Seleksi pada peta MapLibre Plotly terbatas | Peta bisa di-zoom dan direset; sorotan klik dipusatkan di heatmap |
| Peta panas yang halus | Hanya ada 16 titik kota | Peta panas berbobot rata-rata ISPU, diberi catatan bahwa ini sebaran visual 16 titik, **bukan** interpolasi |
| Animasi masuk halaman | Streamlit merender ulang halaman | Transisi hover pada kartu pulau; dihormati `prefers-reduced-motion` |

## Halaman referensi

Tautan referensi (`da2026-dashboard-bps-bismillahpastisatu.streamlit.app`) adalah aplikasi Streamlit yang dirender di browser. Struktur halaman ini mengikuti deskripsi tertulis di brief, bukan hasil membuka situsnya.

## Perbaikan bug yang ditemukan selama pengujian

`src/preprocessing.ringkasan_kota` gagal (`unstack`) jika data terfilter tidak memuat satu pun hari tidak sehat, misalnya filter Papua 2023–2025. Fungsi ini diperbaiki secara defensif. Hasil untuk seluruh data tetap identik dengan `data/processed/ringkasan_kota.csv`.
