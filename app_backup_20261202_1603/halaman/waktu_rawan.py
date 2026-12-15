"""Waktu Rawan — Kapan udara paling berbahaya?"""
import re

import streamlit as st

import umum
from components import ui
from src.preprocessing import BULAN_KEMARAU
from umum import LABEL_CAMS, angka, pl

ins = umum.muat_insights()
INS = {i["id"]: i for i in ins["insight"]}
harian_semua = umum.muat_harian()
TAHUN_AKHIR = int(harian_semua["tahun"].max())
BULAN_MAKS = int(harian_semua.loc[harian_semua["tahun"] == TAHUN_AKHIR, "bulan"].max())
AMBANG_EP = ins["episode_ekstrem"]["ambang"]
KR = ins["kalender_risiko"]
KEMARAU = f"{pl.NAMA_BULAN_PENDEK[min(BULAN_KEMARAU)]}–{pl.NAMA_BULAN_PENDEK[max(BULAN_KEMARAU)]}"
f = umum.filter_aktif()
df = umum.data_terfilter()

ikut_akhir = st.session_state.get("tren_heat_akhir", False)
df_heat = df if ikut_akhir else df[df["tahun"] < TAHUN_AKHIR]

# Episode ekstrem dalam kota & rentang tanggal terpilih (untuk KPI "Jumlah episode" di hero)
ep = umum.muat_episode()
ep = ep[ep["kota"].isin(f["kota"]) & (ep["selesai"] >= f["mulai"]) & (ep["mulai"] <= f["selesai"])]

# --- Hero: gauge bulan puncak
if len(df_heat):
    per_bulan = df_heat.groupby("bulan")["ispu_max"].mean()
    bln_puncak = int(per_bulan.idxmax())
    gauge = ui.arc_gauge(bln_puncak, 1, 12, pl.NAMA_BULAN_PENDEK[bln_puncak], "bulan puncak",
                         ticks=[(1, "Jan"), (4, "Apr"), (7, "Jul"), (10, "Okt"), (12, "Des")],
                         aria=f"Bulan puncak: {pl.NAMA_BULAN_PENDEK[bln_puncak]}")
else:
    gauge = ui.arc_gauge(1, 1, 12, "–", "tidak ada data")
ui.hero("Waktu Rawan", "Kapan udara paling berbahaya?", gauge, "Jumlah episode", angka(len(ep), 0),
        f"episode ISPU > {AMBANG_EP:g}", ikon="schedule", eyebrow=umum.ringkas_filter(),
        sub=("Bulan puncak dihitung dari rata-rata ISPU per bulan kalender "
             + (f"termasuk {TAHUN_AKHIR} (Indikatif)" if ikut_akhir else f"tanpa {TAHUN_AKHIR} (Indikatif)") + "."))
if umum.cek_kosong(df):
    st.stop()
st.toggle(f"Sertakan {TAHUN_AKHIR} (Indikatif) pada heatmap & grafik bulanan", key="tren_heat_akhir",
          help=f"Bawaan: tanpa {TAHUN_AKHIR}, supaya pola musiman tidak terdistorsi lonjakan yang belum terkonfirmasi.")

# --- Fokus (klik sel heatmap / grafik lain; chip "Fokus: … ✕" di atas halaman untuk melepas). Kota yang difokuskan
# juga mengganti isi kalender 12 bulan dan grafik per bulan di bawah (seperti sorotan sebelumnya).
sorot = umum.fokus() or {}
kota_sel = sorot.get("kota") if sorot.get("kota") in set(df["kota"]) else None

PESAN_HEAT = f"Tidak ada data sebelum {TAHUN_AKHIR}; aktifkan sakelar di atas untuk menyertakan {TAHUN_AKHIR}."

# --- [12] Heatmap kota × bulan (sel bisa diklik)
with ui.card("heatmap"):
    if not len(df_heat):
        ui.card_header("Rata-rata ISPU per kota per bulan kalender", None,
                       "Klik sel untuk menyorot · rata-rata ISPU per bulan kalender")
        ui.kosong(PESAN_HEAT)
    else:
        piv = df_heat.pivot_table(index="kota", columns="bulan", values="ispu_max", aggfunc="mean")
        k_max, b_max = piv.stack().idxmax()
        ui.card_header(f"Puncak ISPU: {k_max} pada bulan {pl.NAMA_BULAN_PENDEK[int(b_max)]} (rata-rata {angka(piv.loc[k_max, b_max], 0)})",
                       "Rata-rata ispu_max per kota per bulan kalender. Klik satu sel untuk memfokuskan kota & bulan itu "
                       "di semua grafik halaman ini dan membuka detail kota. Skala warna dibatasi 150; angka di sel adalah "
                       "nilai sebenarnya.",
                       "Klik sel untuk fokus & detail kota · rata-rata ISPU per bulan kalender")
        umum.plot(pl.heatmap_kota_bulan_klik(df_heat, zmaks=150), key="heat_kota_bulan",
                  tinggi=umum.tinggi_daftar(df_heat["kota"].nunique()), keterangan=False)

