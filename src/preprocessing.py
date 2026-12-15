"""Fungsi preprocessing untuk proyek ISPU antarpulau.

Prinsip:
- Tidak ada data yang dikarang atau diimputasi. Nilai asli dari sumber tetap disimpan
  di kolom `*_sumber` bila ada nilai yang dihitung ulang.
- Setiap fungsi `bersihkan_*` mengembalikan (DataFrame bersih, DataFrame log),
  sehingga semua perubahan bisa dilacak beserta jumlah baris yang terdampak.
- Kategori ISPU mengikuti Permen LHK No. P.14/MENLHK/SETJEN/KUM.1/7/2020.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.load_data import KOLOM_KONSENTRASI, KOLOM_SUBINDEKS, ROOT_DIR

PROCESSED_DIR = ROOT_DIR / "data" / "processed"

# ---------------------------------------------------------------------------
# Konstanta
# ---------------------------------------------------------------------------
# Batas atas inklusif tiap kategori (ISPU berupa bilangan bulat): 0–50, 51–100, 101–200, 201–300, >300
BATAS_KATEGORI = [-np.inf, 50, 100, 200, 300, np.inf]
LABEL_KATEGORI = ["Baik", "Sedang", "Tidak Sehat", "Sangat Tidak Sehat", "Berbahaya"]
TIPE_KATEGORI = pd.CategoricalDtype(LABEL_KATEGORI, ordered=True)

# Warna kategori ISPU disimpan di src/plots.py (WARNA_KATEGORI)

BATAS_TIDAK_SEHAT = 100  # ispu_max > 100 → hari tidak sehat
BATAS_BERBAHAYA = 300    # ispu_max > 300 → hari berbahaya
BATAS_TABEL_PERMEN = 500  # di atas ini nilai ISPU hasil ekstrapolasi linear

NAMA_BULAN = {
    1: "Januari", 2: "Februari", 3: "Maret", 4: "April", 5: "Mei", 6: "Juni",
    7: "Juli", 8: "Agustus", 9: "September", 10: "Oktober", 11: "November", 12: "Desember",
}
BULAN_KEMARAU = {5, 6, 7, 8, 9, 10}  # Mei–Okt; sisanya (Nov–Apr) musim hujan

# Nama polutan ↔ kolom sub-indeks
SUBINDEKS_KE_NAMA = {
    "ispu_pm10": "PM10", "ispu_pm25": "PM2.5", "ispu_so2": "SO2",
    "ispu_co": "CO", "ispu_o3": "O3", "ispu_no2": "NO2",
}
NAMA_KE_SUBINDEKS = {v: k for k, v in SUBINDEKS_KE_NAMA.items()}
SINONIM_POLUTAN = {"PM25": "PM2.5"}  # penulisan di data DLH Jakarta


# ---------------------------------------------------------------------------
# Fungsi dasar
# ---------------------------------------------------------------------------
def kategori_ispu(nilai):
    """Kategori ISPU menurut Permen LHK P.14/2020.

    0–50 Baik, 51–100 Sedang, 101–200 Tidak Sehat, 201–300 Sangat Tidak Sehat, >300 Berbahaya.
    Menerima skalar (mengembalikan str atau NaN) maupun Series/array
    (mengembalikan Series categorical berurutan). Nilai kosong tetap kosong.
    """
    if np.isscalar(nilai) or nilai is None:
        if nilai is None or pd.isna(nilai):
            return np.nan
        for batas, label in zip(BATAS_KATEGORI[1:], LABEL_KATEGORI):
            if nilai <= batas:
                return label
    s = nilai if isinstance(nilai, pd.Series) else pd.Series(nilai)
    return pd.cut(s, bins=BATAS_KATEGORI, labels=LABEL_KATEGORI, right=True).astype(TIPE_KATEGORI)


def tambah_fitur_waktu(df: pd.DataFrame) -> pd.DataFrame:
    """Menambah kolom tahun, bulan, nama_bulan (Bahasa Indonesia), dan musim."""
    out = df.copy()
    out["tanggal"] = pd.to_datetime(out["tanggal"])
    out["tahun"] = out["tanggal"].dt.year.astype("int16")
    out["bulan"] = out["tanggal"].dt.month.astype("int8")
    out["nama_bulan"] = out["bulan"].map(NAMA_BULAN)
    out["musim"] = np.where(out["bulan"].isin(BULAN_KEMARAU), "Kemarau", "Hujan")
    return out


def tambah_flag(df: pd.DataFrame) -> pd.DataFrame:
    """Menambah flag tidak_sehat (ispu_max > 100) dan berbahaya (ispu_max > 300).

    Baris dengan ispu_max kosong diberi nilai <NA> (bukan False), supaya tidak ikut
    terhitung sebagai hari 'sehat'.
    """
    out = df.copy()
    ada = out["ispu_max"].notna()
    out["tidak_sehat"] = (out["ispu_max"] > BATAS_TIDAK_SEHAT).astype("boolean").where(ada, pd.NA)
    out["berbahaya"] = (out["ispu_max"] > BATAS_BERBAHAYA).astype("boolean").where(ada, pd.NA)
    return out


def rapikan_teks(s: pd.Series) -> pd.Series:
    """Menghapus spasi di awal/akhir dan spasi ganda; string kosong menjadi NaN."""
    hasil = s.astype(object).str.strip().str.replace(r"\s+", " ", regex=True)
    return hasil.replace("", np.nan)


def _jumlah_berubah(sebelum: pd.Series, sesudah: pd.Series) -> int:
    """Jumlah sel yang nilainya berubah (NaN dianggap sama dengan NaN)."""
    sama = (sebelum == sesudah) | (sebelum.isna() & sesudah.isna())
    return int((~sama).sum())


class _Log:
    """Pencatat langkah preprocessing."""

    def __init__(self, dataset: str):
        self.dataset = dataset
        self.baris = []

    def catat(self, langkah, alasan, terdampak, n_sebelum, n_sesudah, keputusan=""):
        self.baris.append({
            "dataset": self.dataset,
            "langkah": langkah,
            "alasan": alasan,
            "keputusan": keputusan,
            "baris_terdampak": int(terdampak),
            "baris_sebelum": int(n_sebelum),
            "baris_sesudah": int(n_sesudah),
        })

    def ke_df(self) -> pd.DataFrame:
        return pd.DataFrame(self.baris)


def _rapikan_kolom_teks(df, kolom, log):
    n = len(df)
    for kol in kolom:
        baru = rapikan_teks(df[kol])
        log.catat(f"rapikan teks kolom '{kol}'", "standarisasi nama (spasi berlebih, string kosong)",
                  _jumlah_berubah(df[kol], baru), n, n, "strip + hapus spasi ganda; string kosong → NaN")
        df[kol] = baru
    return df


def _hapus_duplikat(df, kunci, log):
    n = len(df)
    dup = df.duplicated(kunci, keep="first")
    df = df[~dup].copy()
    log.catat(f"hapus duplikat {'+'.join(kunci)}", "satu entitas hanya boleh punya satu nilai per hari",
              dup.sum(), n, len(df), "simpan kemunculan pertama")
    return df


def _hitung_ulang_kategori(df, log):
    """Kategori dihitung ulang dari ispu_max; kategori asli disimpan di `kategori_sumber`."""
    n = len(df)
    df = df.rename(columns={"kategori": "kategori_sumber"})
    df["kategori"] = kategori_ispu(df["ispu_max"])
    asli = df["kategori_sumber"].str.title()  # 'TIDAK SEHAT' → 'Tidak Sehat'
    beda = df["kategori"].notna() & asli.notna() & (df["kategori"].astype(object) != asli)
    df["kategori_dikoreksi"] = beda
    log.catat("hitung ulang kategori dari ispu_max", "memastikan kategori sesuai batas Permen LHK P.14/2020",
              beda.sum(), n, n,
              "kolom `kategori` = hasil hitung Permen; nilai asli disimpan di `kategori_sumber`; "
              "baris yang berbeda ditandai `kategori_dikoreksi`")
    return df


def _flag_ekstrapolasi(df, log):
    n = len(df)
    df["ispu_ekstrapolasi"] = df["ispu_max"] > BATAS_TABEL_PERMEN
    log.catat("tandai ispu_max > 500", "tabel Permen hanya sampai 500; nilai di atasnya hasil ekstrapolasi linear",
              df["ispu_ekstrapolasi"].sum(), n, n, "nilai dipertahankan (bukan error), diberi flag `ispu_ekstrapolasi`")
    return df


# ---------------------------------------------------------------------------
# Pembersihan dataset
# ---------------------------------------------------------------------------
def bersihkan_utama(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Membersihkan dataset utama (CAMS). Mengembalikan (df_bersih, log)."""
    log = _Log("utama_cams")
    df = df.copy()
    n_awal = len(df)

    # 1. Tanggal → datetime
    df["tanggal"] = pd.to_datetime(df["tanggal"])
    log.catat("ubah tanggal ke datetime", "dibutuhkan untuk fitur waktu dan agregasi", 0, n_awal, len(df))

    # 2. Standarisasi teks
    df = _rapikan_kolom_teks(df, ["pulau", "provinsi", "kota", "parameter_kritis", "kategori"], log)

    # 3. Duplikat
    df = _hapus_duplikat(df, ["kota", "tanggal"], log)

    # 4. Kategori
    df = _hitung_ulang_kategori(df, log)

    # 5. Verifikasi parameter kritis (tidak diubah, hanya dicek)
    n = len(df)
    kol_param = df["parameter_kritis"].map(NAMA_KE_SUBINDEKS)
    nilai_param = _ambil_per_baris(df, kol_param)
    tidak_cocok = (nilai_param != df[KOLOM_SUBINDEKS].max(axis=1)).sum()
    log.catat("verifikasi parameter_kritis = sub-indeks tertinggi", "konsistensi internal dataset",
              tidak_cocok, n, n, "tidak ada perubahan (hanya verifikasi)")

    # 6. Flag nilai ekstrapolasi
    df = _flag_ekstrapolasi(df, log)

    # 7. Fitur waktu & flag
    df = tambah_flag(tambah_fitur_waktu(df))
    log.catat("tambah fitur waktu & flag", "kolom tahun, bulan, nama_bulan, musim, tidak_sehat, berbahaya",
              0, len(df), len(df), "Kemarau = Mei–Okt, Hujan = Nov–Apr")

    urutan = (["tanggal", "tahun", "bulan", "nama_bulan", "musim", "pulau", "provinsi", "kota", "lat", "lon"]
              + KOLOM_KONSENTRASI + KOLOM_SUBINDEKS
              + ["ispu_max", "parameter_kritis", "kategori", "kategori_sumber", "kategori_dikoreksi",
                 "tidak_sehat", "berbahaya", "ispu_ekstrapolasi"])
    df = df[urutan].sort_values(["pulau", "kota", "tanggal"], key=_kunci_urut).reset_index(drop=True)
    return df, log.ke_df()


