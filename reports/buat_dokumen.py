"""Membuat dokumen laporan dari insights.json dan data olahan. Tidak ada angka yang diketik manual.

Pemakaian (dari root proyek):  python reports/buat_dokumen.py
Menghasilkan:
- reports/ringkasan_proyek.md   (draft ringkasan maks. 3 halaman A4)
- reports/naskah_presentasi.md  (naskah 5 menit, alur demo, Q&A juri, skrip video)
- reports/ai_disclosure.md      (tabel AI Assistance Disclosure dari app/konten/ai_disclosure.json)
- blok "ringkasan data" di README.md (di antara penanda <!-- DATA:MULAI --> dan <!-- DATA:SELESAI -->)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import plots as pl  # noqa: E402
from src.analysis import angka, persen  # noqa: E402
from src.load_data import KOLOM_KONSENTRASI, KOLOM_SUBINDEKS  # noqa: E402
from src.preprocessing import BULAN_KEMARAU, NAMA_BULAN, load_processed  # noqa: E402

REPORTS = ROOT / "reports"

# ---------------------------------------------------------------------------
# Sumber angka
# ---------------------------------------------------------------------------
INS = json.loads((ROOT / "data/processed/insights.json").read_text(encoding="utf-8"))
AI = json.loads((ROOT / "app/konten/ai_disclosure.json").read_text(encoding="utf-8"))
H = load_processed("ispu_harian_clean.csv")
J = load_processed("jakarta_stasiun_clean.csv")
LOG = pd.read_csv(REPORTS / "log_preprocessing.csv")
V = INS["validasi"]
SP = INS["skor_prioritas"]
AN = INS["anomali_2026"]
KAL = INS["kalender_risiko"]


def tgl(ts) -> str:
    ts = pd.Timestamp(ts)
    return f"{ts.day} {NAMA_BULAN[ts.month]} {ts.year}"


def kpi(kode):
    return next(k for k in INS["kpi"] if k["id"] == kode)["nilai"]


def insight(kode):
    return next(i for i in INS["insight"] if i["id"] == kode)


def rekom(kode):
    return next(r for r in INS["rekomendasi"] if r["id"] == kode)


def jawaban(kode):
    return next(j for j in INS["jawaban_pertanyaan"] if j["id"] == kode)


def log_jumlah(dataset, awalan):
    m = (LOG["dataset"] == dataset) & LOG["langkah"].str.startswith(awalan)
    return int(LOG.loc[m, "baris_terdampak"].iloc[0])


def kalimat(teks: str, n: int = 1) -> str:
    """n kalimat pertama (pemisah: titik/tanda seru diikuti spasi dan huruf kapital/angka)."""
    bagian = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9(*])", teks.strip())
    return " ".join(bagian[:n])


def singkat(teks: str, batas: int = 210) -> str:
    """Kalimat panjang dipotong pada klausa ', dan ' terakhir sebelum batas karakter (isi tidak diubah)."""
    if len(teks) <= batas:
        return teks
    potong = teks[:batas].rfind(", dan ")
    return teks[:potong] + "." if potong > 0 else teks


def daftar(xs) -> str:
    xs = list(xs)
    return "–" if not xs else xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " dan " + xs[-1]


def nama_kota(sasaran):
    return [re.sub(r"\s*\(.*\)$", "", k) for k in sasaran]


# Fakta dasar (dihitung dari data)
N_BARIS, N_KOTA, N_PULAU, N_PROV = len(H), H["kota"].nunique(), H["pulau"].nunique(), H["provinsi"].nunique()
T0, T1, N_HARI = H["tanggal"].min(), H["tanggal"].max(), H["tanggal"].nunique()
TAHUN_AKHIR = int(H["tahun"].max())
BULAN_MAKS = int(H.loc[H["tahun"] == TAHUN_AKHIR, "bulan"].max())
PERIODE = pl.label_periode(BULAN_MAKS)
J_BARIS, J_STASIUN, J0, J1 = len(J), J["stasiun"].nunique(), J["tanggal"].min(), J["tanggal"].max()
DIBUANG = log_jumlah("jakarta_dlh", "buang baris tanpa ispu_max")
KOREKSI = log_jumlah("jakarta_dlh", "hitung ulang kategori")
DITURUNKAN = log_jumlah("jakarta_dlh", "parameter kritis: turunkan")
EKSTRAP = log_jumlah("utama_cams", "tandai ispu_max > 500")
kw = stats.kruskal(*[g["ispu_max"].values for _, g in H.groupby("pulau")])
EPS2 = kw.statistic / (len(H) - 1)
TOP5 = [k["kota"] for k in SP["kota"] if k["kelompok"] == "Tinggi"]
BOBOT = "; ".join(f"{SP['komponen'][k].split(' (')[0]} {angka(b, 2)}" for k, b in SP["bobot"].items())
MUSIM = INS["musim"]["pulau_konsisten"]
STABIL = INS["meta"]["periode_stabil"]
MEDIAN_NAS = kpi("median_kota")
PULAU_TERTINGGI = kpi("pulau_tertinggi")
SIAGA = KAL["bulan_siaga_per_kota"]
PUNCAK_SK = KAL["bulan_puncak_sumatera_kalimantan"]
EP = {e["periode"]: e for e in INS["episode_ekstrem"]["ringkasan"]}
TOOLS = [re.split(r"==", b)[0] for b in (ROOT / "requirements.txt").read_text(encoding="utf-8").split() if b.strip()]
JUDUL = (f"Peta Risiko Kualitas Udara Antarpulau Indonesia: Dashboard ISPU {N_KOTA} Kota "
         f"{T0.year}–{T1.year} untuk Prioritas Intervensi")
STATUS_ARTI = INS["meta"]["status_keyakinan"]
KOMP = {k["parameter"]: k for k in V["komposisi_parameter_kritis_jakarta"]}
O3_CAMS, O3_DLH = KOMP["O3"]["CAMS Jakarta (% hari)"], KOMP["O3"]["Stasiun DLH (% stasiun-hari)"]
PM25_CAMS, PM25_DLH = KOMP["PM2.5"]["CAMS Jakarta (% hari)"], KOMP["PM2.5"]["Stasiun DLH (% stasiun-hari)"]
KEMARAU = f"{pl.NAMA_BULAN_PENDEK[min(BULAN_KEMARAU)]}–{pl.NAMA_BULAN_PENDEK[max(BULAN_KEMARAU)]}"
N_HALAMAN_APP = len(list((ROOT / "app" / "halaman").glob("*.py")))
# Gambar 1 ringkasan: heatmap musiman pada periode stabil (tanpa tahun terakhir yang berstatus Indikatif),
# supaya konsisten dengan insight musiman yang dihitung pada periode yang sama.
GAMBAR_HEATMAP = REPORTS / "figures" / "11_heatmap_musiman_periode_stabil.png"

# ---------------------------------------------------------------------------
# 1. Ringkasan proyek (maks. 3 halaman A4)
# ---------------------------------------------------------------------------
ringkasan = f"""# {JUDUL}

