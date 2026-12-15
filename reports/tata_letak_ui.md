# Perapian Tata Letak Dashboard

Perubahan ini hanya menyangkut **tata letak dan styling**. Data, angka, insight, status keyakinan, dan logika filter tidak berubah. Buktinya ada di bagian Verifikasi di bawah.

Screenshot halaman penuh:

| Folder | Isi |
|---|---|
| `reports/figures/ui/before/` | sebelum perbaikan, lebar 1440, 1280, dan 768 px |
| `reports/figures/ui/after/` | sesudah perbaikan, lebar yang sama |
| `reports/figures/ui/after/*_pulau.png` | skenario filter satu pulau (Sumatera) |
| `reports/figures/ui/after/*_kota.png` | skenario filter satu kota (Palembang) |

Semua masalah diukur otomatis di browser (Playwright + Chrome) dengan metrik berikut:
- selisih tinggi kartu sebaris;
- celah dan ruang kosong di dalam kartu;
- kolom kosong;
- KPI dengan tinggi/lebar/garis dasar angka berbeda;
- judul yang terpotong;
- angka yang terpotong;
- halaman yang bisa digulir ke samping.

## Akar masalah yang diperbaiki

1. **Kolom Streamlit tidak meregang.** `stColumn` berupa `display:block`, sehingga kartu dalam satu baris setinggi isinya masing-masing. Selisih tingginya sampai 637 px.
   - Kolom kini flex-kolom, dan kartu terakhir di setiap kolom ikut meregang.
   - Bagian interpretasi (`.takeaway`) didorong ke dasar kartu (`margin-top:auto`), jadi dasar kartu sebaris sejajar.
2. **Markdown Streamlit punya `margin-bottom:-16px`.** Komponen HTML (header kartu, KPI) tidak berakhir dengan `<p>`, sehingga elemen berikutnya menimpa 16 px terbawahnya. Akibatnya subjudul kartu terpotong. Margin itu dinolkan untuk komponen kita.
3. **Wadah `<style>` tema setinggi 0 tetap memakan gap.** Wadah itu kini disembunyikan.
4. **KPI memakai `st.columns`.** Akibatnya tinggi tidak sama, angka tidak sejajar, dan ada kolom yatim (7 KPI → 4 + 3 + satu kolom kosong).
   - KPI kini berupa grid HTML yang dibagi rata (7 → 4 + 3, setiap baris terisi penuh).
   - Label selalu 2 baris, sehingga angka berada pada garis dasar yang sama.
   - Angka diperkecil (container query), bukan dipotong, ketika KPI sempit.
5. **Tidak ada wadah kartu yang dibuka dan ditutup di dua `st.markdown` berbeda.** Semua kartu memakai `st.container(key="card_…")` dan di-styling lewat `.st-key-card_*`.

## Sistem grid dan spasi

- **Grid 12 kolom** lewat `ui.baris(nama, pola)`. Pola yang diizinkan hanya [12], [8,4]/[4,8], [6,6], [4,4,4], dan [3,3,3,3]; pola lain ditolak oleh `assert`.
- **Spasi:** jarak antarkartu 24 px, padding kartu 20–24 px, jarak hero ke konten 24 px. Wadah halaman `max-width` 1320 px, rata tengah.
- **Tinggi grafik seragam** (`umum.plot(..., tinggi=)`), margin 8 px, dan `automargin` untuk label sumbu:

  | Jenis grafik | Tinggi |
  |---|---|
  | Grafik utama | 360 px |
  | Grafik pendukung | 280 px |
  | Grafik per kota (heatmap, kalender, peringkat) | ±24 px per kota, 200–480 px |

- **Teks panjang:**
  - Judul dan subjudul kartu dibatasi 2 baris; teks lengkapnya ada di tooltip (`title`).
  - Chip/badge (CAMS, Jan–Okt, Kuat/Sedang/Indikatif) dipindah ke baris sendiri di bawah subjudul, supaya judul temuan dan angkanya muat.
  - Nama kota di daftar peringkat dipotong dengan "…" dan teks lengkapnya ada di tooltip.
  - Judul sumbu-x yang panjang dipecah menjadi 2 baris.
- **Isi berubah karena filter:**
  - Kartu tidak pernah hilang. Jika datanya kosong, kartu tetap tampil dengan header dan pesan "Data tidak tersedia untuk filter ini …".
  - Beranda menyusun ulang barisnya sendiri. Jika kota terpilih kurang dari 5, radar dan daftar prioritas masing-masing menjadi [12]. Jika tidak ada hari Berbahaya, kartu "paling tercemar" dan "hari Berbahaya" masing-masing menjadi [12].
  - Jumlah kartu insight yang ganjil (karena filter status) membuat kartu terakhir lebar penuh.

### Responsif

