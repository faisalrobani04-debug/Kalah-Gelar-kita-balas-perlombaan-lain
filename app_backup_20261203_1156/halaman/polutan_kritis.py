"""Polutan Kritis — Polutan apa yang paling berpengaruh?

Susunan (kerangka bersama components/shell.py, konsep "Vinora"):
  bar atas → rail | KIRI: panggung komposisi parameter kritis (pil "Per pulau" = batang per pulau | "Semua kota" = donut
                          semua kota terpilih | nama pulau = donut pulau itu) → [korelasi di dalam kota | kemarau vs hujan]
                  | KANAN: KPI 2×2 → radar sub-indeks polutan → daftar pulau + polutan dominannya
Semua angka dari data terfilter (komposisi, korelasi) dan insights.json (musim, insight, rekomendasi).
"""
import re

import numpy as np
import pandas as pd
import streamlit as st

import umum
from components import shell, ui
from umum import LABEL_CAMS, angka, persen, pl

ins = umum.muat_insights()
INS = {i["id"]: i for i in ins["insight"]}  # I4 (takeaway per pulau), I2 (takeaway musim)
REK = {r["id"]: r for r in ins["rekomendasi"]}
P2 = next(j for j in ins["jawaban_pertanyaan"] if j["id"] == "P2")
MIN_HARI_KORELASI = 30  # batas minimum hari agar korelasi bermakna
NAMA_SUB = {"ispu_pm10": "PM10", "ispu_pm25": "PM2.5", "ispu_o3": "O₃", "ispu_co": "CO", "ispu_so2": "SO₂", "ispu_no2": "NO₂"}
TINGGI_PANGGUNG = 440
TINGGI_RADAR = 300   # px; dikalibrasi pada 1440 px supaya dasar kolom kiri & kanan sejajar
f = umum.filter_aktif()
df = umum.data_terfilter()

kiri, kanan = shell.page_shell("polutan-kritis", "Polutan Kritis", "Polutan apa yang paling berpengaruh?")
with kiri:
    if umum.cek_kosong(df):
        st.stop()

hanya_ts = st.session_state.get("pol_ts", False)
d = df[df["tidak_sehat"].fillna(False).astype(bool)] if hanya_ts else df
pct = pl.komposisi_parameter_kritis(d) if len(d) else pd.Series(dtype=float)
utama = pct.idxmax() if len(pct) else "–"
kedua = pct.drop(utama).idxmax() if len(pct) > 1 else None
KET_KOMPOSISI = ("% hari ketika polutan itu memiliki sub-indeks ISPU tertinggi"
                 + (" (hanya hari tidak sehat)." if hanya_ts else " (semua hari).") + " Estimasi CAMS.")
pulau_ada = [p for p in pl.URUTAN_PULAU if p in set(d["pulau"])] if len(d) else []

