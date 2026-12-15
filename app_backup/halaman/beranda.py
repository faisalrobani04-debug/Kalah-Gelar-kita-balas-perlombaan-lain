"""Beranda — Bagaimana kualitas udara antarpulau Indonesia?

Susunan (mengikuti dashboard referensi tim): hero lebar penuh, lalu SATU baris st.columns([1, 1.25, 1]) yang
setiap kolomnya berisi tumpukan kartunya sendiri (masonry), supaya tidak ada ruang kosong antar-tingkat kartu.
  kiri   : Paling tercemar · hari Berbahaya · Pulau (tile + daftar kota pulau terpilih)
  tengah : tren bulanan · episode ekstrem terbaru
  kanan  : radar sub-indeks · wilayah paling berisiko
Semua angka dihitung dari data/processed/ (data terfilter sidebar) dan insights.json; tidak ada perhitungan baru.
"""
import pandas as pd
import streamlit as st

import umum
from components import island_explorer, ui
from components.ui import _e
from src.preprocessing import BULAN_KEMARAU, kategori_ispu
from umum import LABEL_CAMS, angka, pl

harian, ins = umum.muat_harian(), umum.muat_insights()
INS = {i["id"]: i for i in ins["insight"]}
TAHUN_AKHIR = int(harian["tahun"].max())
f = umum.filter_aktif()
df = umum.data_terfilter()
W = umum.pemetaan_wilayah()
SEMUA_PULAU = [p for p in pl.URUTAN_PULAU if p in set(W["pulau"])]
SEGMEN_ISPU = [(0, 50, pl.WARNA_KATEGORI["Baik"]), (50, 100, pl.WARNA_KATEGORI["Sedang"]),
               (100, 200, pl.WARNA_KATEGORI["Tidak Sehat"]), (200, 300, pl.WARNA_KATEGORI["Sangat Tidak Sehat"])]
# Urutan sumbu radar seperti referensi; nama polutan dengan subskrip
NAMA_SUB = {"ispu_pm10": "PM10", "ispu_pm25": "PM2.5", "ispu_o3": "O₃", "ispu_co": "CO", "ispu_so2": "SO₂", "ispu_no2": "NO₂"}
NB = pl.NAMA_BULAN_PENDEK
KEMARAU = f"{NB[min(BULAN_KEMARAU)]}–{NB[max(BULAN_KEMARAU)]}"
AMBANG_EP = ins["episode_ekstrem"]["ambang"]
BATAS_BERBAHAYA = 300  # ISPU > 300 = kategori Berbahaya (Permen LHK P.14/2020)


def tgl(ts) -> str:
    ts = pd.Timestamp(ts)
    return f"{ts.day} {NB[ts.month]} {ts.year}"


# ---------------------------------------------------------------------------
# Baris 1: hero (lebar penuh)
# ---------------------------------------------------------------------------
if len(df):
    rata = float(df["ispu_max"].mean())
    kat = kategori_ispu(rata)
    gauge = ui.arc_gauge(rata, 0, 300, kat, f"rata-rata ISPU {angka(rata)}",
                         ticks=[(0, "0"), (50, "50"), (100, "100"), (200, "200"), (300, "300+")], segmen=SEGMEN_ISPU,
                         aria=f"Kategori rata-rata ISPU: {kat}")
    ui.hero("Kualitas Udara Antarpulau Indonesia", "Bagaimana kualitas udara antarpulau Indonesia?", gauge,
            "Rata-rata ISPU", angka(rata), f"ISPU · kategori {kat}", ikon="air", eyebrow=umum.ringkas_filter(),
            sub=f"Rata-rata ispu_max seluruh kota-hari terpilih; {LABEL_CAMS}.")
else:
    ui.hero("Kualitas Udara Antarpulau Indonesia", "Bagaimana kualitas udara antarpulau Indonesia?",
            ui.arc_gauge(0, 0, 300, "–", "tidak ada data"), "Rata-rata ISPU", "–", ikon="air",
            eyebrow=umum.ringkas_filter())
if umum.cek_kosong(df):
    st.stop()

# Data bersama: ringkasan kota terfilter; data semua pulau (periode & kategori terpilih) untuk tile & acuan radar
ring = umum.ringkasan_terfilter()
semua = umum.saring(tuple(SEMUA_PULAU), tuple(W["kota"]), f["mulai"], f["selesai"], f["kategori"])

