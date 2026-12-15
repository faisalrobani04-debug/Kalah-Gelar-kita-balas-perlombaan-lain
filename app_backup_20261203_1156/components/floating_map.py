"""Kartu peta Beranda: peta satelit (Leaflet + Esri World Imagery) dengan elemen kaca mengambang.

Satu blok HTML (components/floating_map.html) dirender lewat st.iframe (srcdoc). st.iframe dipakai karena
streamlit.components.v1.html sudah deprecated di Streamlit 1.67 (memunculkan warning di log server).
Data 16 kota dihitung di sini dari data/processed/ sesuai filter sidebar lalu dikirim sebagai JSON:
- nilai per kota memakai SEMUA kota pada periode & kategori terpilih (sama dengan kartu Pulau);
- kota di luar filter pulau/kota sidebar ditandai `terpilih: false` (tampil redup) dan peta di-zoom ke kota terpilih;
- kartu ringkasan memakai data terfilter (rata-rata ISPU = angka hero; kota paling tercemar = kartu "Paling tercemar").
CATATAN: komponen HTML tidak bisa mengubah filter sidebar atau membuka dialog Streamlit; mode fokus global hanya
diteruskan ke peta (satu arah). Dialog "Detail Kota" dibuka dari pencarian, daftar kota, dan ranking di kartu Streamlit.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

import umum
from components import filters, ui
from src.preprocessing import kategori_ispu
from umum import LABEL_CAMS, LABEL_KATEGORI, angka, pl

TEMPLAT = Path(__file__).with_name("floating_map.html")
TINGGI = 440          # px; < 768 px tinggi iframe diatur theme.css (420 px: peta 340 px + baris menu & layer)


@st.cache_data(show_spinner=False)
def _templat() -> str:
    return TEMPLAT.read_text(encoding="utf-8")


def _angka_atau_none(v, d: int = 2):
    return None if pd.isna(v) else round(float(v), d)


def _nama_lokasi() -> str:
    ss = st.session_state
    for kunci, semua in ((filters.K_KOTA, filters.SEMUA_KOTA), (filters.K_PROV, filters.SEMUA_PROV),
                         (filters.K_PULAU, filters.SEMUA_PULAU)):
        if ss.get(kunci, semua) != semua:
            return ss[kunci]
    return filters.SEMUA_PULAU.capitalize()


def data_peta(df: pd.DataFrame, semua: pd.DataFrame, tercemar: str, tahun_akhir: int, halaman: str = "") -> dict:
    """halaman = url_path halaman yang memuat peta ("" = Beranda) → ikon menu yang disorot."""
    f = umum.filter_aktif()
    w = filters.urut_geografis()
    koord = umum.muat_harian().groupby("kota")[["lat", "lon"]].first()
    ring = umum.ringkas_kota_lengkap(semua, tahun_akhir).set_index("kota")
    kota = []
    for r in w.itertuples():
        x = ring.loc[r.kota] if r.kota in ring.index else None
        ispu = None if x is None else _angka_atau_none(x["rata"])
        ispu_pm25 = None if x is None else _angka_atau_none(x["ispu_pm25"])
        kota.append({
            "kota": r.kota, "provinsi": r.provinsi, "pulau": r.pulau,
            "lat": float(koord.loc[r.kota, "lat"]), "lon": float(koord.loc[r.kota, "lon"]),
            "ispu": ispu, "kat": kategori_ispu(ispu) if ispu is not None else None,
            "pct_ts": None if x is None else _angka_atau_none(x["pct_ts"]),
            "pm25": None if x is None else _angka_atau_none(x["pm25"]),
            "kat_pm25": kategori_ispu(ispu_pm25) if ispu_pm25 is not None else None,
            "polutan": None if x is None or pd.isna(x["polutan"]) else x["polutan"],
            "terpilih": r.kota in f["kota"], "tercemar": r.kota == tercemar,
        })
    rata = float(df["ispu_max"].mean())
    dipilih = [k for k in kota if k["terpilih"]]
    batas = None
    if 0 < len(dipilih) < len(kota):
        lat, lon = [k["lat"] for k in dipilih], [k["lon"] for k in dipilih]
        batas = [[min(lat) - .6, min(lon) - .6], [max(lat) + .6, max(lon) + .6]]
    fk = umum.fokus_lengkap() or {}
    return {
        "kota": kota,
        "ringkasan": {"nama": _nama_lokasi(), "ispu": angka(rata), "kat": kategori_ispu(rata),
                      "n_kota": len(f["kota"]), "n_total": len(kota), "tercemar": tercemar},
        "warna": pl.WARNA_KATEGORI, "teks_warna": pl.TEKS_DI_ATAS_KATEGORI, "urutan_kategori": list(LABEL_KATEGORI),
        "fokus": {k: fk[k] for k in ("kota", "pulau") if fk.get(k)} or None,
        "menu": [{"judul": j, "path": u, "ikon": i, "aktif": u == halaman} for _, j, i, u in umum.HALAMAN],
        "batas": batas, "label_cams": f"Hari tidak sehat = {LABEL_CAMS}.",
    }


def tampilkan(df: pd.DataFrame, semua: pd.DataFrame, tercemar: str, tahun_akhir: int, tinggi: int = TINGGI,
              halaman: str = "") -> None:
    """tinggi: 440 px bawaan; halaman bisa menaikkannya untuk menyejajarkan kolom. halaman = url_path ("" = Beranda)."""
    data = data_peta(df, semua, tercemar, tahun_akhir, halaman)
    # "</" di JSON di-escape supaya tidak menutup tag <script> lebih awal
    html = _templat().replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    with ui.card("peta"):
        st.iframe(html, height=tinggi, alt=f"Peta satelit 16 kota, {data['ringkasan']['nama']}: rata-rata ISPU per kota")
