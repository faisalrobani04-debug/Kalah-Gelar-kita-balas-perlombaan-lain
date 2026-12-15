"""Membuat berkas pengumpulan lomba (isian identitas memakai placeholder).

Pemakaian (dari root proyek):  python reports/buat_berkas_pengumpulan.py
Menghasilkan:
- reports/DASHBOARD_[NamaTim]_[NamaKampus].docx dan .pdf : judul karya, identitas tim, tautan dashboard/GitHub/video,
  dan tautan sumber dataset (dibaca dari data/raw/daftar_link_sumber_data.txt)
- reports/ORISINALITAS_template.docx : template surat pernyataan orisinalitas dengan isian kosong

Placeholder: [NAMA TIM], [NAMA KAMPUS], [TAUTAN DASHBOARD], [TAUTAN GITHUB], [TAUTAN VIDEO].
Isi placeholder di file .docx, lalu ekspor ulang ke PDF dengan nama tim & kampus yang sebenarnya.
"""
from __future__ import annotations

import importlib.util
import logging
import sys
from pathlib import Path

from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.shared import Pt

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(REPORTS))
sys.path.insert(0, str(ROOT / "app"))

from md_ke_docx import atur_font, format_paragraf, hitung_halaman_word, siapkan_dokumen, tambah_inline  # noqa: E402

for _log in ("streamlit", "streamlit.runtime.caching.cache_data_api"):
    logging.getLogger(_log).setLevel(logging.ERROR)
import umum  # noqa: E402  (parser daftar link sumber yang sama dengan halaman Lokasi & Validasi Data)

spec = importlib.util.spec_from_file_location("buat_dokumen", REPORTS / "buat_dokumen.py")
bd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bd)

PLACEHOLDER = {"tim": "[NAMA TIM]", "kampus": "[NAMA KAMPUS]", "dashboard": "[TAUTAN DASHBOARD]",
               "github": "[TAUTAN GITHUB]", "video": "[TAUTAN VIDEO]"}


def paragraf(doc, teks="", tebal=False, tengah=False, setelah=Pt(0), sebelum=Pt(0)):
    p = doc.add_paragraph()
    if tengah:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if teks:
        tambah_inline(p, teks, tebal_dasar=tebal)
    format_paragraf(p, setelah=setelah, sebelum=sebelum)
    return p


def catatan_kuning(doc, teks):
    p = doc.add_paragraph()
    run = p.add_run(teks)
    atur_font(run, tebal=True)
    run.font.highlight_color = WD_COLOR_INDEX.YELLOW
    format_paragraf(p, setelah=Pt(6))


def tabel_isian(doc, baris: list[tuple[str, str]], lebar_label=None):
    t = doc.add_table(rows=len(baris), cols=2)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for r, (label, isi) in enumerate(baris):
        for c, teks in enumerate((label, isi)):
            par = t.cell(r, c).paragraphs[0]
            tambah_inline(par, teks, tebal_dasar=(c == 0))
            format_paragraf(par)
    return t


# ---------------------------------------------------------------------------
# 1. DASHBOARD_[NamaTim]_[NamaKampus]
# ---------------------------------------------------------------------------
def buat_dashboard() -> Path:
    doc = siapkan_dokumen()
    paragraf(doc, "TAUTAN DASHBOARD DAN SUMBER DATA", tebal=True, tengah=True, setelah=Pt(6))
    paragraf(doc, f"**{bd.JUDUL}**", tengah=True, setelah=Pt(12))
    tabel_isian(doc, [
        ("Nama tim", PLACEHOLDER["tim"]),
        ("Perguruan tinggi", PLACEHOLDER["kampus"]),
        ("Subtema / topik", "Lingkungan · ISPU antarpulau di Indonesia"),
        ("Tautan dashboard (Streamlit)", PLACEHOLDER["dashboard"]),
        ("Tautan repositori GitHub", PLACEHOLDER["github"]),
        ("Tautan video demo", PLACEHOLDER["video"]),
    ])
    paragraf(doc, "Sumber dataset", tebal=True, sebelum=Pt(12))
    for b in umum.muat_link_sumber():
        paragraf(doc, f"**{b['kode']}. {b['judul']}**", sebelum=Pt(4))
        for l in b["link"]:
            p = doc.add_paragraph(style="List Bullet")
            tambah_inline(p, (l["label"] + ": " if l["label"] else "") + l["url"])
            format_paragraf(p)
        for t in b["teks"]:
            p = doc.add_paragraph(style="List Bullet")
            tambah_inline(p, t)
            format_paragraf(p)
        if b["kota"]:
            n_link = sum(len(k["link"]) for k in b["kota"])
            p = doc.add_paragraph(style="List Bullet")
            tambah_inline(p, f"Link API per kota: {n_link} link untuk {len(b['kota'])} kota, tercantum lengkap di "
                             f"data/raw/daftar_link_sumber_data.txt (repositori) dan halaman Lokasi & Validasi Data di dashboard.")
            format_paragraf(p)
    paragraf(doc, "Data olahan", tebal=True, sebelum=Pt(8))
    p = doc.add_paragraph(style="List Bullet")
    tambah_inline(p, f"Folder data/processed/ di {PLACEHOLDER['github']}: data harian bersih ({bd.angka(bd.N_BARIS, 0)} baris kota-hari), "
                     f"data stasiun Jakarta ({bd.angka(bd.J_BARIS, 0)} baris), agregat, dan insights.json.")
    format_paragraf(p)
    p = doc.add_paragraph(style="List Bullet")
    tambah_inline(p, "Catatan: data utama adalah estimasi model CAMS (resolusi ±40 km, tanpa parameter HC), bukan hasil ukur stasiun.")
    format_paragraf(p)

    docx_path = REPORTS / "DASHBOARD_[NamaTim]_[NamaKampus].docx"
    doc.save(docx_path)
    n = hitung_halaman_word(docx_path, docx_path.with_suffix(".pdf"))
    print(f"Tersimpan: {docx_path.relative_to(ROOT)} + .pdf ({n if n is not None else '?'} halaman)")
    return docx_path


