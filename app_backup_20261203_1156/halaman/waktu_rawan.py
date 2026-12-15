"""Waktu Rawan — Kapan udara paling berbahaya?

Susunan (kerangka bersama components/shell.py, konsep "Vinora"):
  bar atas → rail | KIRI: panggung kota × bulan (pil "Rata-rata ISPU" = heatmap | "Kalender risiko") + kalender 12 bulan
                          kota terpilih → [rata-rata per bulan (musim) | tren bulanan per pulau]
                          → kartu tambahan: ISPU harian Jambi tahun terakhir
                  | KANAN: KPI 2×2 → gauge bulan puncak (isi hero lama) → daftar episode ekstrem terbaru
Tren bulanan per pulau dipindah dari halaman Kondisi Udara (pemetaan tata letak).
"""
import re

import pandas as pd
import streamlit as st

import umum
from components import shell, ui
from src.preprocessing import BULAN_KEMARAU
from umum import LABEL_CAMS, angka, persen, pl

ins = umum.muat_insights()
INS = {i["id"]: i for i in ins["insight"]}
harian_semua = umum.muat_harian()
TAHUN_AKHIR = int(harian_semua["tahun"].max())
BULAN_MAKS = int(harian_semua.loc[harian_semua["tahun"] == TAHUN_AKHIR, "bulan"].max())
AMBANG_EP = ins["episode_ekstrem"]["ambang"]
KR = ins["kalender_risiko"]
NB = pl.NAMA_BULAN_PENDEK
KEMARAU = f"{NB[min(BULAN_KEMARAU)]}–{NB[max(BULAN_KEMARAU)]}"
f = umum.filter_aktif()
df = umum.data_terfilter()

ikut_akhir = st.session_state.get("tren_heat_akhir", False)
df_heat = df if ikut_akhir else df[df["tahun"] < TAHUN_AKHIR]

# Episode ekstrem dalam kota & rentang tanggal terpilih (KPI "Jumlah episode" + daftar episode terbaru)
ep = umum.muat_episode()
ep = ep[ep["kota"].isin(f["kota"]) & (ep["selesai"] >= f["mulai"]) & (ep["mulai"] <= f["selesai"])]

kiri, kanan = shell.page_shell("waktu-rawan", "Waktu Rawan", "Kapan udara paling berbahaya?")
with kiri:
    if umum.cek_kosong(df):
        st.stop()

# --- Fokus (klik sel heatmap / grafik lain; chip "Fokus: … ✕" di atas halaman untuk melepas). Kota yang difokuskan
# juga mengganti isi kalender 12 bulan dan grafik per bulan di bawah (seperti sorotan sebelumnya).
sorot = umum.fokus() or {}
kota_sel = sorot.get("kota") if sorot.get("kota") in set(df["kota"]) else None
PESAN_HEAT = f"Tidak ada data sebelum {TAHUN_AKHIR}; aktifkan sakelar di atas untuk menyertakan {TAHUN_AKHIR}."
kal = umum.muat_kalender()
kal = kal[kal["kota"].isin(f["kota"])]


def tgl(ts) -> str:
    ts = pd.Timestamp(ts)
    return f"{ts.day} {NB[ts.month]} {ts.year}"


