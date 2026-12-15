"""Lokasi & Validasi Data — Seberapa bisa dipercaya datanya?

Permasalahan, tujuan, dataset, dan sumber data kini ada di halaman ringkas "Tentang & Insight"."""
import pandas as pd
import streamlit as st

import umum
from components import ui
from umum import LABEL_CAMS, angka, persen, pl

ins = umum.muat_insights()
v = ins["validasi"]
INS = {i["id"]: i for i in ins["insight"]}

ui.hero("Lokasi & Validasi Data", "Seberapa bisa dipercaya datanya?",
        ui.arc_gauge(v["r_pearson_bulanan"], 0, 1, angka(v["r_pearson_bulanan"], 2), "korelasi bulanan",
                     ticks=[(0, "0"), (0.5, "0,5"), (1, "1")], aria="Korelasi bulanan CAMS vs stasiun"),
        "Bias rata-rata CAMS", persen(v["bias_pct"], 1, True), "vs stasiun DLH Jakarta", ikon="fact_check",
        eyebrow="Validasi terhadap SPKU DLH DKI Jakarta",
        sub=f"{INS['I7']['judul']}. Polanya cocok, angka absolutnya lebih tinggi.")

# --- Peta: tab titik kota / peta panas + reset zoom
df = umum.data_terfilter()
ring = umum.ringkasan_terfilter() if len(df) else pd.DataFrame()
with ui.card("peta"):
    if not len(ring):
        ui.card_header("Titik estimasi CAMS", None, f"Warna = kategori rata-rata ISPU; ukuran = % hari tidak sehat ({LABEL_CAMS})")
        ui.kosong("Peta kosong. Bagian validasi di bawah tetap memakai seluruh tanggal yang ada di kedua sumber.")
    else:
        top = ring.sort_values("pct_hari_tidak_sehat", ascending=False).iloc[0]
        ui.card_header(f"{len(ring)} titik estimasi CAMS · {top['kota']} paling sering tidak sehat ({persen(top['pct_hari_tidak_sehat'])} hari)",
                       "Satu titik grid CAMS (±40 km) mewakili satu kota; variasi di dalam kota tidak tertangkap. "
                       "Peta dasar: Carto Positron (OpenStreetMap). Gulir/cubit untuk zoom.",
                       f"Warna = kategori rata-rata ISPU; ukuran = % hari tidak sehat ({LABEL_CAMS})")
        if st.button("Lihat seluruh Indonesia", icon=":material/zoom_out_map:", key="reset_peta"):
            st.session_state["peta_revisi"] = st.session_state.get("peta_revisi", 0) + 1
        rev = st.session_state.get("peta_revisi", 0)
        tab_titik, tab_panas = st.tabs([":material/location_on: Titik kota", ":material/local_fire_department: Peta panas"])
        with tab_titik:
            umum.plot(pl.peta_titik(ring, sorot=top["kota"], revisi=rev,
                                    median_acuan=next(k["nilai"] for k in ins["kpi"] if k["id"] == "median_kota")),
                      peta=True, key="peta_titik")
        with tab_panas:
            umum.plot(pl.peta_panas(ring, "rata2_ispu", "Rata-rata ISPU", revisi=rev), peta=True, key="peta_panas")
            st.caption("Peta panas hanya visualisasi sebaran 16 titik kota, bukan interpolasi nilai di antara kota.")
        per_pulau = ring.groupby("pulau")["rata2_ispu"].mean()
        tertinggi = ring.sort_values("rata2_ispu", ascending=False).iloc[0]
        ui.takeaway(f"Rata-rata ISPU tertinggi per pulau ada di {per_pulau.idxmax()}; titik dengan rata-rata tertinggi adalah "
                    f"{tertinggi['kota']} ({angka(tertinggi['rata2_ispu'])}, {LABEL_CAMS}).",
                    next(r for r in ins["rekomendasi"] if r["id"] == "R4")["aksi"][0])