**Nama tim:** [NAMA TIM] · **Perguruan tinggi:** [NAMA KAMPUS]
**Subtema:** Lingkungan · **Tautan dashboard:** [TAUTAN DASHBOARD]

## 1. Permasalahan dan tujuan
Polusi udara Indonesia berbeda karakter antarpulau: cenderung kronis di kota besar Jawa dan episodik saat kemarau di Sumatera–Kalimantan (sumber emisinya tidak tercakup dataset). Data stasiun belum terbuka di semua provinsi, sehingga pemda, BPBD, dan DLH sulit menentukan prioritas. **Tujuan:** memetakan ISPU {N_KOTA} kota di {N_PULAU} wilayah pulau, mengukur keandalan datanya, lalu menyusun prioritas serta rekomendasi per tipe wilayah.

## 2. Data
- **Utama:** estimasi model CAMS (Copernicus) melalui Open-Meteo, diolah menjadi ISPU menurut Permen LHK P.14/2020; {angka(N_BARIS, 0)} baris kota-hari ({N_KOTA} kota, {N_PROV} provinsi, {N_PULAU} pulau), {tgl(T0)} – {tgl(T1)}; {len(KOLOM_KONSENTRASI)} konsentrasi polutan, {len(KOLOM_SUBINDEKS)} sub-indeks, ISPU harian, parameter kritis, dan kategori.
- **Validasi:** ISPU {J_STASIUN} SPKU DLH DKI Jakarta (Satu Data Jakarta), {angka(J_BARIS, 0)} baris stasiun-hari, {tgl(J0)} – {tgl(J1)}.

