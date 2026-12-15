"""Beranda — Bagaimana kualitas udara antarpulau Indonesia?

Susunan (konsep "Vinora", warna tema dashboard):
  hero lebar penuh → bar atas (components/toolbar.py: logo · pencarian · reset filter · tim)
  → SATU st.columns([2, 1]) di container `beranda_grid`:
      kiri (2/3) : peta satelit dengan elemen kaca mengambang (components/floating_map.py)
                   → st.columns([1.2, 1.2]): Pulau (components/island_explorer.py) | tren bulanan
      kanan (1/3): [Paling tercemar | hari Berbahaya] · radar sub-indeks · episode ekstrem terbaru · wilayah paling berisiko
  768–1099 px: peta lebar penuh → kartu kanan dalam grid 2 kolom → Pulau + tren; < 768 px: satu kolom (theme.css).
Isi kartu sama dengan versi sebelumnya; semua angka dihitung dari data/processed/ (data terfilter sidebar) dan
insights.json; tidak ada perhitungan baru.
"""
import pandas as pd
import streamlit as st

import umum
from components import floating_map, island_explorer, toolbar, ui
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

# Menu halaman di sidebar disembunyikan HANYA di Beranda (peta punya menu ikon sendiri). Elemen tautannya tetap ada di
# DOM karena menu ikon peta mengkliknya; gaya ini hilang otomatis saat pindah ke halaman lain.
ui.tampil('<style>[data-testid="stSidebarNav"], [data-testid="stSidebarNavSeparator"] { display: none !important; }</style>')


def tgl(ts) -> str:
    ts = pd.Timestamp(ts)
    return f"{ts.day} {NB[ts.month]} {ts.year}"


# ---------------------------------------------------------------------------
# Hero (lebar penuh) + bar atas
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
toolbar.tampilkan()
if umum.cek_kosong(df):
    st.stop()

# Data bersama: ringkasan kota terfilter; data semua pulau (periode & kategori terpilih) untuk tile, peta & acuan radar
ring = umum.ringkasan_terfilter()
semua = umum.saring(tuple(SEMUA_PULAU), tuple(W["kota"]), f["mulai"], f["selesai"], f["kategori"])
top = ring.sort_values("rata2_ispu", ascending=False).iloc[0]

# Daftar episode (urut terbaru) & ranking risiko: dipakai kartu dan penyeimbang tinggi di bawah
EP_URUT = umum.muat_episode()
EP_URUT = EP_URUT[EP_URUT["kota"].isin(f["kota"]) & (EP_URUT["selesai"] >= f["mulai"]) & (EP_URUT["mulai"] <= f["selesai"])] \
    .sort_values(["mulai", "puncak_ispu"], ascending=[False, False])
SKOR_SEMUA = pd.DataFrame(ins["skor_prioritas"]["kota"]).merge(W[["kota", "provinsi"]], on="kota").sort_values("peringkat")


def skor_risiko(n: int) -> pd.DataFrame:
    """n teratas di filter; kurang dari n → diisi kota peringkat nasional teratas di luar filter ("pembanding nasional",
    supaya kartu tidak menyisakan ruang kosong dan tetap memberi konteks)."""
    skor = SKOR_SEMUA[SKOR_SEMUA["kota"].isin(f["kota"])].head(n).assign(pembanding=False)
    if len(skor) < n:
        skor = pd.concat([skor, SKOR_SEMUA[~SKOR_SEMUA["kota"].isin(f["kota"])].head(n - len(skor)).assign(pembanding=True)])
    return skor


# ---------------------------------------------------------------------------
# Penyeimbang tinggi (dikalibrasi pada 1440 px: kolom kiri 2/3, kanan 1/3; tinggi elemen terukur):
#   kiri  = peta + 18 + baris bawah (grafik tren mengikuti perkiraan tinggi kartu Pulau → kedua kartu sejajar)
#   kanan = kartu mini 271 + radar (140 + grafik) + episode (117 + daftar) + risiko (148 + daftar) + 3 × 18
# Dicari kombinasi dengan daftar sepanjang mungkin (maks. 3 item; ranking risiko dipertahankan 3 lebih dulu karena dicek
# reports/cek_konsistensi.py) lalu peta 440–560 px & radar 200–340 px, supaya selisih dasar kolom ≤ 35 px.
# Kartu terakhir tiap kolom tetap meregang (theme.css) untuk sisa selisih kecil.
# Pada lebar < 1036 px kolom tidak berdampingan (theme.css), sehingga nilai ini hanya memengaruhi tinggi elemen.
# ---------------------------------------------------------------------------
def _tinggi_episode(n: int) -> int:
    d = EP_URUT.head(n)  # item dengan chip Indikatif turun ke 2 baris (93 px), lainnya 69 px; jarak 8 px
    return 50 if d.empty else sum(93 if pd.Timestamp(m).year == TAHUN_AKHIR else 69 for m in d["mulai"]) + 8 * (len(d) - 1)


def _tinggi_risiko(n: int) -> int:
    s = skor_risiko(n)  # 65 px per kota (terakhir 55 px) + pemisah "pembanding nasional" ±30 px
    return 40 if s.empty else 65 * len(s) - 10 + (30 if s["pembanding"].any() else 0)