# ---------------------------------------------------------------------------
# Penyeimbang tinggi kolom (dikalibrasi pada 1440 px): kiri = 697 px + panel Pulau yang terbuka
# (island_explorer.perkiraan_tambahan_tinggi); tengah = 581 px + grafik tren; kanan = 511 px + radar + baris
# tambahan "Wilayah paling berisiko". Radar dibatasi 340 px (lebih tinggi dari lebar kolomnya hanya menambah ruang
# kosong di dalam grafik), sisa selisih diisi kota berikutnya dari peringkat skor yang sama (insights.json, maks. 6).
# Kartu terakhir tiap kolom tetap meregang (theme.css), jadi sisa selisih kecil tidak meninggalkan celah antarkartu.
# ---------------------------------------------------------------------------
TINGGI_KIRI = 697 + island_explorer.perkiraan_tambahan_tinggi(df, semua, TAHUN_AKHIR)
TINGGI_TREN = int(min(480, max(200, TINGGI_KIRI - 581)))
BARIS_RISIKO, TINGGI_BARIS_RISIKO = 3, 65  # tinggi satu baris kota (terukur)
while TINGGI_KIRI - 511 - TINGGI_BARIS_RISIKO * (BARIS_RISIKO - 3) > 340 and BARIS_RISIKO < 6:
    BARIS_RISIKO += 1
TINGGI_RADAR = int(min(340, max(240, TINGGI_KIRI - 511 - TINGGI_BARIS_RISIKO * (BARIS_RISIKO - 3))))

# ---------------------------------------------------------------------------
# Baris 2: SATU st.columns([1, 1.25, 1]); setiap kolom = tumpukan kartu (masonry)
# ---------------------------------------------------------------------------
kiri, tengah, kanan = st.container(key="beranda_grid").columns([1, 1.25, 1], gap="medium")

# === KOLOM KIRI =============================================================
with kiri:
    # 1. Paling tercemar (latar aksen muda, tanpa grafik)
    top = ring.sort_values("rata2_ispu", ascending=False).iloc[0]
    with ui.card("tercemar", aksen=True):
        ui.tampil(
            '<div class="b-label" title="Kota dengan rata-rata ispu_max tertinggi pada data terfilter. Polutan kritis = '
            'polutan yang paling sering memiliki sub-indeks tertinggi.">Paling tercemar</div>'
            f'<div class="b-kota" data-label="Paling tercemar" data-value="{_e(top["kota"])}">{_e(top["kota"])}</div>'
            f'<div class="b-dua"><div><span>Provinsi</span><b>{_e(top["provinsi"])}</b></div>'
            f'<div><span>Pulau</span><b>{_e(top["pulau"])}</b></div></div>'
            f'<div class="b-dua"><div data-label="Rata-rata ISPU paling tercemar" data-value="{angka(top["rata2_ispu"])}">'
            f'<span>Rata-rata ISPU</span><b>{angka(top["rata2_ispu"])}</b></div>'
            f'<div><span>Polutan kritis</span><b>{_e(top["polutan_kritis_dominan"])}</b></div></div>')

    # 2. Hitungan hari Berbahaya (gradien aksen, teks putih)
    n_bhy = int((df["ispu_max"] > BATAS_BERBAHAYA).sum())
    with ui.card("hitung"):
        ui.tampil(
            f'<div class="hitung">{ui.ikon("local_fire_department", "hitung-ikon")}'
            f'<div><div class="hitung-angka" data-label="Hari Berbahaya di lokasi terpilih" data-value="{angka(n_bhy, 0)}">'
            f'{angka(n_bhy, 0)}</div><div class="hitung-teks">hari kategori Berbahaya di lokasi terpilih</div></div></div>'
            f'<div class="hitung-catatan" title="Kota-hari dengan ISPU > {BATAS_BERBAHAYA}; sebagian nilai > 500 adalah hasil '
            f'ekstrapolasi tabel Permen LHK P.14/2020.">{LABEL_CAMS}</div>')
        st.page_link("halaman/waktu_rawan.py", label="LIHAT KAPAN TERJADI →")

    # 3. Pulau: baris tile + panel daftar kota pulau terpilih (components/island_explorer.py; state lokal, filter tetap)
    island_explorer.tampilkan(df, semua, TAHUN_AKHIR)