with kiri:
    # --- Panggung: kota × bulan (heatmap rata-rata ISPU | kalender risiko) + kalender 12 bulan kota terpilih
    with ui.card("panggung"):
        slot, mode = shell.kepala_panggung(["Rata-rata ISPU", "Kalender risiko"], key="wr_panggung", label="Tampilan")
        st.toggle(f"Sertakan {TAHUN_AKHIR} (Indikatif) pada heatmap & grafik bulanan", key="tren_heat_akhir",
                  help=f"Bawaan: tanpa {TAHUN_AKHIR}, supaya pola musiman tidak terdistorsi lonjakan yang belum terkonfirmasi.")
        if mode == "Rata-rata ISPU":
            if not len(df_heat):
                with slot:
                    ui.card_header("Rata-rata ISPU per kota per bulan kalender", None,
                                   "Klik sel untuk menyorot · rata-rata ISPU per bulan kalender")
                ui.kosong(PESAN_HEAT)
            else:
                piv = df_heat.pivot_table(index="kota", columns="bulan", values="ispu_max", aggfunc="mean")
                k_max, b_max = piv.stack().idxmax()
                with slot:
                    ui.card_header(f"Puncak ISPU: {k_max} pada bulan {NB[int(b_max)]} (rata-rata {angka(piv.loc[k_max, b_max], 0)})",
                                   "Rata-rata ispu_max per kota per bulan kalender. Klik satu sel untuk memfokuskan kota & bulan itu "
                                   "di semua grafik halaman ini dan membuka detail kota. Skala warna dibatasi 150; angka di sel adalah "
                                   "nilai sebenarnya.",
                                   "Klik sel untuk fokus & detail kota · rata-rata ISPU per bulan kalender")
                umum.plot(pl.heatmap_kota_bulan_klik(df_heat, zmaks=150), key="heat_kota_bulan",
                          tinggi=umum.tinggi_daftar(df_heat["kota"].nunique()), keterangan=False)
        else:
            n_kronis = int((kal.groupby("kota")["risiko_nasional"].sum() == 12).sum()) if len(kal) else 0
            with slot:
                ui.card_header(f"{n_kronis} kota berada di atas kuartil atas nasional pada 12 dari 12 bulan",
                               f"Warna penuh = rata-rata bulanan di atas kuartil atas nasional ({angka(KR['ambang_kuartil_atas_nasional'])}); "
                               f"garis tepi tebal = 3 bulan puncak kota itu sendiri. Periode stabil {KR['periode']}; hanya disaring menurut kota.",
                               f"Kalender risiko kota × bulan · {KR['periode']}", ui.chip(KR["periode"], "aksen"))
            if not len(kal):
                ui.kosong("Tidak ada kota terpilih untuk kalender risiko.")
            else:
                umum.plot(pl.kalender_risiko_fig(kal, periode=KR["periode"]),
                          tinggi=umum.tinggi_daftar(kal["kota"].nunique()) + 40, keterangan=False)
        # 12 bulan kota terpilih (ikut berganti saat sel heatmap diklik)
        with ui.card("kalender_kota"):
            urut = [k["kota"] for k in ins["skor_prioritas"]["kota"] if k["kota"] in set(kal["kota"])]
            kota_k = kota_sel if kota_sel in set(kal["kota"]) else (urut[0] if urut else None)
            if kota_k:
                kk = kal[kal["kota"] == kota_k]
                puncak = kk.loc[kk["puncak_lokal"], "bulan"].tolist()
                ui.card_header(f"{kota_k}: puncak lokal {', '.join(NB[b] for b in puncak)}",
                               f"Kalender periode stabil {KR['periode']}. Oranye = 3 bulan puncak kota; navy = di atas kuartil atas "
                               f"nasional ({angka(KR['ambang_kuartil_atas_nasional'])}); bingkai = keduanya.",
                               "12 bulan kota terpilih (klik sel heatmap untuk mengganti kota)")
                ui.tampil(ui.segmen_bulan(puncak, kk.loc[kk["risiko_nasional"], "bulan"].tolist()))
            else:
                ui.card_header("12 bulan kota terpilih", None, "12 bulan kota terpilih (klik sel heatmap untuk mengganti kota)")
                ui.kosong("Tidak ada kota terpilih untuk kalender.")

    # --- Bawah: rata-rata per bulan (kemarau disorot) | tren bulanan per pulau
    with st.container(key="kiri_bawah"):
        k1, k2 = st.columns([1.2, 1.2], gap="medium")
        with k1, ui.card("per_bulan"):
            d = df_heat[df_heat["kota"] == kota_sel] if kota_sel else df_heat
            if not len(d):
                ui.card_header(f"Musim kemarau ({KEMARAU}) vs musim hujan", None, f"Rata-rata ISPU per bulan · {LABEL_CAMS}",
                               ui.chip("CAMS", "sorot"))
                ui.kosong(PESAN_HEAT)
            else:
                rata = d.groupby("bulan")["ispu_max"].mean()
                hari_ep = (d["ispu_max"] > AMBANG_EP).groupby(d["bulan"]).sum()
                kemarau = d["bulan"].isin(BULAN_KEMARAU)
                rasio = d.loc[kemarau, "ispu_max"].mean() / d.loc[~kemarau, "ispu_max"].mean() if kemarau.any() and (~kemarau).any() else float("nan")
                lokasi = kota_sel or (f["kota"][0] if len(f["kota"]) == 1 else "lokasi terpilih")
                ui.card_header(f"Musim kemarau ({KEMARAU}) rata-rata {angka(rasio, 2)}× musim hujan di {lokasi}",
                               f"Rata-rata ispu_max per bulan kalender. Musim kemarau didefinisikan {KEMARAU} untuk semua pulau. "
                               f"Label ⚠ = jumlah hari ISPU > {AMBANG_EP:g}.",
                               f"Rata-rata ISPU per bulan · {LABEL_CAMS}", ui.chip("CAMS", "sorot"))
                umum.plot(pl.bar_bulanan_musim(rata, hari_ep, BULAN_KEMARAU, ambang_episode=AMBANG_EP), tinggi=umum.TINGGI_UTAMA)
        with k2, ui.card("tren_pulau"):
            agg = umum.agregat_terfilter(["pulau", "tahun", "bulan"])
            pk = agg.loc[agg["rata2_ispu"].idxmax()]
            ui.card_header(f"{agg.groupby('pulau')['rata2_ispu'].mean().idxmax()} tertinggi secara rata-rata; puncak bulanan "
                           f"tertinggi di {pk['pulau']} ({NB[int(pk['bulan'])]} {int(pk['tahun'])})",
                           "Rata-rata semua kota terpilih dalam satu pulau per bulan. Area abu-abu = tahun terakhir (Indikatif).",
                           "Rata-rata ISPU bulanan per pulau (estimasi CAMS)", ui.badge("Indikatif"))
            fig = pl.line_bulanan_pulau(agg, tahun_indikatif=TAHUN_AKHIR)
            # kartu setengah lebar: legenda mendatar di bawah grafik (tegak memakan lebar area plot); tampilan saja
            fig.update_layout(legend=dict(orientation="h", x=0, xanchor="left", y=-0.22, yanchor="top", font=dict(size=11)))
            fig.update_yaxes(title_font=dict(size=11))
            umum.plot(fig, tinggi=umum.TINGGI_UTAMA, keterangan=False)

    # --- Kartu tambahan (tidak termasuk template): episode Jambi tahun terakhir (Indikatif)
    with ui.card("jambi"):
        kal_jambi = next((s for s in re.split(r"(?<=[.)])\s+", INS["I6"]["teks"]) if "Jambi" in s), INS["I6"]["judul"])
        ui.card_header(kal_jambi, "ISPU harian Jambi tahun terakhir dibandingkan rentang & rata-rata tahun-tahun sebelumnya pada "
                       "tanggal yang sama. Tidak mengikuti filter.", f"ISPU harian Jambi {TAHUN_AKHIR} vs {ins['meta']['periode_stabil']} "
                       f"({pl.label_periode(BULAN_MAKS)})", ui.badge(INS["I6"]["status_keyakinan"]))
        fig = pl.line_harian_vs_tahun_lalu(harian_semua, "Jambi", TAHUN_AKHIR, BULAN_MAKS)
        fig.add_annotation(xref="paper", yref="paper", x=0.99, y=0.98, xanchor="right", yanchor="top", showarrow=False,
                           text="Indikatif – perlu konfirmasi", font=dict(size=12, color="#7C2D12"),
                           bgcolor="#FFF1DE", bordercolor="#F2C894", borderpad=4)
        umum.plot(fig, tinggi=umum.TINGGI_UTAMA)

