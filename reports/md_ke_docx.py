"""Konversi reports/ringkasan_proyek.md → DOCX (A4, Times New Roman 12 pt, spasi 1,5), lalu cek jumlah halaman.

Pemakaian (dari root proyek):  python reports/md_ke_docx.py [--maks-halaman 3]
- Mendukung subset Markdown yang dipakai ringkasan: judul (#, ##), paragraf, daftar (-, 1.),
  **tebal**, *miring*, `kode`, dan tabel berisi gambar (gambar ditempatkan berdampingan).
- Jumlah halaman dihitung dengan Microsoft Word (Windows, lewat PowerShell COM) dan sekaligus
  diekspor ke PDF. Jika Word tidak tersedia, pemeriksaan halaman dilewati dengan pesan.
- Format TIDAK diubah untuk mengejar batas halaman; jika lebih dari batas, ringkas teksnya.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
FONT, UKURAN, SPASI = "Times New Roman", Pt(12), 1.5
LEBAR_TEKS_CM = 21.0 - 2 * 2.54


def atur_font(run, tebal=None, miring=None):
    run.font.name = FONT
    run.font.size = UKURAN
    run._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    if tebal is not None:
        run.bold = tebal
    if miring is not None:
        run.italic = miring


def tambah_inline(par, teks: str, tebal_dasar=False):
    """Menulis teks dengan format inline **tebal**, *miring*, `kode`."""
    for bagian in re.split(r"(\*\*.+?\*\*|\*[^*]+?\*|`[^`]+?`)", teks):
        if not bagian:
            continue
        if bagian.startswith("**"):
            atur_font(par.add_run(bagian[2:-2]), tebal=True)
        elif bagian.startswith("*"):
            atur_font(par.add_run(bagian[1:-1]), tebal=tebal_dasar, miring=True)
        elif bagian.startswith("`"):
            atur_font(par.add_run(bagian[1:-1]), tebal=tebal_dasar)
        else:
            atur_font(par.add_run(bagian), tebal=tebal_dasar)


def format_paragraf(par, setelah=Pt(0), sebelum=Pt(0)):
    pf = par.paragraph_format
    pf.line_spacing = SPASI
    pf.space_after = setelah
    pf.space_before = sebelum


def siapkan_dokumen() -> Document:
    doc = Document()
    s = doc.sections[0]
    s.page_width, s.page_height = Cm(21.0), Cm(29.7)
    for sisi in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(s, sisi, Cm(2.54))
    for nama in ("Normal", "List Bullet", "List Number"):
        st = doc.styles[nama]
        st.font.name, st.font.size = FONT, UKURAN
        st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        st.paragraph_format.line_spacing = SPASI
        st.paragraph_format.space_after = Pt(0)
    return doc


def sel_tabel(baris: str) -> list[str]:
    return [c.strip() for c in baris.strip().strip("|").split("|")]


def konversi(md_path: Path, docx_path: Path):
    doc = siapkan_dokumen()
    baris = md_path.read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(baris):
        b = baris[i].rstrip()
        if not b.strip():
            i += 1
            continue
        if b.startswith("# "):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            tambah_inline(p, b[2:], tebal_dasar=True)
            format_paragraf(p, setelah=Pt(6))
        elif b.startswith("## "):
            p = doc.add_paragraph()
            tambah_inline(p, b[3:], tebal_dasar=True)
            format_paragraf(p, sebelum=Pt(6))
            p.paragraph_format.keep_with_next = True
        elif b.startswith("- "):
            p = doc.add_paragraph(style="List Bullet")
            tambah_inline(p, b[2:])
            format_paragraf(p)
        elif re.match(r"^\d+\. ", b):
            # Nomor ditulis manual (gaya List Number Word melanjutkan nomor antar-daftar)
            nomor, teks = re.match(r"^(\d+)\. (.*)$", b).groups()
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.63)
            p.paragraph_format.first_line_indent = Cm(-0.63)
            atur_font(p.add_run(f"{nomor}.\t"))
            p.paragraph_format.tab_stops.add_tab_stop(Cm(0.63))
            tambah_inline(p, teks)
            format_paragraf(p)
        elif b.startswith("|"):
            blok = []
            while i < len(baris) and baris[i].startswith("|"):
                if not re.match(r"^\|[\s\-|:]+\|$", baris[i].strip()):
                    blok.append(sel_tabel(baris[i]))
                i += 1
            n_kol = max(len(r) for r in blok)
            tabel = doc.add_table(rows=len(blok), cols=n_kol)
            tabel.alignment = WD_TABLE_ALIGNMENT.CENTER
            # Gambar tunggal dibatasi 13 cm (tetap terbaca), gambar berdampingan dibagi rata
            lebar_gambar = Cm(13.0) if n_kol == 1 else Cm(LEBAR_TEKS_CM / n_kol - 0.3)
            for r, isi in enumerate(blok):
                for c, sel in enumerate(isi):
                    par = tabel.cell(r, c).paragraphs[0]
                    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    format_paragraf(par)
                    m = re.match(r"!\[[^\]]*\]\(([^)]+)\)", sel)
                    if m:
                        par.add_run().add_picture(str((md_path.parent / m.group(1)).resolve()), width=lebar_gambar)
                    else:
                        tambah_inline(par, sel)
            continue
        else:
            # Paragraf: gabungkan baris berurutan (baris baru Markdown = spasi)
            isi = [b]
            while i + 1 < len(baris) and baris[i + 1].strip() and not re.match(r"^(#|-|\||\d+\. )", baris[i + 1]):
                i += 1
                isi.append(baris[i].rstrip())
            p = doc.add_paragraph()
            # blok identitas (beberapa baris) rata kiri supaya isian tidak meregang; paragraf biasa rata kanan-kiri
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if len(isi) > 1 else WD_ALIGN_PARAGRAPH.JUSTIFY
            # baris kedua di blok identitas (nama tim/subtema) dipisah dengan line break
            for n, potong in enumerate(isi):
                if n:
                    p.add_run().add_break()
                tambah_inline(p, potong)
            format_paragraf(p)
        i += 1
    doc.save(docx_path)
    return docx_path


def hitung_halaman_word(docx_path: Path, pdf_path: Path) -> int | None:
    """Menghitung halaman dan mengekspor PDF memakai Microsoft Word (COM via PowerShell)."""
    if sys.platform != "win32":
        return None
    skrip = (
        "$ErrorActionPreference='Stop';"
        "$w=New-Object -ComObject Word.Application; $w.Visible=$false;"
        f"$d=$w.Documents.Open('{docx_path}', $false, $true);"
        "$n=$d.ComputeStatistics(2);"
        f"$d.ExportAsFixedFormat('{pdf_path}', 17);"
        "$d.Close($false); $w.Quit(); Write-Output $n"
    )
    try:
        hasil = subprocess.run(["powershell", "-NoProfile", "-Command", skrip], capture_output=True, text=True, timeout=180)
        return int(hasil.stdout.strip().splitlines()[-1])
    except Exception as e:  # Word tidak tersedia atau gagal
        print("Pemeriksaan halaman dengan Word gagal:", e)
        return None


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--maks-halaman", type=int, default=3)
    a = ap.parse_args()
    docx_path = konversi(REPORTS / "ringkasan_proyek.md", REPORTS / "ringkasan_proyek.docx")
    print(f"Tersimpan: {docx_path.relative_to(ROOT)} (A4, {FONT} {UKURAN.pt:g} pt, spasi {SPASI})")
    n = hitung_halaman_word(docx_path, REPORTS / "ringkasan_proyek.pdf")
    if n is None:
        print("Jumlah halaman tidak dapat dihitung otomatis; buka DOCX di Word untuk memeriksa.")
    else:
        print(f"Jumlah halaman (Microsoft Word): {n} — {'OK' if n <= a.maks_halaman else 'MELEBIHI BATAS'} (maks. {a.maks_halaman})")
        print(f"PDF draf: reports/ringkasan_proyek.pdf")
        if n <= a.maks_halaman:
            # Salinan dengan nama berkas pengumpulan (placeholder; ganti NamaTim/NamaKampus setelah identitas diisi)
            tujuan = REPORTS / "RINGKASAN_[NamaTim]_[NamaKampus].pdf"
            shutil.copyfile(REPORTS / "ringkasan_proyek.pdf", tujuan)
            print(f"Berkas pengumpulan: {tujuan.relative_to(ROOT)}")
        sys.exit(0 if n <= a.maks_halaman else 1)
