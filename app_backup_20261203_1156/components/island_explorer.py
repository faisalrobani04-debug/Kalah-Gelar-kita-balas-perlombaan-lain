"""Kartu "Pulau" di Beranda: grid tile pulau (turun ke baris berikutnya bila tidak muat) + panel daftar kota pulau
terpilih (maks. 5 kota; sisanya lewat tombol "Tampilkan semua" → dialog).

Perilaku (mengikuti kartu "Jenis wilayah" di dashboard referensi tim):
- klik tile → panel daftar kota pulau itu terbuka DI DALAM kartu; klik tile yang sama → tertutup.
  State lokal st.session_state["pulau_beranda"] (nama pulau / None = tertutup). Filter sidebar TIDAK berubah.
- belum ada klik → pulau dengan rata-rata ISPU tertinggi pada data terfilter yang terbuka.
- klik baris kota → dialog "Detail Kota" (lewat data-fokus/data-dialog yang ditangani interaksi.js).

Semua angka dihitung dari data harian (data/processed/) pada periode & kategori sidebar untuk SEMUA kota pulau itu
(seperti tile pulau sebelumnya); tidak ada perhitungan statistik baru selain rata-rata, median, dan proporsi.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

import umum
from components import filters, ui
from components.ui import _e
from src.preprocessing import BATAS_TIDAK_SEHAT, kategori_ispu
from umum import LABEL_CAMS, angka, persen, pl

KUNCI = "pulau_beranda"
SKALA_MIN = 150  # skala bar tetap 0 … max(150, rata-rata kota tertinggi nasional) → antarpulau bisa dibandingkan
MAKS_BARIS = 5   # baris kota di panel; lebih dari ini → "Tampilkan semua" (data sekarang: maks. 3 kota per pulau)


def _daftar(nama: list[str]) -> str:
    return nama[0] if len(nama) == 1 else f"{', '.join(nama[:-1])} dan {nama[-1]}"


def _toggle(pulau: str, terbuka: str | None) -> None:
    st.session_state[KUNCI] = None if pulau == terbuka else pulau


def pulau_terbuka(df: pd.DataFrame, semua: pd.DataFrame) -> str | None:
    """Pulau yang panelnya terbuka: pilihan pengguna, atau (belum ada klik) rata-rata ISPU tertinggi pada data terfilter."""
    if KUNCI in st.session_state:
        return st.session_state[KUNCI]
    sumber = df if len(df) else semua
    return sumber.groupby("pulau")["ispu_max"].mean().idxmax() if len(sumber) else None


def _data_panel(pulau: str, semua: pd.DataFrame, tahun_akhir: int) -> tuple[pd.DataFrame, str, float]:
    """Baris kota pulau (urut rata-rata ISPU tertinggi, + kolom indikatif), kalimat deskripsi, dan skala bar."""
    ring = umum.ringkas_kota_lengkap(semua, tahun_akhir)
    nasional = ring["rata"]
    skala = max(SKALA_MIN, float(nasional.max()) if len(nasional) else 0)
    median = float(nasional.median()) if len(nasional) else None
    w = filters.urut_geografis()
    d = (w[w["pulau"] == pulau].merge(ring, on="kota", how="left")
         .sort_values("rata", ascending=False, na_position="last").reset_index(drop=True))
    d["indikatif"] = d["rata"].notna() & d["porsi_akhir"].gt(0.5)
    sp = semua[semua["pulau"] == pulau]["ispu_max"]
    if len(sp) and median:
        ringkas = f"Rata-rata ISPU pulau {angka(sp.mean())} ({angka(sp.mean() / median, 2)}× median nasional)."
    else:
        ringkas = "Tidak ada data pada periode/kategori terpilih."
    provinsi = list(w.loc[w["pulau"] == pulau, "provinsi"])
    return d, f"Mencakup {_daftar(provinsi)}. {ringkas}", skala


def perkiraan_tambahan_tinggi(df: pd.DataFrame, semua: pd.DataFrame, tahun_akhir: int) -> int:
    """Perkiraan tambahan tinggi kartu (px, terukur pada 1440 px) saat panel terbuka dibanding tertutup.

    Dipakai Beranda untuk menyeimbangkan tinggi kolom. Kalibrasi 1440 px (kolom kiri 318 px): panel = 105 px +
    18 px per baris deskripsi (±42 karakter per baris) + 49 px per kota satu baris, 69 px bila nama
    "Kota, Provinsi" > 23 karakter (2 baris) atau ada chip Indikatif (bertumpuk di bawah badge kategori)."""
    p = pulau_terbuka(df, semua)
    if not p:
        return 0
    d, desk, _ = _data_panel(p, semua, tahun_akhir)
    baris_desk = -(-len(desk) // 42)
    return (105 + 18 * baris_desk + (36 if len(d) > MAKS_BARIS else 0)
            + sum(69 if r.indikatif or len(f"{r.kota}, {r.provinsi}") > 23 else 49
                  for r in d.head(MAKS_BARIS).itertuples()))


def _ke_halaman(pulau: str, halaman: str) -> None:
    umum.atur_fokus({"pulau": pulau})
    st.switch_page(halaman)


def tampilkan(df: pd.DataFrame, semua: pd.DataFrame, tahun_akhir: int) -> None:
    """df = data terfilter sidebar (penentu pulau default); semua = semua kota pada periode & kategori terpilih."""
    w = filters.urut_geografis()
    pulau_urut = list(dict.fromkeys(w["pulau"]))
    rata_pulau = semua.groupby("pulau")["ispu_max"].mean()  # sama dengan "Rata-rata ISPU pulau" di deskripsi panel
    n_kota = w.groupby("pulau")["kota"].nunique()
    buka = pulau_terbuka(df, semua)

    with ui.card("pulau"):
        ui.card_header("Pulau", "Klik tile untuk membuka daftar kota pulau itu di kartu ini; klik lagi untuk menutup. "
                                "Filter sidebar tidak berubah. Rata-rata ISPU mengikuti periode dan kategori terpilih "
                                "(semua kota di pulau itu).")
        with st.container(key="pulau_tiles"):  # grid auto-fill (theme.css): tile yang tidak muat turun ke baris berikutnya
            for i, p in enumerate(pulau_urut):
                aktif = p == buka
                nilai = angka(rata_pulau[p]) if p in rata_pulau.index else "–"
                with st.container(key=f"ptile_{'aktif_' if aktif else ''}{i}"):
                    ui.tampil(f'<div class="ptile" aria-hidden="true">{ui.ikon(ui.IKON_PULAU.get(p, "place"), "ptile-ikon")}'
                              f'<div class="ptile-nama">{_e(p)}</div><div class="ptile-sub">{int(n_kota.get(p, 0))} kota</div>'
                              f'<div class="ptile-nilai" data-label="Tile ISPU {_e(p)}" data-value="{nilai}">ISPU {nilai}</div>'
                              f'{ui.ikon("expand_less" if aktif else "expand_more", "ptile-chevron")}</div>')
                    st.button(f"{p}: {'tutup' if aktif else 'buka'} daftar kota", key=f"btn_ptile_{i}",
                              on_click=_toggle, args=(p, buka))
        if not buka:
            ui.tampil('<div class="catatan-kecil">Klik salah satu pulau untuk melihat daftar kotanya.</div>')
            return
        _panel(buka, semua, tahun_akhir)


def _baris_html(r, pulau: str, skala: float, tahun_akhir: int) -> str:
    """Satu baris kota: nama, rata-rata ISPU, badge kategori, chip Indikatif, bar, tooltip."""
    ada = pd.notna(r.rata)
    kat = kategori_ispu(r.rata) if ada else None
    warna, teks = (pl.WARNA_KATEGORI[kat], pl.TEKS_DI_ATAS_KATEGORI[kat]) if kat else ("#C9D2E0", "#0B132B")
    lebar = min(100.0, 100 * r.rata / skala) if ada else 0
    tip = (f'<b>{_e(r.kota)}</b><span>Hari tidak sehat: {persen(r.pct_ts)} · {_e(LABEL_CAMS)}</span>'
           f'<span>Polutan kritis dominan: {_e(r.polutan or "–")}</span>' if ada else
           '<span>Tidak ada data pada periode/kategori terpilih.</span>')
    return (
        f'<div class="pk-baris{umum.kelas_fokus({"kota": r.kota, "pulau": pulau})}" role="button" tabindex="0" '
        f'data-fokus=\'{{"kota": "{_e(r.kota)}"}}\' data-dialog="kota" aria-label="Detail {_e(r.kota)}">'
        f'<div class="pk-atas"><b class="pk-nama">{_e(r.kota)}, {_e(r.provinsi)}</b>'
        f'<span class="pk-nilai" data-label="ISPU {_e(r.kota)}" data-value="{angka(r.rata) if ada else "–"}">'
        f'{angka(r.rata) if ada else "–"}</span>'
        f'<span class="pk-kanan"><span class="pk-kat" style="background:{warna};color:{teks}">{_e(kat or "tidak ada data")}</span>'
        + (f'<span class="pk-indikatif" title="Lebih dari separuh hari ISPU > {BATAS_TIDAK_SEHAT} kota ini berasal dari '
           f'{tahun_akhir} (Indikatif, perlu konfirmasi).">Indikatif</span>' if bool(r.indikatif) else "")
        + '</span></div>'
        f'<div class="pk-bar" style="--batas:{100 * BATAS_TIDAK_SEHAT / skala:.1f}%">'
        f'<i style="width:{lebar:.1f}%;background:{warna}"></i></div>'
        f'<div class="pk-tip" role="tooltip">{tip}</div></div>')


@st.dialog("Semua kota", width="medium")
def _dialog_semua(pulau: str, tahun_akhir: int) -> None:
    """Daftar lengkap kota satu pulau (dibuka dari "Tampilkan semua" bila kota > MAKS_BARIS)."""
    f = umum.filter_aktif()
    w = umum.pemetaan_wilayah()
    semua = umum.saring(tuple(w["pulau"].unique()), tuple(w["kota"]), f["mulai"], f["selesai"], f["kategori"])
    d, deskripsi, skala = _data_panel(pulau, semua, tahun_akhir)
    ui.tampil(f'<div class="pk-kepala">{_e(pulau)} · {len(d)} kota</div><div class="pk-desk">{_e(deskripsi)}</div>'
              f'<div class="pk-list">{"".join(_baris_html(r, pulau, skala, tahun_akhir) for r in d.itertuples())}</div>')


def _panel(pulau: str, semua: pd.DataFrame, tahun_akhir: int) -> None:
    d, deskripsi, skala = _data_panel(pulau, semua, tahun_akhir)
    baris = [_baris_html(r, pulau, skala, tahun_akhir) for r in d.head(MAKS_BARIS).itertuples()]

    with st.container(key="pulau_panel"):
        ui.tampil(f'<div class="pk-kepala">{_e(pulau)} · {len(d)} kota</div>'
                  f'<div class="pk-desk">{_e(deskripsi)}</div>'
                  f'<div class="pk-list">{"".join(baris)}</div>'
                  '<div class="catatan-kecil">Rata-rata ISPU per kota pada periode terpilih. Garis tipis menandai batas '
                  'Tidak Sehat (ISPU 100). Estimasi CAMS – baca sebagai perbandingan relatif.</div>')
        if len(d) > MAKS_BARIS:
            if st.button(f"Tampilkan semua ({len(d)} kota)", key="pk_semua", type="tertiary"):
                _dialog_semua(pulau, tahun_akhir)
        with st.container(key="pulau_tautan", horizontal=True, horizontal_alignment="distribute"):
            if st.button("Lihat di peta", key="pk_peta", icon=":material/map:", type="tertiary",
                         help=f"Buka Lokasi & Validasi Data dengan fokus pulau {pulau}."):
                _ke_halaman(pulau, "halaman/lokasi_validasi.py")
            if st.button("Bandingkan di Kondisi Udara →", key="pk_kondisi", type="tertiary",
                         help=f"Buka Kondisi Udara dengan fokus pulau {pulau}."):
                _ke_halaman(pulau, "halaman/kondisi_udara.py")