with kiri:
    # --- Panggung: komposisi parameter kritis
    with ui.card("panggung"):
        slot, mode = shell.kepala_panggung(["Per pulau", "Semua kota"] + pulau_ada, key="pol_panggung", label="Komposisi")
        st.toggle("Hanya hari tidak sehat (ISPU > 100)", key="pol_ts")
        if not len(d):
            with slot:
                ui.card_header("Komposisi parameter kritis", None, "Komposisi parameter kritis (% hari)", ui.chip("CAMS", "sorot"))
            ui.kosong("Tidak ada hari tidak sehat.")
        elif mode == "Per pulau":
            komp = pd.crosstab(d["pulau"], d["parameter_kritis"], normalize="index") * 100
            dom = komp.idxmax(axis=1)
            with slot:
                ui.card_header(f"{utama} dominan di {int((dom == utama).sum())} dari {len(dom)} pulau",
                               "Persentase hari per parameter kritis di setiap pulau (n = jumlah kota-hari).",
                               "Komposisi parameter kritis per pulau (% hari) · estimasi CAMS")
            umum.plot(pl.bar_parameter_kritis(d, "pulau", hanya_tidak_sehat=bool(hanya_ts)), tinggi=TINGGI_PANGGUNG)
            ui.takeaway(re.split(r"(?<=[.)])\s+", INS["I4"]["teks"])[0])
        elif mode == "Semua kota":
            with slot:
                ui.card_header(f"{utama} menjadi parameter kritis pada {persen(pct.max())} hari",
                               "Parameter kritis = polutan dengan sub-indeks ISPU tertinggi pada hari itu.",
                               "Komposisi parameter kritis, semua kota terpilih (% hari)", ui.chip("CAMS", "sorot"))
            umum.plot(pl.ring_parameter_kritis(pct), tinggi=TINGGI_PANGGUNG)
            ui.takeaway((f"Urutan kedua: {kedua} ({persen(pct[kedua])}). " if kedua else "")
                        + "Porsi O3 menurut CAMS belum terkonfirmasi stasiun (lihat Lokasi & Validasi Data).")
        else:  # satu pulau: donut komposisi pulau itu (angka sama dengan baris pulau itu di grafik "Per pulau")
            dp = d[d["pulau"] == mode]
            pp = pl.komposisi_parameter_kritis(dp)
            with slot:
                ui.card_header(f"{pp.idxmax()} menjadi parameter kritis pada {persen(pp.max())} hari di {mode}",
                               "Parameter kritis = polutan dengan sub-indeks ISPU tertinggi pada hari itu; semua kota terpilih di "
                               f"pulau {mode} (n = {angka(len(dp), 0)} kota-hari).",
                               f"Komposisi parameter kritis, {mode} (% hari) · estimasi CAMS", ui.chip("CAMS", "sorot"))
            umum.plot(pl.ring_parameter_kritis(pp), tinggi=TINGGI_PANGGUNG)
            ui.takeaway(re.split(r"(?<=[.)])\s+", INS["I4"]["teks"])[0])

    # --- Bawah: korelasi di dalam kota | musim kemarau vs hujan
    rentang_kor = None
    with st.container(key="kiri_bawah"):
        k1, k2 = st.columns([1.2, 1.2], gap="medium")
        with k1, ui.card("korelasi"):
            kepala = st.container()  # header kartu diisi setelah pilihan kota diketahui, tetapi tampil paling atas
            kota_ada = [k for k in pl._urut_kota(df)]
            OPSI_MEDIAN = "Median di dalam kota (semua kota terpilih)"
            pilih = st.selectbox("Kota", [OPSI_MEDIAN] + kota_ada, key="pol_kota",
                                 help="Korelasi dihitung di dalam satu kota, supaya perbedaan antarkota tidak mendongkrak angkanya.")
            data_kor, alasan = None, None
            if pilih == OPSI_MEDIAN:
                cukup = df.groupby("kota").filter(lambda g: len(g) >= MIN_HARI_KORELASI)
                if not len(cukup):
                    alasan = f"Tidak ada kota dengan minimal {MIN_HARI_KORELASI} hari data."
                else:
                    data_kor, sub = cukup, f"Median korelasi di dalam {cukup['kota'].nunique()} kota terpilih"
                    fig = pl.heatmap_korelasi(cukup, per_kota=True, subjudul=sub)
            else:
                dk = df[df["kota"] == pilih]
                if len(dk) < MIN_HARI_KORELASI:
                    alasan = f"{pilih} hanya memiliki {len(dk)} hari; dibutuhkan minimal {MIN_HARI_KORELASI} hari."
                else:
                    data_kor, sub = dk, f"Di dalam kota {pilih} ({angka(len(dk), 0)} hari)"
                    fig = pl.heatmap_korelasi(dk, subjudul=sub)
            if data_kor is not None:
                m = pl.matriks_korelasi(data_kor, per_kota=(pilih == OPSI_MEDIAN))
                segitiga = m.where(np.triu(np.ones(m.shape, dtype=bool), k=1)).stack()
                a, b = segitiga.idxmax()
                rentang_kor = (segitiga.min(), segitiga.max(), sub)
                with kepala:
                    ui.card_header(f"Korelasi terkuat: {a}–{b} (ρ = {angka(segitiga.max(), 2)})",
                                   "Korelasi Spearman antar konsentrasi polutan harian.", sub)
                umum.plot(fig, tinggi=umum.TINGGI_UTAMA)
                ui.takeaway(next(k for k in ins["keterbatasan"] if k["kode"] == "C")["teks"],
                            "Pantau dan kendalikan setiap polutan secara terpisah.")
            else:
                with kepala:
                    ui.card_header("Korelasi antarpolutan di dalam kota", "Korelasi Spearman antar konsentrasi polutan harian.")
                ui.kosong(alasan)
        with k2, ui.card("musim"):
            musim = ins["musim"]
            tbl = pd.DataFrame(musim["per_pulau"])
            tbl = tbl[tbl["pulau"].isin(f["pulau"])]
            ui.card_header(f"Kemarau lebih buruk secara konsisten di {', '.join(musim['pulau_konsisten'])}",
                           P2["alasan_status"] + f" Dihitung pada periode stabil {ins['meta']['periode_stabil']}; tidak mengikuti filter tanggal/kategori.",
                           "Rasio rata-rata ISPU musim kemarau ÷ musim hujan per pulau", ui.badge(P2["status_keyakinan"]))
            if not len(tbl):
                ui.kosong("Tidak ada pulau terpilih.")
            else:
                umum.plot(pl.bar_musim_pulau(tbl, musim["pulau_konsisten"]), tinggi=umum.TINGGI_UTAMA)
                ui.takeaway(re.split(r"(?<=[.)])\s+", INS["I2"]["teks"])[0], REK["R2"]["judul"] + ".")