| Lebar layar | Perilaku |
|---|---|
| ≥ 1280 px | Layout penuh |
| 768–1279 px | [4,4,4] → [6,6] + [12]; KPI 4 per baris → 2 per baris; daftar peringkat 2 kolom |
| < 1200 px | [6,6] dan [8,4] → [12] + [12] (penyimpangan dari brief, lihat catatan di bawah) |
| < 1024 px | Kartu pulau: "Semua" selebar baris, 6 pulau di bawahnya |
| < 768 px | Semua kartu menumpuk satu kolom; kartu pulau 3 lalu 2 per baris |

Di semua lebar yang diuji (1440, 1280, 1024, 768, 390 px), peta dan heatmap tidak membuat halaman bisa digulir ke samping.

**Penyimpangan dari brief: [6,6] ditumpuk di bawah 1200 px.** Brief hanya meminta [4,4,4] → [6,6] + [12] pada 768–1279 px. Namun pada 1024 px dengan sidebar terbuka, kartu setengah lebar hanya ±330 px. Hasil ukurnya:
- 5 judul temuan terpotong;
- celah antar-kartu sebaris sampai 144 px.

Dengan penumpukan, kedua masalah itu hilang (0 temuan di 1024 dan 768 px).

## Before/after per halaman

Status **Beres** berarti metrik terkait bernilai 0 di semua lebar dan skenario yang diuji. Status **Sebagian** berarti masih ada sisa terukur, dengan alasan di kolom terakhir.

### Beranda

| Masalah sebelum | Ukuran sebelum (1280 px) | Status | Sesudah / alasan |
|---|---|---|---|
| Kolom kiri (2 kartu ditumpuk) vs kartu tren | Selisih tinggi 227 px | Beres | Ringkasan filter [12]; tercemar dan berbahaya [6,6]; tren [12] |
| Radar vs daftar prioritas | Selisih 85 px | Beres | [6,6] sama tinggi; jika kota < 5, masing-masing [12] |
| "Permasalahan" vs "Tujuan" | Selisih 304 px | Beres | Kini dipindahkan ke halaman Lokasi & Validasi Data (lihat "Tahap 2" di bawah) |
| KPI sebaris berbeda tinggi; angka tidak sejajar | 4 baris KPI bermasalah | Beres | Grid HTML; 0 baris bermasalah |
| Nama pulau terpotong di tengah kata ("Sumate ra") | Terlihat di screenshot | Beres | Ikon di atas label; grid 7 kolom / "Semua" + 6 / 3 / 2 |
| Nilai KPI "PM2.5" pecah menjadi "PM2./5" | Terlihat di screenshot | Beres | Angka tidak dipecah; diperkecil bila sempit |
| Judul kartu 3 baris di kartu sempit | 2 kartu | Beres | 0 judul terpotong |
| Subjudul "Ringkasan nasional/filter" tertimpa | 16 px tertimpa | Beres | Margin markdown dinolkan |
| Keterangan "… kota-hari terpilih" di sidebar hampir tak terbaca | #3A506B di atas navy | Beres | #C9D2E0 (lolos WCAG AA) |
| Kartu berbahaya lebih pendek dari kartu "paling tercemar" | — | Sebagian | Tinggi kedua kartu sudah sama. Ada ruang 77 px di atas takeaway kartu berbahaya karena isinya (angka + tombol) lebih pendek. Pada filter tanpa hari Berbahaya, kedua kartu menjadi [12] |

### Kondisi Udara

| Masalah sebelum | Ukuran sebelum | Status | Sesudah / alasan |
|---|---|---|---|
| Kategori per kota vs peringkat pulau | Selisih 579 px | Beres | Masing-masing [12] |
| Boxplot vs tren per pulau | Selisih 128 px | Beres | [6,6], kedua grafik 360 px |
| Tabel peringkat pulau terpotong (kolom "Ju…") | Terlihat di screenshot | Beres | Lebar penuh |
| Boxplot sempit: label sumbu bertumpuk, judul sumbu terpotong | Terlihat di screenshot | Beres | Lebar 6 kolom |
| Kontrol "Ukuran" di atas judul kartu | Judul tidak sejajar | Beres | Header kartu → kontrol → grafik |
| Ruang kosong di bawah grafik antartahun | `margin_b` 120 px | Beres | Margin 8 px + automargin |
| Badge "? Indikatif" pecah 2 baris | Terlihat di screenshot | Beres | `white-space: nowrap` |
| Judul tren per pulau panjang | — | Sebagian | Pada filter satu pulau/kota, judulnya dibatasi 2 baris; teks lengkap ada di tooltip |

### Waktu Rawan