# --- Validasi CAMS vs stasiun DLH Jakarta
gab = umum.muat_validasi()
bulanan = (gab.groupby(gab["tanggal"].dt.to_period("M"))[["ispu_cams", "ispu_dlh"]].mean()
           .reset_index().assign(periode=lambda d: d["tanggal"].dt.to_timestamp()))
# Kotak "Cara membaca dashboard ini" (keterangan batas data CAMS), tepat di atas kartu validasi
st.warning(
    f"**Cara membaca dashboard ini.** Data utama adalah **estimasi model CAMS**, bukan hasil ukur stasiun. "
    f"Dibandingkan stasiun DLH Jakarta, polanya cocok (korelasi bulanan r = {angka(v['r_pearson_bulanan'], 2)}), "
    f"tetapi angkanya lebih tinggi rata-rata **{persen(v['bias_pct'], 1, True)}**. Karena itu, dashboard menonjolkan "
    f"**perbandingan relatif** (peringkat, rasio, pola musiman). Jumlah hari tidak sehat diberi label *{LABEL_CAMS}*.",
    icon=":material/info:")
with ui.card("validasi"):
    ui.card_header(f"CAMS menandai {v['hari_tidak_sehat_cams']} hari tidak sehat, stasiun hanya {v['hari_tidak_sehat_dlh']}",
                   f"CAMS untuk Jakarta dibandingkan dengan rata-rata SPKU DLH yang tersedia pada {angka(v['jumlah_hari'], 0)} hari "
                   f"yang ada di kedua sumber ({umum.tanggal_id(v['tanggal_awal'])} – {umum.tanggal_id(v['tanggal_akhir'])}). "
                   "Halaman ini tidak mengikuti filter.",
                   "Validasi CAMS vs stasiun DLH Jakarta", ui.badge(INS["I7"]["status_keyakinan"]))
    ui.baris_kpi([
        ui.kpi("Korelasi bulanan (r)", angka(v["r_pearson_bulanan"], 2), catatan=f"Pearson, {v['jumlah_bulan']} bulan. Mengukur kecocokan POLA."),
        ui.kpi("Korelasi harian (r)", angka(v["r_pearson_harian"], 2), catatan=f"Pearson; Spearman ρ = {angka(v['rho_spearman_harian'], 2)}"),
        ui.kpi("Bias rata-rata CAMS", persen(v["bias_pct"], 1, True),
               catatan=f"Rata-rata CAMS {angka(v['rata2_cams'])} vs stasiun {angka(v['rata2_dlh'])}; MAE {angka(v['mae'])} poin ISPU"),
        ui.kpi("Kategori ISPU sama", persen(v["pct_kategori_sama"]),
               catatan=f"CAMS lebih tinggi dari stasiun pada {persen(v['pct_hari_cams_lebih_tinggi'])} hari"),
        ui.kpi("Hari tidak sehat menurut CAMS", angka(v["hari_tidak_sehat_cams"], 0), catatan=LABEL_CAMS),
        ui.kpi("Hari tidak sehat menurut stasiun", angka(v["hari_tidak_sehat_dlh"], 0), catatan="Rata-rata SPKU DLH > 100"),
        ui.kpi("Ditandai keduanya", angka(v["hari_tidak_sehat_keduanya"], 0),
               catatan="CAMS jarang melewatkan hari buruk, tetapi sering memberi alarm berlebih"),
    ], kolom=4)
    tab_b, tab_h = st.tabs([":material/show_chart: Pola bulanan", ":material/scatter_plot: Sebaran harian"])
    with tab_b:
        umum.plot(pl.line_validasi_bulanan(bulanan), tinggi=umum.TINGGI_UTAMA)
    with tab_h:
        umum.plot(pl.scatter_validasi(gab, r=v["r_pearson_harian"]), tinggi=umum.TINGGI_UTAMA)
    ui.takeaway(INS["I7"]["teks"], next(r for r in ins["rekomendasi"] if r["id"] == "R4")["aksi"][2])

