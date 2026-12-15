"""Kondisi Udara — Seberapa sering udara tidak sehat?"""
import pandas as pd
import streamlit as st

import umum
from components import ui
from umum import LABEL_CAMS, LABEL_KATEGORI, angka, persen, pl

harian_semua = umum.muat_harian()
TAHUN_AKHIR = int(harian_semua["tahun"].max())
BULAN_MAKS = int(harian_semua.loc[harian_semua["tahun"] == TAHUN_AKHIR, "bulan"].max())
PERIODE = pl.label_periode(BULAN_MAKS)
df = umum.data_terfilter()

pct_ts = float(100 * df["tidak_sehat"].mean()) if len(df) else 0.0
ui.hero("Kondisi Udara", "Seberapa sering udara tidak sehat?",
        ui.arc_gauge(pct_ts, 0, 100, persen(pct_ts), "hari tidak sehat",
                     ticks=[(0, "0"), (25, "25"), (50, "50"), (75, "75"), (100, "100%")],
                     aria=f"{persen(pct_ts)} hari tidak sehat"),
        "Kota-hari terpilih", angka(len(df), 0), "kota-hari", ikon="calendar_month", eyebrow=umum.ringkas_filter(),
        sub=f"% hari dengan ISPU > 100 (kategori Tidak Sehat ke atas); {LABEL_CAMS}.")
if umum.cek_kosong(df):
    st.stop()

# --- [12] Distribusi kategori per kota
with ui.card("kategori_kota"):
    pct = pd.crosstab(df["kota"], df["kategori"].astype(str), normalize="index") * 100
    ts = pct[[k for k in LABEL_KATEGORI[2:] if k in pct.columns]].sum(axis=1).sort_values(ascending=False)
    ui.card_header(f"{ts.index[0]} paling sering tidak sehat ({persen(ts.iloc[0])} hari)",
                   "Persentase hari per kategori ISPU (Permen LHK P.14/2020) untuk setiap kota pada data terfilter. "
                   "Kategori dihitung dari ambang absolut, sehingga ikut terpengaruh bias CAMS.",
                   f"Komposisi hari per kategori ISPU (% hari) · {LABEL_CAMS}", ui.chip("CAMS", "sorot"))
    umum.plot(pl.bar_kategori_per_kota(df), tinggi=umum.tinggi_daftar(df["kota"].nunique()), keterangan=False)

# --- [12] Antartahun Jan–Okt
with ui.card("antartahun"):
    jan_okt = df[df["bulan"] <= BULAN_MAKS]
    if not len(jan_okt):
        ui.card_header(f"Perbandingan antartahun ({PERIODE})", None, f"Perbandingan antartahun per kota · periode {PERIODE} setiap tahun",
                       ui.chip(PERIODE, "aksen"))
        ui.kosong(f"Tidak ada data pada bulan {PERIODE}.")
    else:
        per_th = jan_okt.groupby("tahun")["ispu_max"].mean()
        th_max = int(per_th.idxmax())
        # Header dulu (judul tidak bergantung pada pilihan ukuran), lalu kontrol, lalu grafik
        ui.card_header(f"Rata-rata ISPU {PERIODE} tertinggi pada {th_max}" + (" (Indikatif)" if th_max == TAHUN_AKHIR else ""),
                       f"Semua tahun dibandingkan pada bulan yang sama ({PERIODE}) karena data {TAHUN_AKHIR} hanya sampai "
                       f"{pl.NAMA_BULAN_PENDEK[BULAN_MAKS]}.", f"Perbandingan antartahun per kota · periode {PERIODE} setiap tahun",
                       ui.chip(PERIODE, "aksen") + (ui.badge("Indikatif") if TAHUN_AKHIR in per_th.index else ""))
        pilihan = st.segmented_control(
            "Ukuran", ["Rata-rata ISPU (utama)", f"Jumlah hari tidak sehat — {LABEL_CAMS}"],
            default="Rata-rata ISPU (utama)", key="tren_metrik")
        metrik = "hari_tidak_sehat" if pilihan and pilihan.startswith("Jumlah") else "rata2_ispu"
        umum.plot(pl.bar_antartahun(jan_okt, metrik, BULAN_MAKS), tinggi=umum.TINGGI_UTAMA, keterangan=False)

# --- [6,6] Sebaran per pulau + tren per pulau
kiri, kanan = ui.baris("pulau", (6, 6))
with kiri, ui.card("box_pulau"):
    med = df.groupby("pulau")["ispu_max"].median().sort_values(ascending=False)
    ui.card_header(f"Median ISPU harian tertinggi di {med.index[0]} ({angka(med.iloc[0], 0)})",
                   "Boxplot ispu_max harian per pulau (skala logaritmik): kotak = kuartil 1–3, garis tengah = median, "
                   "titik = pencilan.", "Sebaran ISPU harian per pulau (indeks)")
    umum.plot(pl.box_ispu_per_pulau(df), tinggi=umum.TINGGI_UTAMA, keterangan=False)
with kanan, ui.card("tren_pulau"):
    agg = umum.agregat_terfilter(["pulau", "tahun", "bulan"])
    pk = agg.loc[agg["rata2_ispu"].idxmax()]
    ui.card_header(f"{agg.groupby('pulau')['rata2_ispu'].mean().idxmax()} tertinggi secara rata-rata; puncak bulanan "
                   f"tertinggi di {pk['pulau']} ({pl.NAMA_BULAN_PENDEK[int(pk['bulan'])]} {int(pk['tahun'])})",
                   "Rata-rata semua kota terpilih dalam satu pulau per bulan. Area abu-abu = tahun terakhir (Indikatif).",
                   "Rata-rata ISPU bulanan per pulau (estimasi CAMS)", ui.badge("Indikatif"))
    umum.plot(pl.line_bulanan_pulau(agg, tahun_indikatif=TAHUN_AKHIR), tinggi=umum.TINGGI_UTAMA, keterangan=False)
