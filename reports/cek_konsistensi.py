"""Verifikasi konsistensi angka: dokumen & dashboard terhadap insights.json / output kode.

Pemakaian (dari root proyek):  python reports/cek_konsistensi.py
1. Setiap angka di ringkasan, naskah, AI disclosure, dan README dicocokkan dengan kumpulan angka yang
   berasal dari insights.json + fakta yang dihitung dari data (reports/buat_dokumen.py). Angka struktural
   (nomor bagian, tahun, durasi menit, ukuran font, dsb.) dikecualikan secara eksplisit.
2. Poin wajib (bias, 517 vs 62, status Indikatif, HC) harus muncul di dokumen.
3. Dashboard: app.py dijalankan (AppTest, tanpa exception); nilai Ringkasan (paling tercemar, hari Berbahaya, 3 skor
   prioritas) dan metrik Validasi Data yang TAMPIL (dihitung app.js) dibaca dengan Playwright lalu dibandingkan
   dengan insights.json. Tanpa Playwright bagian ini dilewati dengan peringatan.
Keluar dengan kode 1 jika ada ketidakcocokan.
"""
from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.analysis import angka, persen  # noqa: E402

# Fakta dari skrip pembuat dokumen (tanpa menulis file)
spec = importlib.util.spec_from_file_location("buat_dokumen", ROOT / "reports" / "buat_dokumen.py")
bd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bd)
INS = bd.INS

# ---------------------------------------------------------------------------
# Kumpulan angka yang sah
# ---------------------------------------------------------------------------
SAH: set[str] = set()


def tambah_angka(v):
    if isinstance(v, bool):
        return
    if isinstance(v, (int, float)):
        for d in range(0, 4):
            SAH.add(angka(abs(v), d))
        if float(v).is_integer():
            SAH.add(str(int(abs(v))))
    elif isinstance(v, str):
        for t in re.findall(r"\d+(?:[.,]\d+)*", v):
            SAH.add(t)
    elif isinstance(v, dict):
        for x in v.values():
            tambah_angka(x)
    elif isinstance(v, (list, tuple)):
        for x in v:
            tambah_angka(x)


tambah_angka(INS)
tambah_angka(bd.AI)
for nama in dir(bd):  # fakta numerik & teks yang dihitung di buat_dokumen.py
    if nama.isupper():
        tambah_angka(getattr(bd, nama))
for ts in [bd.T0, bd.T1, bd.J0, bd.J1]:
    SAH.update({str(ts.day), str(ts.year)})

# Batas kategori ISPU dari konstanta kode (Permen LHK P.14/2020), mis. 0–50, 51–100, 101–200
from src.preprocessing import BATAS_KATEGORI  # noqa: E402
for b in BATAS_KATEGORI[1:-1]:
    SAH.update({str(int(b)), str(int(b) + 1)})

# Angka struktural yang memang bukan data: nomor bagian/bulan (0–12), nomor peraturan, resolusi video,
# zoom browser, spasi 1,5, versi Python di README
STRUKTURAL = {str(n) for n in range(0, 13)} | {"2020", "14", "1920", "1080", "90", "1,5", "3.11", "3.12", "3.13"}


def bersihkan(teks: str) -> str:
    teks = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", teks)          # tautan gambar
    teks = re.sub(r"`[^`]*`", " ", teks)                         # nama file / kode
    teks = re.sub(r"https?://\S+", " ", teks)                    # URL
    teks = re.sub(r"\d+:\d{2}", " ", teks)                       # penanda waktu 0:40
    teks = re.sub(r"P\.\d+/\d{4}", " ", teks)                    # nomor peraturan
    teks = re.sub(r"P\.\d+/MENLHK/SETJEN/KUM\.\d+/\d+/\d{4}", " ", teks)
    teks = re.sub(r"\b(PM2\.5|PM10|SO2|NO2|O3|DKI\d)\b", " ", teks)  # nama polutan / stasiun
    teks = re.sub(r"<!--.*?-->", " ", teks)
    return teks


def cek_dokumen(path: Path) -> list[str]:
    masalah = []
    teks = path.read_text(encoding="utf-8")
    for no, baris in enumerate(teks.splitlines(), 1):
        for m in re.finditer(r"(?<![\w])\d+(?:[.,]\d+)*", bersihkan(baris)):
            t = m.group().rstrip(".,")
            if t in SAH or t in STRUKTURAL:
                continue
            masalah.append(f"{path.relative_to(ROOT)}:{no}: angka '{t}' tidak ditemukan di insights.json/output kode → "
                           f"…{baris.strip()[:110]}…")
    return masalah