| Masalah sebelum | Ukuran sebelum | Status | Sesudah / alasan |
|---|---|---|---|
| Bar per bulan vs kalender kota | Selisih 428 px | Beres | Kalender kota [12] tepat di bawah heatmap (ikut berganti saat sel diklik); per bulan dan Jambi [6,6] |
| Ruang kosong besar di bawah legenda kalender risiko | `margin_b` 130 px, tinggi 640 px | Beres | Tinggi menurut jumlah kota |
| Data heatmap kosong → `st.stop()` memotong sisa halaman | — | Beres | Pesan di dalam kartu; kartu lain tetap tampil |

### Polutan Kritis

| Masalah sebelum | Ukuran sebelum | Status | Sesudah / alasan |
|---|---|---|---|
| Donut vs komposisi per pulau | Selisih 288 px | Beres | Donut dipasangkan dengan tabel CAMS vs stasiun (I4) [6,6]; per pulau [12] |
| Ruang kosong di atas batang per pulau | `margin_t` 135 px | Beres | Margin 8 px + automargin |
| Korelasi: pemilih kota di atas judul (judul tidak sejajar dengan kartu musim) | Offset judul 103 vs 19 px | Beres | Header di posisi teratas (placeholder) |
| Takeaway korelasi vs musim tidak sejajar | Jarak ke dasar 1 vs 57 px | Beres | Takeaway rata bawah; tabel efek musim dipindah ke bawah baris |
| Judul sumbu-x musim terpotong ("… ÷ huja") | Terlihat di screenshot | Beres | Dipecah 2 baris |
| Kartu per pulau kosong tanpa header jika tidak ada hari tidak sehat | — | Beres | Header + pesan |
| Ruang di atas takeaway korelasi | — | Sebagian | 51–92 px, karena isi kartu musim (header 2 baris + badge + teks 5 baris) lebih panjang. Tinggi kedua kartu sama |

### Wilayah Prioritas

| Masalah sebelum | Ukuran sebelum | Status | Sesudah / alasan |
|---|---|---|---|
| Daftar 16 kota (sempit, tinggi) vs tabel skor | Selisih 637 px | Beres | Daftar [12] sebagai grid 4/2/1 kolom; tabel [12] |
| Nama kota/provinsi terpotong; chip turun baris | Terlihat di screenshot | Beres | Nama satu baris + tooltip |
| Kartu insight berpasangan berbeda tinggi | Selisih 43–112 px | Beres | Tinggi sama |
| Judul insight 3–4 baris | 3 kartu | Beres | Maksimal 2 baris + tooltip. Masih 1 judul terpotong (I8, kalimat terpanjang) di 1280 px |
| Kartu "Peringkat relatif" hilang jika data kosong | — | Beres | Kartu tetap ada, berisi pesan |
| Jumlah insight ganjil (filter status) → kolom yatim | — | Beres | Kartu terakhir [12] |
| Ruang di antara teks insight dan kotak "Alasan status" | — | Sebagian | 57–101 px. Panjang teks insight tetap (dari `insights.json`); urutan I1–I8 dipertahankan |

### Lokasi & Validasi Data

| Masalah sebelum | Ukuran sebelum | Status | Sesudah / alasan |
|---|---|---|---|
| 7 KPI validasi: baris kedua 3 KPI + 1 kolom kosong | 1 kolom kosong | Beres | 4 + 3, setiap baris penuh |
| KPI sebaris berbeda tinggi | 3 baris bermasalah | Beres | 0 |
| Sebaran harian di kolom [3,1] dengan kolom kanan kosong | 1 kolom kosong | Beres | Lebar penuh, 360 px |
| Sensitivitas vs cara baca | Selisih 134 px | Beres | Masing-masing [12] |
| Sumber vs metode | Selisih 191 px | Beres | Masing-masing [12]; metode dibagi [8,4] (teks + tabel kategori) |
| Galat konsol peta ("text-offset … NaN") | Muncul di setiap muat | Beres | Label kota di trace terpisah dengan ukuran marker tunggal; 0 galat |

## Verifikasi

**Angka dan tabel:** semua 88 label angka dan 32 tabel (data-label/data-value dan isi `st.dataframe`) identik dengan snapshot sebelum perubahan, pada 3 skenario: default, Sumatera+Kalimantan 2025, dan kota Palembang.

**Teks:** perbandingan tingkat kata atas semua teks yang tampil (judul temuan, takeaway, keterangan) memberi 0 kata hilang pada 3 skenario. Satu-satunya "kata baru" berasal dari komentar CSS di dalam `<style>`, yang tidak tampil di layar.

**Konsistensi:** `reports/cek_konsistensi.py` → "SEMUA ANGKA COCOK".

**AppTest:** 6 halaman × 8 skenario filter (termasuk pulau kosong, satu provinsi, Papua 2023–2025) → semua OK.

**Browser (Playwright + Chrome):**

| Lebar | Skenario filter |
|---|---|
| 1440, 1280, 768 px | Semua pulau, satu pulau (Sumatera), satu kota (Palembang) |
| 1024, 390 px | Semua pulau (metrik saja) |