# === KOLOM TENGAH ===========================================================
with tengah:
    # 4. Tren bulanan
    bulanan = umum.agregat_terfilter(["tahun", "bulan"])
    pk = bulanan.loc[bulanan["rata2_ispu"].idxmax()]
    th_pk = int(pk["tahun"])
    with ui.card("tren"):
        ui.card_header(f"ISPU tertinggi pada {NB[int(pk['bulan'])]} {th_pk}: {angka(pk['rata2_ispu'])}",
                       f"Rata-rata ispu_max semua kota terpilih per bulan; {LABEL_CAMS}. Area abu-abu = {TAHUN_AKHIR} "
                       "(Indikatif, perlu konfirmasi sumber eksternal).",
                       "Rata-rata bulanan di lokasi terpilih. Garis putus-putus menandai batas Tidak Sehat (ISPU 100).",
                       ui.badge("Indikatif") if th_pk == TAHUN_AKHIR else "")
        # Tinggi mengikuti penyeimbang kolom (200–480 px; 250 px saat kolom kiri setinggi kondisi lama)
        umum.plot(pl.tren_ringkas(bulanan, tahun_indikatif=TAHUN_AKHIR), tinggi=TINGGI_TREN, keterangan=False)
        # Paragraf 2 kalimat dari data: rasio rata-rata kemarau ÷ hujan (tanpa tahun Indikatif bila ada data lain)
        d = df[df["tahun"] < TAHUN_AKHIR] if (df["tahun"] < TAHUN_AKHIR).any() else df
        kem = d["bulan"].isin(BULAN_KEMARAU)
        th = sorted(d["tahun"].unique())
        periode = (f"{th[0]}–{th[-1]}" if len(th) > 1 else f"{th[0]}") + (" (Indikatif)" if th[-1] == TAHUN_AKHIR else "")
        if kem.any() and (~kem).any():
            rasio = d.loc[kem, "ispu_max"].mean() / d.loc[~kem, "ispu_max"].mean()
            if rasio >= 1.05:
                teks, aksi = (f"ISPU cenderung naik pada musim kemarau ({KEMARAU}): pada {periode} rata-ratanya "
                              f"{angka(rasio, 2)}× musim hujan.", "Waspadai bulan-bulan tersebut.")
            elif rasio <= 0.95:
                teks, aksi = (f"Pada {periode}, rata-rata ISPU musim kemarau ({KEMARAU}) justru {angka(rasio, 2)}× "
                              "musim hujan.", "Pantau kualitas udara sepanjang tahun, termasuk musim hujan.")
            else:
                teks, aksi = (f"Pada {periode}, rata-rata ISPU musim kemarau ({KEMARAU}) hampir sama dengan musim hujan "
                              f"({angka(rasio, 2)}×).", "Pantau kualitas udara sepanjang tahun.")
        else:
            teks, aksi = ("Periode terpilih hanya mencakup satu musim, sehingga kemarau dan hujan belum bisa dibandingkan.",
                          "Perluas periode di sidebar untuk melihat pola musiman.")
        ui.tampil(f'<div class="paragraf-aksi">{_e(teks)} <b>{_e(aksi)}</b></div>')

    # 5. Episode ekstrem terbaru (episode_ekstrem.csv, disaring menurut kota & rentang tanggal)
    ep = umum.muat_episode()
    ep = ep[ep["kota"].isin(f["kota"]) & (ep["selesai"] >= f["mulai"]) & (ep["mulai"] <= f["selesai"])]
    terbaru = ep.sort_values(["mulai", "puncak_ispu"], ascending=[False, False]).head(3)
    with ui.card("episode"):
        ui.card_header("Episode ekstrem terbaru",
                       f"Episode = rangkaian hari berurutan dengan ISPU > {AMBANG_EP:g} di satu kota (minimal 1 hari), dari "
                       f"data/processed/episode_ekstrem.csv; {LABEL_CAMS}. Episode {TAHUN_AKHIR} berstatus Indikatif.",
                       f"Episode = ISPU > {AMBANG_EP:g} pada hari berurutan di satu kota. Tiga yang paling baru.")
        if len(terbaru):
            ui.tampil('<div class="ep-list">' + "".join(
                f'<div class="ep-item{umum.kelas_fokus({"kota": e.kota, "pulau": e.pulau})}" role="button" tabindex="0" '
                f'data-fokus=\'{{"kota": "{_e(e.kota)}"}}\' title="Klik untuk fokus {_e(e.kota)}">'
                f'{ui.ikon("arrow_upward", "ep-ikon")}'
                f'<div class="ep-isi"><div class="ep-tgl">{tgl(e.mulai)}' + (f" – {tgl(e.selesai)}" if e.selesai != e.mulai else "")
                + "</div>"
                f'<div class="ep-kota">{_e(e.kota)} · {int(e.durasi_hari)} hari'
                + (f' {ui.badge("Indikatif")}' if pd.Timestamp(e.mulai).year == TAHUN_AKHIR else "") + "</div></div>"
                f'<div class="ep-puncak"><b>{angka(e.puncak_ispu, 0)}</b><span>tertinggi</span></div></div>'
                for e in terbaru.itertuples()) + "</div>")
        else:
            ui.tampil('<div class="kosong-kecil">Tidak ada episode pada filter ini</div>')