DOKUMEN = [ROOT / "reports" / f for f in ["ringkasan_proyek.md", "naskah_presentasi.md", "ai_disclosure.md"]] + [ROOT / "README.md"]
masalah = []
for d in DOKUMEN:
    masalah += cek_dokumen(d)

# ---------------------------------------------------------------------------
# Poin wajib
# ---------------------------------------------------------------------------
V = INS["validasi"]
WAJIB = {
    "bias": persen(V["bias_pct"], 1, True),
    "hari tidak sehat CAMS": str(V["hari_tidak_sehat_cams"]),
    "hari tidak sehat stasiun": str(V["hari_tidak_sehat_dlh"]),
    "korelasi bulanan": angka(V["r_pearson_bulanan"], 2),
    "status Indikatif": "Indikatif",
    "tanpa HC": "HC",
}
for f in ["ringkasan_proyek.md", "naskah_presentasi.md"]:
    isi = (ROOT / "reports" / f).read_text(encoding="utf-8")
    for nama, nilai in WAJIB.items():
        if nilai not in isi:
            masalah.append(f"reports/{f}: poin wajib '{nama}' ({nilai}) tidak ditemukan")

# Status keyakinan: judul + status setiap insight harus sama persis dengan insights.json
ringkasan_md = (ROOT / "reports" / "ringkasan_proyek.md").read_text(encoding="utf-8")
naskah_md = (ROOT / "reports" / "naskah_presentasi.md").read_text(encoding="utf-8")
n_status = 0
for i in INS["insight"]:
    if f"**{i['judul']}** *({i['status_keyakinan']})*" not in ringkasan_md:
        masalah.append(f"ringkasan_proyek.md: insight {i['id']} tidak tertulis dengan status '{i['status_keyakinan']}'")
    n_status += 1
    for m in re.finditer(re.escape(i["judul"]) + r"[^\n]*?status (Kuat|Sedang|Indikatif)", naskah_md):
        n_status += 1
        if not i["status_keyakinan"].startswith(m.group(1)):
            masalah.append(f"naskah_presentasi.md: status {i['id']} tertulis {m.group(1)}, insights.json {i['status_keyakinan']}")
# Istilah yang dilarang/diganti setelah review juri (klaim sumber emisi tanpa data)
for f, isi in [("ringkasan_proyek.md", ringkasan_md), ("naskah_presentasi.md", naskah_md)]:
    for frasa in ["dari transportasi dan industri", "polusinya kronis dari"]:
        if frasa in isi:
            masalah.append(f"{f}: frasa klaim sumber emisi tanpa data '{frasa}'")

# ---------------------------------------------------------------------------
# Dashboard
# Tampilan Vinora menghitung angka di JavaScript (app/static/vinora/app.js) dari JSON app/vinora_data.py, jadi angka
# yang TAMPIL dibaca dari dokumen HTML yang sama dengan yang dikirim app.py, dibuka di browser tanpa kepala (Playwright).
# Setiap angka penting diberi atribut data-label/data-value. Selain itu app.py dijalankan dengan AppTest (tanpa exception).
# ---------------------------------------------------------------------------
import logging  # noqa: E402
import tempfile  # noqa: E402

logging.getLogger("streamlit").setLevel(logging.ERROR)  # modul app diimpor di luar runtime → abaikan peringatan cache
from streamlit.testing.v1 import AppTest  # noqa: E402

sys.path.insert(0, str(ROOT / "app"))
for _log in ("streamlit", "streamlit.runtime.caching.cache_data_api", "streamlit.runtime.scriptrunner_utils.script_run_context"):
    logging.getLogger(_log).setLevel(logging.ERROR)
import vinora_data  # noqa: E402

at = AppTest.from_file(str(ROOT / "app" / "app.py"), default_timeout=180)
at.run()
if at.exception:
    masalah.append(f"Dashboard: app.py gagal dijalankan: {at.exception[0].message}")

JS_ANGKA = "() => Object.fromEntries([...document.querySelectorAll('[data-label]')].map(e => [e.dataset.label, e.dataset.value]))"


