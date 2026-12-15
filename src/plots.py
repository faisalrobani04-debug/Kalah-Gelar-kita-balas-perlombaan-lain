"""Fungsi grafik Plotly yang dapat dipakai ulang (notebook EDA & dashboard Streamlit).

Setiap fungsi menerima DataFrame (hasil `data/processed/`) dan mengembalikan `go.Figure`.
Aturan visual:
- Warna kategori ISPU mengikuti konvensi Permen LHK P.14/2020 (hijau, biru, kuning, merah, hitam).
- Warna pulau memakai palet kategorikal berurutan tetap (warna mengikuti entitas, bukan peringkat).
- Besaran (heatmap, peta) memakai satu hue (biru) terang → gelap; korelasi memakai diverging biru–merah.
- Tidak ada grafik dua sumbu-y.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio

# ---------------------------------------------------------------------------
# Konstanta warna & label
# ---------------------------------------------------------------------------
LABEL_KATEGORI = ["Baik", "Sedang", "Tidak Sehat", "Sangat Tidak Sehat", "Berbahaya"]
# Warna kategori ISPU (Permen LHK P.14/2020) — SAMA di semua tema; hanya untuk informasi kategori
WARNA_KATEGORI = {
    "Baik": "#2E9E5B",                # hijau
    "Sedang": "#3B82F6",              # biru
    "Tidak Sehat": "#FACC15",         # kuning
    "Sangat Tidak Sehat": "#DC2626",  # merah
    "Berbahaya": "#111111",           # hitam
}
# Warna teks di atas warna kategori (kontras WCAG AA ≥ 4,5:1)
TEKS_DI_ATAS_KATEGORI = {"Baik": "#0B132B", "Sedang": "#0B132B", "Tidak Sehat": "#0B132B",
                         "Sangat Tidak Sehat": "#FFFFFF", "Berbahaya": "#FFFFFF"}

URUTAN_PULAU = ["Sumatera", "Jawa", "Kalimantan", "Sulawesi", "Bali & Nusa Tenggara", "Papua"]
# Palet kategorikal (urutan tetap, lolos uji CVD untuk pasangan bersebelahan)
PALET_KATEGORIKAL = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
WARNA_PULAU = dict(zip(URUTAN_PULAU, PALET_KATEGORIKAL))

URUTAN_POLUTAN = ["PM2.5", "O3", "CO", "PM10", "NO2", "SO2"]
WARNA_POLUTAN = dict(zip(URUTAN_POLUTAN, PALET_KATEGORIKAL))

# Ramp sekuensial biru (100 → 700)
RAMP_BIRU = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
SKALA_BIRU = [[i / (len(RAMP_BIRU) - 1), c] for i, c in enumerate(RAMP_BIRU)]
# Diverging: merah (−1) – abu-abu (0) – biru (+1)
SKALA_DIVERGING = [[0.0, "#b3261e"], [0.25, "#ec8a8a"], [0.5, "#efefef"], [0.75, "#84b9f3"], [1.0, "#1757ac"]]

WARNA_KONTEKS = "#9c9c9c"   # seri pembanding (abu-abu)
TINTA = "#191919"
TINTA_2 = "#666666"
JUDUL = "#191919"           # warna judul grafik
GRID = "#e7e7e7"
SUMBU = "#c2c2c2"
PERMUKAAN = "#ffffff"       # latar kertas/plot
GARIS_PEMISAH = "#ffffff"   # celah tipis antar-batang/segmen
NETRAL = "#e7e7e7"          # sel/penanda "di bawah ambang"
NETRAL_BATANG = "#9c9c9c"   # batang netral pada gaya pill bars
SOROT = "#f47230"           # satu batang/titik yang disorot
LATAR_HOVER = "white"
FONT = 'system-ui, -apple-system, "Segoe UI", sans-serif'
TEMPLATE = "plotly_white"

NAMA_BULAN_PENDEK = {1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "Mei", 6: "Jun",
                     7: "Jul", 8: "Agu", 9: "Sep", 10: "Okt", 11: "Nov", 12: "Des"}

SUMBER_CAMS = "Sumber: CAMS via Open-Meteo, diolah menjadi ISPU (Permen LHK P.14/2020). Estimasi model ±40 km, tanpa HC."
SUMBER_VALIDASI = "Sumber: CAMS via Open-Meteo (estimasi model) & SPKU DLH DKI Jakarta (Satu Data Jakarta)."

# ---------------------------------------------------------------------------
# Tema dashboard: kartu putih (#FFFFFF) di latar krem (#F7F4EF); teks #0B132B / #3A506B, garis #E5E0D8,
# aksen utama #D97706 (sorotan), aksen sekunder #5BC0DE (garis tren).
# Tema terang lama tetap dipakai untuk PNG laporan (notebook & ringkasan PDF).
# ---------------------------------------------------------------------------
FONT_DASHBOARD = 'Inter, "Plus Jakarta Sans", system-ui, -apple-system, "Segoe UI", sans-serif'
KALENDER_ISI, KALENDER_TEPI = "#1757ac", "#f47230"
_TERANG = dict(TINTA=TINTA, TINTA_2=TINTA_2, JUDUL=JUDUL, GRID=GRID, SUMBU=SUMBU, PERMUKAAN=PERMUKAAN,
               GARIS_PEMISAH=GARIS_PEMISAH, NETRAL=NETRAL, NETRAL_BATANG=NETRAL_BATANG, SOROT=SOROT,
               LATAR_HOVER=LATAR_HOVER, FONT=FONT, TEMPLATE=TEMPLATE, WARNA_KONTEKS=WARNA_KONTEKS,
               KALENDER_ISI=KALENDER_ISI, KALENDER_TEPI=KALENDER_TEPI, DASHBOARD=False)
_DASHBOARD = dict(TINTA="#0B132B", TINTA_2="#3A506B", JUDUL="#0B132B", GRID="rgba(58,80,107,0.12)",
                  SUMBU="rgba(58,80,107,0.30)", PERMUKAAN="rgba(0,0,0,0)", GARIS_PEMISAH="#FFFFFF",
                  NETRAL="#ECE7DF", NETRAL_BATANG="#7F8DA3", SOROT="#D97706", LATAR_HOVER="#FFFFFF",
                  FONT=FONT_DASHBOARD, TEMPLATE="ispu_kartu", WARNA_KONTEKS="#8A97AB",
                  KALENDER_ISI="#D97706", KALENDER_TEPI="#0B132B", DASHBOARD=True)
_PALET_TERANG = list(PALET_KATEGORIKAL)   # lolos validator palet mode terang (urutan tetap)
_RAMP_TERANG = list(RAMP_BIRU)
# Heatmap/sekuensial dashboard: putih/krem → oranye → coklat tua
_RAMP_DASHBOARD = ["#FFFFFF", "#FBEBD6", "#F4D6B0", "#E8A65C", "#D97706", "#A84A0D", "#7C2D12"]
_DIVERGING_TERANG = [list(x) for x in SKALA_DIVERGING]
_DIVERGING_DASHBOARD = [[0.0, "#7C2D12"], [0.25, "#E8A65C"], [0.5, "#F7F4EF"], [0.75, "#8FD3EA"], [1.0, "#1F6F8B"]]
DASHBOARD = False

pio.templates["ispu_kartu"] = go.layout.Template(layout=dict(
    font=dict(family=FONT_DASHBOARD, color="#0B132B", size=13),
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    colorway=_PALET_TERANG, separators=",.",
    xaxis=dict(gridcolor="rgba(58,80,107,0.12)", linecolor="rgba(58,80,107,0.30)", zeroline=False,
               tickfont=dict(color="#3A506B"), title_font=dict(color="#3A506B")),
    yaxis=dict(gridcolor="rgba(58,80,107,0.12)", linecolor="rgba(58,80,107,0.30)", zeroline=False,
               tickfont=dict(color="#3A506B"), title_font=dict(color="#3A506B")),
    legend=dict(font=dict(color="#3A506B"), bgcolor="rgba(0,0,0,0)"),
    barcornerradius=6,
))

# ---------------------------------------------------------------------------
# Tooltip standar (satu sumber untuk semua grafik dashboard)
#   ┌──────────────────────────────┐
#   │ Nov 2025                     │  judul tebal
#   │ ● Rata-rata ISPU   31,8 ISPU │  titik warna seri + label + nilai tebal
#   │ ● Kategori  Sedang           │  (bila relevan) + catatan kecil / "Indikatif"
#   └──────────────────────────────┘
# Teks sudah diformat di Python (koma desimal, titik ribuan, bulan Indonesia) dan dikirim lewat customdata;
# hovertemplate = "%{customdata}<extra></extra>" (tanpa kotak nama seri). Efek timbul/sudut membulat: theme.css.
# ---------------------------------------------------------------------------
TOOLTIP_LATAR = "#0B132B"
TOOLTIP_REDUP = "#C9D2E0"      # teks sekunder di tooltip (≈ 11:1 di atas #0B132B)
TOOLTIP_INDIKATIF = "#F4D6B0"
HOVERLABEL = dict(bgcolor=TOOLTIP_LATAR, bordercolor=TOOLTIP_LATAR, align="left", namelength=-1,
                  font=dict(family=FONT_DASHBOARD, size=13, color="#FFFFFF"))
HOVER_TEMPLATE = "%{customdata}<extra></extra>"
_SPASI = "  "        # spasi tak-terputus (spasi biasa digabung oleh SVG)
pio.templates["ispu_kartu"].layout.hoverlabel = HOVERLABEL


def fmt(nilai, desimal: int = 1, satuan: str = "") -> str:
    """Angka format Indonesia: 1.234,5 (+ satuan). NaN → '–'."""
    try:
        if nilai is None or np.isnan(float(nilai)):
            return "–"
    except (TypeError, ValueError):
        return str(nilai)
    s = f"{float(nilai):,.{desimal}f}".replace(",", "§").replace(".", ",").replace("§", ".")
    if satuan in ("%", "×"):
        return s + satuan
    return f"{s} {satuan}" if satuan else s


def titik(warna: str | None) -> str:
    """Titik warna seri. Kategori Berbahaya (hitam) tidak terlihat di latar gelap → cincin putih."""
    if not warna:
        return ""
    if warna.lower() in ("#111111", "#000000"):
        return "<span style='color:#FFFFFF'>○</span> "
    return f"<span style='color:{warna}'>●</span> "


def baris_tt(label: str, nilai: str, warna: str | None = None) -> str:
    """Satu baris isi tooltip: ● label + nilai tebal (15 px)."""
    return (f"{titik(warna)}<span style='color:{TOOLTIP_REDUP}'>{label}</span>{_SPASI}"
            f"<span style='font-size:15px'><b>{nilai}</b></span>")


def baris_banding(rasio: float, acuan: str = "median nasional") -> str:
    """Baris perbandingan: '↑ 1,3× median nasional' / '↓ 0,8× …'."""
    if rasio is None or pd.isna(rasio):
        return ""
    panah, warna = ("↑", "#F4B979") if rasio >= 1 else ("↓", "#8FD3EA")
    return f"<span style='color:{warna}'>{panah} {fmt(rasio, 2, '×')}</span> <span style='color:{TOOLTIP_REDUP}'>{acuan}</span>"


def baris_peringkat(posisi: int, total: int, ukuran: str) -> str:
    """Baris peringkat: '# 2 dari 16 · rata-rata ISPU'."""
    return f"<span style='color:{TOOLTIP_REDUP}'>Peringkat</span>{_SPASI}<b>{posisi}</b> dari {total} · {ukuran}"


def tooltip(judul: str, baris: list[str], kategori_dari: float | None = None, catatan=(), indikatif: bool = False) -> str:
    """Teks HTML tooltip standar. `kategori_dari` = nilai ISPU → baris kategori berwarna (Permen LHK P.14/2020)."""
    teks = [f"<span style='font-size:14px'><b>{judul}</b></span>"] + [b for b in baris if b]
    if kategori_dari is not None and not pd.isna(kategori_dari):
        from src.preprocessing import kategori_ispu
        k = kategori_ispu(float(kategori_dari))
        teks.append(f"{titik(WARNA_KATEGORI.get(k))}<span style='color:{TOOLTIP_REDUP}'>Kategori</span>{_SPASI}{k}")
    teks += [f"<span style='font-size:11px;color:{TOOLTIP_REDUP}'>{c}</span>" for c in catatan if c]
    if indikatif:
        teks.append(f"<span style='font-size:11px;color:{TOOLTIP_INDIKATIF}'>◆ Indikatif – perlu konfirmasi</span>")
    return "<br>".join(teks)


def bulan_tahun(t) -> str:
    t = pd.Timestamp(t)
    return f"{NAMA_BULAN_PENDEK[t.month]} {t.year}"


_HOVERMODE = {"garis": "x", "garis_multi": "closest", "titik": "closest", "batang": "closest", "heatmap": "closest",
              "kalender": "closest", "radar": "closest", "donut": "closest", "box_h": "y", "box_v": "x", "peta": "closest"}


def apply_tooltip_style(fig: go.Figure, kind: str, klik: list[str] | None = None, dialog: str | None = None) -> go.Figure:
    """Gaya tooltip & interaksi seragam per jenis grafik.

    kind: garis (1–2 seri, hovermode x) · garis_multi (banyak seri, closest; seri lain memudar) · titik · batang ·
    heatmap · kalender · radar · donut · box_h/box_v · peta. Jenis disimpan di layout.meta.tooltip supaya skrip
    interaksi (app/styles/interaksi.js) tahu efek apa yang dipasang (batang lain memudar, titik membesar, dst.).
    klik: kunci entitas yang dikirim saat elemen diklik (mode fokus), mis. ["kota"]; dialog: "kota"/"bulan" →
    klik juga membuka dialog detail."""
    meta = dict(fig.layout.meta) if isinstance(fig.layout.meta, dict) else {}
    meta["tooltip"] = kind
    if klik:
        meta["klik"] = list(klik)
    if dialog:
        meta["dialog"] = dialog
    fig.update_layout(hoverlabel=HOVERLABEL, hovermode=_HOVERMODE[kind], meta=meta,
                      transition=dict(duration=250, easing="cubic-in-out"),
                      legend=dict(itemclick="toggleothers", itemdoubleclick="toggle"))
    if kind in ("garis", "garis_multi"):
        # garis bantu vertikal tipis selebar tinggi grafik; label nilai sumbu (bahasa Inggris) disembunyikan di CSS
        fig.update_xaxes(showspikes=True, spikemode="across", spikesnap="data" if kind == "garis" else "cursor",
                         spikethickness=1, spikecolor="rgba(58,80,107,0.45)", spikedash="solid")
        fig.update_yaxes(showspikes=False)
        fig.update_layout(spikedistance=-1 if kind == "garis" else 30)
    return fig


# ---------------------------------------------------------------------------
# Mode fokus (klik): elemen yang cocok tetap penuh & ditebalkan, sisanya memudar ke abu-biru netral.
# Setiap trace menyimpan entitas per titik di trace.meta["entitas"] (dict untuk seluruh trace, list per titik,
# atau list 2D untuk heatmap), mis. {"kota": "Jambi", "pulau": "Sumatera", "bulan": 10}. Fokus = dict entitas
# yang sama. Cocok = semua kunci yang DIMILIKI BERSAMA sama nilainya (nilai list = salah satu) → fokus kota
# menyorot kotanya di grafik kota, pulaunya di grafik pulau, dan tidak mengubah grafik tanpa kunci bersama.
# ---------------------------------------------------------------------------
FOKUS_PUDAR = "rgba(58,80,107,0.18)"
FOKUS_PUDAR_GARIS = "rgba(58,80,107,0.28)"
FOKUS_AKSEN = "#D97706"


def cocok_fokus(entitas: dict | None, fokus: dict | None) -> bool | None:
    """True/False bila entitas & fokus punya kunci bersama; None bila tidak relevan (tidak diubah)."""
    if not entitas or not fokus:
        return None
    kunci = [k for k in fokus if k in entitas]
    if not kunci:
        return None
    return all((fokus[k] in entitas[k]) if isinstance(entitas[k], (list, tuple)) else entitas[k] == fokus[k] for k in kunci)


def _redup(warna, legenda: bool, alpha: float = 0.22) -> str:
    """Warna elemen yang dipudarkan. Grafik ber-legenda warna (kategori, polutan, pulau, tahun): warna asli dengan
    alpha rendah, supaya kotak legenda tetap terbaca; tanpa legenda: abu-biru netral (#3A506B, alpha rendah)."""
    if legenda and isinstance(warna, str) and warna.startswith("#") and len(warna) == 7:
        r, g, b = (int(warna[i:i + 2], 16) for i in (1, 3, 5))
        return f"rgba({r},{g},{b},{alpha})"
    return FOKUS_PUDAR


def _per_titik(nilai, n: int) -> list:
    """Nilai per titik sebagai list. Plotly ≥ 6 menyimpan larik numerik sebagai {"dtype", "bdata"} (base64)."""
    if isinstance(nilai, dict) and "bdata" in nilai:
        import base64
        nilai = np.frombuffer(base64.b64decode(nilai["bdata"]), dtype=nilai["dtype"])
    if isinstance(nilai, (list, tuple, np.ndarray)):
        return [v.item() if hasattr(v, "item") else v for v in nilai]
    return [nilai] * n


def terapkan_fokus(fig: go.Figure, fokus: dict | None) -> go.Figure:
    """Mewarnai ulang figure sesuai fokus (tanpa mengubah nilai data apa pun)."""
    if not fokus:
        return fig
    tambahan, ada = [], False
    legenda = fig.layout.showlegend is not False and sum(1 for t in fig.data if t.showlegend is not False and t.name) > 1
    for tr in list(fig.data):
        m = tr.meta if isinstance(tr.meta, dict) else None
        if not m or "entitas" not in m or m.get("gaya") is False:
            continue
        ent, t = m["entitas"], tr.type
        if t == "heatmap":
            flags = [[cocok_fokus(e, fokus) for e in baris] for baris in ent]
            if all(f is None for b in flags for f in b):
                continue
            ada = True
            # Sel berurutan dengan status sama dalam satu baris digabung jadi SATU kotak (±16–32 kotak, bukan 192),
            # lalu semua kotak dipasang sekaligus: fig.add_shape per sel membuat rerun ±6 detik (terukur).
            kotak = []
            for i, baris in enumerate(flags):
                j = 0
                while j < len(baris):
                    f, awal = bool(baris[j]), j
                    while j < len(baris) and bool(baris[j]) == f:
                        j += 1
                    kotak.append(dict(type="rect", xref="x", yref="y", x0=awal - 0.5, x1=j - 0.5, y0=i - 0.5, y1=i + 0.5,
                                      layer="above", **(dict(line=dict(color=FOKUS_AKSEN, width=2.5), fillcolor="rgba(0,0,0,0)")
                                                         if f else dict(line=dict(width=0), fillcolor="rgba(247,244,239,0.80)"))))
            fig.update_layout(shapes=list(fig.layout.shapes or []) + kotak)
            continue
        if isinstance(ent, dict):
            f = cocok_fokus(ent, fokus)
            if f is None:
                continue
            flags = None
            semua = f
        else:
            flags = [cocok_fokus(e, fokus) for e in ent]
            if all(f is None for f in flags):
                continue
            flags = [bool(f) for f in flags]
            semua = all(flags) if not any(f is False for f in flags) else (False if not any(flags) else None)
        ada = True
        if t == "box":
            if semua:
                tr.line.width = 2.8
            else:
                tr.update(fillcolor="rgba(58,80,107,0.05)", line_color=FOKUS_PUDAR_GARIS, marker_color=FOKUS_PUDAR)
            continue
        n = len(flags) if flags is not None else 1
        flags = flags if flags is not None else [semua]
        if t == "bar":
            warna = _per_titik(tr.marker.color if tr.marker.color is not None else NETRAL_BATANG, n)
            tr.marker.color = [w if f else _redup(w, legenda) for w, f in zip(warna, flags)]
            tr.marker.line.color = [FOKUS_AKSEN if f else "rgba(0,0,0,0)" for f in flags]
            tr.marker.line.width = [2.5 if f else 0 for f in flags]
        elif t == "scatter":
            mode = tr.mode or "markers"
            if "lines" in mode:
                asli = tr.line.color or FOKUS_AKSEN
                if all(flags):
                    tr.line.width = (tr.line.width or 2) + 1.5
                    continue
                tr.line.color = _redup(asli, legenda, 0.3) if legenda else FOKUS_PUDAR_GARIS
                if tr.fill:
                    tr.fillcolor = "rgba(58,80,107,0.05)"
                if "markers" in mode:
                    tr.marker.color = FOKUS_PUDAR
                if any(flags):  # sebagian titik cocok (mis. fokus bulan) → titik itu ditandai besar
                    xs, ys = list(tr.x), list(tr.y)
                    tambahan.append(go.Scatter(
                        x=[x for x, f in zip(xs, flags) if f], y=[y for y, f in zip(ys, flags) if f], mode="markers",
                        marker=dict(size=13, color=asli, line=dict(color="#FFFFFF", width=2.5)), hoverinfo="skip",
                        showlegend=False, xaxis=tr.xaxis, yaxis=tr.yaxis))
            else:
                warna = _per_titik(tr.marker.color if tr.marker.color is not None else FOKUS_AKSEN, n)
                ukuran = _per_titik(tr.marker.size if tr.marker.size is not None else 8, n)
                tr.marker.color = [w if f else _redup(w, legenda) for w, f in zip(warna, flags)]
                tr.marker.size = [s + 5 if f else s for s, f in zip(ukuran, flags)]
                tr.marker.opacity = [1 if f else 0.6 for f in flags] if not isinstance(tr.marker.opacity, (int, float)) \
                    or tr.marker.opacity >= 0.5 else tr.marker.opacity
        elif t == "scatterpolar":
            warna = _per_titik(tr.marker.color or FOKUS_AKSEN, n)
            tr.marker.color = [w if f else FOKUS_PUDAR for w, f in zip(warna, flags)]
            tr.marker.size = [13 if f else 6 for f in flags]
            tr.marker.line = dict(color="#FFFFFF", width=2)
        elif t == "pie":
            warna = list(tr.marker.colors) if tr.marker.colors is not None else [FOKUS_AKSEN] * n
            tr.marker.colors = [w if f else _redup(w, True, 0.2) for w, f in zip(warna, flags)]  # legenda donut per irisan
            tr.pull = [0.08 if f else 0 for f in flags]
        elif t == "scattermap":
            warna = _per_titik(tr.marker.color or FOKUS_AKSEN, n)
            ukuran = _per_titik(tr.marker.size if tr.marker.size is not None else 14, n)
            tr.marker.color = [w if f else _redup(w, legenda, 0.3) for w, f in zip(warna, flags)]  # legenda kategori
            tr.marker.size = [s + 9 if f else s for s, f in zip(ukuran, flags)]
        elif t == "densitymap":
            lat, lon = list(tr.lat), list(tr.lon)
            tr.opacity = 0.45
            tambahan.append(go.Scattermap(lat=[a for a, f in zip(lat, flags) if f], lon=[b for b, f in zip(lon, flags) if f],
                                          mode="markers", marker=dict(size=30, color="rgba(217,119,6,0.9)"),
                                          hoverinfo="skip", showlegend=False))
    for t in tambahan:
        fig.add_trace(t)
    if ada:
        meta = dict(fig.layout.meta) if isinstance(fig.layout.meta, dict) else {}
        meta["fokus_aktif"] = True
        fig.update_layout(meta=meta)
    return fig


def pakai_tema(nama: str = "dashboard") -> None:
    """Mengganti tema semua grafik di proses ini ('dashboard' untuk aplikasi, 'terang' untuk PNG laporan).

    Hanya mengubah warna/tipografi; data dan perhitungan grafik tidak berubah.
    """
    g = globals()
    d = nama == "dashboard"
    for k, v in (_DASHBOARD if d else _TERANG).items():
        g[k] = v
    PALET_KATEGORIKAL[:] = _PALET_TERANG
    WARNA_PULAU.update(zip(URUTAN_PULAU, PALET_KATEGORIKAL))
    WARNA_POLUTAN.update(zip(URUTAN_POLUTAN, PALET_KATEGORIKAL))
    RAMP_BIRU[:] = _RAMP_DASHBOARD if d else _RAMP_TERANG
    SKALA_BIRU[:] = [[i / (len(RAMP_BIRU) - 1), c] for i, c in enumerate(RAMP_BIRU)]
    SKALA_DIVERGING[:] = [list(x) for x in (_DIVERGING_DASHBOARD if d else _DIVERGING_TERANG)]


def garis_kategori(k: str) -> dict:
    """Garis tepi tipis antar-segmen kategori."""
    return dict(color=GARIS_PEMISAH, width=1)


# ---------------------------------------------------------------------------
# Utilitas tata letak
# ---------------------------------------------------------------------------
def label_periode(bulan_maks: int) -> str:
    """Label periode yang sama tiap tahun, mis. 'Jan–Okt'."""
    return f"Jan–{NAMA_BULAN_PENDEK[bulan_maks]}"


def terapkan_tema(fig: go.Figure, judul: str, subjudul: str | None = None,
                  sumber: str | None = SUMBER_CAMS, tinggi: int = 520) -> go.Figure:
    """Tema seragam: permukaan putih, grid tipis, judul rata kiri, legenda horizontal di atas."""
    teks_judul = f"<b>{judul}</b>"
    if subjudul:
        teks_judul += f"<br><span style='font-size:12px;color:{TINTA_2}'>{subjudul}</span>"
    if DASHBOARD:
        # Judul statis digantikan header kartu (kalimat temuan). Subjudul & sumber (berisi label wajib seperti
        # "Jan–Okt" dan "estimasi CAMS") disimpan di layout.meta dan ditampilkan sebagai keterangan di bawah grafik
        # oleh app/umum.plot(), karena judul Plotly tidak bisa membungkus baris di kartu sempit.
        teks_judul = ""
    fig.update_layout(
        template=TEMPLATE,
        height=tinggi,
        font=dict(family=FONT, color=TINTA, size=13),
        paper_bgcolor=PERMUKAAN, plot_bgcolor=PERMUKAAN,
        title=dict(text=teks_judul, x=0.01, xanchor="left", y=0.97, yanchor="top", font=dict(color=JUDUL)),
        margin=dict(l=70, r=30, t=110, b=80 if sumber else 50),
        legend=dict(orientation="h", yanchor="bottom", y=1.01, x=0, xanchor="left",
                    title_text="", font=dict(color=TINTA_2)),
        hoverlabel=HOVERLABEL,  # tooltip standar gelap (juga untuk PNG notebook; tidak tampil di gambar statis)
    )
    gaya_sumbu = dict(gridcolor=GRID, linecolor=SUMBU, zeroline=False,
                      tickfont=dict(color=TINTA_2), title_font=dict(color=TINTA_2))
    fig.update_xaxes(**gaya_sumbu)
    fig.update_yaxes(**gaya_sumbu)
    if DASHBOARD:
        fig.update_layout(separators=",.", barcornerradius=6, margin=dict(l=60, r=20, t=24, b=40),
                          meta=dict(subjudul=subjudul or "", sumber=sumber or ""))
        fig.update_xaxes(automargin=True)
        fig.update_yaxes(automargin=True)  # label kategori panjang (mis. "Palangka Raya · Kalimantan") tidak terpotong
        return fig
    if sumber:
        fig.add_annotation(text=sumber, xref="paper", yref="paper", x=0, y=-0.02, yshift=-45,
                           xanchor="left", yanchor="top", showarrow=False,
                           font=dict(size=11, color=TINTA_2))
    return fig


def garis_batas(fig: go.Figure, sumbu: str = "y", batas=(100,), **kw) -> go.Figure:
    """Garis acuan batas ISPU (100 = mulai Tidak Sehat, 300 = mulai Berbahaya)."""
    label = {100: "Batas Tidak Sehat (100)", 200: "Batas Sangat Tidak Sehat (200)", 300: "Batas Berbahaya (300)"}
    for b in batas:
        args = dict(line=dict(color=TINTA_2, width=1, dash="dash"),
                    annotation_text=label.get(b, str(b)), annotation_font=dict(size=11, color=TINTA_2), **kw)
        if sumbu == "y":
            fig.add_hline(y=b, annotation_position="top left", **args)
        else:
            fig.add_vline(x=b, annotation_position="top right", **args)
    return fig


def simpan_png(fig: go.Figure, path: Path | str, lebar: int = 1100, tinggi: int | None = None, skala: int = 2) -> Path:
    """Menyimpan figure sebagai PNG (butuh kaleido)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.write_image(path, width=lebar, height=tinggi or fig.layout.height, scale=skala)
    return path


def _urut_kota(df: pd.DataFrame) -> list[str]:
    """Daftar kota diurutkan berdasarkan pulau (barat → timur) lalu nama kota."""
    k = df[["pulau", "kota"]].drop_duplicates()
    k["_p"] = k["pulau"].map({p: i for i, p in enumerate(URUTAN_PULAU)})
    return k.sort_values(["_p", "kota"])["kota"].tolist()


def sumbu_tanggal_id(fig: go.Figure, mulai, selesai, frek: str = "QS", gaya: str = "bulan_tahun") -> go.Figure:
    """Label sumbu-x tanggal dalam Bahasa Indonesia (Plotly memakai nama bulan bahasa Inggris).

    gaya='bulan_tahun' → 'Jan<br>2023', 'Apr', ... (tahun hanya di Januari/tick pertama)
    gaya='bulan'       → 'Jan', 'Feb', ...
    gaya='hari'        → '1 Agu', '15 Agu', ...
    """
    awal = pd.Timestamp(mulai).to_period("M").to_timestamp()
    tick = pd.date_range(awal, pd.Timestamp(selesai), freq=frek)
    if len(tick) < 3 and frek != "MS" and gaya != "hari":   # rentang pendek → tick bulanan
        tick = pd.date_range(awal, pd.Timestamp(selesai), freq="MS")
    if len(tick) == 0:
        return fig
    teks = []
    for i, t in enumerate(tick):
        bln = NAMA_BULAN_PENDEK[t.month]
        if gaya == "hari":
            teks.append(f"{t.day} {bln}" + (f"<br>{t.year}" if i == 0 else ""))
        elif gaya == "bulan":
            teks.append(bln)
        else:
            teks.append(f"{bln}<br>{t.year}" if (t.month == 1 or i == 0) else bln)
    fig.update_xaxes(tickvals=list(tick), ticktext=teks, tickformat=None, dtick=None)
    return fig


# ---------------------------------------------------------------------------
# 1. Distribusi
# ---------------------------------------------------------------------------
def box_ispu_per_pulau(harian: pd.DataFrame, skala_log: bool = True) -> go.Figure:
    """Boxplot ispu_max harian per pulau (tema dashboard: horizontal, supaya muat di kartu sempit)."""
    fig = go.Figure()
    horizontal = DASHBOARD
    urut = [p for p in URUTAN_PULAU if p in set(harian["pulau"])]
    for p in (urut[::-1] if horizontal else urut):
        nilai = harian.loc[harian["pulau"] == p, "ispu_max"]
        fig.add_trace(go.Box(
            **({"x": nilai, "y0": p, "orientation": "h"} if horizontal else {"y": nilai, "x0": p}), name=p,
            marker=dict(color=WARNA_PULAU[p], size=4, opacity=0.6), line=dict(width=1.5),
            boxpoints="outliers", showlegend=False, hoverinfo="skip", meta=dict(entitas={"pulau": p}),
        ))
        # Tooltip ringkas satu kotak: statistik yang sama dengan yang digambar Plotly (kuartil linear, pencilan
        # = di luar 1,5×IQR), dipasang pada titik tak terlihat di median supaya muncul sebagai SATU label.
        q1, med, q3 = np.percentile(nilai, [25, 50, 75])
        pencilan = int(((nilai > q3 + 1.5 * (q3 - q1)) | (nilai < q1 - 1.5 * (q3 - q1))).sum())
        tt = tooltip(p, [baris_tt("Median", fmt(med, 0, "ISPU"), WARNA_PULAU[p]),
                         baris_tt("Kuartil 1–3", f"{fmt(q1, 0)}–{fmt(q3, 0)}"),
                         baris_tt("Maksimum", fmt(nilai.max(), 0)),
                         baris_tt("Pencilan", f"{fmt(pencilan, 0)} hari")],
                     kategori_dari=med, catatan=[f"{fmt(len(nilai), 0)} kota-hari · median menentukan kategori"])
        fig.add_trace(go.Scatter(**({"x": [med], "y": [p]} if horizontal else {"x": [p], "y": [med]}), mode="markers",
                                 marker=dict(size=1, opacity=0), showlegend=False, customdata=[tt],
                                 hovertemplate=HOVER_TEMPLATE, meta=dict(sorot=False, gaya=False, entitas=[{"pulau": p}])))
    sumbu = fig.update_xaxes if horizontal else fig.update_yaxes
    if skala_log:
        maks = float(harian["ispu_max"].max())
        sumbu(type="log", tickvals=[10, 25, 50, 100, 200, 300, 500, 1000],
              range=[np.log10(max(float(harian["ispu_max"].min()), 1) * 0.8), np.log10(maks * 1.2)])
    garis_batas(fig, sumbu="x" if horizontal else "y", batas=(100, 300))
    sumbu(title_text="ISPU harian (ispu_max)" + (" — skala logaritmik" if skala_log else ""))
    fig = terapkan_tema(fig, "Sebaran ISPU harian per pulau",
                        "Kotak = kuartil 1–3, garis tengah = median, titik = pencilan; "
                        "garis putus-putus = batas 100 (Tidak Sehat) dan 300 (Berbahaya)")
    return apply_tooltip_style(fig, "box_h" if horizontal else "box_v", klik=["pulau"])


def bar_kategori_per_kota(harian: pd.DataFrame) -> go.Figure:
    """Stacked bar horizontal: % hari per kategori ISPU untuk setiap kota (urut dari % tidak sehat tertinggi)."""
    pct = pd.crosstab(harian["kota"], harian["kategori"].astype(str), normalize="index") * 100
    pct = pct.reindex(columns=[k for k in LABEL_KATEGORI if k in pct.columns])
    tidak_sehat = pct[[k for k in LABEL_KATEGORI[2:] if k in pct.columns]].sum(axis=1)
    pct = pct.loc[tidak_sehat.sort_values().index]  # tertinggi di atas
    jml = pd.crosstab(harian["kota"], harian["kategori"].astype(str)).reindex(index=pct.index, columns=pct.columns)
    total = jml.sum(axis=1)
    pulau = harian.groupby("kota")["pulau"].first()
    label_y = [f"{k} ({pulau[k]})" for k in pct.index]
    urut_ts = {k: i + 1 for i, k in enumerate(tidak_sehat.sort_values(ascending=False).index)}  # peringkat % tidak sehat
    fig = go.Figure()
    for k in pct.columns:
        tt = [tooltip(f"{kota} ({pulau[kota]})", [baris_tt(k, fmt(pct.loc[kota, k], 1, "%"), WARNA_KATEGORI[k]),
                                                  baris_peringkat(urut_ts[kota], len(urut_ts), "% hari tidak sehat")],
                      catatan=[f"{fmt(jml.loc[kota, k], 0)} dari {fmt(total[kota], 0)} hari · estimasi CAMS"])
              for kota in pct.index]
        fig.add_trace(go.Bar(
            y=label_y, x=pct[k], name=k, orientation="h",
            marker=dict(color=WARNA_KATEGORI[k], line=garis_kategori(k)),
            customdata=tt, hovertemplate=HOVER_TEMPLATE,
            meta=dict(entitas=[{"kota": kota, "pulau": pulau[kota]} for kota in pct.index]),
        ))
    fig.update_layout(barmode="stack", bargap=0.25, legend_traceorder="normal")
    fig.update_xaxes(title_text="% hari", range=[0, 100], ticksuffix="%")
    fig = terapkan_tema(fig, "Komposisi hari per kategori ISPU di setiap kota",
                        "Diurutkan dari persentase hari Tidak Sehat ke atas yang tertinggi; "
                        "estimasi CAMS (cenderung lebih tinggi dari stasiun)", tinggi=640)
    return apply_tooltip_style(fig, "batang", klik=["kota"])


# ---------------------------------------------------------------------------
# 2. Tren
# ---------------------------------------------------------------------------
def line_bulanan_pulau(bulanan_pulau: pd.DataFrame, kolom: str = "rata2_ispu",
                       tahun_indikatif: int | None = None) -> go.Figure:
    """Line chart rata-rata ISPU bulanan per pulau (seluruh periode)."""
    fig = go.Figure()
    for p in [p for p in URUTAN_PULAU if p in set(bulanan_pulau["pulau"])]:
        d = bulanan_pulau[bulanan_pulau["pulau"] == p].sort_values("periode")
        per = pd.to_datetime(d["periode"])
        tt = [tooltip(bulan_tahun(t), [baris_tt(p, fmt(v, 1, "ISPU"), WARNA_PULAU[p])], kategori_dari=v,
                      catatan=["rata-rata semua kota di pulau ini · estimasi CAMS"],
                      indikatif=tahun_indikatif is not None and t.year == tahun_indikatif)
              for t, v in zip(per, d[kolom])]
        fig.add_trace(go.Scatter(
            x=d["periode"], y=d[kolom], name=p, mode="lines",
            line=dict(color=WARNA_PULAU[p], width=2),
            customdata=tt, hovertemplate=HOVER_TEMPLATE,
            meta=dict(entitas=[{"pulau": p, "bulan": t.month, "tahun": t.year} for t in per]),
        ))
    garis_batas(fig)
    fig.update_yaxes(title_text="Rata-rata ISPU bulanan (estimasi CAMS)")
    fig.update_xaxes(title_text="")
    akhir = pd.to_datetime(bulanan_pulau["periode"]).max()
    awal = pd.to_datetime(bulanan_pulau["periode"]).min()
    sumbu_tanggal_id(fig, pd.to_datetime(bulanan_pulau["periode"]).min(), akhir, "QS")
    sub = (f"{NAMA_BULAN_PENDEK[awal.month]} {awal.year} – {NAMA_BULAN_PENDEK[akhir.month]} {akhir.year}; "
           "rata-rata semua kota dalam satu pulau")
    if tahun_indikatif is not None and awal <= pd.Timestamp(tahun_indikatif, 1, 1) <= akhir:
        # Tahun terakhir ditandai: lonjakannya berstatus Indikatif (perlu konfirmasi sumber eksternal)
        fig.add_vrect(x0=pd.Timestamp(tahun_indikatif, 1, 1) - pd.Timedelta(days=15), x1=akhir + pd.Timedelta(days=15),
                      fillcolor="#9c9c9c", opacity=0.12, line_width=0, layer="below",
                      annotation_text=f"{tahun_indikatif}: Indikatif (perlu konfirmasi)", annotation_position="top left",
                      annotation_font=dict(size=11, color=TINTA_2))
        sub += f"; area abu-abu = {tahun_indikatif}, berstatus Indikatif"
    return apply_tooltip_style(terapkan_tema(fig, "Tren rata-rata ISPU bulanan per pulau", sub), "garis_multi", klik=["pulau"])


def ringkas_antartahun(harian: pd.DataFrame, bulan_maks: int = 10, kunci: str = "kota") -> pd.DataFrame:
    """Rata-rata ISPU & jumlah hari tidak sehat per kunci per tahun, HANYA bulan 1..bulan_maks."""
    d = harian[harian["bulan"] <= bulan_maks]
    hasil = (d.groupby([kunci, "tahun"], observed=True)
             .agg(jumlah_hari=("ispu_max", "size"), rata2_ispu=("ispu_max", "mean"),
                  hari_tidak_sehat=("tidak_sehat", "sum"), hari_berbahaya=("berbahaya", "sum"))
             .reset_index())
    hasil["hari_tidak_sehat"] = hasil["hari_tidak_sehat"].astype(int)
    hasil["hari_berbahaya"] = hasil["hari_berbahaya"].astype(int)
    hasil["pct_hari_tidak_sehat"] = 100 * hasil["hari_tidak_sehat"] / hasil["jumlah_hari"]
    hasil["periode"] = label_periode(bulan_maks)
    return hasil


def bar_antartahun(harian: pd.DataFrame, metrik: str = "rata2_ispu", bulan_maks: int = 10) -> go.Figure:
    """Grouped bar per kota × tahun untuk periode yang sama (Jan–bulan_maks) setiap tahun."""
    data = ringkas_antartahun(harian, bulan_maks)
    tahun = sorted(data["tahun"].unique())
    # Ramp biru ordinal (tahun lama terang → tahun baru gelap), mulai dari step 250
    langkah = {1: ["#1b64be"], 2: ["#84b9f3", "#1757ac"], 3: ["#9dc8f7", "#338ced", "#0e3d7e"],
               4: ["#b6d5f8", "#6aabf1", "#2370cd", "#0e3d7e"]}
    if DASHBOARD:  # tahun stabil = biru tua bertingkat; tahun terakhir (Indikatif) = oranye sorotan
        ramp = ["#9AAAC2", "#5E7593", "#1C2541"][-(len(tahun) - 1):] if len(tahun) > 1 else []
        warna = dict(zip(tahun, ramp + [SOROT]))
    else:
        warna = dict(zip(tahun, langkah.get(len(tahun), RAMP_BIRU[-len(tahun):])))
    urutan = _urut_kota(harian)
    judul_y = {"rata2_ispu": "Rata-rata ISPU",
               "hari_tidak_sehat": "Jumlah hari tidak sehat (ISPU > 100)",
               "pct_hari_tidak_sehat": "% hari tidak sehat"}[metrik]
    # Angka berbasis ambang absolut diberi label karena CAMS cenderung lebih tinggi dari stasiun
    label_cams = " (estimasi CAMS, cenderung lebih tinggi)" if metrik != "rata2_ispu" else ""
    tahun_akhir = int(harian["tahun"].max())
    per = label_periode(bulan_maks)
    pulau_kota = harian.groupby("kota")["pulau"].first().to_dict()
    fig = go.Figure()
    for t in tahun:
        d = data[data["tahun"] == t].set_index("kota").reindex(urutan)
        lalu = data[data["tahun"] == t - 1].set_index("kota").reindex(urutan)
        tt = []
        for kota in urutan:
            v = d.loc[kota, metrik]
            if metrik == "rata2_ispu":
                baris = [baris_tt("Rata-rata ISPU", fmt(v, 1, "ISPU"), warna[t])]
                v0 = lalu.loc[kota, metrik] if t - 1 in tahun else np.nan
                cat = [f"{'+' if v >= v0 else ''}{fmt(100 * (v / v0 - 1), 1, '%')} dibanding {t - 1}"] if pd.notna(v0) and pd.notna(v) else []
                kat = v
            else:
                baris = [baris_tt(judul_y.split(" (")[0], fmt(v, 0 if metrik == "hari_tidak_sehat" else 1,
                                                                "hari" if metrik == "hari_tidak_sehat" else "%"), warna[t]),
                         baris_tt("% hari tidak sehat", fmt(d.loc[kota, "pct_hari_tidak_sehat"], 1, "%"))]
                cat, kat = ["estimasi CAMS (cenderung lebih tinggi)"], None
            tt.append(tooltip(f"{kota} · {t} ({per})", baris, kategori_dari=kat, catatan=cat, indikatif=t == tahun_akhir))
        fig.add_trace(go.Bar(
            x=urutan, y=d[metrik], name=f"{t} ({per})",
            marker=dict(color=warna[t], line=dict(color=GARIS_PEMISAH, width=1)),
            customdata=tt, hovertemplate=HOVER_TEMPLATE,
            meta=dict(entitas=[{"kota": kota, "pulau": pulau_kota.get(kota), "tahun": int(t)} for kota in urutan]),
        ))
    fig.update_layout(barmode="group", bargap=0.2, bargroupgap=0.05)
    fig.update_yaxes(title_text=judul_y)
    fig.update_xaxes(tickangle=-35)
    fig = terapkan_tema(fig, f"{judul_y} per kota{label_cams}, {label_periode(bulan_maks)} setiap tahun",
                        f"Periode dibuat sama ({label_periode(bulan_maks)}) karena data {tahun_akhir} hanya sampai "
                        f"{NAMA_BULAN_PENDEK[bulan_maks]}; kota diurutkan per pulau (barat → timur)")
    fig.update_layout(margin_b=120)
    if not DASHBOARD:  # anotasi terakhir = keterangan sumber (tidak ada di mode dashboard)
        fig.layout.annotations[-1].yshift = -80
    return apply_tooltip_style(fig, "batang", klik=["kota"])


# ---------------------------------------------------------------------------
# 3. Pola musiman
# ---------------------------------------------------------------------------
def heatmap_kota_bulan(harian: pd.DataFrame, zmaks: float | None = None) -> go.Figure:
    """Heatmap kota × bulan kalender: rata-rata ispu_max (semua tahun digabung)."""
    urutan = _urut_kota(harian)
    piv = harian.pivot_table(index="kota", columns="bulan", values="ispu_max", aggfunc="mean").reindex(urutan)
    pulau = harian.groupby("kota")["pulau"].first()
    label_y = [f"{k} · {pulau[k]}" for k in piv.index]
    label_x = [NAMA_BULAN_PENDEK[b] for b in piv.columns]
    # Tooltip per sel: nilai, kategori, dan penanda bila bulan itu termasuk 3 bulan tertinggi kota tersebut
    tiga = {k: set(piv.loc[k].nlargest(3).index) for k in piv.index}
    tt = [[tooltip(f"{k} · {NAMA_BULAN_PENDEK[b]}", [baris_tt("Rata-rata ISPU", fmt(piv.loc[k, b], 1, "ISPU"), SOROT)],
                   kategori_dari=piv.loc[k, b],
                   catatan=["★ 3 bulan puncak kota (tertinggi pada data ini)" if b in tiga[k] else ""])
           for b in piv.columns] for k in piv.index]
    fig = go.Figure(go.Heatmap(
        z=piv.values, x=label_x, y=label_y, colorscale=SKALA_BIRU, zmin=0, zmax=zmaks,
        text=[["" if np.isnan(v) else f"{v:.0f}" for v in baris] for baris in piv.values],
        texttemplate="%{text}", textfont=dict(size=11),
        xgap=2, ygap=2,
        colorbar=dict(title=dict(text="Rata-rata<br>ISPU", font=dict(color=TINTA_2)), thickness=12),
        customdata=tt, hovertemplate=HOVER_TEMPLATE,
        meta=dict(entitas=[[{"kota": k, "pulau": pulau[k], "bulan": int(b)} for b in piv.columns] for k in piv.index]),
    ))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(showgrid=False, side="top")
    # Cakupan tahun per bulan dihitung dari data (bulan bisa diwakili jumlah tahun yang berbeda)
    tahun_per_bulan = harian.groupby("bulan")["tahun"].agg(lambda s: f"{s.min()}–{s.max()}" if s.nunique() > 1 else str(s.min()))
    kelompok = []
    for rentang_th, bulan in tahun_per_bulan.groupby(tahun_per_bulan):
        b = sorted(bulan.index)
        label_b = NAMA_BULAN_PENDEK[b[0]] if len(b) == 1 else f"{NAMA_BULAN_PENDEK[b[0]]}–{NAMA_BULAN_PENDEK[b[-1]]}"
        kelompok.append((b[0], f"{label_b}: {rentang_th}"))
    sub = "Rata-rata seluruh tahun per bulan kalender; cakupan tahun " + ", ".join(t for _, t in sorted(kelompok))
    if zmaks is not None:
        sub += f". Skala warna dibatasi pada {zmaks:g}; angka di sel adalah nilai sebenarnya"
    return apply_tooltip_style(terapkan_tema(fig, "Pola musiman: rata-rata ISPU per kota per bulan", sub, tinggi=640),
                               "heatmap", klik=["kota", "bulan"], dialog="kota")


# ---------------------------------------------------------------------------
# 4. Parameter kritis
# ---------------------------------------------------------------------------
def bar_parameter_kritis(harian: pd.DataFrame, kelompok: str = "pulau", hanya_tidak_sehat: bool = False) -> go.Figure:
    """Stacked bar 100%: komposisi parameter kritis per kelompok (pulau/kota)."""
    d = harian[harian["tidak_sehat"].fillna(False).astype(bool)] if hanya_tidak_sehat else harian
    pct = pd.crosstab(d[kelompok], d["parameter_kritis"], normalize="index") * 100
    pct = pct.reindex(columns=[p for p in URUTAN_POLUTAN if p in pct.columns])
    urut = [p for p in URUTAN_PULAU if p in pct.index] if kelompok == "pulau" else list(pct.index)
    pct = pct.reindex(urut[::-1])
    n = d.groupby(kelompok).size()
    jml = pd.crosstab(d[kelompok], d["parameter_kritis"]).reindex(index=pct.index, columns=pct.columns).fillna(0)
    label_y = [f"{k} (n={n[k]:,} hari)".replace(",", ".") for k in pct.index]
    fig = go.Figure()
    for p in pct.columns:
        tt = [tooltip(k, [baris_tt(f"{p} sebagai parameter kritis", fmt(pct.loc[k, p], 1, "%"), WARNA_POLUTAN[p])],
                      catatan=[f"{fmt(jml.loc[k, p], 0)} dari {fmt(n[k], 0)} hari"
                               + (" tidak sehat" if hanya_tidak_sehat else "") + " · estimasi CAMS"])
              for k in pct.index]
        fig.add_trace(go.Bar(
            y=label_y, x=pct[p], name=p, orientation="h",
            marker=dict(color=WARNA_POLUTAN[p], line=dict(color=GARIS_PEMISAH, width=1)),
            customdata=tt, hovertemplate=HOVER_TEMPLATE,
            meta=dict(entitas=[{kelompok: k, "polutan": p} for k in pct.index]),
        ))
    fig.update_layout(barmode="stack", bargap=0.3, legend_traceorder="normal")
    fig.update_xaxes(title_text="% hari", range=[0, 100], ticksuffix="%")
    judul = "Komposisi parameter kritis per " + kelompok
    sub = "Hanya hari tidak sehat (ISPU > 100)" if hanya_tidak_sehat else "Semua hari; parameter kritis = polutan dengan sub-indeks ISPU tertinggi"
    sub += ".<br>Estimasi CAMS; porsi O3 belum terkonfirmasi stasiun (lihat halaman Validasi)"
    fig = terapkan_tema(fig, judul, sub, tinggi=480)
    fig.update_layout(margin_t=135)  # ruang untuk subjudul dua baris + legenda
    return apply_tooltip_style(fig, "batang", klik=[kelompok, "polutan"])


# ---------------------------------------------------------------------------
# 5. Korelasi
# ---------------------------------------------------------------------------
def matriks_korelasi(harian: pd.DataFrame, kolom: list[str] | None = None, metode: str = "spearman",
                     per_kota: bool = False) -> pd.DataFrame:
    """Matriks korelasi antar konsentrasi polutan.

    per_kota=False: semua kota & hari digabung (bisa didominasi perbedaan antarkota).
    per_kota=True : median dari matriks korelasi masing-masing kota (pola di dalam kota).
    """
    kolom = kolom or ["pm10_ugm3", "pm25_ugm3", "so2_ugm3", "co_ugm3", "o3_ugm3", "no2_ugm3"]
    nama = {"pm10_ugm3": "PM10", "pm25_ugm3": "PM2.5", "so2_ugm3": "SO2", "co_ugm3": "CO", "o3_ugm3": "O3", "no2_ugm3": "NO2"}
    if per_kota:
        mats = [g[kolom].corr(method=metode).values for _, g in harian.groupby("kota")]
        kor = pd.DataFrame(np.median(np.stack(mats), axis=0), index=kolom, columns=kolom)
    else:
        kor = harian[kolom].corr(method=metode)
    return kor.rename(index=nama, columns=nama)


def heatmap_korelasi(harian: pd.DataFrame, kolom: list[str] | None = None, metode: str = "spearman",
                     per_kota: bool = False, subjudul: str | None = None) -> go.Figure:
    """Heatmap matriks korelasi antar konsentrasi polutan (lihat `matriks_korelasi`)."""
    kor = matriks_korelasi(harian, kolom, metode, per_kota)
    ket = "median di dalam kota" if per_kota else "semua kota & hari digabung"
    tt = [[tooltip(f"{a} – {b}", [baris_tt(f"Korelasi {metode.capitalize()} (ρ)", fmt(kor.loc[a, b], 2), SOROT)],
                   catatan=[ket, "polutan yang sama (selalu 1)" if a == b else ""])
           for b in kor.columns] for a in kor.index]
    fig = go.Figure(go.Heatmap(
        z=kor.values, x=kor.columns, y=kor.index, zmin=-1, zmax=1, colorscale=SKALA_DIVERGING,
        text=np.round(kor.values, 2), texttemplate="%{text:.2f}", xgap=2, ygap=2,
        colorbar=dict(title=dict(text="ρ", font=dict(color=TINTA_2)), thickness=12),
        customdata=tt, hovertemplate=HOVER_TEMPLATE,
        meta=dict(entitas=[[{"polutan": [a, b]} for b in kor.columns] for a in kor.index]),
    ))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(showgrid=False, side="top")
    if per_kota:
        sub = f"Median korelasi di dalam masing-masing kota ({harian['kota'].nunique()} kota)"
    else:
        sub = f"Semua kota & hari digabung (n = {len(harian):,})".replace(",", ".")
    return apply_tooltip_style(terapkan_tema(fig, f"Korelasi {metode.capitalize()} antar konsentrasi polutan",
                                             subjudul or sub, tinggi=520), "heatmap", klik=["polutan"])


# ---------------------------------------------------------------------------
# 6. Peta
# ---------------------------------------------------------------------------
POSISI_LABEL_PETA = {"Jakarta": "middle left", "Bandung": "bottom right", "Jambi": "top left",
                     "Palembang": "middle right", "Pekanbaru": "top center", "Surabaya": "bottom center",
                     "Banjarmasin": "bottom center", "Palangka Raya": "top center"}


def peta_kota(ringkasan: pd.DataFrame, warna: str = "pct_hari_tidak_sehat", ukuran: str = "rata2_ispu",
              periode: str | None = None) -> go.Figure:
    """Peta titik kota: warna = % hari tidak sehat, ukuran = rata-rata ISPU."""
    r = ringkasan.copy()
    rentang = r[ukuran].max() - r[ukuran].min()
    # Rentang ukuran dibatasi supaya titik Jakarta dan Bandung yang berdekatan tidak saling menutupi
    ukuran_px = 9 + 15 * (r[ukuran] - r[ukuran].min()) / rentang if rentang > 0 else pd.Series(16, index=r.index)
    fig = go.Figure(go.Scattergeo(
        lon=r["lon"], lat=r["lat"], text=r["kota"], mode="markers+text",
        textposition=[POSISI_LABEL_PETA.get(k, "top center") for k in r["kota"]],
        textfont=dict(size=11, color=TINTA),
        marker=dict(size=ukuran_px, color=r[warna], colorscale=SKALA_BIRU, cmin=0,
                    line=dict(color=GARIS_PEMISAH, width=1.5), opacity=0.9,
                    colorbar=dict(title=dict(text="% hari<br>tidak sehat<br>(estimasi<br>CAMS)", font=dict(color=TINTA_2)),
                                  ticksuffix="%", thickness=12)),
        customdata=np.stack([r["pulau"], r[ukuran], r[warna]], axis=-1),
        hovertemplate="<b>%{text}</b> (%{customdata[0]})<br>Rata-rata ISPU: %{customdata[1]:.1f}"
                      "<br>Hari tidak sehat: %{customdata[2]:.1f}%<extra></extra>",
    ))
    fig.update_geos(
        projection_type="mercator", lonaxis_range=[94, 142], lataxis_range=[-11.5, 7],
        showland=True, landcolor="#f2f2f2", showocean=True, oceancolor="#ffffff",
        showcountries=True, countrycolor=SUMBU, coastlinecolor=SUMBU, showframe=False, resolution=50,
    )
    fig = terapkan_tema(fig, f"Peta kualitas udara {r['kota'].nunique()} kota",
                        "Warna = % hari tidak sehat (ISPU > 100), estimasi CAMS (cenderung lebih tinggi); "
                        "ukuran titik = rata-rata ISPU" + (f"; {periode}" if periode else ""), tinggi=560)
    fig.update_layout(margin=dict(l=10, r=10, t=90, b=70))
    return fig


# ---------------------------------------------------------------------------
# 7. Investigasi harian
# ---------------------------------------------------------------------------
def _tanggal_acuan(tgl: pd.Series) -> pd.Series:
    """Memetakan tanggal ke tahun acuan 2000 (tahun kabisat) supaya tahun berbeda bisa ditumpuk."""
    return pd.to_datetime(dict(year=2000, month=tgl.dt.month, day=tgl.dt.day))


def line_harian_vs_tahun_lalu(harian: pd.DataFrame, kota: str, tahun_sorot: int, bulan_maks: int = 10) -> go.Figure:
    """ispu_max harian satu kota: tahun sorot vs rentang (min–maks) & rata-rata tahun-tahun lain, periode Jan–bulan_maks."""
    d = harian[(harian["kota"] == kota) & (harian["bulan"] <= bulan_maks)].copy()
    d["x"] = _tanggal_acuan(d["tanggal"])
    lain = d[d["tahun"] != tahun_sorot]
    th_lain = sorted(lain["tahun"].unique())
    rentang = lain.groupby("x")["ispu_max"].agg(["min", "max", "mean"]).reset_index()
    sorot = d[d["tahun"] == tahun_sorot].sort_values("x")
    lbl_lain = f"{th_lain[0]}–{th_lain[-1]}"
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=rentang["x"], y=rentang["max"], mode="lines", line=dict(width=0),
                             showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=rentang["x"], y=rentang["min"], mode="lines", line=dict(width=0),
                             fill="tonexty", fillcolor="rgba(156,156,156,0.25)",
                             name=f"Rentang min–maks {lbl_lain}", hoverinfo="skip"))
    tgl = lambda t: f"{t.day} {NAMA_BULAN_PENDEK[t.month]}"  # noqa: E731
    indikatif = tahun_sorot == int(harian["tahun"].max())
    pulau_k = str(d["pulau"].iloc[0]) if len(d) else None
    from src.preprocessing import kategori_ispu
    # ±600 titik: teks tooltip dibangun SEKALI sebagai hovertemplate; per titik hanya tanggal, kategori, dsb.
    fig.add_trace(go.Scatter(x=rentang["x"], y=rentang["mean"], mode="lines",
                             line=dict(color=WARNA_KONTEKS, width=1.5), name=f"Rata-rata {lbl_lain}",
                             customdata=np.stack([[tgl(t) for t in rentang["x"]], rentang["min"], rentang["max"]], axis=-1),
                             hovertemplate=tooltip("%{customdata[0]}", [baris_tt(f"Rata-rata {lbl_lain}", "%{y:.0f} ISPU",
                                                                                 WARNA_KONTEKS)],
                                                   catatan=["rentang %{customdata[1]:.0f}–%{customdata[2]:.0f}"])
                                           + "<extra></extra>",
                             meta=dict(entitas=[{"kota": kota, "pulau": pulau_k, "bulan": t.month} for t in rentang["x"]])))
    kat = [kategori_ispu(v) for v in sorot["ispu_max"]]
    fig.add_trace(go.Scatter(x=sorot["x"], y=sorot["ispu_max"], mode="lines",
                             line=dict(color=PALET_KATEGORIKAL[0], width=2), name=str(tahun_sorot),
                             customdata=np.stack([[f"{tgl(t)} {tahun_sorot}" for t in sorot["x"]],
                                                  [f"{titik(WARNA_KATEGORI.get(k))}<span style='color:{TOOLTIP_REDUP}'>Kategori"
                                                   f"</span>{_SPASI}{k}" for k in kat],
                                                  sorot["parameter_kritis"]], axis=-1),
                             hovertemplate=tooltip("%{customdata[0]}", [baris_tt(f"ISPU {kota}", "%{y:.0f} ISPU",
                                                                                 PALET_KATEGORIKAL[0]),
                                                                        f"%{{customdata[1]}}"],
                                                   catatan=["Polutan kritis: %{customdata[2]}"], indikatif=indikatif)
                                           + "<extra></extra>",
                             meta=dict(entitas=[{"kota": kota, "pulau": pulau_k, "bulan": t.month} for t in sorot["x"]])))
    garis_batas(fig)
    fig.update_xaxes(title_text="")
    sumbu_tanggal_id(fig, "2000-01-01", f"2000-{bulan_maks:02d}-28", "MS", gaya="bulan")
    fig.update_yaxes(title_text="ISPU harian (ispu_max)")
    fig = terapkan_tema(fig, f"{kota}: ISPU harian {tahun_sorot} dibanding {lbl_lain} ({label_periode(bulan_maks)})",
                        "Pita abu-abu = rentang nilai terendah–tertinggi pada tanggal yang sama di tahun-tahun sebelumnya")
    return apply_tooltip_style(fig, "garis", klik=["bulan"])


def line_harian_kota(harian: pd.DataFrame, daftar_kota: list[str], mulai: str, selesai: str) -> go.Figure:
    """ispu_max harian beberapa kota pada rentang tanggal yang sama."""
    d = harian[harian["kota"].isin(daftar_kota) & harian["tanggal"].between(mulai, selesai)]
    fig = go.Figure()
    for i, k in enumerate(daftar_kota):
        dk = d[d["kota"] == k].sort_values("tanggal")
        fig.add_trace(go.Scatter(x=dk["tanggal"], y=dk["ispu_max"], name=k, mode="lines",
                                 line=dict(color=PALET_KATEGORIKAL[i], width=2),
                                 customdata=dk["parameter_kritis"],
                                 hovertemplate=k + "<br>%{x|%d %b %Y}: %{y:.0f} (kritis: %{customdata})<extra></extra>"))
    garis_batas(fig)
    fig.update_yaxes(title_text="ISPU harian (ispu_max)")
    fig.update_xaxes(title_text="")
    m, s = pd.Timestamp(mulai), pd.Timestamp(selesai)
    sumbu_tanggal_id(fig, m, s, "SMS", gaya="hari")
    return terapkan_tema(fig, f"ISPU harian {', '.join(daftar_kota)}",
                         f"{m.day} {NAMA_BULAN_PENDEK[m.month]} – {s.day} {NAMA_BULAN_PENDEK[s.month]} {s.year}")


# ---------------------------------------------------------------------------
# 8. Validasi CAMS vs stasiun
# ---------------------------------------------------------------------------
def scatter_validasi(gabung: pd.DataFrame, x: str = "ispu_dlh", y: str = "ispu_cams", r: float | None = None) -> go.Figure:
    """Scatter harian CAMS vs rata-rata SPKU DLH dengan garis 1:1."""
    batas = [0, float(np.nanmax(gabung[[x, y]].values)) * 1.05]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=batas, y=batas, mode="lines", line=dict(color=TINTA_2, width=1, dash="dash"),
                             name="Garis 1:1 (nilai sama)", hoverinfo="skip"))
    # >1.000 titik: teks tooltip dibangun SEKALI sebagai hovertemplate; per titik hanya tanggal & selisih (hemat data).
    # Nilai x/y diformat Plotly memakai layout.separators ",." (koma desimal Indonesia).
    selisih = (gabung[y] - gabung[x]).round()
    cd = np.stack([[f"{t.day} {NAMA_BULAN_PENDEK[t.month]} {t.year}" for t in gabung["tanggal"]],
                   [("+" if s >= 0 else "−") + fmt(abs(s), 0) if pd.notna(s) else "–" for s in selisih]], axis=-1)
    tpl = tooltip("%{customdata[0]}", [baris_tt("Stasiun DLH", "%{x:.0f} ISPU", PALET_KATEGORIKAL[0]),
                                       baris_tt("Estimasi CAMS", "%{y:.0f} ISPU", PALET_KATEGORIKAL[1])],
                  catatan=["CAMS %{customdata[1]} poin dari stasiun"]) + "<extra></extra>"
    fig.add_trace(go.Scatter(
        x=gabung[x], y=gabung[y], mode="markers", name="Hari",
        marker=dict(color=PALET_KATEGORIKAL[0], size=8, opacity=0.4, line=dict(color=GARIS_PEMISAH, width=0.5)),
        customdata=cd, hovertemplate=tpl,
        meta=dict(entitas=[{"kota": "Jakarta", "pulau": "Jawa", "bulan": t.month, "tahun": t.year} for t in gabung["tanggal"]]),
    ))
    fig.update_xaxes(title_text="ISPU stasiun DLH (rata-rata SPKU yang tersedia)", range=batas)
    fig.update_yaxes(title_text="ISPU estimasi CAMS (Jakarta)", range=batas, scaleanchor="x", scaleratio=1)
    sub = "Titik di atas garis putus-putus = CAMS lebih tinggi dari stasiun"
    if r is not None:
        sub = f"Korelasi Pearson harian r = {r:.2f}. " + sub
    return apply_tooltip_style(terapkan_tema(fig, "Validasi harian: CAMS vs stasiun DLH Jakarta", sub,
                                             sumber=SUMBER_VALIDASI, tinggi=620), "titik", klik=["bulan", "tahun"])


def line_validasi_bulanan(bulanan: pd.DataFrame) -> go.Figure:
    """Rata-rata ISPU bulanan CAMS vs DLH Jakarta (kolom: periode, ispu_cams, ispu_dlh)."""
    # Lengkapi semua bulan supaya bulan tanpa data stasiun tampil sebagai celah (garis tidak disambung)
    b = bulanan.assign(periode=pd.to_datetime(bulanan["periode"])).set_index("periode").sort_index()
    b = b.reindex(pd.date_range(b.index.min(), b.index.max(), freq="MS")).rename_axis("periode").reset_index()
    bulanan = b
    fig = go.Figure()
    for i, (kol, nama) in enumerate([("ispu_dlh", "Stasiun DLH (rata-rata SPKU yang tersedia)"), ("ispu_cams", "Estimasi CAMS")]):
        fig.add_trace(go.Scatter(x=bulanan["periode"], y=bulanan[kol], name=nama, mode="lines+markers",
                                 line=dict(color=PALET_KATEGORIKAL[i], width=2),
                                 marker=dict(size=8, line=dict(color=GARIS_PEMISAH, width=2)),
                                 customdata=[tooltip(bulan_tahun(t), [baris_tt(nama.split(" (")[0], fmt(v, 1, "ISPU"),
                                                                               PALET_KATEGORIKAL[i])], kategori_dari=v)
                                             for t, v in zip(bulanan["periode"], bulanan[kol])],
                                 hovertemplate=HOVER_TEMPLATE,
                                 meta=dict(entitas=[{"kota": "Jakarta", "pulau": "Jawa", "bulan": t.month, "tahun": t.year}
                                                    for t in bulanan["periode"]])))
    garis_batas(fig)
    fig.update_yaxes(title_text="Rata-rata ISPU bulanan", rangemode="tozero")
    fig.update_xaxes(title_text="")
    sumbu_tanggal_id(fig, bulanan["periode"].min(), bulanan["periode"].max(), "QS")
    return apply_tooltip_style(terapkan_tema(fig, "Validasi bulanan: CAMS vs stasiun DLH Jakarta",
                         "Hanya hari yang tersedia di kedua sumber" + (
                             "; celah = bulan tanpa data stasiun (" + ", ".join(
                                 f"{NAMA_BULAN_PENDEK[t.month]} {t.year}"
                                 for t in bulanan.loc[bulanan["ispu_dlh"].isna(), "periode"]) + ")"
                             if bulanan["ispu_dlh"].isna().any() else ""),
                         sumber=SUMBER_VALIDASI), "garis", klik=["bulan", "tahun"])


# ---------------------------------------------------------------------------
# 9. Dashboard: ranking relatif & kalender risiko
# ---------------------------------------------------------------------------
def bar_rasio_kota(ringkas: pd.DataFrame, median_acuan: float, kolom: str = "rata2_ispu",
                   sorot: str | None = None) -> go.Figure:
    """Bar horizontal: rasio rata-rata ISPU kota terhadap median nasional (acuan relatif).

    Tema dashboard: gaya "pill bars" — batang netral ramping, kota `sorot` diberi warna sorotan.
    """
    r = ringkas.assign(rasio=ringkas[kolom] / median_acuan).sort_values("rasio")
    peringkat = {k: i + 1 for i, k in enumerate(r["kota"].iloc[::-1])}

    def ent(d):
        return dict(entitas=[{"kota": k, "pulau": p} for k, p in zip(d["kota"], d["pulau"])])

    def tt_rasio(d, warna):
        return [tooltip(f"{k} ({p})", [baris_tt("Rasio thd median nasional", fmt(x, 2, "×"), warna),
                                       baris_tt("Rata-rata ISPU", fmt(v, 1, "ISPU")),
                                       baris_peringkat(peringkat[k], len(peringkat), "rata-rata ISPU")], kategori_dari=v,
                        catatan=[f"{fmt(abs(100 * (x - 1)), 0, '%')} {'di atas' if x >= 1 else 'di bawah'} median "
                                 f"({fmt(median_acuan, 1)}) · estimasi CAMS"])
                for k, p, x, v in zip(d["kota"], d["pulau"], d["rasio"], d[kolom])]
    fig = go.Figure()
    if DASHBOARD:
        for nama, d, warna in [("Kota lain", r[r["kota"] != sorot], NETRAL_BATANG),
                               (f"{sorot} (terpilih)", r[r["kota"] == sorot], SOROT)]:
            if d.empty:
                continue
            fig.add_trace(go.Bar(
                y=d["kota"], x=d["rasio"], name=nama, orientation="h", width=0.5,
                marker=dict(color=warna, line=dict(width=0)),
                customdata=tt_rasio(d, warna), hovertemplate=HOVER_TEMPLATE, meta=ent(d),
            ))
        fig.add_vline(x=1, line=dict(color=TINTA_2, width=1, dash="dot"),
                      annotation_text="Median nasional (1×)", annotation_position="bottom right",
                      annotation_font=dict(size=11, color=TINTA_2))
        fig.update_layout(barmode="overlay", yaxis=dict(categoryorder="array", categoryarray=r["kota"].tolist()))
        fig.update_xaxes(title_text="Rasio rata-rata ISPU terhadap median nasional", ticksuffix="×",
                         rangemode="tozero", showline=False)
        fig.update_yaxes(showgrid=False, showline=False)
        fig = terapkan_tema(fig, "Peringkat relatif kota",
                            "1× = sama dengan median rata-rata kota; batang oranye = kota tertinggi/terpilih",
                            tinggi=max(380, 30 * len(r) + 220))
        return apply_tooltip_style(fig, "batang", klik=["kota"], dialog="kota")
    for p in [p for p in URUTAN_PULAU if p in set(r["pulau"])]:
        d = r[r["pulau"] == p]
        fig.add_trace(go.Bar(
            y=d["kota"], x=d["rasio"], name=p, orientation="h",
            marker=dict(color=WARNA_PULAU[p], line=dict(color=GARIS_PEMISAH, width=1)),
            customdata=tt_rasio(d, WARNA_PULAU[p]), hovertemplate=HOVER_TEMPLATE, meta=ent(d),
        ))
    fig.add_vline(x=1, line=dict(color=TINTA_2, width=1, dash="dash"),
                  annotation_text="Median nasional (1×)", annotation_position="bottom right",
                  annotation_font=dict(size=11, color=TINTA_2))
    fig.update_layout(barmode="overlay", bargap=0.25, yaxis=dict(categoryorder="array", categoryarray=r["kota"].tolist()))
    fig.update_xaxes(title_text="Rasio rata-rata ISPU terhadap median nasional", ticksuffix="×", rangemode="tozero")
    fig = terapkan_tema(fig, "Peringkat relatif kota", "1× = sama dengan median rata-rata kota; warna = pulau",
                        tinggi=max(380, 34 * len(r) + 220))
    fig.update_layout(margin_t=170)
    return apply_tooltip_style(fig, "batang", klik=["kota"], dialog="kota")


def kalender_risiko_fig(kal: pd.DataFrame, periode: str | None = None) -> go.Figure:
    """Kalender risiko kota × bulan.

    Kotak berisi warna penuh = rata-rata bulan di atas kuartil atas nasional;
    kotak bergaris tepi tebal = termasuk 3 bulan puncak kota itu sendiri (bisa keduanya).
    """
    k = kal.copy()
    urut = _urut_kota(k)
    k["x"] = k["bulan"].map(NAMA_BULAN_PENDEK)
    status = np.select([k["risiko_nasional"] & k["puncak_lokal"], k["risiko_nasional"], k["puncak_lokal"]],
                       ["Di atas kuartil atas nasional & puncak kota", "Di atas kuartil atas nasional",
                        "Puncak kota (3 bulan tertinggi)"], default="Di bawah kedua ambang")
    k["status"] = status
    k["tt"] = [tooltip(f"{kota} · {x}", [baris_tt("Rata-rata ISPU", fmt(v, 1, "ISPU"), KALENDER_ISI)], kategori_dari=v,
                       catatan=["★ 3 bulan puncak kota" if pk else "",
                                "▲ di atas kuartil atas nasional" if rn else "",
                                "di bawah kedua ambang" if not (pk or rn) else "",
                                f"rata-rata bulanan {periode}" if periode else ""])
               for kota, x, v, pk, rn in zip(k["kota"], k["x"], k["rata2_ispu"], k["puncak_lokal"], k["risiko_nasional"])]
    fig = go.Figure()
    ent = lambda d: dict(entitas=[{"kota": a, "pulau": p, "bulan": int(b)}  # noqa: E731
                                  for a, p, b in zip(d["kota"], d["pulau"], d["bulan"])])
    lain = k[~k["risiko_nasional"] & ~k["puncak_lokal"]]
    fig.add_trace(go.Scatter(x=lain["x"], y=lain["kota"], mode="markers", name="Di bawah kedua ambang",
                             marker=dict(symbol="square", size=10, color=NETRAL),
                             customdata=lain["tt"], hovertemplate=HOVER_TEMPLATE, meta=ent(lain)))
    nas = k[k["risiko_nasional"]]
    fig.add_trace(go.Scatter(x=nas["x"], y=nas["kota"], mode="markers", name="Di atas kuartil atas nasional (warna penuh)",
                             marker=dict(symbol="square", size=24, color=KALENDER_ISI, line=dict(color=GARIS_PEMISAH, width=1)),
                             customdata=nas["tt"], hovertemplate=HOVER_TEMPLATE, meta=ent(nas)))
    lok = k[k["puncak_lokal"]]
    fig.add_trace(go.Scatter(x=lok["x"], y=lok["kota"], mode="markers", name="3 bulan puncak kota (garis tepi)",
                             marker=dict(symbol="square-open", size=26, color=KALENDER_TEPI, line=dict(width=3)),
                             customdata=lok["tt"], hovertemplate=HOVER_TEMPLATE, meta=ent(lok)))
    fig.update_xaxes(categoryorder="array", categoryarray=list(NAMA_BULAN_PENDEK.values()), side="top", showgrid=False)
    fig.update_yaxes(categoryorder="array", categoryarray=urut[::-1], showgrid=False)
    fig = terapkan_tema(fig, "Kalender risiko kota × bulan",
                        (f"Rata-rata bulanan {periode}. " if periode else "")
                        + "Warna penuh = di atas kuartil atas nasional; garis tepi tebal = 3 bulan puncak kota itu sendiri",
                        tinggi=max(360, 36 * k["kota"].nunique() + 240))
    fig.update_layout(legend=dict(y=-0.02, yanchor="top"), margin_b=130)
    if not DASHBOARD:  # anotasi terakhir = keterangan sumber (tidak ada di mode dashboard)
        fig.layout.annotations[-1].yshift = -85
    return apply_tooltip_style(fig, "kalender", klik=["kota", "bulan"])


# ---------------------------------------------------------------------------
# 10. Grafik interaktif dashboard (tema kartu terang)
# ---------------------------------------------------------------------------
def tren_bulanan_nasional(bulanan: pd.DataFrame, tahun_indikatif: int | None = None,
                          batas: float = 100) -> go.Figure:
    """Garis rata-rata ISPU bulanan (data terfilter) + garis batas putus-putus + anotasi puncak.

    `bulanan` berkolom tahun, bulan, rata2_ispu (hasil agregat per tahun-bulan).
    """
    b = bulanan.sort_values(["tahun", "bulan"]).copy()
    b["periode"] = pd.to_datetime(dict(year=b["tahun"], month=b["bulan"], day=1))
    fig = go.Figure(go.Scatter(
        x=b["periode"], y=b["rata2_ispu"], mode="lines", name="Rata-rata ISPU",
        # garis = turunan #5BC0DE yang lebih gelap (#2A9BC4, 3,2:1 di atas putih); #5BC0DE asli hanya 2,1:1
        line=dict(color="#2A9BC4" if DASHBOARD else PALET_KATEGORIKAL[0], width=2.5, shape="spline", smoothing=0.6),
        fill="tozeroy", fillcolor="rgba(91,192,222,0.12)",
        customdata=_tt_tren(b, tahun_indikatif), hovertemplate=HOVER_TEMPLATE, meta=_ent_tren(b)))
    fig.add_hline(y=batas, line=dict(color=SOROT, width=1.5, dash="dash"),
                  annotation_text=f"Batas Tidak Sehat ({batas:g})", annotation_position="top left",
                  annotation_font=dict(size=11, color="#B45309" if DASHBOARD else TINTA_2))
    puncak = b.loc[b["rata2_ispu"].idxmax()]
    fig.add_trace(go.Scatter(x=[puncak["periode"]], y=[puncak["rata2_ispu"]], mode="markers", showlegend=False,
                             marker=dict(size=11, color=SOROT, line=dict(color="#FFFFFF", width=2)), hoverinfo="skip"))
    fig.add_annotation(x=puncak["periode"], y=puncak["rata2_ispu"], ax=-40, ay=-28, showarrow=True, arrowhead=0,
                       arrowcolor=SOROT, text=f"Puncak {NAMA_BULAN_PENDEK[int(puncak['bulan'])]} {int(puncak['tahun'])}: "
                                              f"{puncak['rata2_ispu']:.0f}".replace(".", ","),
                       font=dict(size=11, color=TINTA), bgcolor="#FFFFFF", bordercolor="#E5E0D8", borderpad=3)
    if tahun_indikatif is not None and b["periode"].min() <= pd.Timestamp(tahun_indikatif, 1, 1) <= b["periode"].max():
        fig.add_vrect(x0=pd.Timestamp(tahun_indikatif, 1, 1) - pd.Timedelta(days=15),
                      x1=b["periode"].max() + pd.Timedelta(days=15), fillcolor="#3A506B", opacity=0.06,
                      line_width=0, layer="below", annotation_text=f"{tahun_indikatif}: Indikatif",
                      annotation_position="bottom left", annotation_font=dict(size=10, color=TINTA_2))
    fig.update_yaxes(title_text="Rata-rata ISPU (estimasi CAMS)", rangemode="tozero")
    fig.update_xaxes(title_text="")
    sumbu_tanggal_id(fig, b["periode"].min(), b["periode"].max(), "QS")
    return apply_tooltip_style(terapkan_tema(fig, "Tren rata-rata ISPU bulanan",
                                             "Rata-rata semua kota terpilih per bulan; estimasi CAMS (cenderung lebih tinggi)",
                                             tinggi=380), "garis", klik=["bulan", "tahun"], dialog="bulan")


def _ent_tren(b: pd.DataFrame) -> dict:
    return dict(entitas=[{"bulan": int(m), "tahun": int(t)} for t, m in zip(b["tahun"], b["bulan"])])


def _tt_tren(b: pd.DataFrame, tahun_indikatif: int | None) -> list[str]:
    """Tooltip tren bulanan: 'Nov 2025' · ● Rata-rata ISPU 31,8 ISPU · kategori · Indikatif (tahun terakhir)."""
    return [tooltip(bulan_tahun(t), [baris_tt("Rata-rata ISPU", fmt(v, 1, "ISPU"), "#5BC0DE")], kategori_dari=v,
                    catatan=["rata-rata semua kota terpilih · estimasi CAMS"],
                    indikatif=tahun_indikatif is not None and t.year == tahun_indikatif)
            for t, v in zip(b["periode"], b["rata2_ispu"])]


def tren_ringkas(bulanan: pd.DataFrame, tahun_indikatif: int | None = None, batas: float = 100) -> go.Figure:
    """Versi ringkas tren bulanan untuk kartu sempit Beranda: spline + area tipis, garis batas putus-putus berlabel,
    label sumbu-x per 6 bulan (Jan/Jul), tanpa legenda dan tanpa anotasi puncak (puncak disebut di judul kartu).

    `bulanan` berkolom tahun, bulan, rata2_ispu (hasil agregat per tahun-bulan). Tidak ada perhitungan baru."""
    b = bulanan.sort_values(["tahun", "bulan"]).copy()
    b["periode"] = pd.to_datetime(dict(year=b["tahun"], month=b["bulan"], day=1))
    fig = go.Figure(go.Scatter(
        x=b["periode"], y=b["rata2_ispu"], mode="lines", showlegend=False, customdata=_tt_tren(b, tahun_indikatif),
        line=dict(color="#2A9BC4" if DASHBOARD else PALET_KATEGORIKAL[0], width=2.2, shape="spline", smoothing=0.7),
        fill="tozeroy", fillcolor="rgba(91,192,222,0.10)", hovertemplate=HOVER_TEMPLATE, meta=_ent_tren(b)))
    fig.add_hline(y=batas, line=dict(color=SOROT, width=1.4, dash="dash"),
                  annotation_text=f"Batas Tidak Sehat ({batas:g})", annotation_position="top left",
                  annotation_font=dict(size=10, color="#B45309" if DASHBOARD else TINTA_2))
    if tahun_indikatif is not None and b["periode"].min() <= pd.Timestamp(tahun_indikatif, 1, 1) <= b["periode"].max():
        fig.add_vrect(x0=pd.Timestamp(tahun_indikatif, 1, 1) - pd.Timedelta(days=15),
                      x1=b["periode"].max() + pd.Timedelta(days=15), fillcolor="#3A506B", opacity=0.06,
                      line_width=0, layer="below")
    awal = pd.Timestamp(int(b["tahun"].min()), 1, 1)
    tick = [t for t in pd.date_range(awal, b["periode"].max(), freq="6MS") if t >= b["periode"].min()]
    if len(tick) < 2:  # rentang pendek → tick bulanan
        tick = list(pd.date_range(b["periode"].min(), b["periode"].max(), freq="MS"))
    # "Jan<br>2023": dua baris supaya 8 label muat di kartu ±360 px tanpa diputar
    fig.update_xaxes(tickvals=tick, ticktext=[f"{NAMA_BULAN_PENDEK[t.month]}<br>{t.year}" for t in tick],
                     showgrid=False, title_text="")
    fig.update_yaxes(rangemode="tozero", title_text="", nticks=5)
    return apply_tooltip_style(terapkan_tema(fig, "Tren rata-rata ISPU bulanan",
                                             "Rata-rata semua kota terpilih per bulan; estimasi CAMS (cenderung lebih tinggi)",
                                             tinggi=300), "garis", klik=["bulan", "tahun"], dialog="bulan")


def heatmap_kota_bulan_klik(harian: pd.DataFrame, zmaks: float | None = None,
                            sorot_kota: str | None = None, sorot_bulan: int | None = None) -> go.Figure:
    """Heatmap kota × bulan yang SELNYA BISA DIKLIK (lapisan titik transparan untuk seleksi Streamlit).

    Baris/kolom yang disorot diberi bingkai warna sorotan.
    """
    fig = heatmap_kota_bulan(harian, zmaks)
    hm = fig.data[0]
    xs, ys = list(hm.x), list(hm.y)
    gx, gy = np.meshgrid(range(len(xs)), range(len(ys)))
    tt = np.asarray(hm.customdata, dtype=object)  # tooltip standar per sel (dibuat heatmap_kota_bulan)
    # Plotly hanya mengirim event klik untuk titik yang punya hover → tooltip dipindah ke lapisan titik ini
    hm.update(hoverinfo="skip", hovertemplate=None)
    fig.add_trace(go.Scatter(
        x=[xs[i] for i in gx.ravel()], y=[ys[j] for j in gy.ravel()], mode="markers", showlegend=False,
        marker=dict(symbol="square", size=28, color="rgba(0,0,0,0)", opacity=0.01),
        customdata=[f"{t}<br><span style='font-size:11px;color:{TOOLTIP_REDUP}'><i>klik untuk fokus & detail kota</i></span>"
                    for t in tt[gy.ravel(), gx.ravel()]],
        hovertemplate=HOVER_TEMPLATE, name="pilih",
        # entitas sel untuk klik (lapisan ini yang menerima klik); gaya=False → tidak diwarnai ulang oleh mode fokus
        meta=dict(gaya=False, entitas=[hm.meta["entitas"][j][i] for i, j in zip(gx.ravel(), gy.ravel())])))
    fig.update_layout(dragmode=False)
    for i, lab in enumerate(ys):
        if sorot_kota and lab.split(" · ")[0] == sorot_kota:
            fig.add_shape(type="rect", xref="paper", yref="y", x0=0, x1=1, y0=i - 0.5, y1=i + 0.5,
                          line=dict(color=TINTA, width=2.5), fillcolor="rgba(0,0,0,0)")
    if sorot_bulan:
        nb = NAMA_BULAN_PENDEK[sorot_bulan]
        if nb in xs:
            j = xs.index(nb)
            fig.add_shape(type="rect", xref="x", yref="paper", x0=j - 0.5, x1=j + 0.5, y0=0, y1=1,
                          line=dict(color=SOROT, width=2.5), fillcolor="rgba(0,0,0,0)")
    return fig


def bar_bulanan_musim(rata: pd.Series, hari_episode: pd.Series, bulan_kemarau: set,
                      sorot_bulan: int | None = None, ambang_episode: float = 200) -> go.Figure:
    """Rata-rata ISPU per bulan kalender; bulan kemarau disorot; label jumlah hari episode ekstrem di atas batang."""
    rata = rata.reindex(range(1, 13))
    hari_episode = hari_episode.reindex(range(1, 13)).fillna(0).astype(int)
    x = [NAMA_BULAN_PENDEK[b] for b in rata.index]
    warna = [SOROT if b in bulan_kemarau else NETRAL_BATANG for b in rata.index]
    garis = [dict(color=TINTA, width=2.5) if b == sorot_bulan else dict(color="rgba(0,0,0,0)", width=0)
             for b in rata.index]
    total_ep = int(hari_episode.sum())
    tt = [tooltip(f"{NAMA_BULAN_PENDEK[b]} · musim {'kemarau' if b in bulan_kemarau else 'hujan'}",
                  [baris_tt("Rata-rata ISPU", fmt(rata[b], 1, "ISPU"), w),
                   baris_tt(f"Hari ISPU > {ambang_episode:g}",
                            f"{fmt(n, 0)} hari" + (f" ({fmt(100 * n / total_ep, 0, '%')})" if total_ep else ""))],
                  kategori_dari=rata[b],
                  catatan=[f"persen = porsi dari {fmt(total_ep, 0)} hari ISPU > {ambang_episode:g} · estimasi CAMS" if total_ep else
                           "estimasi CAMS"])
          for b, w, n in zip(rata.index, warna, hari_episode.values)]
    fig = go.Figure(go.Bar(
        x=x, y=rata.values, width=0.55, marker=dict(color=warna, line=dict(color=[g["color"] for g in garis],
                                                                       width=[g["width"] for g in garis])),
        customdata=tt, hovertemplate=HOVER_TEMPLATE, meta=dict(entitas=[{"bulan": int(b)} for b in rata.index])))
    for b, n in hari_episode.items():
        if n > 0 and pd.notna(rata[b]):
            fig.add_annotation(x=NAMA_BULAN_PENDEK[b], y=rata[b], yshift=14, showarrow=False,
                               text=f"⚠ {n}", font=dict(size=11, color="#7C2D12"))
    fig.update_yaxes(title_text="Rata-rata ISPU", rangemode="tozero")
    fig.update_xaxes(showgrid=False)
    return apply_tooltip_style(terapkan_tema(fig, "Rata-rata ISPU per bulan",
                                             f"Oranye = musim kemarau; ⚠ n = jumlah hari ISPU > {ambang_episode:g} "
                                             "(estimasi CAMS, cenderung lebih tinggi)", tinggi=360), "batang",
                               klik=["bulan"], dialog="bulan")


def radar_subindeks(nilai: pd.Series, acuan: pd.Series, nama_lokasi: str) -> go.Figure:
    """Radar 6 sub-indeks: rata-rata lokasi terpilih ÷ rata-rata kota terburuk per polutan (tepi = 100%)."""
    pct = (100 * nilai / acuan).clip(upper=100)
    teta = list(pct.index) + [pct.index[0]]
    r = list(pct.values) + [pct.values[0]]
    tt = [tooltip(f"{p} · {fmt(pct[p], 0, '%')} dari kota terburuk",
                  [baris_tt("Rata-rata sub-indeks", fmt(nilai[p], 1), SOROT),
                   baris_tt("Kota terburuk", fmt(acuan[p], 1))], catatan=[nama_lokasi])
          for p in pct.index]
    fig = go.Figure(go.Scatterpolar(
        r=r, theta=teta, fill="toself", fillcolor="rgba(217,119,6,0.18)", line=dict(color=SOROT, width=2),
        mode="lines+markers", marker=dict(size=7, color=SOROT, line=dict(color="#FFFFFF", width=1.5)),
        name=nama_lokasi, customdata=tt + [tt[0]], hovertemplate=HOVER_TEMPLATE,
        meta=dict(entitas=[{"polutan": _polutan_ascii(p)} for p in teta])))
    fig.update_layout(polar=dict(bgcolor="rgba(0,0,0,0)",
                                 radialaxis=dict(range=[0, 100], ticksuffix="%", tickfont=dict(size=10, color=TINTA_2),
                                                 gridcolor=GRID, linecolor=SUMBU, angle=90),
                                 angularaxis=dict(tickfont=dict(size=12, color=TINTA), gridcolor=GRID, linecolor=SUMBU)),
                      showlegend=False)
    fig = terapkan_tema(fig, "Profil sub-indeks polutan", "Tepi = 100% (rata-rata kota terburuk untuk polutan itu)",
                        sumber=None, tinggi=340)
    fig.update_layout(margin=dict(l=40, r=40, t=40, b=20))
    return apply_tooltip_style(fig, "radar", klik=["polutan"])


def _polutan_ascii(p: str) -> str:
    """'O₃' → 'O3', 'NO₂' → 'NO2' (kunci entitas polutan sama di radar, donut, korelasi, dan komposisi)."""
    return str(p).translate(str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789"))


def bar_musim_pulau(per_pulau: pd.DataFrame, konsisten: list[str]) -> go.Figure:
    """Rasio rata-rata ISPU kemarau/hujan per pulau (periode stabil); pulau dengan efek konsisten disorot."""
    d = per_pulau.sort_values("rasio_kemarau_hujan_stabil")
    warna = [SOROT if p in konsisten else NETRAL_BATANG for p in d["pulau"]]
    tt = [tooltip(p, [baris_tt("Kemarau ÷ hujan", fmt(x, 2, "×"), w),
                      baris_tt("Ukuran efek (r)", fmt(ef, 2)),
                      baris_tt("3 bulan tertinggi", str(tb))],
                  catatan=[f"rata-rata kemarau {fmt(abs(100 * (x - 1)), 0, '%')} {'lebih tinggi' if x >= 1 else 'lebih rendah'}",
                           "✔ efek konsisten (dengan & tanpa tahun terakhir)" if p in konsisten else "efek tidak konsisten"])
          for p, x, ef, tb, w in zip(d["pulau"], d["rasio_kemarau_hujan_stabil"], d["r_efek_stabil"],
                                      d["3_bulan_tertinggi_stabil"], warna)]
    fig = go.Figure(go.Bar(
        y=d["pulau"], x=d["rasio_kemarau_hujan_stabil"], orientation="h", width=0.55, marker=dict(color=warna),
        customdata=tt, hovertemplate=HOVER_TEMPLATE, meta=dict(entitas=[{"pulau": p} for p in d["pulau"]])))
    fig.add_vline(x=1, line=dict(color=TINTA_2, width=1, dash="dot"), annotation_text="sama (1×)",
                  annotation_position="top right", annotation_font=dict(size=10, color=TINTA_2))
    fig.update_xaxes(title_text="Rasio rata-rata ISPU kemarau ÷ hujan", ticksuffix="×", rangemode="tozero")
    fig.update_yaxes(showgrid=False)
    return apply_tooltip_style(terapkan_tema(fig, "Musim kemarau vs hujan",
                                             "Oranye = efek konsisten (dengan & tanpa tahun terakhir)", tinggi=330), "batang",
                               klik=["pulau"])


def _warna_kategori_kota(ringkas: pd.DataFrame) -> list[str]:
    from src.preprocessing import kategori_ispu
    return [WARNA_KATEGORI.get(kategori_ispu(v), NETRAL) for v in ringkas["rata2_ispu"]]


def peta_titik(ringkas: pd.DataFrame, sorot: str | None = None, revisi: int = 0, tinggi: int = 520,
               median_acuan: float | None = None) -> go.Figure:
    """Peta titik kota (MapLibre, peta dasar Carto Positron tanpa token): warna = kategori rata-rata ISPU,
    ukuran = % hari tidak sehat. `revisi` mengubah uirevision → tombol "Lihat seluruh Indonesia" mereset zoom.
    median_acuan (median nasional dari insights.json) → baris "↑ 1,3× median nasional" di tooltip."""
    from src.preprocessing import kategori_ispu
    r = ringkas.copy()
    r["kat"] = [kategori_ispu(v) for v in r["rata2_ispu"]]
    rentang = r["pct_hari_tidak_sehat"].max() - r["pct_hari_tidak_sehat"].min()
    r["ukuran"] = 12 + 18 * (r["pct_hari_tidak_sehat"] - r["pct_hari_tidak_sehat"].min()) / rentang if rentang > 0 else 18
    peringkat = {k: i + 1 for i, k in enumerate(r.sort_values("rata2_ispu", ascending=False)["kota"])}
    teks = [tooltip(k, [baris_tt("Rata-rata ISPU", fmt(i, 1, "ISPU"), WARNA_KATEGORI[kt]),
                        baris_banding(i / median_acuan) if median_acuan else "",
                        baris_tt("Hari tidak sehat", fmt(ts, 1, "%")),
                        baris_peringkat(peringkat[k], len(peringkat), "rata-rata ISPU")], kategori_dari=i,
                    catatan=[f"{pv} · {p}", "% hari tidak sehat = estimasi CAMS (cenderung lebih tinggi)"])
            for k, p, pv, i, kt, ts in
            zip(r["kota"], r["pulau"], r["provinsi"], r["rata2_ispu"], r["kat"], r["pct_hari_tidak_sehat"])]
    fig = go.Figure()
    fig.add_trace(go.Scattermap(lat=r["lat"], lon=r["lon"], mode="markers", hoverinfo="skip", showlegend=False,
                                marker=dict(size=r["ukuran"] + 5, color="#FFFFFF")))
    if sorot in set(r["kota"]):
        s = r[r["kota"] == sorot]
        fig.add_trace(go.Scattermap(lat=s["lat"], lon=s["lon"], mode="markers", hoverinfo="skip", showlegend=False,
                                    marker=dict(size=s["ukuran"] + 14, color=SOROT, opacity=0.5)))
    for k in LABEL_KATEGORI:  # satu trace per kategori → legenda kategori
        d = r[r["kat"] == k]
        if d.empty:
            continue
        fig.add_trace(go.Scattermap(
            lat=d["lat"], lon=d["lon"], mode="markers", name=k,
            marker=dict(size=d["ukuran"], color=WARNA_KATEGORI[k]),
            customdata=[teks[i] for i in d.index.map(r.index.get_loc)], hovertemplate=HOVER_TEMPLATE,
            meta=dict(entitas=[{"kota": a, "pulau": p} for a, p in zip(d["kota"], d["pulau"])])))
    # Label nama kota di trace terpisah dengan ukuran marker tunggal: MapLibre menghitung offset teks dari
    # marker.size, dan ukuran berupa larik menghasilkan offset NaN (galat konsol "text-offset ... NaN").
    # (mode "text" saja tidak cukup: Plotly membuang marker.size sehingga offset tetap NaN → pakai marker transparan.)
    fig.add_trace(go.Scattermap(lat=r["lat"], lon=r["lon"], mode="markers+text", text=r["kota"], textposition="top right",
                                textfont=dict(color="#0B132B", size=12), marker=dict(size=18, opacity=0),
                                hoverinfo="skip", showlegend=False))
    fig.update_layout(map=dict(style="carto-positron", center=dict(lat=-2.3, lon=118.0), zoom=3.4),
                      uirevision=f"peta-{revisi}", margin=dict(l=0, r=0, t=0, b=0), height=tinggi,
                      paper_bgcolor="rgba(0,0,0,0)",
                      legend=dict(orientation="h", y=0.01, x=0.01, yanchor="bottom", bgcolor="rgba(255,255,255,0.9)",
                                  bordercolor="#E5E0D8", borderwidth=1, font=dict(size=11, color=TINTA)))
    return apply_tooltip_style(fig, "peta", klik=["kota"], dialog="kota")


def peta_panas(ringkas: pd.DataFrame, kolom: str = "rata2_ispu", label: str = "Rata-rata ISPU",
               revisi: int = 0, tinggi: int = 520) -> go.Figure:
    """Peta panas (density) berbobot nilai kota. Hanya 16 titik, jadi 'panas' = sebaran visual, bukan interpolasi."""
    r = ringkas
    tt = [tooltip(k, [baris_tt(label, fmt(v, 1, "ISPU" if kolom == "rata2_ispu" else ""), SOROT)],
                  kategori_dari=v if kolom == "rata2_ispu" else None,
                  catatan=[f"{pv} · {p}" if "provinsi" in r else p, "sebaran visual 16 titik, bukan interpolasi"])
          for k, v, p, pv in zip(r["kota"], r[kolom], r["pulau"], r["provinsi"] if "provinsi" in r else r["pulau"])]
    fig = go.Figure(go.Densitymap(
        lat=r["lat"], lon=r["lon"], z=r[kolom], radius=45, opacity=0.85,
        colorscale=[[0, "rgba(244,214,176,0)"], [0.25, "#F4D6B0"], [0.55, "#D97706"], [1, "#7C2D12"]],
        colorbar=dict(title=dict(text=label, font=dict(size=11, color=TINTA)), thickness=10, len=0.6,
                      tickfont=dict(size=10, color=TINTA_2), outlinewidth=0),
        customdata=tt, hovertemplate=HOVER_TEMPLATE,
        meta=dict(entitas=[{"kota": a, "pulau": p} for a, p in zip(r["kota"], r["pulau"])])))
    # marker transparan bertinggi tunggal: tanpa marker.size, MapLibre menghitung offset label sebagai NaN
    fig.add_trace(go.Scattermap(lat=r["lat"], lon=r["lon"], mode="markers+text", text=r["kota"], textposition="top center",
                                textfont=dict(size=11, color="#0B132B"), marker=dict(size=10, opacity=0),
                                hoverinfo="skip", showlegend=False))
    fig.update_layout(map=dict(style="carto-positron", center=dict(lat=-2.3, lon=118.0), zoom=3.4),
                      uirevision=f"peta-{revisi}", margin=dict(l=0, r=0, t=0, b=0), height=tinggi,
                      paper_bgcolor="rgba(0,0,0,0)")
    return apply_tooltip_style(fig, "peta", klik=["kota"], dialog="kota")


def komposisi_parameter_kritis(harian: pd.DataFrame) -> pd.Series:
    """% hari per parameter kritis (seluruh baris yang diberikan), urut URUTAN_POLUTAN."""
    pct = harian["parameter_kritis"].value_counts(normalize=True) * 100
    return pct.reindex([p for p in URUTAN_POLUTAN if p in pct.index])


def ring_parameter_kritis(pct: pd.Series, tinggi: int = 280) -> go.Figure:
    """Donut komposisi parameter kritis dengan polutan dominan di tengah."""
    fig = go.Figure(go.Pie(
        labels=pct.index, values=pct.values, hole=0.72, sort=False, direction="clockwise",
        marker=dict(colors=[WARNA_POLUTAN[p] for p in pct.index], line=dict(color="#FFFFFF", width=2)),
        textinfo="none", hovertemplate=HOVER_TEMPLATE,
        customdata=[tooltip(p, [baris_tt("Parameter kritis pada", fmt(v, 1, "%") + " hari", WARNA_POLUTAN[p])],
                            catatan=["estimasi CAMS" + (" · porsi O3 belum terkonfirmasi stasiun" if p == "O3" else "")])
                    for p, v in pct.items()],
        meta=dict(entitas=[{"polutan": p} for p in pct.index])))
    utama = pct.idxmax()
    fig.update_layout(
        template=TEMPLATE, height=tinggi, margin=dict(l=10, r=10, t=10, b=10), showlegend=True,
        legend=dict(orientation="h", y=-0.05, x=0.5, xanchor="center", font=dict(size=11, color=TINTA_2)),
        paper_bgcolor="rgba(0,0,0,0)", separators=",.",
        annotations=[dict(text=f"<span style='font-size:26px;font-weight:700;color:{TINTA}'>"
                               f"{pct.max():.0f}%</span><br><span style='font-size:12px;color:{TINTA_2}'>{utama}</span>",
                          showarrow=False, x=0.5, y=0.5, xref="paper", yref="paper")])
    return apply_tooltip_style(fig, "donut", klik=["polutan"])