with kanan:
    # --- (a) KPI 2×2
    if len(df_heat):
        per_bulan = df_heat.groupby("bulan")["ispu_max"].mean()
        bln_puncak = int(per_bulan.idxmax())
    else:
        per_bulan, bln_puncak = pd.Series(dtype=float), None
    ket_puncak = ("Bulan puncak dihitung dari rata-rata ISPU per bulan kalender "
                  + (f"termasuk {TAHUN_AKHIR} (Indikatif)" if ikut_akhir else f"tanpa {TAHUN_AKHIR} (Indikatif)") + ".")
    an = ins["anomali_2026"]
    lonjak = pd.DataFrame(an["per_kota"])
    lonjak = lonjak[lonjak["kota"].isin(f["kota"])].sort_values("rasio", ascending=False)
    kemarau_ep = float(100 * ep["mulai"].dt.month.isin(BULAN_KEMARAU).mean()) if len(ep) else None
    shell.panel_kpi([
        shell.kpi_mini("Bulan puncak", NB[bln_puncak] if bln_puncak else "–", "",
                       ui.chip(f"termasuk {TAHUN_AKHIR}" if ikut_akhir else f"tanpa {TAHUN_AKHIR}", "aksen"),
                       per_bulan.values if len(per_bulan) else None, title=ket_puncak + " Garis = rata-rata per bulan Jan–Des."),
        shell.kpi_mini("Jumlah episode", angka(len(ep), 0), "episode", ui.chip(f"ISPU > {AMBANG_EP:g}", "sorot"),
                       ep.groupby(ep["mulai"].dt.year).size().values if len(ep) else None, data_label="Jumlah episode",
                       title=f"Episode ISPU > {AMBANG_EP:g} di kota & rentang tanggal terpilih ({LABEL_CAMS}). Garis = episode per tahun."),
        shell.kpi_mini("% episode di musim kemarau", persen(kemarau_ep) if kemarau_ep is not None else "–", "",
                       ui.chip(KEMARAU, "aksen"), sub=f"episode yang mulai {KEMARAU}",
                       title=f"Porsi episode ekstrem (daftar di bawah) yang dimulai pada musim kemarau ({KEMARAU})."),
        shell.kpi_mini("Pulau dengan lonjakan terbesar", lonjak.iloc[0]["pulau"] if len(lonjak) else "–", "",
                       ui.badge(INS["I6"]["status_keyakinan"]),
                       sub=(f"{lonjak.iloc[0]['kota']} {angka(lonjak.iloc[0]['rasio'], 2)}× ({an['bulan']} {an['tahun']})"
                            if len(lonjak) else ""),
                       title=f"Rasio rata-rata ISPU {an['bulan']} {an['tahun']} terhadap {an['bulan']} tahun acuan per kota "
                             f"(insights.json, anomali {an['tahun']}; {an['status']}); kota dengan rasio tertinggi dan pulaunya."),
    ])

    # --- (b) Gauge bulan puncak (isi hero lama)
    if bln_puncak:
        gauge = ui.arc_gauge(bln_puncak, 1, 12, NB[bln_puncak], "bulan puncak",
                             ticks=[(1, "Jan"), (4, "Apr"), (7, "Jul"), (10, "Okt"), (12, "Des")],
                             aria=f"Bulan puncak: {NB[bln_puncak]}")
    else:
        gauge = ui.arc_gauge(1, 1, 12, "–", "tidak ada data")
    shell.kartu_gauge(gauge, None, ikon="schedule", eyebrow=umum.ringkas_filter(), sub=ket_puncak)

    # --- (c) Episode ekstrem terbaru
    terbaru = ep.sort_values(["mulai", "puncak_ispu"], ascending=[False, False])
    shell.kartu_daftar(
        "episode", "Episode ekstrem terbaru",
        f"Episode = rangkaian hari berurutan dengan ISPU > {AMBANG_EP:g} di satu kota (minimal 1 hari), dari "
        f"data/processed/episode_ekstrem.csv; {LABEL_CAMS}. Episode {TAHUN_AKHIR} berstatus Indikatif.",
        f"Episode = ISPU > {AMBANG_EP:g} pada hari berurutan di satu kota. Urut terbaru; klik untuk fokus kota.",
        [shell.item_daftar(f"{e.kota} · {int(e.durasi_hari)} hari",
                           tgl(e.mulai) + (f" – {tgl(e.selesai)}" if e.selesai != e.mulai else ""),
                           angka(e.puncak_ispu, 0), "tertinggi", ikon="arrow_upward",
                           badge=ui.badge("Indikatif") if pd.Timestamp(e.mulai).year == TAHUN_AKHIR else "",
                           fokus={"kota": e.kota}, entitas={"kota": e.kota, "pulau": e.pulau})
         for e in terbaru.itertuples()],
        kosong="Tidak ada episode pada filter ini.")
