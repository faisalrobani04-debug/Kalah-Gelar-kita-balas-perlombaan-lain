"""Komponen UI reusable: hero, kartu, gauge busur, takeaway, KPI, sparkline, badge.

Semua komponen hanya MENAMPILKAN nilai yang sudah dihitung (dari insights.json atau data olahan);
tidak ada perhitungan statistik baru di sini. Angka utama ditandai atribut data-label/data-value
supaya bisa diperiksa otomatis (reports/cek_konsistensi.py).
"""
from __future__ import annotations

import html
import math
import re
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from src import plots as pl  # noqa: E402

CSS_PATH = Path(__file__).resolve().parents[1] / "styles" / "theme.css"
JS_PATH = CSS_PATH.with_name("interaksi.js")
STATUS_IKON = {"Kuat": "✔", "Sedang": "◐", "Indikatif": "?"}


@st.cache_data(show_spinner=False)
def _baca_css() -> str:
    return CSS_PATH.read_text(encoding="utf-8")


@st.cache_data(show_spinner=False)
def _baca_js() -> str:
    return JS_PATH.read_text(encoding="utf-8")


def pasang_tema() -> None:
    """Menyuntikkan theme.css, skrip efek hover grafik (interaksi.js), dan template Plotly dashboard (ispu_kartu).

    Skrip dijalankan di dokumen halaman (st.html, unsafe_allow_javascript) dan hanya memasang efek visual pada
    event hover Plotly; wadahnya disembunyikan di theme.css (.st-key-ispu_js)."""
    # Warna kategori ISPU sebagai variabel CSS (--kat1..5, --kat1-teks..) dari satu sumber: src/plots.py
    warna = "".join(f"--kat{i}:{pl.WARNA_KATEGORI[k]};--kat{i}-teks:{pl.TEKS_DI_ATAS_KATEGORI[k]};"
                    for i, k in enumerate(pl.LABEL_KATEGORI, 1))
    st.markdown(f"<style>:root{{{warna}}}{_baca_css()}</style>", unsafe_allow_html=True)
    with st.container(key="ispu_js"):
        st.html(f"<script>{_baca_js()}</script>", unsafe_allow_javascript=True)
    pl.pakai_tema("dashboard")


def _e(teks) -> str:
    return html.escape(str(teks), quote=True)


