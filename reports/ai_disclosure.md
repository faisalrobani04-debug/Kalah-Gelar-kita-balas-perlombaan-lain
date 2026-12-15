# AI Assistance Disclosure

| No | Tools AI | Tujuan penggunaan | Bagian karya terkait |
|---|---|---|---|
| 1 | Claude (Anthropic) melalui Claude Code | Brainstorming kerangka masalah, tujuan, dan pertanyaan analisis | Tahap 1 — notebooks/01_business_understanding.ipynb |
| 2 | Claude (Anthropic) melalui Claude Code | Penulisan dan debugging kode pemeriksaan kualitas data serta preprocessing | src/load_data.py, src/preprocessing.py, notebooks/02–03 |
| 3 | Claude (Anthropic) melalui Claude Code | Pembuatan visualisasi Plotly dan uji statistik | src/plots.py, notebooks/04_eda.ipynb |
| 4 | Claude (Anthropic) melalui Claude Code | Penyusunan draf insight, rekomendasi, dan aturan status keyakinan (angka diisi otomatis oleh kode) | src/analysis.py, notebooks/05_insights.ipynb, data/processed/insights.json |
| 5 | Claude (Anthropic) melalui Claude Code | Pembuatan dan debugging dashboard Streamlit | app/ |
| 6 | Claude (Anthropic) melalui Claude Code | Perbaikan bahasa dan penyuntingan teks | Teks dashboard, notebook, dan README |

**Pernyataan:** Semua angka dihitung oleh kode dari data; keluaran AI diperiksa dan disetujui tim.

> **Catatan untuk tim:** Lengkapi tabel ini jika tim juga memakai tools AI lain (misalnya untuk desain, terjemahan, atau penyusunan video).

> Sumber tabel: `app/konten/ai_disclosure.json` (tabel ini disampaikan sebagai dokumen pendamping; tidak lagi ditampilkan di dashboard).
> Ubah file JSON tersebut, lalu jalankan `python reports/buat_dokumen.py` agar dokumen ini ikut diperbarui.