Hasil:
- 0 exception;
- 0 halaman yang bisa digulir ke samping;
- 0 baris kartu dengan tinggi berbeda;
- 0 kolom kosong;
- 0 KPI tidak sejajar;
- 0 angka terpotong;
- 0 galat konsol dari aplikasi.

Masih ada 404 pada `/<halaman>/_stcore/health` saat sub-URL dibuka langsung. Itu probe bawaan frontend Streamlit, bukan dari kode kita.

**Terminal server:** hanya baris "Uvicorn server started", tanpa error atau warning.

## Tahap 2: Beranda dirampingkan (30 November 2026)

Screenshot: `reports/figures/ui/beranda/before/` dan `reports/figures/ui/beranda/after/` (Beranda, Wilayah Prioritas, Lokasi & Validasi Data pada 1440, 1280, 768 px).

### Yang dipindahkan dari Beranda

Permasalahan, Tujuan, Dataset, dan keterangan estimasi CAMS adalah komponen wajib lomba, jadi tidak dibuang, hanya dipindahkan. Isi teksnya sama persis; angka tetap dihitung dari data dan `insights.json`.

| Elemen di Beranda | Tempat baru |
|---|---|
| Kartu "Permasalahan & urgensi" | Lokasi & Validasi Data → bagian **Tentang Proyek** di atas halaman, baris [8,4] bersama "Tujuan" |
| Kartu "Tujuan" | Idem |
| Kartu "Dataset utama: estimasi CAMS" | Tentang Proyek, baris [6,6] bersama dataset validasi |
| Kartu "Dataset validasi: SPKU DLH DKI Jakarta" | Idem |
| Kotak kuning "Cara membaca dashboard ini" | Lokasi & Validasi Data, tepat di atas kartu validasi CAMS vs stasiun. Di Beranda diganti chip "ⓘ Data estimasi CAMS – lihat validasi" di bawah hero (`st.page_link` ke halaman itu; tooltip memuat r bulanan dan bias dari `insights.json`) |
| Expander "Pratinjau data hasil filter (10 baris pertama)" | Lokasi & Validasi Data, kartu [12] di bawah Tentang Proyek, bersama tombol unduh CSV (tombol di sidebar tetap ada) |

Pratinjau data diperbaiki tampilannya, tanpa mengubah data:
- tanggal tampil `DD-MM-YYYY`, tanpa "00:00:00";
- kolom teknis `tahun`, `bulan`, `lat`, `lon` disembunyikan di pratinjau, tetapi tetap ada di CSV unduhan;
- nama kolom ramah, mis. `pm25_ugm3` → "PM2.5 (µg/m³)", `ispu_max` → "ISPU (sub-indeks tertinggi)";
- kolom Pulau, Provinsi, Kota, dan Kategori diberi lebar tetap supaya tidak terpotong ("Bali & Nusa Tenggara" utuh).

### Urutan Beranda sekarang

Hero → chip info CAMS → kartu pulau → Ringkasan hasil filter [12] → Ringkasan nasional [12] → Paling tercemar | Hari Berbahaya [6,6] → Tren bulanan [12] → Radar | Wilayah prioritas [6,6]. Ringkasan nasional dinaikkan supaya kedua kartu KPI berdampingan dan wilayah prioritas menjadi bagian terakhir.

### Penyimpangan dari brief: Permasalahan | Tujuan memakai [8,4], bukan [6,6]

Teks Permasalahan kira-kira dua kali lebih panjang dari Tujuan. Pada [6,6], kartu Tujuan menyisakan ruang kosong 177 px (1440) dan 254 px (1280). Pada [8,4], sisa terbesar 30 px (1440) dan 55 px (1280). [8,4] kini ditumpuk di bawah 1200 px (sebelumnya di bawah 1024 px), karena pada 1100 px kolom 4/12 hanya 233 px. Pola [8,4] lewat `ui.baris` hanya dipakai di sini, jadi halaman lain tidak terpengaruh.

### Before/after

| Halaman · ukuran (1280 px) | Sebelum | Sesudah | Status |
|---|---|---|---|
| Beranda · jumlah kartu | 11 | 7 | Beres |
| Beranda · kotak info/expander yang menyela kartu | Kotak kuning + expander | Chip 1 baris (34 px) | Beres |
| Beranda · baris tinggi berbeda, kolom kosong, judul terpotong | 0 | 0 | Beres |
| Beranda · ruang dalam kartu | Berbahaya 77 px, Dataset validasi 49 px | Berbahaya 77 px | Sebagian: sisa lama kartu Berbahaya (angka + tombol lebih pendek dari kartu sebelahnya) |
| Lokasi & Validasi · ruang dalam kartu | — | Permasalahan 55 px, Dataset validasi 49 px | Sebagian: panjang teks tetap; di 1440 px 30 px dan 0 px |
| Wilayah Prioritas | Tidak berubah | Tidak berubah | — |

