"""Kerangka halaman (app shell) bersama, bentuk dashboard konsep "Vinora" (warna tema dashboard tetap).

    page_shell(page_id, title, question)  → bar atas + grid; mengembalikan (kolom_kiri, kolom_kanan)

Susunan setiap halaman:
  bar atas (components/toolbar.py): logo + nama · judul halaman + pertanyaan kunci · pencarian · ↺ + tim
  st.columns([0.06, 1.94, 1]) di container `grid_<page_id>`:
      rail ikon (st.page_link asli)  |  KIRI: panggung (visual utama) → baris [1.2, 1.2] (`kiri_bawah`) → kartu tambahan
                                     |  KANAN: KPI 2×2 (`panel_kpi`) → kartu gauge → kartu daftar (`card_daftar_*`)
  Halaman berpeta (Beranda, Lokasi & Validasi): st.columns([2, 1]); menu ikon ada di peta mengambang (floating_map).

Responsif (theme.css, container query `hal`): lebar grid ≤ 1035 px → rail menjadi baris ikon, panggung lebar penuh,
panel kanan grid 2 kolom, lalu baris bawah; < 768 px satu kolom.
Menu halaman sidebar disembunyikan dengan CSS hanya bila rail sudah tampil (atau peta berhasil dimuat) → cadangan
otomatis: jika rail/peta gagal, menu sidebar tampil lagi.

Komponen panel kanan hanya MENAMPILKAN nilai yang dihitung halaman (tanpa perhitungan statistik di sini).
"""
from __future__ import annotations

import streamlit as st

import umum
from components import toolbar, ui
from components.ui import _e


def _id(url: str) -> str:
    return url or "beranda"


def rail(page_id: str) -> None:
    """Menu ikon vertikal: st.page_link asli (navigasi di dalam app, filter sidebar tetap). Label = tooltip (CSS)."""
    with st.container(key="rail", gap=None):
        for i, (berkas, judul, ikon, url) in enumerate(umum.HALAMAN):
            aktif = _id(url) == page_id
            with st.container(key=f"rail_{'aktif_' if aktif else ''}{i}"):
                st.page_link(berkas, label=judul, icon=f":material/{ikon}:")


def page_shell(page_id: str, title: str, question: str, peta: bool = False):
    """Bar atas + grid halaman. peta=True → [2, 1] tanpa rail (menu ikon ada di peta). Mengembalikan (kiri, kanan)."""
    toolbar.tampilkan(judul=title, pertanyaan=question)
    wadah = st.container(key=f"grid_{page_id.replace('-', '_')}")
    if peta:
        kiri, kanan = wadah.columns([2, 1], gap="medium")
    else:
        k_rail, kiri, kanan = wadah.columns([0.06, 1.94, 1], gap="medium")
        with k_rail:
            rail(page_id)
    return kiri, kanan


# ---------------------------------------------------------------------------
# Panggung (visual utama kolom kiri): header kartu + pil pilihan (st.segmented_control) rata kanan
# ---------------------------------------------------------------------------
def kepala_panggung(opsi: list, key: str, default=None, label: str = "Tampilan", format_func=None):
    """Baris header panggung. Mengembalikan (slot_judul, pilihan). Header kartu diisi pemanggil ke slot_judul
    (judulnya bisa bergantung pada pilihan), pil selalu memilih satu opsi (required)."""
    with st.container(key="pg_kepala", horizontal=True, vertical_alignment="top", gap="small"):
        slot = st.container(key="pg_judul")
        kw = {"format_func": format_func} if format_func else {}
        pilihan = st.segmented_control(label, opsi, default=default if default is not None else opsi[0], key=key,
                                       required=True, label_visibility="collapsed", **kw)
    return slot, (pilihan if pilihan is not None else (default if default is not None else opsi[0]))


# ---------------------------------------------------------------------------
# Panel kanan: (a) KPI 2×2, (b) kartu gauge, (c) kartu daftar
# ---------------------------------------------------------------------------
def kpi_mini(label: str, nilai: str, satuan: str = "", chip: str = "", spark=None, sub: str = "",
             data_label: str | None = None, data_value: str | None = None, title: str = "", nilai_html: str = "") -> str:
    """HTML satu kartu mini KPI: label kecil, angka besar, chip status, sparkline mini (opsional)."""
    dl = (f' data-label="{_e(data_label)}" data-value="{_e(data_value if data_value is not None else nilai)}"'
          if data_label else "")
    garis = ui.sparkline(spark, lebar=72, tinggi=24) if spark is not None else ""
    return (f'<div class="mk" title="{_e(title or label)}"><div class="mk-lbl">{_e(label)}</div>'
            f'<div class="mk-val"{dl}>{nilai_html or _e(nilai)}' + (f"<small>{_e(satuan)}</small>" if satuan else "") + "</div>"
            + (f'<div class="mk-sub">{_e(sub)}</div>' if sub else "")
            + f'<div class="mk-bawah"><span class="mk-chip">{chip}</span><span class="mk-spark">{garis}</span></div></div>')