## 3. Metode
1. **ISPU:** interpolasi linear tabel Permen LHK P.14/2020; ISPU harian = sub-indeks tertinggi.
2. **Preprocessing tanpa imputasi:** {DIBUANG} baris stasiun tanpa data dibuang, {KOREKSI} kategori stasiun dikoreksi (nilai asli disimpan), dan {EKSTRAP} nilai ISPU > 500 ditandai sebagai ekstrapolasi.
3. **EDA dan uji statistik:** Kruskal–Wallis antarpulau (ε² = {angka(EPS2, 2)}, efek besar) dan Mann–Whitney kemarau ({KEMARAU}) vs hujan, dengan uji sensitivitas pada data bulanan dan tanpa data {TAHUN_AKHIR}. Pembanding relatif: *median nasional* = median rata-rata ISPU {N_KOTA} kota ({angka(MEDIAN_NAS)}).
4. **Validasi:** CAMS vs rata-rata SPKU Jakarta pada {angka(V['jumlah_hari'], 0)} hari yang sama.
5. **Skor prioritas:** min–max {len(SP['bobot'])} komponen berbobot ({BOBOT}), diuji dengan bobot disamakan dan tanpa data {TAHUN_AKHIR}.

**Produk:** dashboard Streamlit {N_HALAMAN_APP} halaman dengan filter pulau, kota, tanggal, dan kategori, unduhan CSV, serta badge status keyakinan.

## 4. Visualisasi utama
| ![Heatmap musiman](figures/{GAMBAR_HEATMAP.name}) |
|---|
| Gambar 1. Pola musiman: rata-rata ISPU per kota per bulan, {STABIL} |

| ![Peta kota](figures/07_peta_kota.png) | ![Validasi bulanan](figures/10_validasi_cams_vs_dlh_bulanan.png) |
|---|---|
| Gambar 2. Peta % hari tidak sehat (CAMS) | Gambar 3. Validasi CAMS vs DLH Jakarta |

## 5. Insight utama (status keyakinan: Kuat / Sedang / Indikatif)
""" + "\n".join(
    f"{n}. **{i['judul']}** *({i['status_keyakinan']})* — {singkat(kalimat(i['teks'], 1))}"
    for n, i in enumerate(INS["insight"], 1)
) + f"""

## 6. Rekomendasi
""" + "\n".join(
    f"- **{r['wilayah']}:** {r['judul']} ({daftar(nama_kota(r['kota_sasaran'])[:3])}{', dst.' if len(r['kota_sasaran']) > 3 else ''}; "
    f"pelaksana: {daftar(r.get('pelaksana', '–').split(', ')[:2])})."
    for r in INS["rekomendasi"]
) + f"""

## 7. Keterbatasan
- **Data relatif, bukan absolut:** CAMS lebih tinggi {persen(V['bias_pct'], 1, True)} daripada stasiun Jakarta ({V['hari_tidak_sehat_cams']} vs {V['hari_tidak_sehat_dlh']} hari tidak sehat), meskipun polanya cocok (r bulanan {angka(V['r_pearson_bulanan'], 2)}).
- **Data {TAHUN_AKHIR} indikatif:** pada {AN['bulan']} {TAHUN_AKHIR}, {AN['kota_naik']} dari {AN['jumlah_kota']} kota naik serentak, termasuk wilayah bersih; perlu konfirmasi ke ISPU KLHK dan data hotspot.
- **Tanpa HC dan resolusi kasar:** ISPU dihitung dari {len(KOLOM_SUBINDEKS)} parameter; satu titik grid mewakili satu kota; validasi hanya tersedia di Jakarta.

**Tools dan deklarasi penggunaan AI.** **Tools:** Python ({', '.join(t for t in TOOLS if t not in ('streamlit', 'jupyter', 'kaleido', 'python-docx'))}), Jupyter, Streamlit. **AI:** {AI['baris'][0]['tools']} untuk kode, analisis, draf insight, dan bahasa (rincian: `ai_disclosure.md`). {AI['pernyataan']}
"""

# ---------------------------------------------------------------------------
# 2. AI disclosure
# ---------------------------------------------------------------------------
ai_md = """# AI Assistance Disclosure