with kanan:
    # --- (a) KPI 2×2 (sparkline = % hari bulanan polutan itu menjadi parameter kritis)
    def seri(polutan: str):
        if not len(d):
            return None
        return (d["parameter_kritis"] == polutan).groupby([d["tahun"], d["bulan"]]).mean().mul(100).values

    shell.panel_kpi([
        shell.kpi_mini("Polutan kritis dominan", utama, "", ui.chip("CAMS", "sorot"), seri(utama),
                       sub=f"{persen(pct.max())} hari" if len(pct) else "", data_label="Polutan kritis dominan",
                       title=KET_KOMPOSISI + " Garis = % bulanan."),
        shell.kpi_mini("% hari PM2.5 kritis", persen(pct["PM2.5"]) if "PM2.5" in pct.index else "–", "",
                       ui.chip("CAMS", "sorot"), seri("PM2.5"), title=KET_KOMPOSISI + " Garis = % bulanan."),
        shell.kpi_mini("Polutan kedua", kedua or "–", "", ui.chip("CAMS", "sorot"), seri(kedua) if kedua else None,
                       sub=f"{persen(pct[kedua])} hari" if kedua else "", title=KET_KOMPOSISI + " Garis = % bulanan."),
        shell.kpi_mini("Rentang korelasi antarpolutan",
                       f"{angka(rentang_kor[0], 2)} – {angka(rentang_kor[1], 2)}" if rentang_kor else "–", "",
                       ui.chip("Spearman ρ", "aksen"), sub=rentang_kor[2] if rentang_kor else "",
                       title="Korelasi terlemah dan terkuat antarpasangan polutan pada kartu korelasi (pilihan kota yang sama)."),
    ])

    # --- (b) Radar sub-indeks polutan: rata-rata lokasi terpilih ÷ kota tertinggi (periode & kategori yang sama)
    W = umum.pemetaan_wilayah()
    semua = umum.saring(tuple(p for p in pl.URUTAN_PULAU if p in set(W["pulau"])), tuple(W["kota"]),
                        f["mulai"], f["selesai"], f["kategori"])
    kolom = list(NAMA_SUB)
    acuan = semua.groupby("kota")[kolom].mean().max().rename(NAMA_SUB)
    nilai = df[kolom].mean().rename(NAMA_SUB)
    lokasi = f["kota"][0] if len(f["kota"]) == 1 else f"{len(f['kota'])} kota terpilih"
    with ui.card("radar"):
        ui.card_header(f"{(100 * nilai / acuan).idxmax()} paling menonjol di lokasi terpilih",
                       "Rata-rata sub-indeks ISPU tiap polutan pada lokasi terpilih dibagi rata-rata kota tertinggi untuk "
                       "polutan itu (semua kota, periode & kategori yang sama).",
                       "Semakin mendekati tepi, semakin mendekati kondisi kota terburuk (tepi = 100%).")
        umum.plot(pl.radar_subindeks(nilai, acuan, lokasi), tinggi=TINGGI_RADAR, keterangan=False)

    # --- (c) Pulau + polutan dominannya
    items = []
    if len(d):
        komp = pd.crosstab(d["pulau"], d["parameter_kritis"], normalize="index") * 100
        n_pulau = d.groupby("pulau").size()
        for p in pulau_ada:
            urut = komp.loc[p].sort_values(ascending=False)
            items.append(shell.item_daftar(
                p, f"kedua: {urut.index[1]} ({persen(urut.iloc[1])}) · {angka(n_pulau[p], 0)} kota-hari" if len(urut) > 1 and urut.iloc[1] > 0
                else f"{angka(n_pulau[p], 0)} kota-hari",
                urut.index[0], persen(urut.iloc[0]) + " hari", ikon=ui.IKON_PULAU.get(p, "place"), fokus={"pulau": p}))
        # lalu kota (urut porsi polutan dominan tertinggi): rincian pulau yang sama, tampil sebanyak yang muat
        komp_k = pd.crosstab(d["kota"], d["parameter_kritis"], normalize="index") * 100
        pulau_k = d.groupby("kota")["pulau"].first()
        for k in komp_k.max(axis=1).sort_values(ascending=False).index:
            urut = komp_k.loc[k].sort_values(ascending=False)
            items.append(shell.item_daftar(
                k, f"{pulau_k[k]}" + (f" · kedua: {urut.index[1]} ({persen(urut.iloc[1])})" if len(urut) > 1 and urut.iloc[1] > 0 else ""),
                urut.index[0], persen(urut.iloc[0]) + " hari",
                avatar="".join(w[0] for w in k.split()[:2]).upper() if " " in k else k[:2].upper(),
                fokus={"kota": k}, entitas={"kota": k, "pulau": pulau_k[k]}, dialog="kota"))
    shell.kartu_daftar("pulau_polutan", "Polutan dominan per pulau & kota",
                       "Parameter kritis yang paling sering per pulau, lalu per kota (% hari) pada data terfilter; sama dengan "
                       "grafik komposisi. " + LABEL_CAMS + ".",
                       "Enam pulau, lalu kota menurut porsi polutan dominan. Klik untuk fokus.", items,
                       kosong="Tidak ada hari tidak sehat.")
