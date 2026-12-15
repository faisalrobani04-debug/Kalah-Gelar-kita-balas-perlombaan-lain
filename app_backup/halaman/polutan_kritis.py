"""Polutan Kritis — Polutan apa yang paling berpengaruh?"""
import re

import numpy as np
import pandas as pd
import streamlit as st

import umum
from components import ui
from umum import angka, persen, pl

ins = umum.muat_insights()
INS = {i["id"]: i for i in ins["insight"]}  # I4 (takeaway per pulau), I2 (takeaway musim)
REK = {r["id"]: r for r in ins["rekomendasi"]}
P2 = next(j for j in ins["jawaban_pertanyaan"] if j["id"] == "P2")
MIN_HARI_KORELASI = 30  # batas minimum hari agar korelasi bermakna
f = umum.filter_aktif()
df = umum.data_terfilter()

hanya_ts = st.session_state.get("pol_ts", False)
d = df[df["tidak_sehat"].fillna(False).astype(bool)] if hanya_ts else df
pct = pl.komposisi_parameter_kritis(d) if len(d) else pd.Series(dtype=float)
utama = pct.idxmax() if len(pct) else "–"
ui.hero("Polutan Kritis", "Polutan apa yang paling berpengaruh?",
        ui.arc_gauge(float(pct.max()) if len(pct) else 0, 0, 100, persen(pct.max(), 0) if len(pct) else "–", utama,
                     ticks=[(0, "0"), (50, "50"), (100, "100%")], aria=f"{utama} menjadi parameter kritis"),
        "Polutan kritis dominan", utama, "parameter kritis", ikon="science", eyebrow=umum.ringkas_filter(),
        sub="% hari ketika polutan itu memiliki sub-indeks ISPU tertinggi"
            + (" (hanya hari tidak sehat)." if hanya_ts else " (semua hari).") + " Estimasi CAMS.")
if umum.cek_kosong(df):
    st.stop()
st.toggle("Hanya hari tidak sehat (ISPU > 100)", key="pol_ts")

# --- [6,6] Donut (komposisi CAMS semua kota) · komposisi per pulau. Pasangan lama donut (kartu I4, tabel CAMS vs
# stasiun) sudah dihapus; donut lebar penuh menyisakan ruang kosong besar, jadi dipasangkan dengan grafik per pulau.
kiri, kanan = ui.baris("komposisi", (6, 6))
with kiri, ui.card("donut"):
    if not len(d):
        ui.card_header("Komposisi parameter kritis", None, "Komposisi parameter kritis, semua kota terpilih (% hari)",
                       ui.chip("CAMS", "sorot"))
        ui.kosong("Tidak ada hari tidak sehat.")
    else:
        ui.card_header(f"{utama} menjadi parameter kritis pada {persen(pct.max())} hari",
                       "Parameter kritis = polutan dengan sub-indeks ISPU tertinggi pada hari itu.",
                       "Komposisi parameter kritis, semua kota terpilih (% hari)", ui.chip("CAMS", "sorot"))
        # Kartu per pulau di sebelahnya lebih tinggi (judul 2 baris + legenda) → donut diberi tinggi lebih supaya
        # tidak ada ruang kosong besar di atas takeaway (terukur 105 px pada 360 px).
        umum.plot(pl.ring_parameter_kritis(pct), tinggi=umum.TINGGI_UTAMA + 100)
        kedua = pct.drop(utama).idxmax() if len(pct) > 1 else None
        ui.takeaway((f"Urutan kedua: {kedua} ({persen(pct[kedua])}). " if kedua else "")
                    + "Porsi O3 menurut CAMS belum terkonfirmasi stasiun (lihat Lokasi & Validasi Data).")

with kanan, ui.card("per_pulau"):
    if not len(d):
        ui.card_header("Komposisi parameter kritis per pulau", None, "Komposisi parameter kritis per pulau (% hari) · estimasi CAMS")
        ui.kosong("Tidak ada hari tidak sehat.")
    else:
        komp = pd.crosstab(d["pulau"], d["parameter_kritis"], normalize="index") * 100
        dom = komp.idxmax(axis=1)
        ui.card_header(f"{utama} dominan di {int((dom == utama).sum())} dari {len(dom)} pulau",
                       "Persentase hari per parameter kritis di setiap pulau (n = jumlah kota-hari).",
                       "Komposisi parameter kritis per pulau (% hari) · estimasi CAMS")
        umum.plot(pl.bar_parameter_kritis(d, "pulau", hanya_tidak_sehat=bool(hanya_ts)), tinggi=umum.TINGGI_UTAMA)
        ui.takeaway(re.split(r"(?<=[.)])\s+", INS["I4"]["teks"])[0])

# --- [6,6] Korelasi di dalam kota + musim kemarau vs hujan
kiri, kanan = ui.baris("korelasi_musim", (6, 6))
with kiri, ui.card("korelasi"):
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
with kanan, ui.card("musim"):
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