# === KOLOM KANAN ============================================================
with kanan:
    # 6. Radar sub-indeks: rata-rata lokasi terpilih ÷ kota tertinggi (periode & kategori yang sama)
    kolom = list(NAMA_SUB)
    acuan = semua.groupby("kota")[kolom].mean().max().rename(NAMA_SUB)
    nilai = df[kolom].mean().rename(NAMA_SUB)
    utama = (100 * nilai / acuan).idxmax()
    lokasi = f["kota"][0] if len(f["kota"]) == 1 else f"{len(f['kota'])} kota terpilih"
    with ui.card("radar"):
        ui.card_header(f"{utama} paling menonjol di lokasi terpilih",
                       "Rata-rata sub-indeks ISPU tiap polutan pada lokasi terpilih dibagi rata-rata kota tertinggi untuk "
                       "polutan itu (semua kota, periode & kategori yang sama).",
                       "Semakin mendekati tepi, semakin mendekati kondisi kota terburuk (tepi = 100%).")
        umum.plot(pl.radar_subindeks(nilai, acuan, lokasi), tinggi=TINGGI_RADAR, keterangan=False)

    # 7. Wilayah paling berisiko: 3–6 teratas Skor Prioritas (insights.json; jumlah baris dari penyeimbang kolom)
    #    + sparkline bulanan (data terfilter)
    skor_semua = pd.DataFrame(ins["skor_prioritas"]["kota"]).merge(W[["kota", "provinsi"]], on="kota").sort_values("peringkat")
    skor = skor_semua[skor_semua["kota"].isin(f["kota"])].head(BARIS_RISIKO).assign(pembanding=False)
    # Filter berisi lebih sedikit kota: sisa baris diisi kota peringkat nasional teratas di luar filter, diberi label
    # "pembanding nasional" (supaya kartu tidak menyisakan ruang kosong dan tetap memberi konteks).
    if len(skor) < BARIS_RISIKO:
        skor = pd.concat([skor, skor_semua[~skor_semua["kota"].isin(f["kota"])].head(BARIS_RISIKO - len(skor))
                          .assign(pembanding=True)])
    seri = semua.groupby(["kota", "tahun", "bulan"])["ispu_max"].mean()  # periode & kategori terpilih
    with ui.card("risiko"):
        ui.card_header("Wilayah paling berisiko",
                       "Skor risiko relatif dari insights.json: normalisasi min–max 4 komponen berbobot dari seluruh periode "
                       "data, ditampilkan ×100. Garis kecil = rata-rata ISPU bulanan kota itu pada data terfilter.",
                       "Skor risiko relatif 0–100 (seluruh periode data). Klik kota untuk detail.",
                       ui.badge(INS["I5"]["status_keyakinan"]))
        if len(skor):
            ui.tampil('<div class="risiko-list">' + "".join(
                ('<div class="risiko-pemisah">Pembanding nasional (di luar filter)</div>'
                 if r.pembanding and (i == 0 or not skor.iloc[i - 1]["pembanding"]) else "")
                + (f'<div class="risiko-item pembanding">' if r.pembanding else
                   f'<div class="risiko-item{umum.kelas_fokus({"kota": r.kota, "pulau": r.pulau})}" role="button" tabindex="0" '
                   f'data-fokus=\'{{"kota": "{_e(r.kota)}"}}\' data-dialog="kota" title="Klik untuk fokus & detail {_e(r.kota)}">')
                + f'<div class="avatar k-{_e(r.kelompok.lower())}">'
                f'{_e("".join(w[0] for w in r.kota.split()[:2]).upper() if len(r.kota.split()) > 1 else r.kota[:2].upper())}</div>'
                f'<div class="risiko-isi"><b title="{_e(r.kota)}">{_e(r.kota)}</b><span>{_e(r.provinsi)}</span></div>'
                f'<div class="risiko-spark">{ui.sparkline(seri.get(r.kota, pd.Series(dtype=float)).values, lebar=48, tinggi=24)}</div>'
                f'<div class="risiko-skor" data-label="Skor {_e(r.kota)}" data-value="{angka(100 * r.skor, 0)}">'
                f'<b>{angka(100 * r.skor, 0)}</b><span>peringkat {int(r.peringkat)}</span></div></div>'
                for i, r in enumerate(skor.itertuples())) + "</div>")
        else:
            ui.kosong("Tidak ada kota terpilih.")