TINGGI_PULAU = 373 + island_explorer.perkiraan_tambahan_tinggi(df, semua, TAHUN_AKHIR)
TINGGI_TREN = int(min(460, max(200, TINGGI_PULAU - 283)))
BAWAH = max(TINGGI_PULAU, TINGGI_TREN + 283)
pilihan = []
for n_ep, n_rk in [(3, 3), (2, 3), (1, 3), (3, 2), (2, 2), (1, 2), (2, 1), (1, 1)]:
    kanan_tanpa_radar = 730 + _tinggi_episode(n_ep) + _tinggi_risiko(n_rk)
    radar = int(min(340, max(200, 440 + 20 + BAWAH - kanan_tanpa_radar)))
    peta = int(min(560, max(440, kanan_tanpa_radar + radar - 20 - BAWAH)))
    selisih = abs(peta + 20 + BAWAH - (kanan_tanpa_radar + radar))
    pilihan.append((selisih, n_ep, n_rk, peta, radar))
    if selisih <= 35:
        break
_, N_EPISODE, N_RISIKO, TINGGI_PETA, TINGGI_RADAR = pilihan[-1] if pilihan[-1][0] <= 35 else min(pilihan)


# ---------------------------------------------------------------------------
# Kartu (isi sama dengan layout sebelumnya)
# ---------------------------------------------------------------------------
def kartu_tercemar() -> None:
    """Paling tercemar (latar aksen muda, tanpa grafik)."""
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


def kartu_hitung() -> None:
    """Hitungan hari Berbahaya (gradien aksen, teks putih)."""
    n_bhy = int((df["ispu_max"] > BATAS_BERBAHAYA).sum())
    with ui.card("hitung"):
        ui.tampil(
            f'<div class="hitung">{ui.ikon("local_fire_department", "hitung-ikon")}'
            f'<div><div class="hitung-angka" data-label="Hari Berbahaya di lokasi terpilih" data-value="{angka(n_bhy, 0)}">'
            f'{angka(n_bhy, 0)}</div><div class="hitung-teks">hari kategori Berbahaya di lokasi terpilih</div></div></div>'
            f'<div class="hitung-catatan" title="Kota-hari dengan ISPU > {BATAS_BERBAHAYA}; sebagian nilai > 500 adalah hasil '
            f'ekstrapolasi tabel Permen LHK P.14/2020.">{LABEL_CAMS}</div>')
        st.page_link("halaman/waktu_rawan.py", label="LIHAT KAPAN TERJADI →")


def kartu_tren() -> None:
    """Tren bulanan + paragraf kemarau ÷ hujan."""
    bulanan = umum.agregat_terfilter(["tahun", "bulan"])
    pk = bulanan.loc[bulanan["rata2_ispu"].idxmax()]
    th_pk = int(pk["tahun"])
    with ui.card("tren"):
        ui.card_header(f"ISPU tertinggi pada {NB[int(pk['bulan'])]} {th_pk}: {angka(pk['rata2_ispu'])}",
                       f"Rata-rata ispu_max semua kota terpilih per bulan; {LABEL_CAMS}. Area abu-abu = {TAHUN_AKHIR} "
                       "(Indikatif, perlu konfirmasi sumber eksternal).",
                       "Rata-rata bulanan di lokasi terpilih. Garis putus-putus menandai batas Tidak Sehat (ISPU 100).",
                       ui.badge("Indikatif") if th_pk == TAHUN_AKHIR else "")
        fig = pl.tren_ringkas(bulanan, tahun_indikatif=TAHUN_AKHIR)
        # Kartu tren kini setengah lebar kolom kiri (±300 px): label sumbu-x per 12 bulan & tidak diputar (hanya tampilan)
        tv, tt = fig.layout.xaxis.tickvals, fig.layout.xaxis.ticktext
        if tv and len(tv) > 5:
            fig.update_xaxes(tickvals=tv[::2], ticktext=tt[::2])
        fig.update_xaxes(tickangle=0)
        umum.plot(fig, tinggi=TINGGI_TREN, keterangan=False)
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


def kartu_radar() -> None:
    """Radar sub-indeks: rata-rata lokasi terpilih ÷ kota tertinggi (periode & kategori yang sama)."""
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