def md_ke_html(teks: str) -> str:
    """Escape HTML lalu ubah **tebal** Markdown menjadi <b> (untuk teks insight di dalam blok HTML)."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", _e(teks))


def tampil(html_teks: str) -> None:
    st.markdown(html_teks, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Chip & badge
# ---------------------------------------------------------------------------
def chip(teks: str, gaya: str = "") -> str:
    return f'<span class="chip{" chip-" + gaya if gaya else ""}">{_e(teks)}</span>'


def badge(status: str) -> str:
    """Badge status keyakinan: ikon + label (tidak bergantung warna saja)."""
    kunci = next((k for k in STATUS_IKON if status.startswith(k)), "Indikatif")
    return f'<span class="badge badge-{kunci}">{STATUS_IKON[kunci]} {_e(status)}</span>'


# ---------------------------------------------------------------------------
# Gauge busur ~270° (SVG)
# ---------------------------------------------------------------------------
def _titik(cx, cy, r, t):
    a = math.radians(135 + 270 * t)
    return cx + r * math.cos(a), cy + r * math.sin(a)


def _busur(cx, cy, r, t0, t1):
    x0, y0 = _titik(cx, cy, r, t0)
    x1, y1 = _titik(cx, cy, r, t1)
    besar = 1 if (t1 - t0) * 270 > 180 else 0
    return f"M {x0:.1f} {y0:.1f} A {r} {r} 0 {besar} 1 {x1:.1f} {y1:.1f}"


def arc_gauge(nilai: float, vmin: float, vmax: float, teks_tengah: str, teks_bawah: str = "",
              ticks: list[tuple[float, str]] | None = None, segmen: list[tuple[float, float, str]] | None = None,
              aria: str = "") -> str:
    """SVG gauge busur 270° dengan titik penanda. `segmen` = pita tipis berwarna (mis. batas kategori ISPU)."""
    cx, cy, r = 120, 118, 92
    t = 0 if vmax == vmin else max(0.0, min(1.0, (nilai - vmin) / (vmax - vmin)))
    bagian = [f'<path d="{_busur(cx, cy, r, 0, 1)}" stroke="rgba(255,255,255,0.16)" stroke-width="14" fill="none" stroke-linecap="round"/>']
    for v0, v1, w in segmen or []:
        a0, a1 = (max(0, (v0 - vmin) / (vmax - vmin)), min(1, (v1 - vmin) / (vmax - vmin)))
        if a1 > a0:
            bagian.append(f'<path d="{_busur(cx, cy, r - 15, a0, a1)}" stroke="{w}" stroke-width="4" fill="none"/>')
    if t > 0.001:
        bagian.append(f'<path d="{_busur(cx, cy, r, 0, t)}" stroke="#F4D6B0" stroke-width="14" fill="none" stroke-linecap="round"/>')
    for v, lab in ticks or []:
        tt = (v - vmin) / (vmax - vmin)
        x, y = _titik(cx, cy, r + 17, tt)
        bagian.append(f'<text x="{x:.1f}" y="{y + 3:.1f}" font-size="10" fill="#C9D2E0" text-anchor="middle">{_e(lab)}</text>')
    px, py = _titik(cx, cy, r, t)
    bagian.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="10" fill="#F4D6B0" stroke="#FFFFFF" stroke-width="3"/>')
    bagian.append(f'<text x="{cx}" y="{cy + 6}" font-size="30" font-weight="800" fill="#FFFFFF" text-anchor="middle" '
                  f'font-family="Plus Jakarta Sans, Inter, sans-serif">{_e(teks_tengah)}</text>')
    if teks_bawah:
        bagian.append(f'<text x="{cx}" y="{cy + 30}" font-size="12" fill="#F4D6B0" text-anchor="middle" font-weight="700">{_e(teks_bawah)}</text>')
    return (f'<svg viewBox="0 0 240 225" role="img" aria-label="{_e(aria or teks_tengah)}" '
            f'xmlns="http://www.w3.org/2000/svg">{"".join(bagian)}</svg>')


# ---------------------------------------------------------------------------
# Hero, kartu, takeaway, KPI
# ---------------------------------------------------------------------------
def hero(judul: str, pertanyaan: str, gauge_svg: str, kpi_label: str, kpi_value: str, kpi_satuan: str = "",
         ikon: str = "air", eyebrow: str = "", sub: str = "") -> None:
    """Hero card: gradien + motif gelombang, judul, pertanyaan kunci, gauge, dan satu KPI berikon."""
    tampil(
        f'<div class="hero"><div class="hero-grid"><div>'
        f'<div class="hero-eyebrow">{_e(eyebrow)}</div><div class="hero-judul">{_e(judul)}</div>'
        f'<div class="hero-tanya">{_e(pertanyaan)}</div>' + (f'<div class="hero-sub">{_e(sub)}</div>' if sub else "")
        + f'<div class="hero-kpi" data-label="{_e(kpi_label)}" data-value="{_e(kpi_value)}">'
        f'<div class="ikon"><span class="material-symbols-rounded">{_e(ikon)}</span></div>'
        f'<div><div class="lbl">{_e(kpi_label)}</div><div class="val">{_e(kpi_value)}'
        + (f'<small>{_e(kpi_satuan)}</small>' if kpi_satuan else "") + '</div></div></div>'
        f'</div><div class="hero-gauge">{gauge_svg}</div></div></div>')


def kepala_halaman(judul: str, pertanyaan: str, eyebrow: str = "") -> None:
    """Hero ringkas (tanpa gauge & KPI) untuk halaman teks pendek, mis. "Tentang & Insight"."""
    tampil(f'<div class="hero hero-ringkas"><div class="hero-eyebrow">{_e(eyebrow)}</div>'
           f'<div class="hero-judul">{_e(judul)}</div><div class="hero-tanya">{_e(pertanyaan)}</div></div>')


def judul_bagian(judul: str, sub: str | None = None) -> None:
    """Judul bagian halaman (di luar kartu), mis. "Tentang Proyek". Div ber-role heading supaya Streamlit tidak
    menambahkan ikon tautan jangkar seperti pada <h2> markdown."""
    tampil(f'<div class="judul-bagian"><div class="jb-judul" role="heading" aria-level="2">{_e(judul)}</div>'
           + (f'<div class="jb-sub">{_e(sub)}</div>' if sub else "") + "</div>")


def card(nama: str, aksen: bool = False, **kw):
    """Container kartu putih (dipakai dengan `with`). Gaya dari class st-key-card_* di theme.css."""
    return st.container(key=f"card_{'aksen_' if aksen else ''}{nama}", **kw)


GRID_SAH = {(12,), (8, 4), (4, 8), (6, 6), (4, 4, 4), (3, 3, 3, 3)}


def baris(nama: str, lebar: tuple[int, ...]):
    """Satu baris grid 12 kolom: [12], [8,4]/[4,8], [6,6], [4,4,4], atau [3,3,3,3].

    Kolom dibungkus container ber-key `baris_<pola>_<nama>` supaya theme.css bisa mengatur perilaku responsifnya
    (mis. [4,4,4] → [6,6] + [12] pada 768–1279 px). Kartu di dalam satu baris dibuat sama tinggi oleh CSS.
    """
    lebar = tuple(lebar)
    assert lebar in GRID_SAH and sum(lebar) == 12, f"Pola grid {lebar} tidak dipakai"
    wadah = st.container(key=f"baris_{'-'.join(map(str, lebar))}_{nama}")
    return wadah.columns(list(lebar), gap="medium", vertical_alignment="top")


def _polos(teks: str) -> str:
    return re.sub(r"\*\*(.+?)\*\*", r"\1", str(teks))


def card_header(judul: str, info: str | None = None, sub: str | None = None, kanan: str = "") -> None:
    """Header kartu: (a) kalimat temuan, (b) ikon ⓘ bertooltip metode, (c) subjudul + satuan.

    Judul & subjudul dibatasi 2 baris (CSS line-clamp); teks lengkap ada di tooltip (atribut title)."""
    ikon = (f'<span class="info" tabindex="0" aria-label="Metode">i<span class="tip">{_e(info)}</span></span>'
            if info else "")
    # Chip/badge (CAMS, Jan–Okt, Kuat/Sedang/Indikatif) di baris sendiri di bawah subjudul → judul mendapat hampir
    # seluruh lebar kartu sehingga kalimat temuan (termasuk angkanya) muat dalam 2 baris.
    tampil(f'<div class="card-head"><div class="card-teks"><div class="card-judul" title="{_e(_polos(judul))}">'
           f'{md_ke_html(judul)}</div>'
           + (f'<div class="card-sub" title="{_e(_polos(sub))}">{md_ke_html(sub)}</div>' if sub else "")
           + (f'<div class="card-meta">{kanan}</div>' if kanan else "")
           + f'</div><div class="card-kanan">{ikon}</div></div>')


def takeaway(teks: str, aksi: str | None = None) -> None:
    """(e) Paragraf interpretasi + kalimat aksi TEBAL. Di dalam kartu, blok ini didorong ke dasar kartu (CSS)."""
    tampil(f'<div class="takeaway">{md_ke_html(teks)}'
           + (f'<span class="aksi"><b>{md_ke_html(aksi)}</b></span>' if aksi else "") + "</div>")


def kosong(alasan: str | None = None) -> None:
    """Pesan ramah di DALAM kartu ketika filter tidak menyisakan data (kartu tetap ada, tidak meninggalkan lubang)."""
    st.info("Data tidak tersedia untuk filter ini." + (f" {alasan}" if alasan else ""), icon=":material/filter_alt_off:")


def kpi(label: str, nilai: str, satuan: str | None = None, catatan: str | None = None, kanan: str = "") -> str:
    """HTML KPI kecil; label & nilai disimpan di data-label/data-value (nilai = teks terformat)."""
    return (f'<div class="kpi" data-label="{_e(label)}" data-value="{_e(nilai)}" title="{_e(catatan or label)}">'
            f'<div class="kepala"><span class="lbl">{_e(label)}</span>{kanan}</div>'
            f'<span class="val">{_e(nilai)}' + (f"<small>{_e(satuan)}</small>" if satuan else "") + "</span>"
            + (f'<span class="cat">{_e(catatan)}</span>' if catatan else "") + "</div>")


def _bagi_rata(n: int, kolom: int) -> list[int]:
    """Bagi n kartu ke baris-baris berisi paling banyak `kolom` kartu, serata mungkin (7, 4 → [4, 3]; 5, 4 → [3, 2])."""
    n_baris = max(1, math.ceil(n / kolom))
    dasar, sisa = divmod(n, n_baris)
    return [dasar + (1 if i < sisa else 0) for i in range(n_baris)]


def baris_kpi(kartu: list[str], kolom: int = 4) -> None:
    """Baris KPI sebagai grid HTML: setiap baris terisi penuh (tidak ada kolom yatim), tinggi & lebar kartu sama,
    angka berada pada garis dasar yang sama. Kelas kpi-n<k> mengatur jumlah kolom responsif di theme.css."""
    html_baris, i = [], 0
    for jumlah in _bagi_rata(len(kartu), kolom):
        html_baris.append(f'<div class="kpi-baris kpi-n{jumlah}">{"".join(kartu[i:i + jumlah])}</div>')
        i += jumlah
    tampil(f'<div class="kpi-grid">{"".join(html_baris)}</div>')


# Nama ikon Material Symbols (garis) per pulau, dipakai tile pulau di Beranda
IKON_PULAU = {"Sumatera": "forest", "Jawa": "location_city", "Kalimantan": "park", "Sulawesi": "landscape",
              "Bali & Nusa Tenggara": "beach_access", "Papua": "terrain"}


def ikon(nama: str, kelas: str = "") -> str:
    """Ikon Material Symbols sebagai span (font ikon bawaan Streamlit)."""
    return f'<span class="ms {kelas}" aria-hidden="true">{_e(nama)}</span>'


def sparkline(nilai, lebar: int = 64, tinggi: int = 26) -> str:
    """Sparkline SVG kecil tanpa sumbu (garis memakai currentColor). Kosong jika titik < 2."""
    v = [float(x) for x in nilai if pd.notna(x)]
    if len(v) < 2:
        return ""
    lo, hi = min(v), max(v)
    rentang = (hi - lo) or 1.0
    titik = " ".join(f"{1 + i * (lebar - 2) / (len(v) - 1):.1f},{tinggi - 2 - (x - lo) / rentang * (tinggi - 4):.1f}"
                     for i, x in enumerate(v))
    return (f'<svg class="spark" viewBox="0 0 {lebar} {tinggi}" width="{lebar}" height="{tinggi}" aria-hidden="true">'
            f'<polyline points="{titik}" fill="none" stroke="currentColor" stroke-width="1.6" '
            'stroke-linejoin="round" stroke-linecap="round"/></svg>')


def segmen_bulan(bulan_puncak: list[int], bulan_risiko: list[int]) -> str:
    """12 segmen bulan: oranye = 3 bulan puncak kota, navy = di atas kuartil atas nasional (bingkai = keduanya)."""
    seg = []
    for b in range(1, 13):
        warna = "#D97706" if b in bulan_puncak else ("#1C2541" if b in bulan_risiko else "#ECE7DF")
        tepi = "outline:2px solid #1C2541;outline-offset:1px;" if (b in bulan_puncak and b in bulan_risiko) else ""
        seg.append(f'<div style="flex:1;text-align:center"><div style="height:12px;border-radius:999px;'
                   f'background:{warna};{tepi}" title="{pl.NAMA_BULAN_PENDEK[b]}"></div>'
                   f'<div style="font-size:.68rem;color:#3A506B;margin-top:3px">{pl.NAMA_BULAN_PENDEK[b]}</div></div>')
    return f'<div style="display:flex;gap:4px">{"".join(seg)}</div>'