| No | Tools AI | Tujuan penggunaan | Bagian karya terkait |
|---|---|---|---|
""" + "\n".join(f"| {n} | {b['tools']} | {b['tujuan']} | {b['bagian']} |" for n, b in enumerate(AI["baris"], 1)) + f"""

**Pernyataan:** {AI['pernyataan']}

> **Catatan untuk tim:** {AI['catatan_tim']}

> Sumber tabel: `app/konten/ai_disclosure.json` (tabel ini disampaikan sebagai dokumen pendamping; tidak lagi ditampilkan di dashboard).
> Ubah file JSON tersebut, lalu jalankan `python reports/buat_dokumen.py` agar dokumen ini ikut diperbarui.
"""

# ---------------------------------------------------------------------------
# 3. Naskah presentasi
# ---------------------------------------------------------------------------
i = {k: insight(k) for k in ["I1", "I2", "I3", "I4", "I5", "I6", "I7", "I8"]}
r1, r2, r3, r4 = (rekom(k) for k in ["R1", "R2", "R3", "R4"])
siaga_teks = "; ".join(f"{k}: {v}" for k, v in SIAGA.items())
naskah = f"""# Naskah Presentasi — {JUDUL}

> Semua angka di naskah ini dibuat otomatis dari `data/processed/insights.json` oleh `reports/buat_dokumen.py`.

## A. Presentasi 5 menit

**[0:00–0:40] Pembuka dan masalah**
"Kualitas udara di Indonesia tidak seragam. Di kota besar Jawa, polusinya cenderung kronis sepanjang tahun. Di Sumatera dan Kalimantan, polusi datang dalam bentuk episode saat kemarau, yang umumnya dikaitkan dengan asap karhutla. Masalahnya, data stasiun belum terbuka di semua provinsi, sehingga sulit membandingkan wilayah dan menentukan prioritas. Dashboard kami menjawab pertanyaan: wilayah mana yang paling berisiko, kapan, karena polutan apa, dan apa yang harus dilakukan."

**[0:40–1:30] Data dan kejujuran data**
"Kami memakai {angka(N_BARIS, 0)} data harian ISPU dari {N_KOTA} kota di {N_PULAU} wilayah pulau, {tgl(T0)} sampai {tgl(T1)}. Datanya berasal dari estimasi model CAMS, karena itulah satu-satunya sumber yang konsisten untuk semua kota. Karena ini estimasi, kami memvalidasinya dengan {J_STASIUN} stasiun resmi DLH Jakarta. Hasilnya: polanya cocok, dengan korelasi bulanan {angka(V['r_pearson_bulanan'], 2)}, tetapi angkanya {persen(V['bias_pct'], 1, True)} lebih tinggi. CAMS menghitung {V['hari_tidak_sehat_cams']} hari tidak sehat di Jakarta, sedangkan stasiun hanya {V['hari_tidak_sehat_dlh']}. Karena itu, kami menyajikan semua insight sebagai perbandingan relatif, dan setiap insight diberi status keyakinan: Kuat, Sedang, atau Indikatif."

**[1:30–3:30] Insight utama**
1. "{i['I1']['judul']}. {kalimat(i['I1']['teks'], 1)}" — status {i['I1']['status_keyakinan']}.
2. "{i['I2']['judul']}. {kalimat(i['I2']['teks'], 1)}" — status {i['I2']['status_keyakinan']}. Efek musim ini konsisten di {daftar(MUSIM)}.
3. "{i['I4']['judul']}. {kalimat(i['I4']['teks'], 1)}" — status {i['I4']['status_keyakinan']}.
4. "{i['I5']['judul']}: {daftar(TOP5)}." — status {i['I5']['status_keyakinan']}.
5. "{i['I6']['judul']}. {kalimat(i['I6']['teks'], 1)} Karena itu, kami memberinya status {i['I6']['status_keyakinan']} dan tidak mengklaim penyebabnya."

