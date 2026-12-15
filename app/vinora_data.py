"""Data untuk tampilan Vinora (app/static/vinora/): dimuat dari data/processed/ & insights.json, lalu dikirim ke
JavaScript sebagai SATU objek JSON. Tidak ada angka yang diketik manual.

Isi (ringkas, < 1 MB):
- meta      : periode, ambang kategori ISPU (src.preprocessing), warna kategori (src.plots), urutan pulau & polutan
- kota      : 16 kota (pulau, provinsi, koordinat) urut barat → timur
- harian    : per kota, larik sejajar indeks hari (tgl_awal + i): ispu_max, kode kategori, kode parameter kritis,
              PM2.5 (µg/m³), dan 6 sub-indeks — dipakai JS untuk SEMUA agregasi ber-filter (periode/pulau/kota/kategori)
- episode, skor prioritas, kalender risiko, validasi (ringkasan + seri harian CAMS vs DLH), insight, rekomendasi,
  keterbatasan, musim, anomali 2026, KPI insights.json, metadata dataset, dan link sumber.
Kategori & parameter kritis dikirim apa adanya dari data (bukan dihitung ulang di JS).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

import umum
from components import konten
from src import plots as pl
from src.preprocessing import (BATAS_BERBAHAYA, BATAS_KATEGORI, BATAS_TIDAK_SEHAT, BULAN_KEMARAU, KOLOM_KONSENTRASI,
                               KOLOM_SUBINDEKS, LABEL_KATEGORI, SUBINDEKS_KE_NAMA)

SUB = ["ispu_pm10", "ispu_pm25", "ispu_so2", "ispu_co", "ispu_o3", "ispu_no2"]
KON = ["pm10_ugm3", "pm25_ugm3", "so2_ugm3", "co_ugm3", "o3_ugm3", "no2_ugm3"]   # urutan sama dengan SUB

# Teks permasalahan & tujuan halaman "Tentang & Insight" lama (ringkasan kartu lama, tanpa klaim baru)
PERMASALAHAN = [
    "**Berbeda antarpulau:** polusi cenderung kronis di kota besar Jawa dan episodik saat kemarau di Sumatera–Kalimantan.",
    "**Dampak kesehatan:** PM2.5 dan PM10 masuk jauh ke saluran pernapasan; hari tidak sehat berisiko bagi anak, "
    "lansia, dan penderita penyakit paru atau jantung.",
    "**Data stasiun terbatas:** data SPKU belum terbuka di semua provinsi.",
]
TUJUAN = [
    "Memetakan kualitas udara (ISPU) antarwilayah secara konsisten.",
    "Mengidentifikasi frekuensi hari tidak sehat, pola musiman, dan polutan kritis.",
    "Membandingkan risiko antarwilayah secara relatif dan menyusun rekomendasi untuk setiap tipe wilayah.",
]


STATIK = Path(__file__).parent / "static" / "vinora"


@st.cache_data(show_spinner=False)
def rakit_html(peta2d: bool = False) -> str:
    """index.html + style.css + app.js (+ peta3d.js di dalamnya) + JSON data + geometri peta 3D → satu dokumen HTML
    mandiri. Dipakai app.py (st.iframe) dan reports/cek_konsistensi.py (dibuka di browser untuk membaca angka yang tampil).
    Penanda data diganti SEBELUM skrip disisipkan, supaya teks skrip tidak ikut terganti.
    peta2d=True: peta 2D Leaflet lama dipaksa (tanpa peta 3D), mis. untuk perangkat dengan WebGL bermasalah."""
    baca = lambda nama: (STATIK / nama).read_text(encoding="utf-8")  # noqa: E731
    js = baca("app.js").replace("/* @sisip peta3d.js */", baca("peta3d.js"))
    if peta2d:
        js = "window.__PETA2D = true;\n" + js
    # geometri provinsi (GeoJSON 38 provinsi, CC BY 4.0 — lihat data/buat_peta3d.py); "</" di-escape seperti data JSON
    geo = (STATIK / "data" / "peta3d.json").read_text(encoding="utf-8").replace("</", "<\\/")
    return (baca("index.html")
            .replace("__DATA__", bangun())
            .replace("__GEO3D__", geo)
            .replace('<link rel="stylesheet" href="style.css">', f"<style>{baca('style.css')}</style>")
            .replace('<script src="app.js"></script>', f"<script>{js}</script>"))


def _tgl(x) -> str | None:
    return None if pd.isna(x) else pd.Timestamp(x).strftime("%Y-%m-%d")


@st.cache_data(show_spinner=False)
def bangun() -> str:
    h = umum.muat_harian().sort_values(["kota", "tanggal"])
    ins = umum.muat_insights()
    tgl0 = h["tanggal"].min()
    n_hari = int((h["tanggal"].max() - tgl0).days) + 1
    polutan = list(pl.URUTAN_POLUTAN)
    kode_kat = {k: i for i, k in enumerate(LABEL_KATEGORI)}
    kode_par = {p: i for i, p in enumerate(polutan)}

    # Kota urut barat → timur (urutan pulau grafik, lalu bujur)
    w = h.groupby(["pulau", "provinsi", "kota"], as_index=False)[["lat", "lon"]].first()
    w["_u"] = w["pulau"].map({p: i for i, p in enumerate(pl.URUTAN_PULAU)})
    w = w.sort_values(["_u", "lon"]).drop(columns="_u")
    kota = [{"kota": r.kota, "provinsi": r.provinsi, "pulau": r.pulau, "lat": round(r.lat, 4), "lon": round(r.lon, 4)}
            for r in w.itertuples()]

    # Larik harian dikodekan basis-36 lebar tetap (bilangan bulat, tanpa kehilangan presisi): ispu_max & sub-indeks
    # sudah bulat; konsentrasi µg/m³ di data ber-1 desimal → dikirim ×10. Lebar per kolom dari nilai maksimum.
    def b36(nilai, lebar):
        return "".join(np.base_repr(int(v), 36).rjust(lebar, "0") for v in nilai)

    def lebar(maks):
        return max(1, int(np.ceil(np.log(maks + 1) / np.log(36))))

    w_ispu = lebar(max(h["ispu_max"].max(), *(h[c].max() for c in SUB)))
    kon10 = {c: (h[c] * 10).round().astype(int) for c in KON}
    assert all(((h[c] * 10 - kon10[c]).abs() < 1e-6).all() for c in KON), "konsentrasi tidak ber-1 desimal"
    w_kon = [lebar(kon10[c].max()) for c in KON]
    harian = {}
    for k, d in h.groupby("kota", sort=False):
        idx = ((d["tanggal"] - tgl0).dt.days).to_numpy()
        assert len(d) == n_hari and (idx == range(n_hari)).all(), f"data harian {k} tidak lengkap/urut"
        harian[k] = {
            "ispu": b36(d["ispu_max"], w_ispu),
            "kat": "".join(str(kode_kat[x]) for x in d["kategori"].astype(str)),
            "par": "".join(str(kode_par[x]) for x in d["parameter_kritis"]),
            "sub": [b36(d[c], w_ispu) for c in SUB],
            "kon": [b36(kon10[c].loc[d.index], w) for c, w in zip(KON, w_kon)],
        }

    ep = umum.muat_episode()
    episode = [{"kota": r.kota, "pulau": r.pulau, "mulai": _tgl(r.mulai), "selesai": _tgl(r.selesai),
                "durasi": int(r.durasi_hari), "puncak": float(r.puncak_ispu), "tgl_puncak": _tgl(r.tanggal_puncak),
                "rata": float(r.rata2_ispu), "polutan": r.polutan_kritis_dominan, "ekstrapolasi": bool(r.ada_nilai_ekstrapolasi)}
               for r in ep.itertuples()]

    prov = dict(zip(w["kota"], w["provinsi"]))
    skor = [{**{k: s[k] for k in ("peringkat", "kota", "pulau", "kelompok", "skor")}, "provinsi": prov.get(s["kota"])}
            for s in ins["skor_prioritas"]["kota"]]

    kal = umum.muat_kalender()
    kalender = [{"kota": r.kota, "bulan": int(r.bulan), "risiko": bool(r.risiko_nasional), "puncak": bool(r.puncak_lokal)}
                for r in kal.itertuples()]

    gab = umum.muat_validasi().sort_values("tanggal")
    validasi_harian = {"tanggal": [_tgl(t) for t in gab["tanggal"]],
                       "cams": gab["ispu_cams"].round(4).tolist(), "dlh": gab["ispu_dlh"].round(4).tolist()}

    jkt = umum.muat_jakarta()
    bagian = umum.muat_link_sumber()
    dataset = {
        "tgl_awal": _tgl(h["tanggal"].min()), "tgl_akhir": _tgl(h["tanggal"].max()), "n_hari": int(h["tanggal"].nunique()),
        "n_baris": int(len(h)), "n_kota": int(h["kota"].nunique()), "n_pulau": int(h["pulau"].nunique()),
        "n_stasiun_hari": int(len(jkt)), "n_spku": int(jkt["stasiun"].nunique()),
        "n_konsentrasi": len(KOLOM_KONSENTRASI), "n_subindeks": len(KOLOM_SUBINDEKS),
    }

    # Isi halaman "Tentang & Insight" lama, dipilih/dipotong dengan fungsi yang sama (components/konten.py)
    konsisten = ins["musim"]["pulau_konsisten"]
    insight_ringkas = []
    for no, i in enumerate(konten.pilih_insight(ins), 1):
        if "kemarau" in i["judul"].lower():  # insight musim: kalimat pertama + pulau yang konsisten (field musim)
            teks = konten.kalimat(i["teks"], 1) + (f" Kemarau lebih buruk secara konsisten di {', '.join(konsisten[:-1])} "
                                                  f"dan {konsisten[-1]}." if konsisten else "")
        else:
            teks = konten.kalimat(i["teks"], 2)
        insight_ringkas.append({"no": no, "id": i["id"], "judul": i["judul"], "status": i["status_keyakinan"], "teks": teks})
    rekomendasi_ringkas = [{"id": r["id"], "wilayah": r["wilayah"], "judul": r["judul"], "pelaksana": r["pelaksana"],
                            "kota": [k.split(" (")[0] for k in r["kota_sasaran"]], "kota_teks": konten.nama_kota(r["kota_sasaran"]),
                            "aksi": r["aksi"][0]} for r in konten.pilih_rekomendasi(ins)]
    tentang = {
        "permasalahan": PERMASALAHAN, "tujuan": TUJUAN, "insight": insight_ringkas, "rekomendasi": rekomendasi_ringkas,
        "dataset": {
            "Sumber": "CAMS via Open-Meteo, diolah menjadi ISPU (Permen LHK P.14/2020). Validasi: SPKU DLH DKI Jakarta.",
            "Periode": f"{umum.tanggal_id(h['tanggal'].min())} – {umum.tanggal_id(h['tanggal'].max())} "
                       f"({umum.angka(h['tanggal'].nunique(), 0)} hari)",
            "Jumlah data": f"{umum.angka(len(h), 0)} kota-hari ({h['kota'].nunique()} kota, {h['pulau'].nunique()} pulau); "
                           f"validasi {umum.angka(len(jkt), 0)} stasiun-hari ({jkt['stasiun'].nunique()} SPKU)",
            "Variabel": f"{len(KOLOM_KONSENTRASI)} konsentrasi polutan, {len(KOLOM_SUBINDEKS)} sub-indeks ISPU, ISPU harian, "
                        "parameter kritis, kategori",
        },
        "catatan_dataset": "Estimasi model, bukan hasil ukur stasiun – disajikan sebagai perbandingan relatif.",
    }

    data = {
        "meta": {
            "tgl_awal": _tgl(tgl0), "n_hari": n_hari, "tahun_akhir": int(h["tahun"].max()),
            "bulan_maks": int(h.loc[h["tahun"] == h["tahun"].max(), "bulan"].max()),
            "label_cams": umum.LABEL_CAMS, "periode_stabil": ins["meta"]["periode_stabil"],
            "batas": [float(b) for b in BATAS_KATEGORI[1:-1]], "batas_ts": BATAS_TIDAK_SEHAT, "batas_bhy": BATAS_BERBAHAYA,
            "kategori": list(LABEL_KATEGORI), "warna": pl.WARNA_KATEGORI, "teks_warna": pl.TEKS_DI_ATAS_KATEGORI,
            "warna_pulau": pl.WARNA_PULAU, "warna_polutan": pl.WARNA_POLUTAN, "pulau": [p for p in pl.URUTAN_PULAU if p in set(h["pulau"])],
            "polutan": polutan, "sub": [SUBINDEKS_KE_NAMA[c] for c in SUB],
            "bulan_kemarau": sorted(BULAN_KEMARAU), "nama_bulan": [pl.NAMA_BULAN_PENDEK[b] for b in range(1, 13)],
            "ambang_ep": ins["episode_ekstrem"]["ambang"], "status": ins["meta"]["status_keyakinan"],
            "lebar_ispu": w_ispu, "lebar_kon": w_kon, "min_hari_korelasi": 30,
        },
        "tentang": tentang,
        "kota": kota, "harian": harian, "episode": episode, "skor": skor, "kalender": kalender,
        "kalender_info": {k: v for k, v in ins["kalender_risiko"].items() if k != "kota"},
        "validasi": ins["validasi"], "validasi_harian": validasi_harian,
        "insight": ins["insight"], "insight_utama": [i["id"] for i in konten.pilih_insight(ins)],
        "rekomendasi": ins["rekomendasi"], "rekomendasi_utama": [r["id"] for r in konten.pilih_rekomendasi(ins)],
        "jawaban": ins["jawaban_pertanyaan"], "keterbatasan": ins["keterbatasan"], "musim": ins["musim"],
        "anomali": ins["anomali_2026"], "kpi": ins["kpi"], "episode_info": ins["episode_ekstrem"]["ringkasan"],
        "dataset": dataset,
        "sumber": {"utama": konten.link_utama(bagian), "api": konten.link_api_kota(bagian)},
    }
    # "</" di-escape supaya isi JSON tidak menutup tag <script> lebih awal
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