def panel_kpi(kartu: list[str]) -> None:
    """(a) Grid 2×2 kartu mini KPI (satu blok HTML)."""
    with st.container(key="panel_kpi"):
        ui.tampil(f'<div class="mk-grid">{"".join(kartu)}</div>')


def kartu_gauge(gauge_svg: str, kpi_label: str | None, kpi_nilai: str = "", kpi_satuan: str = "", ikon: str = "air",
                eyebrow: str = "", sub: str = "", judul: str = "") -> None:
    """(b) Kartu gauge = isi hero lama (gauge busur + KPI berikon + keterangan), dalam kartu navy bergaya hero.
    kpi_label=None → di samping gauge tampil keterangan (sub) saja."""
    if kpi_label:
        kanan = (f'<div class="gk-kpi" data-label="{_e(kpi_label)}" data-value="{_e(kpi_nilai)}">'
                 f'<div class="ikon"><span class="material-symbols-rounded">{_e(ikon)}</span></div>'
                 f'<div><div class="lbl">{_e(kpi_label)}</div><div class="val">{_e(kpi_nilai)}'
                 + (f"<small>{_e(kpi_satuan)}</small>" if kpi_satuan else "") + "</div></div></div>")
        bawah = f'<div class="gk-sub">{_e(sub)}</div>' if sub else ""
    else:
        kanan = (f'<div class="gk-kpi"><div class="ikon"><span class="material-symbols-rounded">{_e(ikon)}</span></div>'
                 f'<div class="gk-sub gk-sub-samping">{_e(sub)}</div></div>')
        bawah = ""
    with ui.card("gauge"):
        ui.tampil('<div class="gk">' + (f'<div class="gk-alis">{_e(eyebrow)}</div>' if eyebrow else "")
                  + (f'<div class="gk-judul">{_e(judul)}</div>' if judul else "")
                  + f'<div class="gk-isi"><div class="gk-gauge">{gauge_svg}</div>{kanan}</div>{bawah}</div>')


def item_daftar(judul: str, desk: str = "", nilai: str = "", nilai_sub: str = "", avatar: str = "", ikon: str = "",
                fokus: dict | None = None, dialog: str | None = None, href: str | None = None, badge: str = "",
                kelas: str = "", data_label: str | None = None, warna: str = "", entitas: dict | None = None) -> str:
    """HTML satu baris daftar gaya "Recent messages": avatar/ikon bulat · judul + 1 baris deskripsi · nilai kanan.
    fokus → baris bisa diklik (mode fokus, lewat interaksi.js; entitas = penentu sorot/redup, bawaan = fokus);
    href → tautan keluar (tab baru)."""
    lingkar = (ui.ikon(ikon, "vl-ikon") if ikon else _e(avatar))
    gaya = f' style="--vl-warna:{_e(warna)}"' if warna else ""
    isi = (f'<span class="vl-avatar{" vl-avatar-ikon" if ikon else ""}"{gaya} aria-hidden="true">{lingkar}</span>'
           f'<span class="vl-teks"><b title="{_e(judul)}">{_e(judul)}</b>' + (f" {badge}" if badge else "")
           + (f'<span title="{_e(desk)}">{_e(desk)}</span>' if desk else "") + "</span>"
           + ('<span class="vl-nilai"' + (f' data-label="{_e(data_label)}" data-value="{_e(nilai)}"' if data_label else "")
              + f"><b>{_e(nilai)}</b>" + (f"<span>{_e(nilai_sub)}</span>" if nilai_sub else "") + "</span>" if nilai else ""))
    if href:
        return f'<a class="vl-item{kelas}" href="{_e(href)}" target="_blank" rel="noopener">{isi}</a>'
    if fokus:
        import json
        atr = (f' role="button" tabindex="0" data-fokus=\'{_e(json.dumps(fokus, ensure_ascii=False))}\''
               + (f' data-dialog="{_e(dialog)}"' if dialog else "") + f' title="Klik untuk fokus {_e(judul)}"')
        return f'<div class="vl-item{umum.kelas_fokus(entitas or fokus)}{kelas}"{atr}>{isi}</div>'
    return f'<div class="vl-item{kelas}">{isi}</div>'


def kartu_daftar(nama: str, judul: str, info: str | None, sub: str | None, items: list[str], kanan: str = "",
                 kosong: str = "Tidak ada data pada filter ini.", potong: bool = True, bawah=None) -> None:
    """(c) Kartu daftar di dasar panel kanan. potong=True → saat kolom berdampingan kartu ini mengisi sisa tinggi
    kolom dan baris yang tidak muat disembunyikan (interaksi.js) → dasar kolom kiri & kanan sejajar."""
    with ui.card(f"daftar_{nama}"):
        ui.card_header(judul, info, sub, kanan)
        if items:
            ui.tampil(f'<div class="vl-list"{" data-potong" if potong else ""}>{"".join(items)}</div>')
        else:
            ui.tampil(f'<div class="kosong-kecil">{_e(kosong)}</div>')
        if bawah:
            bawah()
