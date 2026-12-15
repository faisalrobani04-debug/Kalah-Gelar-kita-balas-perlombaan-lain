"""Fungsi bersama dashboard: muat data (cache), filter global, dan komponen tampilan.

Semua angka yang tampil di dashboard dibaca dari data/processed/ atau insights.json,
atau dihitung dari data tersebut. Tidak ada angka yang diketik manual.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import plots as pl  # noqa: E402
from src.analysis import angka, gabung_validasi, persen  # noqa: E402
from src.load_data import KOLOM_KONSENTRASI, KOLOM_SUBINDEKS  # noqa: E402
from src.preprocessing import (BATAS_TIDAK_SEHAT, LABEL_KATEGORI, NAMA_BULAN, PROCESSED_DIR,  # noqa: E402
                               agregat, load_processed, ringkasan_kota)

LABEL_CAMS = "estimasi CAMS (cenderung lebih tinggi)"
# Daftar halaman: (berkas, judul, ikon Material, url_path). Satu sumber untuk st.navigation (app.py) dan menu ikon
# di peta Beranda (components/floating_map.py), supaya keduanya tidak pernah berbeda.
HALAMAN = [
    ("halaman/beranda.py", "Beranda", "home", ""),
    ("halaman/kondisi_udara.py", "Kondisi Udara", "air", "kondisi-udara"),
    ("halaman/waktu_rawan.py", "Waktu Rawan", "schedule", "waktu-rawan"),
    ("halaman/polutan_kritis.py", "Polutan Kritis", "science", "polutan-kritis"),
    ("halaman/lokasi_validasi.py", "Lokasi & Validasi Data", "location_on", "lokasi-validasi"),
    ("halaman/tentang_insight.py", "Tentang & Insight", "lightbulb", "tentang-insight"),
]
KONFIG_PLOT = {"displaylogo": False, "displayModeBar": False, "scrollZoom": False}
__all__ = ["pl", "angka", "persen", "LABEL_CAMS", "LABEL_KATEGORI", "NAMA_BULAN", "KOLOM_KONSENTRASI",
           "KOLOM_SUBINDEKS"]


# ---------------------------------------------------------------------------
# Muat data (cache)
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner="Memuat data ISPU…")
def muat_harian() -> pd.DataFrame:
    return load_processed("ispu_harian_clean.csv")


@st.cache_data(show_spinner=False)
def muat_jakarta() -> pd.DataFrame:
    return load_processed("jakarta_stasiun_clean.csv")


@st.cache_data(show_spinner=False)
def muat_insights() -> dict:
    return json.loads((PROCESSED_DIR / "insights.json").read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def muat_kalender() -> pd.DataFrame:
    return load_processed("kalender_risiko.csv")


@st.cache_data(show_spinner=False)
def muat_episode() -> pd.DataFrame:
    ep = load_processed("episode_ekstrem.csv")
    for kol in ["mulai", "selesai", "tanggal_puncak"]:
        ep[kol] = pd.to_datetime(ep[kol])
    return ep


@st.cache_data(show_spinner=False)
def muat_validasi() -> pd.DataFrame:
    """Gabungan harian CAMS Jakarta vs rata-rata SPKU DLH (seluruh irisan tanggal)."""
    return gabung_validasi(muat_harian(), muat_jakarta(), "Jakarta")


@st.cache_data(show_spinner=False)
def muat_teks(rel_path: str) -> str:
    return (ROOT / rel_path).read_text(encoding="utf-8")


@st.cache_data(show_spinner=False)
def muat_link_sumber() -> list[dict]:
    """Mengurai data/raw/daftar_link_sumber_data.txt menjadi daftar bagian berisi link."""
    bagian, kini, kota = [], None, None
    for baris in muat_teks("data/raw/daftar_link_sumber_data.txt").splitlines():
        baris = baris.strip()
        if not baris:
            continue
        if m := re.match(r"^([A-Z])\. (.+)$", baris):
            kini = {"kode": m.group(1), "judul": m.group(2), "link": [], "teks": [], "kota": []}
            bagian.append(kini)
            kota = None
        elif kini is None:
            continue
        elif m := re.match(r"^\[(.+?)\] (.+?) - (.+?) \((.+)\)$", baris):
            kota = {"pulau": m.group(1), "provinsi": m.group(2), "kota": m.group(3), "koordinat": m.group(4), "link": []}
            kini["kota"].append(kota)
        elif m := re.search(r"(https?://\S+)", baris):
            label = baris[: m.start()].strip().rstrip(":").strip()
            if kota is not None and re.match(r"^\d+\.", label):
                kota["link"].append(m.group(1))
            else:
                kini["link"].append({"label": re.sub(r"^\d+\.\s*", "", label), "url": m.group(1)})
        else:
            kini["teks"].append(baris)
    return bagian


# ---------------------------------------------------------------------------
# Filter global
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def saring(pulau: tuple, kota: tuple, mulai, selesai, kategori: tuple) -> pd.DataFrame:
    h = muat_harian()
    m = (h["pulau"].isin(pulau) & h["kota"].isin(kota)
         & h["tanggal"].between(pd.Timestamp(mulai), pd.Timestamp(selesai))
         & h["kategori"].astype(str).isin(kategori))
    return h[m].reset_index(drop=True)


def filter_aktif() -> dict:
    return st.session_state["filter_aktif"]


def data_terfilter() -> pd.DataFrame:
    return saring(**filter_aktif())


@st.cache_data(show_spinner=False)
def _ringkasan_kota(pulau, kota, mulai, selesai, kategori) -> pd.DataFrame:
    return ringkasan_kota(saring(pulau, kota, mulai, selesai, kategori))


def ringkasan_terfilter() -> pd.DataFrame:
    return _ringkasan_kota(**filter_aktif())


@st.cache_data(show_spinner=False)
def _agregat(kunci: tuple, pulau, kota, mulai, selesai, kategori) -> pd.DataFrame:
    return agregat(saring(pulau, kota, mulai, selesai, kategori), list(kunci))


def agregat_terfilter(kunci: list[str]) -> pd.DataFrame:
    return _agregat(tuple(kunci), **filter_aktif())


def ringkas_kota_lengkap(data: pd.DataFrame, tahun_akhir: int) -> pd.DataFrame:
    """Satu baris per kota dari data harian (biasanya semua kota pada periode & kategori terpilih), dipakai kartu Pulau
    dan peta Beranda: rata-rata ISPU, % hari tidak sehat, polutan kritis dominan, porsi hari ISPU > 100 dari tahun
    terakhir, rata-rata konsentrasi PM2.5 (µg/m³) dan sub-indeks ISPU PM2.5. Hanya rata-rata, modus, dan proporsi."""
    kolom = ["kota", "rata", "pct_ts", "polutan", "porsi_akhir", "pm25", "ispu_pm25"]
    if data.empty:
        return pd.DataFrame(columns=kolom)
    g = data.groupby("kota")
    ts = data[data["ispu_max"] > BATAS_TIDAK_SEHAT]
    r = pd.DataFrame({
        "rata": g["ispu_max"].mean(),
        "pct_ts": 100 * g["tidak_sehat"].mean(),
        "polutan": g["parameter_kritis"].agg(lambda s: s.value_counts().index[0] if s.notna().any() else None),
        "porsi_akhir": (ts["tahun"] == tahun_akhir).groupby(ts["kota"]).mean(),
        "pm25": g["pm25_ugm3"].mean(),
        "ispu_pm25": g["ispu_pm25"].mean(),
    })
    return r.reset_index()[kolom]


# ---------------------------------------------------------------------------
# Pemetaan wilayah & aksi filter dari kartu
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def pemetaan_wilayah() -> pd.DataFrame:
    """Tabel pulau–provinsi–kota (urut barat → timur) untuk filter bertingkat."""
    w = muat_harian()[["pulau", "provinsi", "kota"]].drop_duplicates()
    w["_u"] = w["pulau"].map({p: i for i, p in enumerate(pl.URUTAN_PULAU)})
    return w.sort_values(["_u", "provinsi", "kota"]).drop(columns="_u").reset_index(drop=True)


# ---------------------------------------------------------------------------
# Komponen tampilan
# ---------------------------------------------------------------------------
def tanggal_id(ts) -> str:
    ts = pd.Timestamp(ts)
    return f"{ts.day} {NAMA_BULAN[ts.month]} {ts.year}"


KONFIG_PETA = {"displaylogo": False, "displayModeBar": False, "scrollZoom": True}

# Tinggi grafik seragam per jenis baris (px). Judul grafik ada di header kartu, bukan di dalam figure.
TINGGI_UTAMA = 360      # grafik di baris kartu berdampingan & grafik lebar biasa
TINGGI_DAFTAR = 480     # grafik yang memuat 16 kota per baris/batang (heatmap, kalender, peringkat kota)


def tinggi_daftar(n_baris: int) -> int:
    """Tinggi grafik per-kota (heatmap/kalender/batang per kota): ±24 px per baris, 200–480 px."""
    return int(min(TINGGI_DAFTAR, max(200, 100 + 24 * n_baris)))


_TANPA_SUMBU = {"pie", "scatterpolar", "barpolar", "scattermap", "densitymap", "choroplethmap"}


def plot(fig, key: str | None = None, on_select=None, peta: bool = False, tinggi: int | None = None,
         keterangan: bool = True):
    """Menampilkan grafik Plotly (tema dashboard). on_select="rerun" → klik/seleksi memicu rerun (lihat Waktu Rawan).

    tinggi → tinggi figure seragam + margin tipis (8 px); automargin sumbu & legenda tetap memberi ruang label.
    Grafik tanpa sumbu kartesius (donut, radar, peta) hanya diatur tingginya.
    keterangan=False → caption subjudul/sumber (dari fig.layout.meta) di bawah grafik tidak ditampilkan."""
    if tinggi:
        fig.update_layout(height=tinggi)
        if not any(t.type in _TANPA_SUMBU for t in fig.data):
            fig.update_layout(margin=dict(l=8, r=8, t=8, b=8))
    # Judul sumbu-x panjang tidak dibungkus otomatis oleh Plotly dan terpotong di kartu setengah lebar
    # (mis. "Rasio rata-rata ISPU kemarau ÷ hujan") → pecah menjadi 2 baris pada spasi terdekat ke tengah.
    judul_x = fig.layout.xaxis.title.text if fig.layout.xaxis and fig.layout.xaxis.title else None
    if judul_x and len(judul_x) > 30 and "<br>" not in judul_x:
        spasi = [i for i, c in enumerate(judul_x) if c == " "]
        if spasi:
            i = min(spasi, key=lambda s: abs(s - len(judul_x) / 2))
            fig.update_xaxes(title_text=judul_x[:i] + "<br>" + judul_x[i + 1:])
    fig = pl.terapkan_fokus(fig, fokus_lengkap())  # mode fokus: elemen terpilih penuh, sisanya memudar
    kw = dict(width="stretch", theme=None, config=KONFIG_PETA if peta else KONFIG_PLOT)
    if key:
        kw["key"] = key
    if on_select:
        kw.update(on_select=on_select, selection_mode="points")
    hasil = st.plotly_chart(fig, **kw)
    meta = fig.layout.meta if isinstance(fig.layout.meta, dict) else {}
    teks = " · ".join(t for t in (meta.get("subjudul"), meta.get("sumber")) if t)
    if keterangan and teks:
        st.caption(teks.replace("<br>", " "))
    return hasil


# ---------------------------------------------------------------------------
# Mode fokus (klik): satu entitas (kota/pulau/bulan[/tahun]/polutan) disorot di SEMUA grafik & daftar halaman.
# Tidak mengubah filter sidebar. Klik diteruskan dari browser (app/styles/interaksi.js) lewat input tersembunyi
# "jembatan_fokus" → terima_klik(). Klik elemen yang sama lagi / area kosong / chip ✕ → fokus dilepas.
# ---------------------------------------------------------------------------
def fokus() -> dict | None:
    return st.session_state.get("fokus")


def fokus_lengkap() -> dict | None:
    """Fokus + pulau turunan dari kota (supaya grafik per pulau ikut menyorot pulau kota yang difokuskan)."""
    f = fokus()
    if not f:
        return None
    f = dict(f)
    if "kota" in f and "pulau" not in f:
        w = pemetaan_wilayah()
        p = w.loc[w["kota"] == f["kota"], "pulau"]
        if len(p):
            f["pulau"] = p.iloc[0]
    return f


def kelas_fokus(entitas: dict) -> str:
    """Kelas CSS untuk elemen HTML (tile, item daftar): ' is-focused' / ' is-dimmed' / ''."""
    c = pl.cocok_fokus(entitas, fokus_lengkap())
    return " is-focused" if c else (" is-dimmed" if c is False else "")


def label_fokus(f: dict) -> str:
    bagian = []
    if f.get("kota"):
        bagian.append(f["kota"])
    elif f.get("pulau"):
        bagian.append(f["pulau"])
    if f.get("polutan"):
        bagian.append(f["polutan"])
    if f.get("bulan"):
        bagian.append(pl.NAMA_BULAN_PENDEK[int(f["bulan"])] + (f" {f['tahun']}" if f.get("tahun") else ""))
    return " · ".join(bagian) or "–"


def atur_fokus(baru: dict | None) -> None:
    st.session_state["fokus"] = baru or None


def terima_klik() -> None:
    """Callback input 'jembatan_fokus' (JSON dari interaksi.js): set/lepas fokus, siapkan dialog detail."""
    try:
        data = json.loads(st.session_state.get("jembatan_fokus") or "{}")
    except json.JSONDecodeError:
        return
    if data.get("reset"):
        atur_fokus(None)
        return
    baru = {k: v for k, v in (data.get("fokus") or {}).items() if v is not None}
    if not baru:
        return
    if baru == fokus():          # klik elemen yang sama lagi → lepas fokus
        atur_fokus(None)
        return
    atur_fokus(baru)
    if data.get("dialog"):
        st.session_state["_dialog"] = {"tipe": data["dialog"], "fokus": baru}


def cek_kosong(df: pd.DataFrame, pesan: str | None = None) -> bool:
    """Tampilkan pesan (bukan error) jika data kosong. Mengembalikan True jika kosong."""
    if df is None or len(df) == 0:
        st.info(pesan or "Tidak ada data yang cocok dengan filter saat ini. Ubah pilihan pulau, kota, "
                         "rentang tanggal, atau kategori ISPU di sidebar.", icon=":material/filter_alt_off:")
        return True
    return False


def ringkas_filter() -> str:
    f, h = filter_aktif(), muat_harian()
    bagian = []
    # Satu pilihan → namanya (mis. "Jawa · Jakarta"); beberapa → jumlahnya; semua → "semua ..."
    for kunci, nama in (("pulau", "pulau"), ("kota", "kota")):
        n = len(f[kunci])
        bagian.append(f"semua {nama}" if n == h[kunci].nunique() else (f[kunci][0] if n == 1 else f"{n} {nama}"))
    bagian.append(f"{tanggal_id(f['mulai'])} – {tanggal_id(f['selesai'])}")
    bagian.append("semua kategori" if len(f["kategori"]) == len(LABEL_KATEGORI) else ", ".join(f["kategori"]))
    return " · ".join(bagian)


