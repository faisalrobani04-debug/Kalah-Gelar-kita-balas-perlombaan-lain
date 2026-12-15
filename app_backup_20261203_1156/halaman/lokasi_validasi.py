"""Lokasi & Validasi Data — Seberapa bisa dipercaya datanya?

Susunan (kerangka bersama components/shell.py, konsep "Vinora"; halaman berpeta → [2, 1], menu ikon di peta):
  bar atas | KIRI: panggung peta mengambang (components/floating_map.py, sama dengan Beranda; pil layer)
                   → [validasi CAMS vs stasiun DLH Jakarta | keterbatasan data]
           | KANAN: KPI 2×2 → gauge korelasi bulanan (isi hero lama) → daftar sumber data
  Kartu tambahan lebar penuh di bawah grid: cara membaca · sensitivitas Jakarta · cara membaca data CAMS (+ rincian
  metrik) · peta panas (Plotly; peta titik Plotly digantikan peta mengambang).
Permasalahan, tujuan, dataset, dan sumber data lengkap ada di halaman "Tentang & Insight".
"""
import re

import pandas as pd
import streamlit as st

import umum
from components import floating_map, konten, shell, ui
from umum import LABEL_CAMS, angka, persen, pl

ins = umum.muat_insights()
v = ins["validasi"]
INS = {i["id"]: i for i in ins["insight"]}
TAHUN_AKHIR = int(umum.muat_harian()["tahun"].max())
TINGGI_PETA = 520   # px; dikalibrasi pada 1440 px supaya dasar kolom kiri & kanan sejajar
f = umum.filter_aktif()
df = umum.data_terfilter()
ring = umum.ringkasan_terfilter() if len(df) else pd.DataFrame()

kiri, kanan = shell.page_shell("lokasi-validasi", "Lokasi & Validasi Data", "Seberapa bisa dipercaya datanya?", peta=True)

gab = umum.muat_validasi()
bulanan = (gab.groupby(gab["tanggal"].dt.to_period("M"))[["ispu_cams", "ispu_dlh"]].mean()
           .reset_index().assign(periode=lambda d: d["tanggal"].dt.to_timestamp()))

with kiri:
    # --- Panggung: peta mengambang (16 titik estimasi CAMS; pil layer ISPU / PM2.5 / % hari tidak sehat)
    if not len(ring):
        with ui.card("panggung"):
            ui.card_header("Titik estimasi CAMS", None, f"Warna = kategori rata-rata ISPU; ukuran = % hari tidak sehat ({LABEL_CAMS})")
            ui.kosong("Peta kosong. Bagian validasi di bawah tetap memakai seluruh tanggal yang ada di kedua sumber.")
    else:
        W = umum.pemetaan_wilayah()
        semua = umum.saring(tuple(p for p in pl.URUTAN_PULAU if p in set(W["pulau"])), tuple(W["kota"]),
                            f["mulai"], f["selesai"], f["kategori"])
        tercemar = ring.sort_values("rata2_ispu", ascending=False).iloc[0]["kota"]
        floating_map.tampilkan(df, semua, tercemar, TAHUN_AKHIR, tinggi=TINGGI_PETA, halaman="lokasi-validasi")

    # --- Bawah: validasi CAMS vs stasiun | keterbatasan
    with st.container(key="kiri_bawah"):
        k1, k2 = st.columns([1.2, 1.2], gap="medium")
        with k1, ui.card("validasi"):
            ui.card_header(f"CAMS menandai {v['hari_tidak_sehat_cams']} hari tidak sehat, stasiun hanya {v['hari_tidak_sehat_dlh']}",
                           f"CAMS untuk Jakarta dibandingkan dengan rata-rata SPKU DLH yang tersedia pada {angka(v['jumlah_hari'], 0)} hari "
                           f"yang ada di kedua sumber ({umum.tanggal_id(v['tanggal_awal'])} – {umum.tanggal_id(v['tanggal_akhir'])}). "
                           "Halaman ini tidak mengikuti filter.",
                           "Validasi CAMS vs stasiun DLH Jakarta", ui.badge(INS["I7"]["status_keyakinan"]))
            # Korelasi bulanan, bias, dan hari tidak sehat CAMS vs stasiun tampil di KPI panel kanan
            ui.baris_kpi([
                ui.kpi("Korelasi harian (r)", angka(v["r_pearson_harian"], 2), catatan=f"Pearson; Spearman ρ = {angka(v['rho_spearman_harian'], 2)}"),
                ui.kpi("Kategori ISPU sama", persen(v["pct_kategori_sama"]),
                       catatan=f"CAMS lebih tinggi dari stasiun pada {persen(v['pct_hari_cams_lebih_tinggi'])} hari"),
                ui.kpi("Ditandai keduanya", angka(v["hari_tidak_sehat_keduanya"], 0),
                       catatan="CAMS jarang melewatkan hari buruk, tetapi sering memberi alarm berlebih"),
            ], kolom=1)  # kartu setengah lebar: satu KPI per baris supaya label tidak terpotong
            tab_b, tab_h = st.tabs([":material/show_chart: Pola bulanan", ":material/scatter_plot: Sebaran harian"])
            with tab_b:
                umum.plot(pl.line_validasi_bulanan(bulanan), tinggi=umum.TINGGI_UTAMA)
            with tab_h:
                umum.plot(pl.scatter_validasi(gab, r=v["r_pearson_harian"]), tinggi=umum.TINGGI_UTAMA)
            ui.takeaway(INS["I7"]["teks"], next(r for r in ins["rekomendasi"] if r["id"] == "R4")["aksi"][2])
        with k2, ui.card("keterbatasan"):
            ui.card_header(f"{len(ins['keterbatasan'])} keterbatasan yang perlu diingat", "Dari insights.json (notebooks/05_insights.ipynb).",
                           "Keterbatasan data")
            for k in ins["keterbatasan"]:
                st.markdown(f"**{k['kode']}. {k['judul']}** — {k['teks']}  \n*Dampak: {k['dampak']}.*")

