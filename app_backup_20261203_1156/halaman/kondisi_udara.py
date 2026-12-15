"""Kondisi Udara — Seberapa sering udara tidak sehat?

Susunan (kerangka bersama components/shell.py, konsep "Vinora"):
  bar atas → rail | KIRI: panggung komposisi kategori ISPU per kota (pil "% hari" | "Jumlah hari")
                          → [sebaran ISPU per pulau | perbandingan antartahun Jan–Okt]
                  | KANAN: KPI 2×2 → gauge kategori rata-rata (isi hero lama) → daftar kota menurut hari Berbahaya
Grafik tren bulanan per pulau dipindah ke halaman Waktu Rawan (pemetaan tata letak). Semua angka dari data terfilter.
"""
import pandas as pd
import streamlit as st

import umum
from components import shell, ui
from src.preprocessing import kategori_ispu
from umum import LABEL_CAMS, LABEL_KATEGORI, angka, persen, pl

harian_semua = umum.muat_harian()
TAHUN_AKHIR = int(harian_semua["tahun"].max())
BULAN_MAKS = int(harian_semua.loc[harian_semua["tahun"] == TAHUN_AKHIR, "bulan"].max())
PERIODE = pl.label_periode(BULAN_MAKS)
BATAS_BERBAHAYA = 300  # ISPU > 300 = kategori Berbahaya (Permen LHK P.14/2020)
SEGMEN_ISPU = [(0, 50, pl.WARNA_KATEGORI["Baik"]), (50, 100, pl.WARNA_KATEGORI["Sedang"]),
               (100, 200, pl.WARNA_KATEGORI["Tidak Sehat"]), (200, 300, pl.WARNA_KATEGORI["Sangat Tidak Sehat"])]
df = umum.data_terfilter()

kiri, kanan = shell.page_shell("kondisi-udara", "Kondisi Udara", "Seberapa sering udara tidak sehat?")
with kiri:
    if umum.cek_kosong(df):
        st.stop()

pct_ts = float(100 * df["tidak_sehat"].mean())
pct = pd.crosstab(df["kota"], df["kategori"].astype(str), normalize="index") * 100
ts = pct[[k for k in LABEL_KATEGORI[2:] if k in pct.columns]].sum(axis=1).sort_values(ascending=False)

with kiri:
    # --- Panggung: komposisi hari per kategori ISPU per kota
    with ui.card("panggung"):
        slot, satuan = shell.kepala_panggung(["% hari", "Jumlah hari"], key="ku_satuan", label="Satuan")
        jumlah = satuan == "Jumlah hari"
        with slot:
            ui.card_header(f"{ts.index[0]} paling sering tidak sehat ({persen(ts.iloc[0])} hari)",
                           "Persentase hari per kategori ISPU (Permen LHK P.14/2020) untuk setiap kota pada data terfilter. "
                           "Kategori dihitung dari ambang absolut, sehingga ikut terpengaruh bias CAMS.",
                           f"Komposisi hari per kategori ISPU ({'jumlah hari' if jumlah else '% hari'}) · {LABEL_CAMS}",
                           ui.chip("CAMS", "sorot"))
        fig = pl.bar_kategori_per_kota(df)
        if jumlah:
            # Tampilan saja: panjang batang = jumlah hari (crosstab yang sama dengan tooltip "n dari N hari")
            jml = pd.crosstab(df["kota"], df["kategori"].astype(str))
            for tr in fig.data:
                kota_y = [str(y).rsplit(" (", 1)[0] for y in tr.y]
                tr.x = [int(jml.loc[k, tr.name]) if tr.name in jml.columns else 0 for k in kota_y]
            fig.update_xaxes(title_text="jumlah hari", range=None, autorange=True, ticksuffix="")
        # legenda kecil di kiri bawah visual
        fig.update_layout(legend=dict(orientation="h", x=0, xanchor="left", y=-0.16, yanchor="top", font=dict(size=11),
                                      bgcolor="rgba(255,255,255,0.85)"))
        umum.plot(fig, tinggi=umum.tinggi_daftar(df["kota"].nunique()), keterangan=False)

    # --- Bawah: sebaran per pulau | antartahun Jan–Okt
    with st.container(key="kiri_bawah"):
        k1, k2 = st.columns([1.2, 1.2], gap="medium")
        with k1, ui.card("box_pulau"):
            med = df.groupby("pulau")["ispu_max"].median().sort_values(ascending=False)
            ui.card_header(f"Median ISPU harian tertinggi di {med.index[0]} ({angka(med.iloc[0], 0)})",
                           "Boxplot ispu_max harian per pulau (skala logaritmik): kotak = kuartil 1–3, garis tengah = median, "
                           "titik = pencilan.", "Sebaran ISPU harian per pulau (indeks)")
            fig_box = pl.box_ispu_per_pulau(df)
            fig_box.update_xaxes(title_font=dict(size=11))  # kartu setengah lebar: judul sumbu tidak terpotong
            umum.plot(fig_box, tinggi=umum.TINGGI_UTAMA, keterangan=False)
        with k2, ui.card("antartahun"):
            jan_okt = df[df["bulan"] <= BULAN_MAKS]
            if not len(jan_okt):
                ui.card_header(f"Perbandingan antartahun ({PERIODE})", None,
                               f"Perbandingan antartahun per kota · periode {PERIODE} setiap tahun", ui.chip(PERIODE, "aksen"))
                ui.kosong(f"Tidak ada data pada bulan {PERIODE}.")
            else:
                per_th = jan_okt.groupby("tahun")["ispu_max"].mean()
                th_max = int(per_th.idxmax())
                ui.card_header(f"Rata-rata ISPU {PERIODE} tertinggi pada {th_max}" + (" (Indikatif)" if th_max == TAHUN_AKHIR else ""),
                               f"Semua tahun dibandingkan pada bulan yang sama ({PERIODE}) karena data {TAHUN_AKHIR} hanya sampai "
                               f"{pl.NAMA_BULAN_PENDEK[BULAN_MAKS]}.", f"Perbandingan antartahun per kota · periode {PERIODE} setiap tahun",
                               ui.chip(PERIODE, "aksen") + (ui.badge("Indikatif") if TAHUN_AKHIR in per_th.index else ""))
                pilihan = st.segmented_control(
                    "Ukuran", ["Rata-rata ISPU (utama)", f"Jumlah hari tidak sehat — {LABEL_CAMS}"],
                    default="Rata-rata ISPU (utama)", key="tren_metrik")
                metrik = "hari_tidak_sehat" if pilihan and pilihan.startswith("Jumlah") else "rata2_ispu"
                umum.plot(pl.bar_antartahun(jan_okt, metrik, BULAN_MAKS), tinggi=umum.TINGGI_UTAMA, keterangan=False)