### Verifikasi tahap 2

- **Angka:** 88 label angka identik pada 3 skenario (default, Sumatera+Kalimantan 2025, Palembang). Satu-satunya tabel yang berbeda adalah pratinjau data (10 × 30 → 10 × 26), karena 4 kolom teknis sengaja disembunyikan.
- **Teks:** semua kalimat Permasalahan, Tujuan, Dataset, dan "Cara membaca" ditemukan utuh di halaman baru. Yang hilang hanya keterangan lama "Data lengkap hasil filter dapat diunduh dari tombol di sidebar.", diganti keterangan baru karena tombol kini ada di kartu.
- **Chip:** diklik di Chrome → URL `/lokasi-validasi`, judul bagian "Tentang Proyek" dan kotak "Cara membaca" tampil.
- **AppTest:** 6 halaman × 8 skenario → semua OK. `cek_konsistensi.py` → "SEMUA ANGKA COCOK".
- **Browser:** Beranda dan Lokasi & Validasi pada 1440/1280/768 px × semua pulau, Sumatera, Palembang → 0 exception, 0 halaman bergulir ke samping, 0 baris tinggi berbeda, 0 kolom kosong, 0 galat konsol.
- **Terminal server:** tidak ada error dari aplikasi. Log hanya memuat `ConnectionResetError [WinError 10054]` dari asyncio Windows saat Chrome headless pengujian menutup koneksi secara paksa.

## Tahap 3: bagian dihapus + halaman "Tentang & Insight" (30 November 2026)

Tahap ini menggantikan tahap 2: bagian "Tentang Proyek", pratinjau data, chip CAMS, dan tombol unduh dihapus dari dashboard. Isi wajib lomba (permasalahan, tujuan, dataset, insight, rekomendasi, sumber) kini dirangkum di halaman baru `/tentang-insight`. Screenshot: `reports/figures/ui/after_hapus/` (7 halaman × 1440 dan 768 px).

### Bagian yang dihapus

| Halaman | Dihapus seluruhnya | Dihapus bagian bawahnya saja (grafik tetap) |
|---|---|---|
| Beranda | Chip "ⓘ Data estimasi CAMS – lihat validasi" | Takeaway + kotak saran kartu "Paling tercemar" dan "hari Berbahaya"; caption + takeaway + kotak saran tren bulanan; kotak saran radar ("Prioritaskan: …") |
| Kondisi Udara | Kartu peringkat pulau ("Jawa 1,85× median nasional") | Caption + takeaway (+ kotak saran) pada kategori per kota, antartahun, boxplot per pulau, tren per pulau |
| Waktu Rawan | Kartu episode ekstrem (KPI, tabel, keterangan 15 episode) | Caption + takeaway + kotak saran heatmap; takeaway kalender 12 bulan kota; takeaway rata-rata per bulan; takeaway kartu Jambi; caption + takeaway kalender risiko |
| Polutan Kritis | Kartu I4 (tabel CAMS Jakarta vs Stasiun DLH); expander "Tabel efek musim per pulau" dan "Rata-rata konsentrasi polutan per kota" | Kotak saran "Prioritaskan: …" di kartu per pulau |
| Wilayah Prioritas | Seluruh bagian "Insight & rekomendasi" (kartu arti status, tab Insight/Rekomendasi/Jawaban, filter status, kartu I1–I8) | — |
| Lokasi & Validasi Data | Tentang Proyek (4 kartu), pratinjau data hasil filter, judul bagian, kartu Sumber data, Metode perhitungan ISPU, AI Assistance Disclosure, footer "Insight dibuat …" | — |
| Sidebar | Tombol "Unduh data hasil filter (CSV)" dan catatan CAMS di bawahnya | — |

Caption di bawah grafik dibuat otomatis oleh `umum.plot` dari metadata figure; grafik yang disebut di brief kini dipanggil dengan `keterangan=False`, grafik lain tetap memakai caption-nya.

### Penyusunan ulang grid

- Polutan Kritis: donut kehilangan pasangannya (I4) → dipasangkan dengan grafik komposisi per pulau [6,6] (donut lebar penuh menyisakan ruang kosong horizontal besar). Donut diberi tinggi 460 px supaya sejajar.
- Beranda: radar 280 → 360 px (tanpa kotak saran, kartunya lebih pendek dari daftar prioritas: 73 px kosong). Kartu "hari Berbahaya": blok angka + tombol diletakkan di tengah sisa tinggi kartu (pada [6,6] tersisa 88 px di dasar; [8,4] dicoba tetapi judulnya terpotong di 1280 px).

### Halaman "Tentang & Insight"

