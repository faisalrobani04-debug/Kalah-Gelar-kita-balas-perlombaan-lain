"""Fungsi analisis untuk Tahap 5 (insight) dan dashboard.

Semua fungsi bekerja pada data hasil `data/processed/` dan tidak mengubah nilai sumber.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.preprocessing import kategori_ispu

# scipy diimpor di dalam fungsi yang memerlukannya (bukan di sini) supaya dashboard, yang tidak
# memakai uji statistik, tidak menanggung waktu impor scipy (± 2,5 detik) saat cold start.


# ---------------------------------------------------------------------------
# Format angka Indonesia
# ---------------------------------------------------------------------------
def angka(x, desimal: int = 1) -> str:
    """Format angka gaya Indonesia: 1.234,5 (titik ribuan, koma desimal)."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "–"
    teks = f"{x:,.{desimal}f}"
    return teks.replace(",", "_").replace(".", ",").replace("_", ".")


def persen(x, desimal: int = 1, tanda: bool = False) -> str:
    """Format persen gaya Indonesia, mis. 38,9% atau +38,9%."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "–"
    return ("+" if tanda and x > 0 else "") + angka(x, desimal) + "%"


# ---------------------------------------------------------------------------
# Validasi CAMS vs stasiun
# ---------------------------------------------------------------------------
def gabung_validasi(harian: pd.DataFrame, stasiun: pd.DataFrame, kota: str = "Jakarta") -> pd.DataFrame:
    """Rata-rata ispu_max SPKU yang tersedia per tanggal, digabung dengan CAMS kota yang sama."""
    dlh = (stasiun.groupby("tanggal")
           .agg(ispu_dlh=("ispu_max", "mean"), n_stasiun=("ispu_max", "size"))
           .reset_index())
    cams = harian.loc[harian["kota"] == kota, ["tanggal", "ispu_max", "parameter_kritis"]] \
        .rename(columns={"ispu_max": "ispu_cams", "parameter_kritis": "parameter_kritis_cams"})
    return cams.merge(dlh, on="tanggal", how="inner")


def metrik_validasi(g: pd.DataFrame) -> dict:
    """Metrik kesesuaian CAMS vs stasiun (harian & bulanan)."""
    from scipy import stats

    bulanan = g.groupby(g["tanggal"].dt.to_period("M"))[["ispu_cams", "ispu_dlh"]].mean()
    ts_cams, ts_dlh = g["ispu_cams"] > 100, g["ispu_dlh"] > 100
    return {
        "jumlah_hari": int(len(g)),
        "jumlah_bulan": int(len(bulanan)),
        "tanggal_awal": g["tanggal"].min().strftime("%Y-%m-%d"),
        "tanggal_akhir": g["tanggal"].max().strftime("%Y-%m-%d"),
        "r_pearson_harian": float(stats.pearsonr(g["ispu_cams"], g["ispu_dlh"]).statistic),
        "rho_spearman_harian": float(stats.spearmanr(g["ispu_cams"], g["ispu_dlh"]).statistic),
        "r_pearson_bulanan": float(stats.pearsonr(bulanan["ispu_cams"], bulanan["ispu_dlh"]).statistic),
        "rata2_cams": float(g["ispu_cams"].mean()),
        "rata2_dlh": float(g["ispu_dlh"].mean()),
        "bias_pct": float(100 * (g["ispu_cams"].mean() - g["ispu_dlh"].mean()) / g["ispu_dlh"].mean()),
        "mae": float((g["ispu_cams"] - g["ispu_dlh"]).abs().mean()),
        "pct_hari_cams_lebih_tinggi": float(100 * (g["ispu_cams"] > g["ispu_dlh"]).mean()),
        "hari_tidak_sehat_cams": int(ts_cams.sum()),
        "hari_tidak_sehat_dlh": int(ts_dlh.sum()),
        "hari_tidak_sehat_keduanya": int((ts_cams & ts_dlh).sum()),
        "pct_kategori_sama": float(100 * (kategori_ispu(g["ispu_cams"]) == kategori_ispu(g["ispu_dlh"])).mean()),
    }


# ---------------------------------------------------------------------------
# Episode
# ---------------------------------------------------------------------------
def episode(harian: pd.DataFrame, ambang: float = 200, tahun_batas: int | None = None) -> pd.DataFrame:
    """Menggabungkan hari berurutan dengan ispu_max > ambang menjadi episode, per kota.

    tahun_batas: jika diisi (mis. 2026), kolom `periode` membedakan episode yang dimulai
    sebelum tahun itu ('2023–2025') dan sejak tahun itu ('2026').
    """
    baris = []
    for kota, d in harian.sort_values("tanggal").groupby("kota"):
        lewat = d["ispu_max"] > ambang
        putus = d["tanggal"].diff().dt.days.ne(1)  # tanggal tidak berurutan = blok baru
        blok = (lewat.ne(lewat.shift()) | putus).cumsum()
        for _, e in d[lewat].groupby(blok[lewat]):
            puncak = e.loc[e["ispu_max"].idxmax()]
            baris.append({
                "kota": kota, "pulau": e["pulau"].iloc[0],
                "mulai": e["tanggal"].min(), "selesai": e["tanggal"].max(), "durasi_hari": len(e),
                "puncak_ispu": e["ispu_max"].max(), "tanggal_puncak": puncak["tanggal"],
                "rata2_ispu": round(e["ispu_max"].mean(), 1),
                "polutan_kritis_dominan": e["parameter_kritis"].value_counts().idxmax(),
                "ada_nilai_ekstrapolasi": bool((e["ispu_max"] > 500).any()),
            })
    ep = pd.DataFrame(baris)
    if ep.empty:
        return ep
    ep = ep.sort_values(["mulai", "kota"]).reset_index(drop=True)
    if tahun_batas is not None:
        awal = int(harian["tahun"].min())
        ep.insert(0, "periode", np.where(ep["mulai"].dt.year >= tahun_batas,
                                         str(tahun_batas), f"{awal}–{tahun_batas - 1}"))
    return ep


# ---------------------------------------------------------------------------
# Skor prioritas wilayah
# ---------------------------------------------------------------------------
KOMPONEN_PRIORITAS = {
    "pct_hari_tidak_sehat": "% hari tidak sehat (ISPU > 100)",
    "rata2_ispu": "Rata-rata ISPU",
    "hari_ispu_di_atas_200": "Jumlah hari ISPU > 200",
    "ispu_p95": "ISPU persentil 95",
}
BOBOT_UTAMA = {"pct_hari_tidak_sehat": 0.35, "rata2_ispu": 0.25, "hari_ispu_di_atas_200": 0.25, "ispu_p95": 0.15}


def komponen_prioritas(harian: pd.DataFrame) -> pd.DataFrame:
    """Komponen skor prioritas per kota (dihitung dari data harian)."""
    g = harian.groupby("kota")
    return pd.DataFrame({
        "pulau": g["pulau"].first(),
        "jumlah_hari": g["ispu_max"].size(),
        "pct_hari_tidak_sehat": 100 * g["tidak_sehat"].mean().astype(float),
        "rata2_ispu": g["ispu_max"].mean(),
        "hari_ispu_di_atas_200": g["ispu_max"].apply(lambda s: int((s > 200).sum())),
        "ispu_p95": g["ispu_max"].quantile(0.95),
    })


def skor_prioritas(komponen: pd.DataFrame, bobot: dict | None = None,
                   batas_kelompok: tuple[int, int] = (5, 11)) -> pd.DataFrame:
    """Skor = Σ bobot × komponen ternormalisasi min–max (0–1) antar kota.

    Kelompok berdasarkan peringkat: 1..batas_kelompok[0] = Tinggi,
    s.d. batas_kelompok[1] = Sedang, sisanya Rendah.
    """
    bobot = bobot or BOBOT_UTAMA
    assert abs(sum(bobot.values()) - 1) < 1e-9, "Total bobot harus 1"
    k = komponen.copy()
    for kol in bobot:
        rentang = k[kol].max() - k[kol].min()
        k[f"norm_{kol}"] = (k[kol] - k[kol].min()) / rentang if rentang > 0 else 0.0
    k["skor"] = sum(b * k[f"norm_{kol}"] for kol, b in bobot.items())
    k = k.sort_values("skor", ascending=False)
    k["peringkat"] = np.arange(1, len(k) + 1)
    k["kelompok"] = np.select([k["peringkat"] <= batas_kelompok[0], k["peringkat"] <= batas_kelompok[1]],
                              ["Tinggi", "Sedang"], default="Rendah")
    return k.reset_index()


# ---------------------------------------------------------------------------
# Kalender risiko
# ---------------------------------------------------------------------------
def kalender_risiko(harian: pd.DataFrame, kuantil: float = 0.75, n_puncak_lokal: int = 3) -> tuple[pd.DataFrame, float]:
    """Rata-rata ISPU per kota × bulan kalender, ditandai dengan ambang RELATIF.

    - `risiko_nasional`: rata-rata bulan itu > kuartil atas (kuantil) dari semua sel kota × bulan.
    - `puncak_lokal`  : bulan termasuk n bulan tertinggi kota itu sendiri.
    Mengembalikan (tabel panjang, ambang_nasional).
    """
    kb = harian.groupby(["pulau", "kota", "bulan"], observed=True)["ispu_max"].mean().rename("rata2_ispu").reset_index()
    ambang = float(kb["rata2_ispu"].quantile(kuantil))
    kb["risiko_nasional"] = kb["rata2_ispu"] > ambang
    kb["peringkat_lokal"] = kb.groupby("kota")["rata2_ispu"].rank(ascending=False, method="first").astype(int)
    kb["puncak_lokal"] = kb["peringkat_lokal"] <= n_puncak_lokal
    kb["rasio_thd_median_kota"] = kb["rata2_ispu"] / kb.groupby("kota")["rata2_ispu"].transform("median")
    return kb, ambang


# ---------------------------------------------------------------------------
# Anomali bulan tertentu
# ---------------------------------------------------------------------------
def anomali_bulan(harian: pd.DataFrame, bulan: int, tahun: int, tahun_acuan: list[int]) -> pd.DataFrame:
    """Rata-rata ISPU kota pada (bulan, tahun) dibanding rata-rata bulan yang sama di tahun acuan."""
    d = harian[harian["bulan"] == bulan]
    piv = d.groupby(["pulau", "kota", "tahun"])["ispu_max"].mean().unstack()
    hasil = pd.DataFrame({
        "rata2_acuan": piv[tahun_acuan].mean(axis=1),
        "maks_acuan": piv[tahun_acuan].max(axis=1),
        f"rata2_{tahun}": piv[tahun],
    })
    hasil["rasio"] = hasil[f"rata2_{tahun}"] / hasil["rata2_acuan"]
    hasil["di_atas_maks_acuan"] = hasil[f"rata2_{tahun}"] > hasil["maks_acuan"]
    return hasil.reset_index()


# ---------------------------------------------------------------------------
# Konversi aman ke JSON
# ---------------------------------------------------------------------------
def ke_json(obj):
    """Mengubah tipe numpy/pandas menjadi tipe bawaan Python agar bisa disimpan sebagai JSON."""
    if isinstance(obj, dict):
        return {str(k): ke_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [ke_json(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        return None if np.isnan(obj) else round(float(obj), 4)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, (pd.Timestamp,)):
        return obj.strftime("%Y-%m-%d")
    if obj is pd.NA:
        return None
    return obj
