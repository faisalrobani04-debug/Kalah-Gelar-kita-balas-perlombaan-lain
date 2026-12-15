"""Dialog detail (pop-up modal) yang dibuka saat kota/bulan diklik di grafik atau daftar.

Semua angka dihitung dari data terfilter (periode & kategori sidebar) dan insights.json; tidak ada perhitungan baru:
rata-rata ISPU, % hari tidak sehat, dan polutan kritis memakai ringkasan_kota yang sama dengan kartu lain.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

import umum
from components import ui
from components.ui import _e
from src.preprocessing import ringkasan_kota
from umum import LABEL_CAMS, angka, persen, pl

NAMA_SUB = {"ispu_pm10": "PM10", "ispu_pm25": "PM2.5", "ispu_o3": "O₃", "ispu_co": "CO", "ispu_so2": "SO₂", "ispu_no2": "NO₂"}
NAMA_BULAN = {1: "Januari", 2: "Februari", 3: "Maret", 4: "April", 5: "Mei", 6: "Juni", 7: "Juli", 8: "Agustus",
              9: "September", 10: "Oktober", 11: "November", 12: "Desember"}


def _semua_terfilter() -> pd.DataFrame:
    """Semua kota pada periode & kategori terpilih (dialog tetap berarti walau filter kota sempit)."""
    f, w = umum.filter_aktif(), umum.pemetaan_wilayah()
    return umum.saring(tuple(w["pulau"].unique()), tuple(w["kota"]), f["mulai"], f["selesai"], f["kategori"])


def _tombol_fokus(fokus: dict, kunci: str) -> None:
    kiri, kanan = st.columns([1, 1])
    if kiri.button("Fokuskan di dashboard", icon=":material/center_focus_strong:", type="primary", key=f"dlg_fokus_{kunci}",
                   width="stretch"):
        umum.atur_fokus(fokus)
        st.rerun()
    if kanan.button("Lepas fokus", icon=":material/close:", key=f"dlg_lepas_{kunci}", width="stretch"):
        umum.atur_fokus(None)
        st.rerun()


@st.dialog("Detail Kota", width="large")
def detail_kota(kota: str) -> None:
    semua = _semua_terfilter()
    d = semua[semua["kota"] == kota]
    if not len(d):
        ui.kosong(f"Tidak ada data {kota} pada periode/kategori terpilih.")
        return
    r = ringkasan_kota(d).iloc[0]
    per_bulan = d.groupby("bulan")["ispu_max"].mean()
    b_puncak = int(per_bulan.idxmax())
    ui.tampil(f'<div class="dlg-kepala"><div class="dlg-judul">{_e(kota)}</div>'
              f'<div class="dlg-sub">{_e(r["provinsi"])} · {_e(r["pulau"])} · {_e(umum.ringkas_filter())}</div></div>')
    # Rata-rata & % dari nilai mentah (ringkasan_kota membulatkan ke 2 desimal → 99,95 tampil "100,0", bukan 99,9)
    ui.baris_kpi([
        ui.kpi("Detail · Rata-rata ISPU", angka(d["ispu_max"].mean()), catatan="Rata-rata ispu_max kota-hari terpilih"),
        ui.kpi("Detail · % hari tidak sehat", persen(100 * d["tidak_sehat"].mean()), catatan=LABEL_CAMS),
        ui.kpi("Detail · Bulan puncak", pl.NAMA_BULAN_PENDEK[b_puncak],
               catatan=f"rata-rata {angka(per_bulan.max())} pada bulan kalender ini"),
        ui.kpi("Detail · Polutan kritis", str(r["polutan_kritis_dominan"]), catatan=f"{persen(r['pct_polutan_dominan'])} hari"),
    ], kolom=4)
    kiri, kanan = st.columns([1.15, 1], gap="medium")
    with kiri:
        # Sparkline 200 px: kolom kiri setinggi radar di kolom kanan (230 px + label) tanpa ruang kosong
        seri = d.groupby(["tahun", "bulan"])["ispu_max"].mean()
        awal, akhir = seri.index[0], seri.index[-1]
        ui.tampil(f'<div class="dlg-label">Tren bulanan ({pl.NAMA_BULAN_PENDEK[awal[1]]} {awal[0]} – '
                  f'{pl.NAMA_BULAN_PENDEK[akhir[1]]} {akhir[0]})</div>'
                  f'<div class="dlg-spark">{ui.sparkline(seri.values, lebar=360, tinggi=200)}</div>'
                  f'<div class="dlg-catatan">min {angka(seri.min())} · maks {angka(seri.max())} · {LABEL_CAMS}</div>')
    with kanan:
        kol = list(NAMA_SUB)
        acuan = semua.groupby("kota")[kol].mean().max().rename(NAMA_SUB)
        ui.tampil('<div class="dlg-label">Profil polutan (tepi = kota terburuk)</div>')
        umum.plot(pl.radar_subindeks(d[kol].mean().rename(NAMA_SUB), acuan, kota), tinggi=230, keterangan=False)
    _tombol_fokus({"kota": kota}, kota)


@st.dialog("Detail Bulan", width="large")
def detail_bulan(bulan: int, tahun: int | None = None) -> None:
    f = umum.filter_aktif()
    df = umum.data_terfilter()
    thn_akhir = int(umum.muat_harian()["tahun"].max())
    d = df[(df["bulan"] == bulan) & ((df["tahun"] == tahun) if tahun else True)]
    judul = f"{NAMA_BULAN[bulan]} {tahun}" if tahun else f"{NAMA_BULAN[bulan]} (semua tahun)"
    ui.tampil(f'<div class="dlg-kepala"><div class="dlg-judul">{_e(judul)} '
              + (ui.badge("Indikatif") if tahun == thn_akhir else "") + '</div>'
              f'<div class="dlg-sub">{_e(umum.ringkas_filter())} · {LABEL_CAMS}</div></div>')
    if not len(d):
        ui.kosong("Tidak ada data pada bulan ini untuk filter terpilih.")
        return
    # Episode ekstrem (episode_ekstrem.csv) di kota terpilih yang beririsan dengan bulan ini
    ep = umum.muat_episode()
    ep = ep[ep["kota"].isin(f["kota"]) & (ep["selesai"] >= f["mulai"]) & (ep["mulai"] <= f["selesai"])]
    tahun_list = [tahun] if tahun else sorted(d["tahun"].unique())
    irisan = pd.Series(False, index=ep.index)
    for t in tahun_list:
        a = pd.Timestamp(int(t), bulan, 1)
        irisan |= (ep["mulai"] <= a + pd.offsets.MonthEnd(0)) & (ep["selesai"] >= a)
    ep_b = ep[irisan]
    ui.baris_kpi([
        ui.kpi("Detail · Rata-rata ISPU bulan", angka(d["ispu_max"].mean()), catatan=f"{angka(len(d), 0)} kota-hari"),
        ui.kpi("Detail · % hari tidak sehat bulan", persen(100 * d["tidak_sehat"].mean()), catatan=LABEL_CAMS),
        ui.kpi("Detail · Episode ekstrem", angka(len(ep_b), 0), catatan=f"episode ISPU > {umum.muat_insights()['episode_ekstrem']['ambang']:g}"),
    ], kolom=3)
    kiri, kanan = st.columns(2, gap="medium")
    with kiri:
        top = d.groupby(["kota", "pulau"])["ispu_max"].mean().sort_values(ascending=False).head(3)
        ui.tampil('<div class="dlg-label">3 kota tertinggi</div><div class="risiko-list">' + "".join(
            f'<div class="risiko-item" data-fokus=\'{{"kota": "{_e(k)}"}}\' data-dialog="kota" title="Klik untuk detail kota">'
            f'<div class="avatar k-tinggi">{i}</div><div class="risiko-isi"><b>{_e(k)}</b><span>{_e(p)}</span></div>'
            f'<div class="risiko-skor" data-label="Detail · ISPU {_e(k)}" data-value="{angka(v)}"><b>{angka(v)}</b>'
            '<span>rata-rata ISPU</span></div></div>' for i, ((k, p), v) in enumerate(top.items(), 1)) + "</div>")
    with kanan:
        pp = d.groupby("pulau")["ispu_max"].mean().reindex([p for p in pl.URUTAN_PULAU if p in set(d["pulau"])])
        maks = float(pp.max())
        ui.tampil('<div class="dlg-label">Rata-rata per pulau</div><div class="dlg-batang">' + "".join(
            f'<div class="db-baris"><span>{_e(p)}</span><div class="db-jalur"><i style="width:{100 * v / maks:.0f}%"></i></div>'
            f'<b>{angka(v)}</b></div>' for p, v in pp.items()) + "</div>")
    _tombol_fokus({"bulan": bulan, **({"tahun": tahun} if tahun else {})}, f"{bulan}_{tahun}")


def buka(permintaan: dict) -> None:
    """Membuka dialog sesuai permintaan dari umum.terima_klik ({"tipe": "kota"/"bulan", "fokus": {...}})."""
    f = permintaan.get("fokus") or {}
    if permintaan.get("tipe") == "kota" and f.get("kota"):
        detail_kota(f["kota"])
    elif permintaan.get("tipe") == "bulan" and f.get("bulan"):
        detail_bulan(int(f["bulan"]), int(f["tahun"]) if f.get("tahun") else None)
