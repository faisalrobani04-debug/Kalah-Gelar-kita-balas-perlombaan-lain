"""Dashboard ISPU Antarpulau Indonesia — titik masuk Streamlit.

Jalankan dari root proyek:  streamlit run app/app.py
"""
from pathlib import Path

import streamlit as st

st.set_page_config(page_title="Dashboard ISPU Antarpulau Indonesia", page_icon=":material/air:", layout="wide",
                   initial_sidebar_state="auto")  # terbuka di desktop, tertutup di layar sempit

import umum  # noqa: E402  (setelah set_page_config)
from components import filters, ui  # noqa: E402

ui.pasang_tema()
st.logo(str(Path(__file__).parent / "assets" / "logo.svg"), size="large")
harian = umum.muat_harian()

# ---------------------------------------------------------------------------
# Navigasi (menu sidebar berikon; URL per halaman)
# ---------------------------------------------------------------------------
halaman = st.navigation([
    st.Page("halaman/beranda.py", title="Beranda", icon=":material/home:", default=True),
    st.Page("halaman/kondisi_udara.py", title="Kondisi Udara", icon=":material/air:", url_path="kondisi-udara"),
    st.Page("halaman/waktu_rawan.py", title="Waktu Rawan", icon=":material/schedule:", url_path="waktu-rawan"),
    st.Page("halaman/polutan_kritis.py", title="Polutan Kritis", icon=":material/science:", url_path="polutan-kritis"),
    st.Page("halaman/lokasi_validasi.py", title="Lokasi & Validasi Data", icon=":material/location_on:",
            url_path="lokasi-validasi"),
    st.Page("halaman/tentang_insight.py", title="Tentang & Insight", icon=":material/lightbulb:",
            url_path="tentang-insight"),
], position="sidebar")

# ---------------------------------------------------------------------------
# Filter sidebar (components/filters.py): Periode · Pulau → Provinsi → Kota · Kategori ISPU.
# "Semua ..." / kategori kosong = tanpa penyaringan (tuple lengkap, sama dengan kondisi semua opsi terpilih).
# ---------------------------------------------------------------------------
with st.sidebar:
    f = st.session_state["filter_aktif"] = filters.tampilkan()
    n_baris = len(umum.data_terfilter())
    st.caption(f"{umum.angka(n_baris, 0)} kota-hari terpilih dari {umum.angka(len(harian), 0)}.")

# ---------------------------------------------------------------------------
# Mode fokus (klik). Fokus tidak mengubah filter; jika entitasnya keluar dari filter, fokus dilepas.
# ---------------------------------------------------------------------------
fk = umum.fokus()
if fk and (("kota" in fk and fk["kota"] not in f["kota"]) or ("pulau" in fk and fk["pulau"] not in f["pulau"])):
    umum.atur_fokus(None)
    st.session_state.pop("_dialog", None)
# Input tersembunyi penerima klik dari browser (interaksi.js menulis JSON entitas lalu menekan Enter)
with st.container(key="jembatan_wadah"):
    st.text_input("Jembatan fokus", key="jembatan_fokus", on_change=umum.terima_klik, label_visibility="collapsed")
if umum.fokus():
    with st.container(key="chip_fokus"):
        st.button(f"Fokus: {umum.label_fokus(umum.fokus())}  ✕", key="reset_fokus", on_click=umum.atur_fokus, args=(None,),
                  help="Lepas fokus: semua elemen kembali normal (filter sidebar tidak berubah).")

halaman.run()

# Dialog detail (dibuka sekali, tepat setelah klik kota/bulan di grafik atau daftar)
if permintaan := st.session_state.pop("_dialog", None):
    from components import dialog  # noqa: E402
    dialog.buka(permintaan)