with ui.card("sensitivitas"):
    ui.card_header(f"Faktor {angka(v['faktor_khusus_jakarta'], 2)} hanya berlaku untuk Jakarta",
                   "Faktor = rasio rata-rata stasiun terhadap CAMS di Jakarta. Tidak diterapkan ke kota lain karena bias "
                   "di kota lain tidak diketahui.", "Analisis sensitivitas khusus Jakarta (% hari tidak sehat)")
    ui.baris_kpi([
        ui.kpi("% hari tidak sehat — CAMS asli", persen(v["pct_hari_tidak_sehat_cams_jakarta"]), catatan=LABEL_CAMS),
        ui.kpi(f"% hari tidak sehat — CAMS × {angka(v['faktor_khusus_jakarta'], 2)}",
               persen(v["pct_hari_tidak_sehat_cams_diskalakan_jakarta"]),
               catatan=f"{angka(v['pct_hari_tidak_sehat_cams_diskalakan_jakarta'] - v['pct_hari_tidak_sehat_cams_jakarta'], 1)} poin"),
        ui.kpi("% hari tidak sehat — stasiun DLH", persen(v["pct_hari_tidak_sehat_dlh_jakarta"])),
    ], kolom=3)
    st.error("**Faktor ini TIDAK diterapkan ke kota lain.** Bias CAMS di kota lain tidak diketahui karena data stasiun terbuka "
             "hanya tersedia untuk Jakarta. Semua angka kota lain di dashboard adalah estimasi CAMS apa adanya.",
             icon=":material/block:")
with ui.card("cara_baca"):
    ui.card_header(f"Tren Jakarta: CAMS dan stasiun {v['deskripsi_tren']}",
                   "Perubahan rata-rata ISPU periode yang sama setiap tahun.", "Cara membaca data CAMS di dashboard ini")
    st.markdown(f"Stasiun **{persen(v['ubah_dlh_pct'], 1, True)}**, CAMS **{persen(v['ubah_cams_pct'], 1, True)}**. "
                "Arah tren CAMS di Jakarta dapat dipercaya walaupun angka absolutnya lebih tinggi.")
    st.markdown(
        f"1. **Gunakan untuk perbandingan dan pola** (r bulanan {angka(v['r_pearson_bulanan'], 2)}).\n"
        f"2. **Jangan membaca jumlah hari tidak sehat sebagai angka mutlak** ({angka(v['hari_tidak_sehat_cams'], 0)} vs "
        f"{angka(v['hari_tidak_sehat_dlh'], 0)} hari di Jakarta).\n"
        "3. **Perhatikan badge status keyakinan**: *Kuat*, *Sedang*, atau *Indikatif*.\n"
        "4. **Untuk keputusan operasional harian**, gunakan data SPKU setempat.")
with st.expander("Rincian metrik validasi (dari insights.json)"):
    kunci = ["jumlah_hari", "jumlah_bulan", "r_pearson_harian", "rho_spearman_harian", "r_pearson_bulanan", "rata2_cams",
             "rata2_dlh", "bias_pct", "mae", "pct_hari_cams_lebih_tinggi", "pct_kategori_sama"]
    st.dataframe(pd.DataFrame({"metrik": kunci, "nilai": [v[k] for k in kunci]}), hide_index=True, width="stretch")

# --- Keterbatasan
with ui.card("keterbatasan"):
    ui.card_header(f"{len(ins['keterbatasan'])} keterbatasan yang perlu diingat", "Dari insights.json (notebooks/05_insights.ipynb).",
                   "Keterbatasan data")
    for k in ins["keterbatasan"]:
        st.markdown(f"**{k['kode']}. {k['judul']}** — {k['teks']}  \n*Dampak: {k['dampak']}.*")

