# Langkah Manual Sebelum Pengumpulan

**Tenggat: 16 Desember 2026, 23.59 WIB.** Targetkan semua langkah selesai paling lambat 15 Desember 2026.

Urutan yang disarankan: 1 → 2 → 3 → 4 → 5 → 6 → 7. Tautan dari langkah 2 dan 4 dibutuhkan untuk langkah 5.

## 1. Push ke GitHub (repositori publik)

Git belum terpasang di komputer ini. Pilih salah satu cara.

**Cara A — Git (disarankan)**
1. Pasang Git dari https://git-scm.com/download/win, lalu buka ulang terminal.
2. Buat repositori **Public** baru di https://github.com/new (tanpa README, karena proyek sudah punya).
3. Dari folder root proyek:
   ```bash
   git init
   git add .
   git status          # pastikan venv/, __pycache__/, .ipynb_checkpoints/ TIDAK ikut; data/processed/ IKUT
   git commit -m "Dashboard ISPU antarpulau"
   git branch -M main
   git remote add origin https://github.com/<akun>/<repo>.git
   git push -u origin main
   ```

**Cara B — tanpa Git (unggah lewat browser)**
1. Buat repositori Public, lalu klik **Add file → Upload files**.
2. Seret folder `app`, `data`, `notebooks`, `reports`, `src`, `.streamlit`, serta file `requirements.txt`, `requirements-dev.txt`, `README.md`, `.gitignore`.
   Folder `.streamlit` tersembunyi di beberapa tampilan; pastikan ikut terunggah.
3. Jangan unggah folder venv atau `__pycache__`.

Semua file proyek < 4 MB, jauh di bawah batas GitHub (100 MB per file; 25 MB per file lewat unggah browser).

## 2. Deploy di Streamlit Community Cloud

1. Buka https://share.streamlit.io dan login dengan akun GitHub.
2. Klik **Create app → Deploy a public app from GitHub**.
3. Isi: repositori `<akun>/<repo>`, branch `main`, **Main file path** `app/app.py`.
4. **Advanced settings → Python version: 3.13** (versi yang dipakai saat pengujian).
5. Klik **Deploy**. Instalasi pertama butuh beberapa menit. Di komputer ini, instalasi `requirements.txt` di venv baru memakan ± 4 menit.
6. Salin tautan `https://<nama>.streamlit.app`.

Jika muncul error, buka **Manage app → Logs**. Penyebab paling umum adalah file yang tidak ikut terunggah, misalnya `data/processed/insights.json`.

## 3. Uji tautan di jendela incognito

1. Buka jendela penyamaran (Ctrl+Shift+N di Chrome/Edge) lalu tempel tautan dashboard.
2. Buka ketujuh halaman, ubah filter pulau/kota/tanggal/kategori, lalu klik **Atur ulang filter**.
3. Aplikasi Streamlit gratis "tidur" setelah lama tidak dipakai. Buka tautannya sehari sebelum penilaian dan sebelum merekam video supaya aplikasinya sudah aktif.

## 4. Rekam dan unggah video demo

1. Pakai skrip di `reports/naskah_presentasi.md` bagian **D** (± 4 menit; batas 3–5 menit).
2. Rekam layar dengan OBS Studio atau Xbox Game Bar (Win+G), resolusi 1920×1080, zoom browser 90%.
3. Sebelum merekam, klik **Atur ulang filter**.
4. Unggah video:
   - **YouTube:** visibilitas **Unlisted** (bukan Private), atau
   - **Google Drive:** klik kanan → Bagikan → Akses umum: **Siapa saja yang memiliki link** → Pelihat.
5. Uji tautan video di jendela incognito.

## 5. Isi placeholder

Di setiap file berikut, ganti `[NAMA TIM]`, `[NAMA KAMPUS]`, `[TAUTAN DASHBOARD]`, `[TAUTAN GITHUB]`, dan `[TAUTAN VIDEO]`:

| File | Simpan sebagai |
|---|---|
| `reports/ringkasan_proyek.docx` | `RINGKASAN_NamaTim_NamaKampus.pdf` (File → Save As → PDF). Pastikan tetap ≤ 3 halaman. Jika lebih, ringkas teks, jangan kecilkan font/spasi. |
| `reports/DASHBOARD_[NamaTim]_[NamaKampus].docx` | `DASHBOARD_NamaTim_NamaKampus.pdf` |
| `reports/ORISINALITAS_template.docx` | lihat langkah 6 |

Alternatif agar identitas permanen di sumber: ganti placeholder di `reports/buat_dokumen.py` dan `reports/buat_berkas_pengumpulan.py`, lalu jalankan:
```bash
python reports/buat_dokumen.py
python reports/md_ke_docx.py
python reports/buat_berkas_pengumpulan.py
python reports/cek_konsistensi.py
```

Jika tim memakai tools AI lain, tambahkan barisnya di `app/konten/ai_disclosure.json`, jalankan perintah di atas, lalu push ulang ke GitHub.

## 6. Surat pernyataan orisinalitas

1. Buka `reports/ORISINALITAS_template.docx`.
2. **Ganti kalimat pernyataan dengan teks resmi Lampiran 1 guidebook.** Teks di template hanya struktur umum, karena guidebook tidak tersedia di folder proyek.
3. Hapus catatan berlatar kuning, lalu isi nama, NIM, tempat, dan tanggal.
4. Cetak, tanda tangani semua anggota (dan pembimbing/meterai jika diminta guidebook), lalu pindai ke `ORISINALITAS_NamaTim_NamaKampus.pdf`.

## 7. Unggah ke form panitia

Unggah sebelum **16 Desember 2026, 23.59 WIB**:
- [ ] Tautan dashboard
- [ ] `RINGKASAN_NamaTim_NamaKampus.pdf`
- [ ] Dataset / tautan sumber (tautan GitHub folder `data/`)
- [ ] Tautan video demo
- [ ] Source code (tautan GitHub)
- [ ] `ORISINALITAS_NamaTim_NamaKampus.pdf`
- [ ] `DASHBOARD_NamaTim_NamaKampus.pdf`

Simpan bukti pengiriman (tangkapan layar atau email konfirmasi).