def baca_dashboard() -> dict[str, dict] | None:
    """{tampilan: {data-label: data-value}} untuk Ringkasan (filter bawaan) & Validasi Data; None bila Playwright/browser
    tidak tersedia."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return None
    with tempfile.TemporaryDirectory() as tmp:
        berkas = Path(tmp) / "dashboard.html"
        berkas.write_text(vinora_data.rakit_html(), encoding="utf-8")
        with sync_playwright() as p:
            browser = None
            for opsi in ({}, {"channel": "msedge"}, {"channel": "chrome"}):
                try:
                    browser = p.chromium.launch(**opsi)
                    break
                except Exception:  # browser bawaan Playwright belum dipasang → coba Edge/Chrome sistem
                    continue
            if browser is None:
                return None
            hal = browser.new_page(viewport={"width": 1440, "height": 920})
            galat = []
            hal.on("pageerror", lambda e: galat.append(str(e)))
            hal.goto(berkas.as_uri())
            hal.wait_for_selector('[data-label="Paling tercemar"]', timeout=60000)
            hasil = {"ringkasan": hal.evaluate(JS_ANGKA)}
            hal.click('#rail button[data-v="validasi"]')
            hal.wait_for_selector('[data-label="Korelasi bulanan (r)"]', timeout=30000)
            hasil["validasi"] = hal.evaluate(JS_ANGKA)
            browser.close()
            if galat:
                masalah.append(f"Dashboard: error JavaScript: {galat[0]}")
            return hasil


TAMPIL = baca_dashboard()
DICEK = TAMPIL is not None
if not DICEK:
    print("PERINGATAN: Playwright/browser tidak tersedia → angka yang tampil di dashboard TIDAK dicek "
          "(pip install playwright && playwright install chromium).")
    TAMPIL = {"ringkasan": {}, "validasi": {}}
tampil = TAMPIL["ringkasan"]
# Ringkasan (filter bawaan = semua data): kartu "Paling tercemar", hitungan hari Berbahaya, dan 3 skor prioritas teratas
_skor = INS["skor_prioritas"]["kota"]
_top = max(_skor, key=lambda k: k["rata2_ispu"])
harap_beranda = {
    "Paling tercemar": _top["kota"],
    "Rata-rata ISPU paling tercemar": angka(_top["rata2_ispu"]),
    "Hari Berbahaya di lokasi terpilih": angka(next(k["nilai"] for k in INS["kpi"] if k["id"] == "hari_berbahaya"), 0),
    **{f"Skor {k['kota']}": angka(100 * k["skor"], 0) for k in sorted(_skor, key=lambda k: k["peringkat"])[:3]},
}
for label, harap in harap_beranda.items():
    if DICEK and tampil.get(label) != harap:
        masalah.append(f"Dashboard Ringkasan: '{label}' tampil {tampil.get(label)!r}, insights.json {harap!r}")

tampil = TAMPIL["validasi"]
harap_val = {
    "Korelasi bulanan (r)": angka(V["r_pearson_bulanan"], 2),
    "Korelasi harian (r)": angka(V["r_pearson_harian"], 2),
    "Bias rata-rata CAMS": persen(V["bias_pct"], 1, True),
    "Kategori ISPU sama": persen(V["pct_kategori_sama"]),
    "Hari tidak sehat menurut CAMS": angka(V["hari_tidak_sehat_cams"], 0),
    "Hari tidak sehat menurut stasiun": angka(V["hari_tidak_sehat_dlh"], 0),
    "% hari tidak sehat — CAMS asli": persen(V["pct_hari_tidak_sehat_cams_jakarta"]),
    "% hari tidak sehat — stasiun DLH": persen(V["pct_hari_tidak_sehat_dlh_jakarta"]),
}
for label, harap in harap_val.items():
    if DICEK and tampil.get(label) != harap:
        masalah.append(f"Dashboard Validasi: '{label}' tampil {tampil.get(label)!r}, insights.json {harap!r}")
n_metrik_dicek = (len(harap_beranda) + len(harap_val)) if DICEK else 0

# ---------------------------------------------------------------------------
print(f"Dokumen diperiksa: {', '.join(str(d.relative_to(ROOT)) for d in DOKUMEN)}")
print(f"Kumpulan angka sah: {len(SAH)} nilai | metrik dashboard dicek: {n_metrik_dicek} | status keyakinan dicek: {n_status}")
if masalah:
    print(f"\nDITEMUKAN {len(masalah)} KETIDAKCOCOKAN:")
    print("\n".join(f"- {m}" for m in masalah))
    sys.exit(1)
print("SEMUA ANGKA COCOK dengan insights.json / output kode.")