with kanan:
    # --- (a) KPI 2×2
    hari_ts = (f'<span data-label="Hari tidak sehat menurut CAMS" data-value="{angka(v["hari_tidak_sehat_cams"], 0)}">'
               f'{angka(v["hari_tidak_sehat_cams"], 0)}</span><small>vs</small> '
               f'<span data-label="Hari tidak sehat menurut stasiun" data-value="{angka(v["hari_tidak_sehat_dlh"], 0)}">'
               f'{angka(v["hari_tidak_sehat_dlh"], 0)}</span>')
    shell.panel_kpi([
        shell.kpi_mini("Korelasi bulanan (r)", angka(v["r_pearson_bulanan"], 2), "", ui.badge(INS["I7"]["status_keyakinan"]),
                       sub=f"Pearson, {v['jumlah_bulan']} bulan", data_label="Korelasi bulanan (r)",
                       title=f"Pearson, {v['jumlah_bulan']} bulan. Mengukur kecocokan POLA."),
        shell.kpi_mini("Bias rata-rata CAMS", persen(v["bias_pct"], 1, True), "", ui.chip("vs DLH Jakarta", "aksen"),
                       sub=f"CAMS {angka(v['rata2_cams'])} vs stasiun {angka(v['rata2_dlh'])}",
                       title=f"Rata-rata CAMS {angka(v['rata2_cams'])} vs stasiun {angka(v['rata2_dlh'])}; MAE {angka(v['mae'])} poin ISPU"),
        shell.kpi_mini("Hari tidak sehat CAMS vs stasiun", "", "", ui.chip("CAMS", "sorot"), nilai_html=hari_ts,
                       sub="Jakarta, hari di kedua sumber",
                       title=f"CAMS: {LABEL_CAMS}. Stasiun: rata-rata SPKU DLH > 100."),
        shell.kpi_mini("Jumlah kota", angka(len(ring), 0), "kota", ui.chip("titik CAMS ±40 km"),
                       sub="titik estimasi CAMS di peta",
                       title="Satu titik grid CAMS (±40 km) mewakili satu kota; variasi di dalam kota tidak tertangkap."),
    ])

    # --- (b) Gauge korelasi bulanan (isi hero lama)
    shell.kartu_gauge(
        ui.arc_gauge(v["r_pearson_bulanan"], 0, 1, angka(v["r_pearson_bulanan"], 2), "korelasi bulanan",
                     ticks=[(0, "0"), (0.5, "0,5"), (1, "1")], aria="Korelasi bulanan CAMS vs stasiun"),
        "Bias rata-rata CAMS", persen(v["bias_pct"], 1, True), "vs stasiun DLH Jakarta", ikon="fact_check",
        eyebrow="Validasi terhadap SPKU DLH DKI Jakarta", sub=f"{INS['I7']['judul']}. Polanya cocok, angka absolutnya lebih tinggi.")

    # --- (c) Sumber data (data/raw/daftar_link_sumber_data.txt): sumber utama, lalu API Open-Meteo per kota
    bagian = umum.muat_link_sumber()
    IKON = {"Satu Data": "database", "Copernicus": "satellite_alt", "Dasar": "gavel"}
    items = []
    for l in konten.link_utama(bagian):
        ikon = next((i for k, i in IKON.items() if l["kelompok"].startswith(k)), "link")
        if l["url"]:
            items.append(shell.item_daftar(l["kelompok"], l["label"], ikon=ikon, href=l["url"]))
        else:  # baris tanpa URL (Permen LHK): domain yang disebut di berkas dijadikan tautan
            dom = re.search(r"\b([\w-]+(?:\.[\w-]+)+\.go\.id)\b", l["teks"] or "")
            items.append(shell.item_daftar(l["kelompok"], l["teks"], ikon=ikon, href=f"https://{dom.group(1)}" if dom else None))
    api = konten.link_api_kota(bagian)
    per_kota = {}
    for a in api:
        per_kota.setdefault(a["Kota"], []).append(a)
    for kota, daftar in per_kota.items():
        items.append(shell.item_daftar(f"Open-Meteo API · {kota}",
                                       f"{daftar[0]['Provinsi']} · {len(daftar)} tautan per tahun (lengkap di Tentang & Insight)",
                                       ikon="api", href=daftar[0]["Link"]))
    shell.kartu_daftar("sumber", "Sumber data", "Dibaca dari data/raw/daftar_link_sumber_data.txt.",
                       "Sumber utama, lalu API Open-Meteo per kota (tautan tahun pertama). Buka di tab baru.", items)