**[3:30–4:30] Rekomendasi**
- **{r1['wilayah']}:** {r1['judul']}. {kalimat(r1['aksi'][0], 2)} Pelaksana: {r1['pelaksana']}.
- **{r2['wilayah']}:** {r2['judul']} ({siaga_teks}). Pelaksana: {r2['pelaksana']}.
- **{r3['wilayah']}:** {r3['judul']}. Pelaksana: {r3['pelaksana']}.
- **{r4['wilayah']}:** {r4['judul']}. Pelaksana: {r4['pelaksana']}.

**[4:30–5:00] Penutup**
"Dashboard ini bukan pengganti stasiun pemantau. Fungsinya adalah alat perencanaan yang jujur tentang batas datanya. Dengan data stasiun yang lebih terbuka, peta risiko ini bisa dikalibrasi menjadi lebih akurat. Terima kasih."

## B. Alur demo 3 menit

| Waktu | Halaman | Yang diklik / ditunjukkan | Pesan |
|---|---|---|---|
| 0:00–0:25 | Beranda | Hero (gauge kategori rata-rata ISPU), kartu "Paling tercemar" | Data relatif; bias {persen(V['bias_pct'], 1, True)} |
| 0:25–0:50 | Beranda | Klik tile pulau **Sumatera**, lalu klik lagi untuk kembali ke semua pulau; kartu "Wilayah paling berisiko"; tautan "Lihat kapan terjadi" | {daftar(TOP5)} = prioritas Tinggi |
| 0:50–1:35 | Waktu Rawan | Klik sel heatmap (mis. Palembang · Okt) → grafik bulanan & kalender ikut menyorot; sakelar "Sertakan {TAHUN_AKHIR}"; kartu Jambi {TAHUN_AKHIR} (Indikatif) | Puncak {daftar(PUNCAK_SK)}; bulan siaga per kota |
| 1:35–2:00 | Kondisi Udara & Polutan Kritis | Distribusi kategori per kota; antartahun {PERIODE}; donut parameter kritis; pilih kota **Jakarta** di korelasi | PM2.5 dominan; O3 perlu konfirmasi |
| 2:00–2:30 | Wilayah Prioritas → Tentang & Insight | Daftar & tabel skor, uji sensitivitas; lalu 3 insight utama (badge Kuat) dan 2 rekomendasi | Badge keyakinan; rekomendasi per wilayah |
| 2:30–3:00 | Lokasi & Validasi Data | Tab "Titik kota / Peta panas", tombol "Lihat seluruh Indonesia", kotak "Cara membaca" + kartu validasi | {V['hari_tidak_sehat_cams']} vs {V['hari_tidak_sehat_dlh']} hari; faktor {angka(V['faktor_khusus_jakarta'], 2)} hanya Jakarta |

*Sebelum demo: klik "Atur ulang filter" di sidebar.*

## C. Perkiraan pertanyaan juri

1. **Mengapa memakai data model CAMS, bukan data stasiun?**
   Data stasiun terbuka hanya kami temukan untuk Jakarta ({J_STASIUN} SPKU). CAMS menyediakan data yang konsisten untuk {N_KOTA} kota, sehingga perbandingan antarwilayah adil. Keterbatasannya kami ukur dan tampilkan.
2. **Seberapa valid data CAMS?**
   Polanya valid: korelasi bulanan {angka(V['r_pearson_bulanan'], 2)} dan harian {angka(V['r_pearson_harian'], 2)}, dari {angka(V['jumlah_hari'], 0)} hari. Angka absolutnya terlalu tinggi ({persen(V['bias_pct'], 1, True)}; {V['hari_tidak_sehat_cams']} vs {V['hari_tidak_sehat_dlh']} hari tidak sehat), dan kategorinya hanya sama pada {persen(V['pct_kategori_sama'])} hari. Karena itu kami memakai peringkat dan rasio, bukan jumlah hari mutlak.
3. **Apakah lonjakan {TAHUN_AKHIR} nyata?**
   Belum bisa dipastikan. Pada {AN['bulan']} {TAHUN_AKHIR}, {AN['kota_naik']} dari {AN['jumlah_kota']} kota naik ≥ {angka(AN['ambang_naik'], 1)}× dibanding rata-rata {STABIL}, termasuk {AN['kota_bersih_naik']} kota di wilayah yang biasanya bersih. Kenaikan serentak seperti ini bisa berasal dari episode asap regional, tetapi juga dari perubahan input model. Statusnya Indikatif, dan kami merekomendasikan pengecekan ke ISPU KLHK serta data hotspot (SiPongi/NASA FIRMS).