def bersihkan_jakarta(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Membersihkan dataset SPKU DLH Jakarta. Mengembalikan (df_bersih, log)."""
    log = _Log("jakarta_dlh")
    df = df.copy()
    n_awal = len(df)

    # 1. Tanggal → datetime
    df["tanggal"] = pd.to_datetime(df["tanggal"])
    log.catat("ubah tanggal ke datetime", "dibutuhkan untuk fitur waktu dan agregasi", 0, n_awal, len(df))

    # 2. Standarisasi teks (spasi tunggal ' ' di parameter kritis otomatis menjadi NaN)
    df = _rapikan_kolom_teks(df, ["provinsi", "stasiun", "parameter_pencemar_kritis", "kategori"], log)
    df["kode_stasiun"] = df["stasiun"].str.split(" ").str[0]  # 'DKI1 Bundaran HI' → 'DKI1'

    # 3. Duplikat
    df = _hapus_duplikat(df, ["stasiun", "tanggal"], log)

    # 4. ispu_max = 0 pada baris tanpa satu pun sub-indeks adalah penanda data kosong
    n = len(df)
    tanpa_sub = df[KOLOM_SUBINDEKS].isna().all(axis=1)
    nol_palsu = tanpa_sub & (df["ispu_max"] == 0)
    df.loc[nol_palsu, "ispu_max"] = np.nan
    log.catat("ispu_max = 0 tanpa sub-indeks → NaN",
              "Tahap 2: semua baris ini tidak punya sub-indeks dan kategori; angka 0 bukan hasil ukur",
              nol_palsu.sum(), n, n, "ubah ke NaN agar rata-rata tidak bias ke bawah")

    # 5. Buang baris tanpa ispu_max (tidak ada informasi kualitas udara sama sekali)
    n = len(df)
    kosong = df["ispu_max"].isna()
    df = df[~kosong].copy()
    log.catat("buang baris tanpa ispu_max", "baris tidak memuat satu pun nilai ISPU", kosong.sum(), n, len(df),
              "dibuang; tidak diimputasi")

    # 6. Sub-indeks kosong dibiarkan
    n = len(df)
    log.catat("sub-indeks kosong dibiarkan NaN", "imputasi akan mengarang nilai pengukuran",
              df[KOLOM_SUBINDEKS].isna().any(axis=1).sum(), n, n, "tidak diimputasi")

    # 7. Konsistensi ispu_max dengan sub-indeks tertinggi (nilai resmi DLH tidak diubah)
    maks_sub = df[KOLOM_SUBINDEKS].max(axis=1)
    df["ispu_max_konsisten"] = df["ispu_max"] == maks_sub
    log.catat("tandai ispu_max ≠ sub-indeks tertinggi",
              "Tahap 2: DKI5 Jan 2023, sub-indeks PM2.5 kosong; ispu_max resmi tidak bisa diverifikasi",
              (~df["ispu_max_konsisten"]).sum(), n, n,
              "ispu_max resmi dipertahankan, diberi flag `ispu_max_konsisten` = False")

    # 8. Kategori
    df = _hitung_ulang_kategori(df, log)

    # 9. Parameter kritis
    df = _tentukan_parameter_kritis_jakarta(df, maks_sub, log)

    # 10. Fitur waktu & flag
    df = tambah_flag(tambah_fitur_waktu(df))
    log.catat("tambah fitur waktu & flag", "kolom tahun, bulan, nama_bulan, musim, tidak_sehat, berbahaya",
              0, len(df), len(df), "Kemarau = Mei–Okt, Hujan = Nov–Apr")

    urutan = (["tanggal", "tahun", "bulan", "nama_bulan", "musim", "provinsi", "kode_stasiun", "stasiun"]
              + KOLOM_SUBINDEKS
              + ["ispu_max", "ispu_max_konsisten", "parameter_kritis", "parameter_kritis_sumber",
                 "asal_parameter_kritis", "kategori", "kategori_sumber", "kategori_dikoreksi",
                 "tidak_sehat", "berbahaya"])
    df = df[urutan].sort_values(["kode_stasiun", "tanggal"]).reset_index(drop=True)
    return df, log.ke_df()


def _ambil_per_baris(df: pd.DataFrame, kolom_per_baris: pd.Series) -> pd.Series:
    """Mengambil nilai df[kolom_per_baris[i]] untuk setiap baris i (NaN jika kolom tidak ada)."""
    hasil = pd.Series(np.nan, index=df.index)
    for kol in KOLOM_SUBINDEKS:
        pilih = (kolom_per_baris == kol).fillna(False).astype(bool)
        hasil[pilih] = df.loc[pilih, kol]
    return hasil


def _tentukan_parameter_kritis_jakarta(df, maks_sub, log):
    """Aturan parameter kritis Jakarta (nilai asli disimpan di `parameter_kritis_sumber`):

    1. Nama dari DLH dipertahankan jika valid dan sub-indeksnya = sub-indeks tertinggi.
    2. Selain itu, jika ispu_max konsisten, parameter kritis diturunkan dari sub-indeks tertinggi
       (bila seri, diambil urutan pertama: PM10, PM2.5, SO2, CO, O3, NO2).
    3. Jika ispu_max tidak konsisten dengan sub-indeks, parameter kritis tidak dapat ditentukan → NaN.
    Kode angka (1, 2, 3, 5) TIDAK dipetakan langsung karena tidak ada dokumentasi resmi artinya.
    """
    n = len(df)
    df = df.rename(columns={"parameter_pencemar_kritis": "parameter_kritis_sumber"})
    nama = df["parameter_kritis_sumber"].str.upper().replace(SINONIM_POLUTAN)
    valid = nama.isin(NAMA_KE_SUBINDEKS.keys())
    nilai_nama = _ambil_per_baris(df, nama.map(NAMA_KE_SUBINDEKS))

    sub = df[KOLOM_SUBINDEKS]
    argmax = sub.fillna(-np.inf).idxmax(axis=1).map(SUBINDEKS_KE_NAMA).where(maks_sub.notna())

    pertahankan = valid & df["ispu_max_konsisten"] & (nilai_nama == maks_sub)
    turunkan = ~pertahankan & df["ispu_max_konsisten"]
    tak_tentu = ~df["ispu_max_konsisten"]

    df["parameter_kritis"] = np.where(pertahankan, nama, np.where(turunkan, argmax, np.nan))
    df["parameter_kritis"] = df["parameter_kritis"].replace("nan", np.nan)
    df["asal_parameter_kritis"] = np.select(
        [pertahankan, turunkan], ["sumber DLH", "diturunkan dari sub-indeks"], default="tidak dapat ditentukan")

    rincian_turun = {
        "kosong di sumber": int((turunkan & df["parameter_kritis_sumber"].isna()).sum()),
        "kode angka/tidak valid": int((turunkan & df["parameter_kritis_sumber"].notna() & ~valid).sum()),
        "nama valid tapi bukan sub-indeks tertinggi": int((turunkan & valid).sum()),
    }
    log.catat("parameter kritis: pertahankan nilai DLH yang valid", "nama polutan valid dan cocok dengan sub-indeks tertinggi",
              pertahankan.sum(), n, n, "PM25 diseragamkan menjadi PM2.5")
    log.catat("parameter kritis: turunkan dari sub-indeks tertinggi",
              "nilai sumber kosong, berupa kode angka tanpa dokumentasi, atau tidak cocok dengan sub-indeks",
              turunkan.sum(), n, n, "rincian: " + "; ".join(f"{k} = {v}" for k, v in rincian_turun.items()))
    log.catat("parameter kritis: tidak dapat ditentukan", "ispu_max tidak konsisten dengan sub-indeks yang tersedia",
              tak_tentu.sum(), n, n, "dibiarkan NaN")
    return df


def _kunci_urut(kol: pd.Series) -> pd.Series:
    """Urutan pulau mengikuti urutan barat → timur."""
    if kol.name == "pulau":
        urutan = ["Sumatera", "Jawa", "Kalimantan", "Sulawesi", "Bali & Nusa Tenggara", "Papua"]
        return kol.map({p: i for i, p in enumerate(urutan)}).fillna(len(urutan))
    return kol


# ---------------------------------------------------------------------------
# Agregasi
# ---------------------------------------------------------------------------
def _metrik(g: pd.DataFrame) -> pd.Series:
    """Metrik ringkas ISPU untuk satu kelompok baris."""
    n = g["ispu_max"].notna().sum()
    hari_ts = int(g["tidak_sehat"].sum())
    return pd.Series({
        "jumlah_hari": int(n),
        "rata2_ispu": g["ispu_max"].mean(),
        "median_ispu": g["ispu_max"].median(),
        "maks_ispu": g["ispu_max"].max(),
        "hari_tidak_sehat": hari_ts,
        "pct_hari_tidak_sehat": 100 * hari_ts / n if n else np.nan,
        "hari_berbahaya": int(g["berbahaya"].sum()),
        "rata2_pm25_ugm3": g["pm25_ugm3"].mean() if "pm25_ugm3" in g else np.nan,
    })


def agregat(df: pd.DataFrame, kunci: list[str]) -> pd.DataFrame:
    """Agregasi metrik ISPU berdasarkan kolom kunci (mis. ['kota','tahun','bulan'])."""
    hasil = df.groupby(kunci, sort=False, observed=True).apply(_metrik, include_groups=False).reset_index()
    for kol in ["jumlah_hari", "hari_tidak_sehat", "hari_berbahaya"]:
        hasil[kol] = hasil[kol].astype(int)
    kol_bulat = ["rata2_ispu", "median_ispu", "maks_ispu", "pct_hari_tidak_sehat", "rata2_pm25_ugm3"]
    hasil[kol_bulat] = hasil[kol_bulat].round(2)
    if {"tahun", "bulan"} <= set(kunci):
        hasil.insert(hasil.columns.get_loc("bulan") + 1, "nama_bulan", hasil["bulan"].map(NAMA_BULAN))
        hasil.insert(hasil.columns.get_loc("nama_bulan") + 1, "musim",
                     np.where(hasil["bulan"].isin(BULAN_KEMARAU), "Kemarau", "Hujan"))
        hasil.insert(0, "periode", pd.to_datetime(dict(year=hasil["tahun"], month=hasil["bulan"], day=1)))
    return hasil


def ringkasan_kota(df: pd.DataFrame) -> pd.DataFrame:
    """Satu baris per kota: metrik ISPU utama + polutan kritis dominan."""
    dasar = agregat(df, ["pulau", "provinsi", "kota"])
    info = df.groupby("kota", sort=False).agg(lat=("lat", "first"), lon=("lon", "first"),
                                              tanggal_awal=("tanggal", "min"), tanggal_akhir=("tanggal", "max"))
    tgl_maks = df.loc[df.groupby("kota", sort=False)["ispu_max"].idxmax(), ["kota", "tanggal"]] \
        .set_index("kota")["tanggal"].rename("tanggal_maks_ispu")

    def dominan(s):
        vc = s.value_counts()
        return pd.Series({"polutan_kritis_dominan": vc.index[0] if len(vc) else np.nan,
                          "pct_polutan_dominan": round(100 * vc.iloc[0] / vc.sum(), 2) if len(vc) else np.nan})

    def dominan_per_kota(d: pd.DataFrame) -> pd.DataFrame:
        # Jika subset kosong (mis. tidak ada hari tidak sehat pada filter tertentu), groupby().apply() tidak
        # menghasilkan MultiIndex sehingga unstack() gagal → kembalikan tabel kosong berkolom sama.
        if d.empty:
            return pd.DataFrame(columns=["polutan_kritis_dominan", "pct_polutan_dominan"],
                                index=pd.Index([], name="kota"))
        return d.groupby("kota", sort=False)["parameter_kritis"].apply(dominan).unstack()

    dom_semua = dominan_per_kota(df)
    dom_ts = (dominan_per_kota(df[df["tidak_sehat"].fillna(False).astype(bool)])
              .rename(columns={"polutan_kritis_dominan": "polutan_dominan_saat_tidak_sehat",
                               "pct_polutan_dominan": "pct_polutan_dominan_saat_tidak_sehat"}))
    hasil = (dasar.set_index("kota")
             .join(info).join(tgl_maks).join(dom_semua).join(dom_ts)
             .reset_index())
    awal = ["pulau", "provinsi", "kota", "lat", "lon", "tanggal_awal", "tanggal_akhir"]
    return hasil[awal + [c for c in hasil.columns if c not in awal]]


# ---------------------------------------------------------------------------
# Simpan & muat data hasil olahan
# ---------------------------------------------------------------------------
KOLOM_TANGGAL = ["tanggal", "periode", "tanggal_awal", "tanggal_akhir", "tanggal_maks_ispu"]
KOLOM_BOOLEAN = ["tidak_sehat", "berbahaya", "kategori_dikoreksi", "ispu_ekstrapolasi", "ispu_max_konsisten"]


def simpan_processed(df: pd.DataFrame, nama_file: str) -> None:
    """Menyimpan DataFrame ke data/processed/<nama_file> (CSV, UTF-8)."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(PROCESSED_DIR / nama_file, index=False, encoding="utf-8", date_format="%Y-%m-%d")


def load_processed(nama_file: str) -> pd.DataFrame:
    """Memuat CSV dari data/processed/ dan mengembalikan tipe data yang benar
    (tanggal → datetime, kategori → categorical berurutan, flag → boolean)."""
    df = pd.read_csv(PROCESSED_DIR / nama_file)
    for kol in KOLOM_TANGGAL:
        if kol in df:
            try:
                df[kol] = pd.to_datetime(df[kol], format="ISO8601")
            except (ValueError, TypeError):
                pass  # kolom bernama sama tetapi berisi label teks (mis. periode '2023–2025')
    if "kategori" in df:
        df["kategori"] = df["kategori"].astype(TIPE_KATEGORI)
    for kol in KOLOM_BOOLEAN:
        if kol in df:
            df[kol] = df[kol].astype("boolean")
    return df