- Baris [4,4,4]: Permasalahan (3 poin) · Tujuan (3 poin) · Dataset (sumber, periode, jumlah data, variabel; angka dihitung dari data) + catatan "Estimasi model, bukan hasil ukur stasiun – disajikan sebagai perbandingan relatif."
- Baris [4,4,4] "3 Insight Utama": I1, I2, I4 (status Kuat), dipilih `konten.pilih_insight` dengan kata kunci Jawa / kemarau / PM2.5.
- Baris [6,6] "2 Rekomendasi": R1 (Jawa) dan R2 (Sumatera–Kalimantan), dipilih `konten.pilih_rekomendasi`.
- Baris [12] "Sumber Data": 2 link Satu Data Jakarta, dokumentasi Open-Meteo, Copernicus CAMS, referensi Permen LHK P.14/2020; 64 link API per kota di expander.

Field yang tidak ada di `insights.json` dan cara menanganinya:
- ringkasan pendek insight → 2 kalimat pertama `teks` (untuk insight musim: kalimat pertama + `musim.pulau_konsisten`, yaitu Sumatera, Kalimantan, Sulawesi);
- ikon rekomendasi → dipilih di tampilan menurut `wilayah`;
- "sasaran" rekomendasi → `pelaksana` (siapa) + `kota_sasaran` (di mana); kalimat = `aksi[0]`;
- link resmi Permen LHK → berkas sumber hanya menyebut domain `jdih.menlhk.go.id` / `peraturan.bpk.go.id`; kedua domain itu yang dijadikan tautan.

Tinggi halaman di 1440 px: 1.399 px (±1,55 layar 900 px).

### Verifikasi tahap 3

- **Grep** 57 potongan teks dari 20 butir brief di `app/` (py, css, json): 0 ditemukan.
- **Teks tampil** (AppTest, 7 halaman): potongan yang masih muncul berasal dari kartu yang tidak diminta dihapus, karena kalimat `insights.json` yang sama dipakai ulang di sana — lihat daftar di laporan percakapan.
- **Angka halaman baru:** 32 angka unik; semuanya ada di `insights.json` atau dihitung dari data (`64` = jumlah link API di berkas sumber).
- **AppTest:** 7 halaman × 8 skenario → semua OK. `cek_konsistensi.py` → "SEMUA ANGKA COCOK".
- **Browser:** 7 halaman × 1440/768 px → 0 exception, 0 halaman bergulir ke samping, 0 baris tinggi berbeda, 0 kolom kosong, 0 galat konsol aplikasi.
- **Sisa ruang kosong (1440 px):** kartu Tujuan 109 px (3 poin pendek vs Dataset), I1 63 px, boxplot pulau 55 px, korelasi 51 px, kartu Berbahaya 56 px (dibagi atas–bawah blok angka).

## Tahap 4: Beranda 3 kolom bertumpuk (1 Desember 2026)

Beranda disusun ulang mengikuti tata letak dashboard referensi tim: hero tetap, lalu SATU `st.columns([1, 1.25, 1])` di container `beranda_grid`. Setiap kolom berisi tumpukan kartunya sendiri. Kartu Beranda lama (ringkasan hasil filter, ringkasan nasional, kartu pulau di bawah hero, tren lebar penuh, radar dan daftar prioritas [6,6]) dihapus. Screenshot: `reports/figures/ui/beranda_v2/` (1440 / 1280 / 1100 / 768 px; skenario semua, `_pulau` = tile Sumatera, `_kota` = Palembang).

| Kolom | Kartu |
|---|---|
| Kiri | Paling tercemar · hari Berbahaya (ISPU > 300) + "LIHAT KAPAN TERJADI →" · tile 6 pulau (klik = filter, klik tile aktif = semua pulau) |
| Tengah | Tren bulanan (spline, 250 px) + paragraf kemarau vs hujan · 3 episode ekstrem terbaru |
| Kanan | Radar 6 sub-indeks (280 px) · 3 wilayah paling berisiko (skor ×100, sparkline) |

- Kartu bertinggi alami; hanya kartu terakhir tiap kolom yang meregang. Selisih tinggi isi antarkolom: 38–40 px di 1440 px, 13–28 px di 1100 px, 13–42 px di 768 px.
- Responsif: tengah lebar penuh di atas, kiri dan kanan berdampingan bila layar < 1100 px **atau** lebar konten < 1000 px (sidebar terbuka sampai ±1360 px). Pada 1280 px tiga kolom hanya 269/339/269 px (tile 70 px, selisih tinggi 225 px). Di bawah 768 px semua menumpuk.
- `reports/cek_konsistensi.py` kini mencocokkan Paling tercemar, hari Berbahaya, dan 3 skor Beranda dengan `insights.json` (sebelumnya KPI ringkasan nasional, yang sudah tidak ada).

## Tahap 5: tooltip & efek "timbul" seragam (1 Desember 2026)