4. **Mengapa bias Jakarta tidak dipakai untuk mengoreksi semua kota?**
   Faktor {angka(V['faktor_khusus_jakarta'], 2)} hanya terukur di Jakarta. Bias di kota lain tidak diketahui, sehingga menerapkannya sama saja dengan mengarang data. Di Jakarta sendiri, penskalaan menurunkan % hari tidak sehat dari {persen(V['pct_hari_tidak_sehat_cams_jakarta'])} ke {persen(V['pct_hari_tidak_sehat_cams_diskalakan_jakarta'])}, tetapi angkanya masih di atas stasiun ({persen(V['pct_hari_tidak_sehat_dlh_jakarta'])}).
5. **Bagaimana skor prioritas dihitung, dan apakah stabil?**
   Skor memakai normalisasi min–max {len(SP['bobot'])} komponen ({BOBOT}). Tanpa data {TAHUN_AKHIR}, lima teratas {'sama' if not SP['sensitivitas']['tanpa_2026']['perbedaan_top5'] else 'berubah'} (ρ = {angka(SP['sensitivitas']['tanpa_2026']['rho_peringkat'], 2)}). Dengan bobot disamakan, ρ = {angka(SP['sensitivitas']['bobot_disamakan']['rho_peringkat'], 2)}, dan kota yang bergeser: {daftar(SP['sensitivitas']['bobot_disamakan']['perbedaan_top5']) if SP['sensitivitas']['bobot_disamakan']['perbedaan_top5'] else 'tidak ada'}.
6. **Mengapa tidak ada HC, dan apa dampaknya?**
   CAMS tidak menyediakan HC, sehingga ISPU dihitung dari {len(KOLOM_SUBINDEKS)} parameter. ISPU bisa sedikit lebih rendah pada hari ketika HC seharusnya menjadi parameter kritis. Data stasiun DLH Jakarta yang kami pakai juga hanya memuat {len(KOLOM_SUBINDEKS)} sub-indeks tanpa HC, jadi perbandingan validasinya setara.
7. **Apa bukti bahwa musim kemarau lebih berbahaya?**
   Uji Mann–Whitney menunjukkan kemarau lebih tinggi secara konsisten di {daftar(MUSIM)}, dan hasil ini bertahan saat diuji pada data bulanan maupun tanpa data {TAHUN_AKHIR}. Karena data harian saling berkorelasi, kami lebih bertumpu pada ukuran efek daripada p-value.
8. **Mengapa O3 tidak dijadikan prioritas?**
   Di Jakarta, CAMS menandai O3 sebagai polutan kritis pada {persen(O3_CAMS)} hari, sedangkan stasiun hanya {persen(O3_DLH)}. Karena itu peran O3 kami beri status Indikatif. PM2.5 dominan di CAMS ({persen(PM25_CAMS)}) maupun di stasiun ({persen(PM25_DLH)}).
9. **{i['I8']['judul']} — apakah ini bisa dipercaya?**
   Status {i['I8']['status_keyakinan']}. Di Jakarta, tren CAMS (perubahan {persen(V['ubah_cams_pct'], 1, True)}) dan tren stasiun ({persen(V['ubah_dlh_pct'], 1, True)}) {V['deskripsi_tren']}. Kenaikan di kota lain belum bisa divalidasi, jadi kami menyarankan pengecekan ke SPKU setempat.
10. **Bagaimana dashboard ini dipakai pengambil keputusan?**
   DLH dan pemerintah kota memakai skor prioritas dan peringkat relatif. BPBD dan Satgas Karhutla memakai kalender risiko dan bulan siaga ({siaga_teks}). Data hasil filter bisa diunduh sebagai CSV.

## D. Skrip video demo (± 4 menit)