def kartu_episode() -> None:
    """Episode ekstrem terbaru (episode_ekstrem.csv, disaring menurut kota & rentang tanggal; maks. 3).

    Tiga item selalu dirender; pada tata letak berdampingan (lebar grid ≥ 1036 px) item setelah N_EPISODE disembunyikan
    lewat CSS (.lebih-dari-n) dan subjudul menyebut jumlah yang tampil. Pada tata letak bertumpuk semua item tampil."""
    terbaru = EP_URUT.head(3)
    jumlah = {1: "Satu", 2: "Dua", 3: "Tiga"}
    info = (f"Episode = rangkaian hari berurutan dengan ISPU > {AMBANG_EP:g} di satu kota (minimal 1 hari), dari "
            f"data/processed/episode_ekstrem.csv; {LABEL_CAMS}. Episode {TAHUN_AKHIR} berstatus Indikatif.")
    awal = f"Episode = ISPU > {AMBANG_EP:g} pada hari berurutan di satu kota."
    with ui.card("episode"):
        # Header berstruktur sama dengan ui.card_header; angka jumlah berganti mengikuti tata letak (CSS .jml-*)
        n_semua = jumlah[max(len(terbaru), 1)]
        n_tampil = jumlah[max(min(len(terbaru), N_EPISODE), 1)]
        ui.tampil(f'<div class="card-head"><div class="card-teks"><div class="card-judul" title="Episode ekstrem terbaru">'
                  f'Episode ekstrem terbaru</div><div class="card-sub" title="{_e(awal)} {n_semua} yang paling baru.">{_e(awal)} '
                  f'<span class="jml-semua">{n_semua}</span><span class="jml-tampil">{n_tampil}</span> yang paling baru.</div></div>'
                  f'<div class="card-kanan"><span class="info" tabindex="0" aria-label="Metode">i<span class="tip">{_e(info)}'
                  '</span></span></div></div>')
        if len(terbaru):
            ui.tampil('<div class="ep-list">' + "".join(
                f'<div class="ep-item{umum.kelas_fokus({"kota": e.kota, "pulau": e.pulau})}'
                f'{" lebih-dari-n" if i >= N_EPISODE else ""}" role="button" tabindex="0" '
                f'data-fokus=\'{{"kota": "{_e(e.kota)}"}}\' title="Klik untuk fokus {_e(e.kota)}">'
                f'{ui.ikon("arrow_upward", "ep-ikon")}'
                f'<div class="ep-isi"><div class="ep-tgl">{tgl(e.mulai)}' + (f" – {tgl(e.selesai)}" if e.selesai != e.mulai else "")
                + "</div>"
                f'<div class="ep-kota">{_e(e.kota)} · {int(e.durasi_hari)} hari'
                + (f' {ui.badge("Indikatif")}' if pd.Timestamp(e.mulai).year == TAHUN_AKHIR else "") + "</div></div>"
                f'<div class="ep-puncak"><b>{angka(e.puncak_ispu, 0)}</b><span>tertinggi</span></div></div>'
                for i, e in enumerate(terbaru.itertuples())) + "</div>")
        else:
            ui.tampil('<div class="kosong-kecil">Tidak ada episode pada filter ini</div>')


def kartu_risiko() -> None:
    """Wilayah paling berisiko: 3 teratas Skor Prioritas (insights.json) + sparkline bulanan (data terfilter).
    Baris setelah N_RISIKO disembunyikan hanya pada tata letak berdampingan (CSS .lebih-dari-n)."""
    skor = skor_risiko(3)
    seri = semua.groupby(["kota", "tahun", "bulan"])["ispu_max"].mean()  # periode & kategori terpilih
    with ui.card("risiko"):
        ui.card_header("Wilayah paling berisiko",
                       "Skor risiko relatif dari insights.json: normalisasi min–max 4 komponen berbobot dari seluruh periode "
                       "data, ditampilkan ×100. Garis kecil = rata-rata ISPU bulanan kota itu pada data terfilter.",
                       "Skor risiko relatif 0–100 (seluruh periode data). Klik kota untuk detail.",
                       ui.badge(INS["I5"]["status_keyakinan"]))
        if len(skor):
            ui.tampil('<div class="risiko-list">' + "".join(
                (f'<div class="risiko-pemisah{" lebih-dari-n" if i >= N_RISIKO else ""}">Pembanding nasional (di luar filter)</div>'
                 if r.pembanding and (i == 0 or not skor.iloc[i - 1]["pembanding"]) else "")
                + (f'<div class="risiko-item pembanding{" lebih-dari-n" if i >= N_RISIKO else ""}">' if r.pembanding else
                   f'<div class="risiko-item{umum.kelas_fokus({"kota": r.kota, "pulau": r.pulau})}'
                   f'{" lebih-dari-n" if i >= N_RISIKO else ""}" role="button" tabindex="0" '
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


# ---------------------------------------------------------------------------
# Grid utama: SATU st.columns([2, 1])
# ---------------------------------------------------------------------------
kiri, kanan = st.container(key="beranda_grid").columns([2, 1], gap="medium")

with kiri:
    # A. Peta dengan elemen mengambang
    floating_map.tampilkan(df, semua, top["kota"], TAHUN_AKHIR, tinggi=TINGGI_PETA)
    # B. Di bawah peta: Pulau | tren bulanan
    with st.container(key="kiri_bawah"):
        k_pulau, k_tren = st.columns([1.2, 1.2], gap="medium")
        with k_pulau:
            island_explorer.tampilkan(df, semua, TAHUN_AKHIR)
        with k_tren:
            kartu_tren()

with kanan:
    # C. Dua kartu mini berdampingan
    with st.container(key="mini_kpi"):
        m1, m2 = st.columns(2, gap="small")
        with m1:
            kartu_tercemar()
        with m2:
            kartu_hitung()
    # D–F
    kartu_radar()
    kartu_episode()
    kartu_risiko()