**Pendekatan: tetap Plotly** (tidak beralih ke streamlit-echarts). Heatmap Waktu Rawan bergantung pada klik-seleksi Plotly, dan pindah pustaka berarti menulis ulang 18 grafik serta menambah dependensi. Bagian yang tidak tersedia bawaan di Plotly dibuat dengan:
- CSS: sudut membulat (garis tepi 10 px bersambungan bulat, sewarna latar), bayangan `drop-shadow`, label nilai sumbu berbahasa Inggris disembunyikan;
- `app/styles/interaksi.js` (dimuat lewat `st.html(..., unsafe_allow_javascript=True)`): membaca event `plotly_hover` lalu memudarkan batang/seri lain, membesarkan titik dengan cincin putih, membingkai sel heatmap/kalender, menonjolkan irisan donut, dan menyorot baris `st.dataframe`.

Satu sumber gaya di `src/plots.py`: `HOVERLABEL`, `tooltip()`, `baris_tt()`, `fmt()` (format Indonesia), dan `apply_tooltip_style(fig, kind)` (hovermode, garis bantu vertikal, transisi 250 ms, jenis grafik di `layout.meta.tooltip`). Teks tooltip dikirim lewat `customdata`, dengan hovertemplate berakhiran `<extra></extra>`. Untuk dua grafik bertitik banyak (validasi harian, Jambi harian), angka diformat Plotly lewat placeholder supaya data grafik tidak membengkak: total 20 grafik 1,3 MB (sebelumnya 2,2 MB dengan teks penuh per titik).

| Halaman | Grafik | Tooltip | Efek hover |
|---|---|---|---|
| Beranda | Tren bulanan | Sudah | Garis bantu vertikal + titik membesar |
| Beranda | Radar sub-indeks | Sudah | Titik sumbu membesar |
| Kondisi Udara | Kategori per kota (stacked) | Sudah (persen + jumlah hari) | Batang lain memudar |
| Kondisi Udara | Antartahun (2 ukuran) | Sudah (nilai + Δ% / % hari) | Batang lain memudar |
| Kondisi Udara | Boxplot per pulau | Sudah (median, Q1–Q3, maks, pencilan) | — (satu label per kotak) |
| Kondisi Udara | Tren per pulau | Sudah | Seri lain memudar + titik membesar |
| Waktu Rawan | Heatmap kota × bulan | Sudah (+ "3 bulan puncak kota") | Sel berbingkai putih |
| Waktu Rawan | Rata-rata per bulan | Sudah (nilai + persen hari > 200) | Batang lain memudar |
| Waktu Rawan | Jambi harian | Sudah (+ Indikatif) | Garis bantu + titik membesar |
| Waktu Rawan | Kalender risiko | Sudah | Sel berbingkai putih |
| Polutan Kritis | Donut | Sudah | Irisan menonjol |
| Polutan Kritis | Komposisi per pulau | Sudah (persen + jumlah hari) | Batang lain memudar |
| Polutan Kritis | Korelasi | Sudah | Sel berbingkai putih |
| Polutan Kritis | Musim kemarau vs hujan | Sudah (rasio + persen) | Batang lain memudar |
| Wilayah Prioritas | Rasio kota | Sudah (rasio + persen thd median) | Batang lain memudar |
| Lokasi & Validasi | Peta titik / peta panas | Sudah | Penanda TIDAK membesar (peta digambar di kanvas MapLibre) |
| Lokasi & Validasi | Validasi bulanan / harian | Sudah | Garis bantu / titik membesar |

Verifikasi: 23 grafik/tab di 6 halaman, 5 titik acak per grafik di Chrome. Teks tooltip yang tampil = data titik itu, dan angka nilai muncul dalam format Indonesia. Pengecualian: scatter validasi harian, yang memiliki 1.033 titik bertumpuk sehingga Plotly memilih titik lain di posisi yang sama; kelima tooltip yang tampil dicek cocok dengan baris data aslinya. Efek hover hilang saat kursor keluar (0 sisa). AppTest 7 halaman × 8 skenario OK; `cek_konsistensi.py` cocok; 0 galat konsol dan log server bersih. Screenshot: `reports/figures/ui/tooltip/`.
## Tahap 6: mode fokus saat diklik + pop-up detail (1 Desember 2026)

**Cara kerja.** Klik elemen grafik (Plotly `plotly_click`) atau elemen HTML ber-atribut `data-fokus` (tile pulau, item episode, wilayah berisiko, daftar peringkat) ditangkap `app/styles/interaksi.js`. Skrip menulis entitasnya (JSON) ke input tersembunyi `jembatan_fokus`, lalu Streamlit menjalankan `umum.terima_klik`, yang mengisi `st.session_state["fokus"]`. Setiap trace menyimpan entitas per titik di `trace.meta["entitas"]`, dan `src/plots.terapkan_fokus()` mewarnai ulang semua grafik halaman: elemen cocok tetap penuh (batang berbingkai oranye, garis lebih tebal, titik/penanda membesar, irisan donut keluar), sisanya memudar.