# --- [12] 12 bulan kota terpilih (ikut berganti saat sel heatmap diklik)
kal = umum.muat_kalender()
kal = kal[kal["kota"].isin(f["kota"])]
with ui.card("kalender_kota"):
    urut = [k["kota"] for k in ins["skor_prioritas"]["kota"] if k["kota"] in set(kal["kota"])]
    kota_k = kota_sel if kota_sel in set(kal["kota"]) else (urut[0] if urut else None)
    if kota_k:
        kk = kal[kal["kota"] == kota_k]
        puncak = kk.loc[kk["puncak_lokal"], "bulan"].tolist()
        ui.card_header(f"{kota_k}: puncak lokal {', '.join(pl.NAMA_BULAN_PENDEK[b] for b in puncak)}",
                       f"Kalender periode stabil {KR['periode']}. Oranye = 3 bulan puncak kota; navy = di atas kuartil atas "
                       f"nasional ({angka(KR['ambang_kuartil_atas_nasional'])}); bingkai = keduanya.",
                       "12 bulan kota terpilih (klik sel heatmap untuk mengganti kota)")
        ui.tampil(ui.segmen_bulan(puncak, kk.loc[kk["risiko_nasional"], "bulan"].tolist()))
    else:
        ui.card_header("12 bulan kota terpilih", None, "12 bulan kota terpilih (klik sel heatmap untuk mengganti kota)")
        ui.kosong("Tidak ada kota terpilih untuk kalender.")

# --- [6,6] Bar rata-rata per bulan (kemarau disorot) · episode Jambi tahun terakhir (Indikatif)
kiri, kanan = ui.baris("bulan_jambi", (6, 6))
with kiri, ui.card("per_bulan"):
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
with kanan, ui.card("jambi"):
    kal_jambi = next((s for s in re.split(r"(?<=[.)])\s+", INS["I6"]["teks"]) if "Jambi" in s), INS["I6"]["judul"])
    ui.card_header(kal_jambi, "ISPU harian Jambi tahun terakhir dibandingkan rentang & rata-rata tahun-tahun sebelumnya pada "
                   "tanggal yang sama. Tidak mengikuti filter.", f"ISPU harian Jambi {TAHUN_AKHIR} vs {ins['meta']['periode_stabil']} "
                   f"({pl.label_periode(BULAN_MAKS)})", ui.badge(INS["I6"]["status_keyakinan"]))
    fig = pl.line_harian_vs_tahun_lalu(harian_semua, "Jambi", TAHUN_AKHIR, BULAN_MAKS)
    fig.add_annotation(xref="paper", yref="paper", x=0.99, y=0.98, xanchor="right", yanchor="top", showarrow=False,
                       text="Indikatif – perlu konfirmasi", font=dict(size=12, color="#7C2D12"),
                       bgcolor="#FFF1DE", bordercolor="#F2C894", borderpad=4)
    umum.plot(fig, tinggi=umum.TINGGI_UTAMA)

# --- [12] Kalender risiko semua kota
with ui.card("kalender"):
    n_kronis = int((kal.groupby("kota")["risiko_nasional"].sum() == 12).sum()) if len(kal) else 0
    ui.card_header(f"{n_kronis} kota berada di atas kuartil atas nasional pada 12 dari 12 bulan",
                   f"Warna penuh = rata-rata bulanan di atas kuartil atas nasional ({angka(KR['ambang_kuartil_atas_nasional'])}); "
                   f"garis tepi tebal = 3 bulan puncak kota itu sendiri. Periode stabil {KR['periode']}; hanya disaring menurut kota.",
                   f"Kalender risiko kota × bulan · {KR['periode']}", ui.chip(KR["periode"], "aksen"))
    if not len(kal):
        ui.kosong("Tidak ada kota terpilih untuk kalender risiko.")
    else:
        umum.plot(pl.kalender_risiko_fig(kal, periode=KR["periode"]), tinggi=umum.tinggi_daftar(kal["kota"].nunique()) + 40,
                  keterangan=False)