| Waktu | Layar | Narasi |
|---|---|---|
| 0:00–0:20 | Beranda (hero) | Perkenalan tim dan pertanyaan kunci: bagaimana kualitas udara antarpulau Indonesia? |
| 0:20–0:50 | Beranda: kartu "Paling tercemar" & hari Berbahaya | Data {N_KOTA} kota, {angka(N_BARIS, 0)} data harian; CAMS dicek terhadap stasiun ({persen(V['bias_pct'], 1, True)}); semua insight bersifat relatif. |
| 0:50–1:30 | Waktu Rawan (klik sel heatmap) | Kapan udara paling berbahaya; kemarau disorot; kalender risiko (warna penuh vs garis tepi); bulan siaga per kota. Sebut bahwa {TAHUN_AKHIR} berstatus Indikatif. |
| 1:30–2:05 | Kondisi Udara & Polutan Kritis | Seberapa sering tidak sehat (estimasi CAMS); PM2.5 dominan; korelasi di dalam kota rendah–sedang; catatan O3. |
| 2:05–2:45 | Wilayah Prioritas | Rasio terhadap median nasional ({angka(MEDIAN_NAS)}); {PULAU_TERTINGGI} tertinggi; kelompok prioritas Tinggi: {daftar(TOP5)}; badge status; rekomendasi per wilayah. |
| 2:45–3:30 | Lokasi & Validasi Data | Peta titik/peta panas; pola bulanan cocok, angka absolut lebih tinggi; {V['hari_tidak_sehat_cams']} vs {V['hari_tidak_sehat_dlh']} hari; faktor {angka(V['faktor_khusus_jakarta'], 2)} hanya untuk Jakarta. |
| 3:30–4:00 | Lokasi & Validasi Data (bagian bawah) → Tentang & Insight | Keterbatasan; lalu permasalahan, tujuan, dataset, 3 insight utama, 2 rekomendasi, dan sumber data. Penutup. |

*Tips rekam: resolusi 1920×1080, zoom browser 90%, sidebar terbuka, kursor diperbesar; rekam per adegan lalu gabungkan.*
"""

# ---------------------------------------------------------------------------
# 4. Blok data README
# ---------------------------------------------------------------------------
blok_readme = f"""<!-- DATA:MULAI -->
| Ringkasan | Nilai |
|---|---|
| Dataset utama | {angka(N_BARIS, 0)} baris kota-hari · {N_KOTA} kota · {N_PROV} provinsi · {N_PULAU} pulau · {tgl(T0)} – {tgl(T1)} |
| Dataset validasi | {angka(J_BARIS, 0)} baris stasiun-hari · {J_STASIUN} SPKU DLH Jakarta · {tgl(J0)} – {tgl(J1)} |
| Validasi CAMS vs stasiun | r bulanan {angka(V['r_pearson_bulanan'], 2)} · r harian {angka(V['r_pearson_harian'], 2)} · bias {persen(V['bias_pct'], 1, True)} · {V['hari_tidak_sehat_cams']} vs {V['hari_tidak_sehat_dlh']} hari tidak sehat |
| Prioritas Tinggi | {daftar(TOP5)} |
| Insight / rekomendasi | {len(INS['insight'])} insight (berstatus keyakinan) · {len(INS['rekomendasi'])} rekomendasi |
<!-- DATA:SELESAI -->"""


def tulis(path: Path, teks: str):
    path.write_text(teks, encoding="utf-8")
    print(f"Tersimpan: {path.relative_to(ROOT)} ({len(teks.split())} kata)")


if __name__ == "__main__":
    fig_heat = pl.heatmap_kota_bulan(H[H["tahun"] < TAHUN_AKHIR], zmaks=150)
    pl.simpan_png(fig_heat, GAMBAR_HEATMAP)
    print(f"Tersimpan: {GAMBAR_HEATMAP.relative_to(ROOT)} (heatmap {STABIL}, tanpa {TAHUN_AKHIR})")
    tulis(REPORTS / "ringkasan_proyek.md", ringkasan)
    tulis(REPORTS / "ai_disclosure.md", ai_md)
    tulis(REPORTS / "naskah_presentasi.md", naskah)
    readme = ROOT / "README.md"
    isi = readme.read_text(encoding="utf-8")
    baru, n = re.subn(r"<!-- DATA:MULAI -->.*?<!-- DATA:SELESAI -->", lambda m: blok_readme, isi, flags=re.S)
    if n == 1:
        readme.write_text(baru, encoding="utf-8")
        print("README.md: blok data diperbarui")
    else:
        print("README.md: penanda <!-- DATA:MULAI --> tidak ditemukan, blok data tidak ditulis")