with kanan:
    # --- (a) KPI 2×2 (sparkline = nilai bulanan pada data terfilter)
    rata = float(df["ispu_max"].mean())
    kat = kategori_ispu(rata)
    bln = umum.agregat_terfilter(["tahun", "bulan"]).sort_values(["tahun", "bulan"])
    kb = umum.agregat_terfilter(["kota", "tahun", "bulan"]).sort_values(["tahun", "bulan"])
    pulau_kota = df.groupby("kota")["pulau"].first()

    def seri_kota(k):
        return kb.loc[kb["kota"] == k, "pct_hari_tidak_sehat"].values

    shell.panel_kpi([
        shell.kpi_mini("Rata-rata ISPU", angka(rata), "ISPU", ui.chip(kat), bln["rata2_ispu"].values,
                       title=f"Rata-rata ispu_max seluruh kota-hari terpilih; {LABEL_CAMS}. Garis = rata-rata bulanan."),
        shell.kpi_mini("% hari tidak sehat", persen(pct_ts), "", ui.chip("CAMS", "sorot"), bln["pct_hari_tidak_sehat"].values,
                       title=f"% hari dengan ISPU > 100 (kategori Tidak Sehat ke atas); {LABEL_CAMS}. Garis = % bulanan."),
        shell.kpi_mini("Kota terburuk", ts.index[0], "", ui.chip(pulau_kota[ts.index[0]]), seri_kota(ts.index[0]),
                       sub=f"{persen(ts.iloc[0])} hari tidak sehat",
                       title="Kota dengan % hari tidak sehat tertinggi (sama dengan judul grafik komposisi). Garis = % bulanan."),
        shell.kpi_mini("Kota terbaik", ts.index[-1], "", ui.chip(pulau_kota[ts.index[-1]]), seri_kota(ts.index[-1]),
                       sub=f"{persen(ts.iloc[-1])} hari tidak sehat",
                       title="Kota dengan % hari tidak sehat terendah (batang terbawah grafik komposisi). Garis = % bulanan."),
    ])

    # --- (b) Gauge kategori rata-rata (isi hero lama: KPI "Kota-hari terpilih")
    shell.kartu_gauge(
        ui.arc_gauge(rata, 0, 300, kat, f"rata-rata ISPU {angka(rata)}",
                     ticks=[(0, "0"), (50, "50"), (100, "100"), (200, "200"), (300, "300+")], segmen=SEGMEN_ISPU,
                     aria=f"Kategori rata-rata ISPU: {kat}"),
        "Kota-hari terpilih", angka(len(df), 0), "kota-hari", ikon="calendar_month", eyebrow=umum.ringkas_filter(),
        sub=f"Gauge = kategori rata-rata ispu_max seluruh kota-hari terpilih; {LABEL_CAMS}.")

    # --- (c) Daftar kota menurut hari Berbahaya (lalu % hari tidak sehat)
    ring = umum.ringkasan_terfilter().sort_values(["hari_berbahaya", "pct_hari_tidak_sehat"], ascending=False)
    shell.kartu_daftar(
        "berbahaya", "Kota dengan hari Berbahaya terbanyak",
        f"Jumlah hari ISPU > {BATAS_BERBAHAYA} (kategori Berbahaya) per kota pada data terfilter; kota dengan jumlah sama "
        f"diurutkan menurut % hari tidak sehat. {LABEL_CAMS}; sebagian nilai > 500 adalah hasil ekstrapolasi.",
        "Urut hari Berbahaya, lalu % hari tidak sehat. Klik kota untuk detail.",
        [shell.item_daftar(r.kota, f"{r.provinsi} · {persen(r.pct_hari_tidak_sehat)} hari tidak sehat",
                           angka(r.hari_berbahaya, 0), "hari Berbahaya",
                           avatar="".join(w[0] for w in r.kota.split()[:2]).upper() if " " in r.kota else r.kota[:2].upper(),
                           warna="#B45309" if r.hari_berbahaya > 0 else "",
                           fokus={"kota": r.kota}, entitas={"kota": r.kota, "pulau": r.pulau}, dialog="kota")
         for r in ring.itertuples()],
        ui.chip("CAMS", "sorot"))
