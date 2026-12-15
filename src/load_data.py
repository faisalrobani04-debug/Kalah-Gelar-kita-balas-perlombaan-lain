"""Fungsi untuk memuat dataset mentah proyek ISPU antarpulau.

Path dihitung relatif terhadap lokasi file ini (root proyek = folder induk `src/`),
sehingga fungsi bisa dipanggil dari notebook, skrip, maupun dashboard Streamlit
tanpa bergantung pada working directory.
"""
from pathlib import Path

import pandas as pd

# Root proyek = satu tingkat di atas folder src/
ROOT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT_DIR / "data" / "raw"

FILE_UTAMA = RAW_DIR / "ispu_16kota_6pulau_2023-2026.csv"
FILE_JAKARTA = RAW_DIR / "ispu_jakarta_stasiun_DLH_2022-2025.csv"

# Kolom sub-indeks ISPU (6 parameter; HC tidak tersedia di CAMS)
KOLOM_SUBINDEKS = ["ispu_pm10", "ispu_pm25", "ispu_so2", "ispu_co", "ispu_o3", "ispu_no2"]

# Kolom konsentrasi polutan pada dataset utama (µg/m³)
KOLOM_KONSENTRASI = ["pm10_ugm3", "pm25_ugm3", "so2_ugm3", "co_ugm3", "o3_ugm3", "no2_ugm3"]


def load_utama(path: Path | str = FILE_UTAMA) -> pd.DataFrame:
    """Memuat dataset utama ISPU harian 16 kota (estimasi model CAMS).

    Kolom `tanggal` di-parse menjadi datetime. Tidak ada nilai yang diubah.
    """
    return pd.read_csv(path, parse_dates=["tanggal"])


def load_jakarta(path: Path | str = FILE_JAKARTA) -> pd.DataFrame:
    """Memuat dataset ISPU harian 5 SPKU DLH DKI Jakarta (data ukur resmi).

    Kolom `tanggal` di-parse menjadi datetime. Tidak ada nilai yang diubah.
    """
    return pd.read_csv(path, parse_dates=["tanggal"])
