# Checklist Pengumpulan Berkas Lomba

**Batas pengumpulan: 16 Desember 2026, pukul 23.59 WIB.** Kumpulkan paling lambat sehari sebelumnya untuk mengantisipasi kendala unggah.

> ⚠️ Checklist ini disusun dari brief proyek, karena file `docs/ringkasan_guidebook.md` tidak tersedia di folder proyek. Cocokkan sekali lagi dengan guidebook resmi, terutama format nama berkas, tempat unggah, dan isi surat orisinalitas (Lampiran 1).

Ganti `[NamaTim]` dan `[NamaKampus]` di nama berkas dengan nama tim dan nama kampus (format sesuai guidebook). Langkah rinci ada di `reports/langkah_manual.md`.

| ☐ | Berkas | Sumber di proyek | Yang harus dilakukan |
|---|---|---|---|
| ☐ | **Tautan dashboard** | `app/app.py` | Deploy ke Streamlit Community Cloud (main file `app/app.py`, Python 3.13). Uji tautan di jendela penyamaran (incognito) dan pastikan semua halaman terbuka tanpa login. |
| ☐ | **RINGKASAN_NamaTim_NamaKampus.pdf** | `reports/ringkasan_proyek.docx` → draf `reports/RINGKASAN_[NamaTim]_[NamaKampus].pdf` | Isi [NAMA TIM], [NAMA KAMPUS], dan [TAUTAN DASHBOARD] di DOCX, simpan sebagai PDF dengan nama yang benar, lalu pastikan tetap ≤ 3 halaman, Times New Roman 12, spasi 1,5. |
| ☐ | **Dataset / tautan sumber data** | `data/raw/`, `data/processed/`, `data/raw/daftar_link_sumber_data.txt` | Sertakan tautan repositori GitHub (folder `data/`). Tautan sumber resmi sudah tercantum di berkas DASHBOARD. |
| ☐ | **Video demo** | `reports/naskah_presentasi.md` (bagian D) | Rekam 3–5 menit sesuai skrip, unggah ke YouTube (unlisted) atau Google Drive dengan akses "siapa saja yang memiliki link". Uji tautan di jendela penyamaran. |
| ☐ | **Source code** | seluruh repositori | Push ke GitHub publik. `.gitignore` sudah menyaring venv, `__pycache__`, dan checkpoint; data dashboard tetap ikut. |
| ☐ | **ORISINALITAS_NamaTim_NamaKampus.pdf** | `reports/ORISINALITAS_template.docx` | Ganti kalimat pernyataan dengan teks resmi Lampiran 1 guidebook, hapus catatan kuning, isi identitas, tanda tangani (dan meterai/pembimbing jika diminta), lalu pindai ke PDF. |
| ☐ | **DASHBOARD_NamaTim_NamaKampus.pdf** | `reports/DASHBOARD_[NamaTim]_[NamaKampus].docx` / `.pdf` | Isi [NAMA TIM], [NAMA KAMPUS], [TAUTAN DASHBOARD], [TAUTAN GITHUB], dan [TAUTAN VIDEO], lalu simpan sebagai PDF dengan nama yang benar. Jika guidebook meminta tangkapan layar dashboard, tambahkan di halaman berikutnya. |

## Pemeriksaan akhir sebelum unggah

- [ ] Semua nama berkas sesuai format panitia (tanpa tanda kurung siku).
- [ ] Tidak ada lagi teks `[NAMA TIM]`, `[NAMA KAMPUS]`, atau `[TAUTAN …]` di PDF mana pun.
- [ ] Semua tautan (dashboard, video, GitHub) bisa dibuka tanpa login di jendela penyamaran.
- [ ] Ringkasan PDF ≤ 3 halaman setelah identitas diisi.
- [ ] Tabel AI Assistance Disclosure (`reports/ai_disclosure.md` dan halaman *Lokasi & Validasi Data*) sudah lengkap dengan semua tools AI yang dipakai tim.
- [ ] Angka di ringkasan, naskah, dan dashboard berasal dari `insights.json` terbaru: jalankan `python reports/buat_dokumen.py`, lalu `python reports/cek_konsistensi.py`.
- [ ] Surat orisinalitas memakai teks resmi Lampiran 1 dan sudah ditandatangani.