# ---------------------------------------------------------------------------
# Kartu tambahan lebar penuh (konten lama yang tidak masuk template; tidak dibuang)
# ---------------------------------------------------------------------------
with st.container(key="ekstra"):
    st.warning(
        f"**Cara membaca dashboard ini.** Data utama adalah **estimasi model CAMS**, bukan hasil ukur stasiun. "
        f"Dibandingkan stasiun DLH Jakarta, polanya cocok (korelasi bulanan r = {angka(v['r_pearson_bulanan'], 2)}), "
        f"tetapi angkanya lebih tinggi rata-rata **{persen(v['bias_pct'], 1, True)}**. Karena itu, dashboard menonjolkan "
        f"**perbandingan relatif** (peringkat, rasio, pola musiman). Jumlah hari tidak sehat diberi label *{LABEL_CAMS}*.",
        icon=":material/info:")
    k1, k2 = ui.baris("ekstra_validasi", (6, 6))
    with k1, ui.card("sensitivitas"):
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
    with k2, ui.card("cara_baca"):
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

    # Peta panas (tab kedua kartu peta lama). Peta titik Plotly digantikan peta mengambang di panggung.
    if len(ring):
        with ui.card("peta_panas"):
            top = ring.sort_values("pct_hari_tidak_sehat", ascending=False).iloc[0]
            ui.card_header(f"{len(ring)} titik estimasi CAMS · {top['kota']} paling sering tidak sehat ({persen(top['pct_hari_tidak_sehat'])} hari)",
                           "Satu titik grid CAMS (±40 km) mewakili satu kota; variasi di dalam kota tidak tertangkap. "
                           "Peta dasar: Carto Positron (OpenStreetMap). Gulir/cubit untuk zoom.",
                           f"Peta panas rata-rata ISPU · {LABEL_CAMS}")
            if st.button("Lihat seluruh Indonesia", icon=":material/zoom_out_map:", key="reset_peta"):
                st.session_state["peta_revisi"] = st.session_state.get("peta_revisi", 0) + 1
            rev = st.session_state.get("peta_revisi", 0)
            umum.plot(pl.peta_panas(ring, "rata2_ispu", "Rata-rata ISPU", revisi=rev), peta=True, key="peta_panas")
            st.caption("Peta panas hanya visualisasi sebaran 16 titik kota, bukan interpolasi nilai di antara kota.")
            per_pulau = ring.groupby("pulau")["rata2_ispu"].mean()
            tertinggi = ring.sort_values("rata2_ispu", ascending=False).iloc[0]
            ui.takeaway(f"Rata-rata ISPU tertinggi per pulau ada di {per_pulau.idxmax()}; titik dengan rata-rata tertinggi adalah "
                        f"{tertinggi['kota']} ({angka(tertinggi['rata2_ispu'])}, {LABEL_CAMS}).",
                        next(r for r in ins["rekomendasi"] if r["id"] == "R4")["aksi"][0])
