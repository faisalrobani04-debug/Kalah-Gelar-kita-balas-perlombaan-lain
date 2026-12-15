"""Filter sidebar: Periode · Pulau → Provinsi → Kota (dropdown tunggal bertingkat) · Kategori ISPU (pills).

Pilihan widget disimpan di st.session_state:
  f_tanggal  (mulai, selesai)
  f_pulau    "Semua pulau" | nama pulau
  f_provinsi "Semua provinsi" | nama provinsi
  f_kota     "Semua kota" | nama kota
  f_kategori [] (= semua kategori) | daftar kategori yang dipilih

`terapkan()` menerjemahkan pilihan itu ke dict `filter_aktif` dengan bentuk yang SAMA seperti sebelumnya
(tuple pulau, tuple kota, mulai, selesai, tuple kategori). "Semua ..." / kosong = semua nilai, dalam urutan yang
sama dengan kondisi lama saat semua opsi terpilih, sehingga umum.saring() dan semua perhitungan tidak berubah.

Aturan bertingkat (selalu konsisten, tanpa pilihan yang bentrok):
  - memilih "Semua ..." pada satu tingkat → tingkat di bawahnya ikut kembali ke "Semua ...";
  - memilih pulau/provinsi → pilihan di bawahnya dipertahankan hanya jika masih berlaku;
  - memilih provinsi/kota → tingkat di atasnya ikut menyesuaikan (mis. kota Jakarta → Jawa · DKI Jakarta).
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

import umum
from umum import LABEL_KATEGORI, pl

SEMUA_PULAU, SEMUA_PROV, SEMUA_KOTA = "Semua pulau", "Semua provinsi", "Semua kota"
K_TGL, K_PULAU, K_PROV, K_KOTA, K_KAT = "f_tanggal", "f_pulau", "f_provinsi", "f_kota", "f_kategori"


@st.cache_data(show_spinner=False)
def urut_geografis() -> pd.DataFrame:
    """pulau–provinsi–kota urut barat → timur: urutan pulau seperti di grafik (pl.URUTAN_PULAU), lalu bujur kota."""
    w = umum.muat_harian().groupby(["pulau", "provinsi", "kota"], as_index=False)["lon"].first()
    w["_u"] = w["pulau"].map({p: i for i, p in enumerate(pl.URUTAN_PULAU)})
    return w.sort_values(["_u", "lon"]).drop(columns=["_u", "lon"]).reset_index(drop=True)


def _unik(s: pd.Series) -> list[str]:
    return list(dict.fromkeys(s))


def opsi_pulau() -> list[str]:
    return [SEMUA_PULAU] + _unik(urut_geografis()["pulau"])


def _lingkup(pulau: str = SEMUA_PULAU, provinsi: str = SEMUA_PROV) -> pd.DataFrame:
    w = urut_geografis()
    if pulau != SEMUA_PULAU:
        w = w[w["pulau"] == pulau]
    if provinsi != SEMUA_PROV:
        w = w[w["provinsi"] == provinsi]
    return w


def opsi_provinsi(pulau: str) -> list[str]:
    return [SEMUA_PROV] + _unik(_lingkup(pulau)["provinsi"])


def opsi_kota(pulau: str, provinsi: str) -> list[str]:
    return [SEMUA_KOTA] + _unik(_lingkup(pulau, provinsi)["kota"])


def _induk(kolom: str, nilai: str, induk: str) -> str:
    w = urut_geografis()
    return w.loc[w[kolom] == nilai, induk].iloc[0]


# ---------------------------------------------------------------------------
# State & callback bertingkat
# ---------------------------------------------------------------------------
def _rentang_tanggal() -> tuple:
    h = umum.muat_harian()
    return h["tanggal"].min().date(), h["tanggal"].max().date()


def nilai_awal() -> dict:
    return {K_TGL: _rentang_tanggal(), K_PULAU: SEMUA_PULAU, K_PROV: SEMUA_PROV, K_KOTA: SEMUA_KOTA, K_KAT: []}


def _rapikan() -> None:
    """Jaga pilihan selalu sah: nilai yang tidak ada di opsi (mis. sesi lama) kembali ke "Semua ..."."""
    ss = st.session_state
    if ss.get(K_PULAU) not in opsi_pulau():
        ss[K_PULAU] = SEMUA_PULAU
    if ss.get(K_PROV) not in opsi_provinsi(ss[K_PULAU]):
        ss[K_PROV] = SEMUA_PROV
    if ss.get(K_KOTA) not in opsi_kota(ss[K_PULAU], ss[K_PROV]):
        ss[K_KOTA] = SEMUA_KOTA
    kat = ss.get(K_KAT)
    ss[K_KAT] = [k for k in LABEL_KATEGORI if isinstance(kat, (list, tuple)) and k in kat]


def siapkan_state() -> None:
    for k, v in nilai_awal().items():
        st.session_state.setdefault(k, v)
    _rapikan()


def _ubah_pulau() -> None:
    ss = st.session_state
    if ss[K_PULAU] == SEMUA_PULAU:
        ss[K_PROV], ss[K_KOTA] = SEMUA_PROV, SEMUA_KOTA
    _rapikan()


def _ubah_provinsi() -> None:
    ss = st.session_state
    if ss[K_PROV] == SEMUA_PROV:
        ss[K_KOTA] = SEMUA_KOTA
    else:
        ss[K_PULAU] = _induk("provinsi", ss[K_PROV], "pulau")
    _rapikan()


def _ubah_kota() -> None:
    ss = st.session_state
    if ss[K_KOTA] != SEMUA_KOTA:
        ss[K_PROV] = _induk("kota", ss[K_KOTA], "provinsi")
        ss[K_PULAU] = _induk("kota", ss[K_KOTA], "pulau")
    _rapikan()


def reset() -> None:
    """Tombol "Reset filter": semua kembali ke "Semua ..." dan periode penuh."""
    for k, v in nilai_awal().items():
        st.session_state[k] = v


# ---------------------------------------------------------------------------
# Terjemahan ke filter_aktif
# ---------------------------------------------------------------------------
def terapkan(mulai, selesai) -> dict:
    """Pilihan widget → dict filter_aktif (tuple lengkap untuk "Semua ..." / kosong)."""
    ss, w = st.session_state, umum.pemetaan_wilayah()  # urutan tuple = urutan lama (pemetaan_wilayah)
    if ss[K_KOTA] != SEMUA_KOTA:
        m = w["kota"] == ss[K_KOTA]
    elif ss[K_PROV] != SEMUA_PROV:
        m = w["provinsi"] == ss[K_PROV]
    elif ss[K_PULAU] != SEMUA_PULAU:
        m = w["pulau"] == ss[K_PULAU]
    else:
        m = pd.Series(True, index=w.index)
    pulau_ada = set(w.loc[m, "pulau"])
    return {"pulau": tuple(p for p in pl.URUTAN_PULAU if p in pulau_ada), "kota": tuple(w.loc[m, "kota"]),
            "mulai": pd.Timestamp(mulai), "selesai": pd.Timestamp(selesai),
            "kategori": tuple(ss[K_KAT]) or tuple(LABEL_KATEGORI)}


# ---------------------------------------------------------------------------
# Tampilan sidebar
# ---------------------------------------------------------------------------
def tampilkan() -> dict:
    """Menggambar filter di sidebar (panggil di dalam `with st.sidebar`) dan mengembalikan filter_aktif."""
    siapkan_state()
    ss = st.session_state
    tgl_min, tgl_maks = _rentang_tanggal()
    st.markdown('<div class="sb-label">Pilih data yang ditampilkan</div>', unsafe_allow_html=True)
    rentang = st.date_input("Periode", key=K_TGL, min_value=tgl_min, max_value=tgl_maks, format="DD/MM/YYYY",
                            help="Rentang tanggal data harian. Data tahun terakhir hanya sampai Oktober dan berstatus Indikatif.")
    if isinstance(rentang, (tuple, list)) and len(rentang) == 2:
        mulai, selesai = rentang
    else:
        mulai = rentang[0] if isinstance(rentang, (tuple, list)) and rentang else tgl_min
        selesai = tgl_maks
        st.caption("Pilih tanggal akhir untuk melengkapi periode.")

    st.selectbox("Pulau", opsi_pulau(), key=K_PULAU, on_change=_ubah_pulau,
                 help="Wilayah pulau, urut barat → timur. Pilihan provinsi dan kota menyesuaikan pulau yang dipilih.")
    st.selectbox("Provinsi", opsi_provinsi(ss[K_PULAU]), key=K_PROV, on_change=_ubah_provinsi,
                 help="Provinsi di pulau terpilih. Setiap provinsi diwakili satu kota (ibu kota/kota utama).")
    st.selectbox("Kota", opsi_kota(ss[K_PULAU], ss[K_PROV]), key=K_KOTA, on_change=_ubah_kota,
                 help="Lokasi titik estimasi CAMS (satu titik grid ±40 km per kota).")
    with st.container(key="f_kategori_wadah"):
        kat = st.pills("Kategori ISPU", LABEL_KATEGORI, selection_mode="multi", key=K_KAT,
                       help="Kategori ISPU menurut Permen LHK P.14/2020 (0–50 Baik … > 300 Berbahaya). "
                            "Tidak ada yang dipilih = semua kategori.")
        st.markdown('<div class="sb-ket">' + ("Semua kategori" if not kat else
                    f"{len(kat)} dari {len(LABEL_KATEGORI)} kategori · klik lagi untuk melepas") + "</div>",
                    unsafe_allow_html=True)
    st.button("Reset filter", key="reset_filter", on_click=reset, icon=":material/restart_alt:", type="tertiary",
              help="Kembalikan periode, pulau, provinsi, kota, dan kategori ke \"Semua\".")
    return terapkan(mulai, selesai)