Pencocokan memakai kunci yang dimiliki bersama, sehingga fokus kota juga menyorot pulaunya di boxplot, dan fokus bulan menyorot kolom bulan itu di heatmap. Klik elemen yang sama lagi, area kosong grafik, atau chip "Fokus: … ✕" melepas fokus. Fokus tidak mengubah filter, dan dilepas otomatis bila entitasnya keluar dari filter.

**Mengapa bukan `on_select`.** Seleksi bawaan `st.plotly_chart(on_select=...)` tidak mendukung donut (pie), heatmap, dan radar, dan klik ulang pada titik yang sama tidak selalu mengirim event. Jalur klik di atas seragam untuk semua jenis grafik dan elemen HTML. `@st.fragment` tidak dipakai: rerun dengan fokus dan dialog terukur 0,13–0,75 detik per halaman, dan respons klik di Chrome 0,3–0,9 detik (peta 1,6 detik).

**Pop-up.**
- Tooltip hover: judul 14 px, nilai 15 px, padding lebih lega, bayangan `0 12px 28px rgba(11,19,43,.45)`, animasi muncul (fade + naik 4 px); baris "↑ 1,97× median nasional" dan "Peringkat 3 dari 16" pada grafik kota.
- Dialog `st.dialog`, radius 24 px dengan animasi zoom-in:
  - **Detail Kota** (klik kota di peta, rasio kota, daftar peringkat, wilayah berisiko, heatmap): 4 KPI, sparkline bulanan, radar mini, skor prioritas, tombol "Fokuskan di dashboard".
  - **Detail Bulan** (klik tren bulanan atau batang per bulan): 3 kota tertinggi, rata-rata per pulau, jumlah episode ekstrem.

| Halaman | Grafik / elemen | Fokus klik | Pop-up dialog |
|---|---|---|---|
| Beranda | Tren bulanan | Ya (bulan & tahun) | Ya (Detail Bulan) |
| Beranda | Radar | Ya (polutan) | Tidak |
| Beranda | Tile pulau (badan tile; ⌄ = filter) | Ya (pulau) | Tidak |
| Beranda | Episode ekstrem terbaru | Ya (kota) | Tidak |
| Beranda | Wilayah paling berisiko | Ya (kota) | Ya (Detail Kota) |
| Kondisi Udara | Kategori per kota, antartahun | Ya (kota) | Tidak |
| Kondisi Udara | Boxplot, tren per pulau | Ya (pulau) | Tidak |
| Waktu Rawan | Heatmap kota × bulan | Ya (kota & bulan) | Ya (Detail Kota) |
| Waktu Rawan | Rata-rata per bulan | Ya (bulan) | Ya (Detail Bulan) |
| Waktu Rawan | Jambi harian | Ya (bulan) | Tidak |
| Waktu Rawan | Kalender risiko | Ya (kota & bulan) | Tidak |
| Polutan Kritis | Donut, korelasi | Ya (polutan) | Tidak |
| Polutan Kritis | Komposisi per pulau | Ya (pulau & polutan) | Tidak |
| Polutan Kritis | Musim kemarau vs hujan | Ya (pulau) | Tidak |
| Wilayah Prioritas | Daftar peringkat, rasio kota | Ya (kota) | Ya (Detail Kota) |
| Lokasi & Validasi | Peta titik, peta panas | Ya (kota) | Ya (Detail Kota) |
| Lokasi & Validasi | Validasi bulanan, harian | Ya (bulan & tahun) | Tidak |

Penyimpangan dari brief:
- Elemen yang dipudarkan pada grafik ber-legenda warna (kategori ISPU, polutan, pulau, tahun) memakai warna aslinya dengan alpha 0,2, bukan abu-biru netral, supaya kotak legenda tetap terbaca. Grafik tanpa legenda memudar ke #3A506B.
- Penanda peta MapLibre membesar lewat ukuran titik (bukan animasi). Peta panas ditandai lingkaran oranye karena kepadatan tidak punya titik tersendiri.

Verifikasi:
- AppTest 7 halaman × 6 jenis fokus tanpa exception; 7 halaman × 8 skenario filter "SEMUA OK"; `cek_konsistensi.py` cocok.
- Klik, klik ulang, area kosong, dan chip ✕ diuji di Chrome di semua halaman (screenshot sebelum/sesudah/dialog: `reports/figures/ui/fokus/`).
- Dialog Detail Kota untuk Jakarta, Palangka Raya, dan Jambi = `insights.json` (rata-rata ISPU, % hari tidak sehat, skor).

Temuan lama: `ringkasan_kota` membulatkan rata-rata ke 2 desimal, sehingga Jakarta (99,9486) tampil 100,0 di tooltip peta dan rasio kota. Dialog memakai nilai mentah (99,9).