# ---------------------------------------------------------------------------
# 2. ORISINALITAS_template.docx
# ---------------------------------------------------------------------------
GARIS = "...................................................."


def buat_orisinalitas() -> Path:
    doc = siapkan_dokumen()
    catatan_kuning(doc, "CATATAN (hapus sebelum dicetak): teks Lampiran 1 guidebook tidak tersedia di folder proyek "
                        "(docs/ringkasan_guidebook.md tidak ditemukan). Template ini memakai struktur umum surat pernyataan "
                        "orisinalitas. GANTI kalimat pernyataan dengan teks resmi Lampiran 1 sebelum ditandatangani, dan "
                        "ikuti ketentuan guidebook soal meterai dan tanda tangan pembimbing.")
    paragraf(doc, "SURAT PERNYATAAN ORISINALITAS KARYA", tebal=True, tengah=True)
    paragraf(doc, "AI & Coding Dashboard Challenge 2026", tengah=True, setelah=Pt(12))
    paragraf(doc, "Kami yang bertanda tangan di bawah ini:")
    t = doc.add_table(rows=4, cols=4)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for c, h in enumerate(["No", "Nama lengkap", "NIM", "Peran (ketua/anggota)"]):
        par = t.cell(0, c).paragraphs[0]
        tambah_inline(par, h, tebal_dasar=True)
        format_paragraf(par)
    for r in range(1, 4):
        par = t.cell(r, 0).paragraphs[0]
        tambah_inline(par, str(r))
        format_paragraf(par)
    paragraf(doc, "")
    tabel_isian(doc, [
        ("Nama tim", PLACEHOLDER["tim"]),
        ("Perguruan tinggi", PLACEHOLDER["kampus"]),
        ("Judul karya", bd.JUDUL),
        ("Subtema", "Lingkungan"),
    ])
    paragraf(doc, "")
    paragraf(doc, "dengan ini menyatakan bahwa:")
    butir = [
        "Karya tersebut adalah hasil pekerjaan tim kami sendiri dan bukan hasil plagiasi karya pihak lain.",
        "Karya tersebut belum pernah dipublikasikan atau diikutsertakan dalam kompetisi lain.",
        "Seluruh data yang digunakan berasal dari sumber yang dicantumkan dan tidak dikarang atau dimanipulasi.",
        "Penggunaan tools AI telah kami deklarasikan secara lengkap dalam tabel AI Assistance Disclosure.",
        "Apabila di kemudian hari pernyataan ini terbukti tidak benar, kami bersedia menerima sanksi sesuai "
        "ketentuan panitia, termasuk diskualifikasi.",
    ]
    for n, b in enumerate(butir, 1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = p.paragraph_format.first_line_indent = None
        tambah_inline(p, f"{n}. {b}")
        format_paragraf(p)
    paragraf(doc, "Demikian surat pernyataan ini kami buat dengan sebenar-benarnya.", sebelum=Pt(6))
    paragraf(doc, f"{GARIS[:25]}, {GARIS[:12]} Desember 2026", sebelum=Pt(12), setelah=Pt(6))
    ttd = doc.add_table(rows=3, cols=3)
    ttd.alignment = WD_TABLE_ALIGNMENT.CENTER
    for c in range(3):
        for r, teks in enumerate([f"Anggota {c}" if c else "Ketua tim", "\n\n\n(tanda tangan)", f"({GARIS[:28]})"]):
            par = ttd.cell(r, c).paragraphs[0]
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER
            tambah_inline(par, teks)
            format_paragraf(par)
    paragraf(doc, "Mengetahui, dosen pembimbing (jika diwajibkan guidebook):", sebelum=Pt(12))
    paragraf(doc, "\n\n(tanda tangan)", tengah=True)
    paragraf(doc, f"({GARIS[:28]})  NIDN/NIP: {GARIS[:20]}", tengah=True)
    path = REPORTS / "ORISINALITAS_template.docx"
    doc.save(path)
    print(f"Tersimpan: {path.relative_to(ROOT)}")
    return path


if __name__ == "__main__":
    buat_dashboard()
    buat_orisinalitas()
