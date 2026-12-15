"""Cek kontras WCAG 2.x untuk pasangan warna utama tema dashboard (konten terang, sidebar gelap).

Pemakaian (dari root proyek):  python reports/cek_kontras.py
Yang diuji: PASANGAN_DASHBOARD (tema aktif). PASANGAN_GELAP_LAMA hanya arsip tema "glass" sebelumnya.
Menulis reports/figures/ui/kontras_wcag.md.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LATAR, KARTU_RGB, ALPHA_KARTU = "#0B132B", "#1C2541", 0.68


def _rgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def campur(fg: str, bg: str, a: float) -> str:
    return "#" + "".join(f"{round(a * x + (1 - a) * y):02X}" for x, y in zip(_rgb(fg), _rgb(bg)))


def luminans(h: str) -> float:
    def lin(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = _rgb(h)
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def kontras(a: str, b: str) -> float:
    l1, l2 = sorted([luminans(a), luminans(b)], reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


KARTU = campur(KARTU_RGB, LATAR, ALPHA_KARTU)
# Tema aktif dashboard: konten krem #F7F4EF, kartu putih, sidebar #0B132B→#1C2541, hero #1C2541→#3A506B
PASANGAN_DASHBOARD = [
    ("Teks utama #0B132B di latar konten", "#0B132B", "#F7F4EF", "teks"),
    ("Teks utama #0B132B di kartu putih", "#0B132B", "#FFFFFF", "teks"),
    ("Teks sekunder #3A506B di kartu putih", "#3A506B", "#FFFFFF", "teks"),
    ("Teks sekunder #3A506B di latar konten", "#3A506B", "#F7F4EF", "teks"),
    ("Link #1F6F8B di latar konten", "#1F6F8B", "#F7F4EF", "teks"),
    ("Menu sidebar #E6EAF2 (atas, #0B132B)", "#E6EAF2", "#0B132B", "teks"),
    ("Menu sidebar #E6EAF2 (bawah, #1C2541)", "#E6EAF2", "#1C2541", "teks"),
    ("Label kapital sidebar #9AA8BF di #1C2541", "#9AA8BF", "#1C2541", "teks"),
    ("Catatan sidebar #C9D2E0 di #1C2541", "#C9D2E0", "#1C2541", "teks"),
    ("Menu aktif #0B132B di tab krem #F7F4EF", "#0B132B", "#F7F4EF", "teks"),
    ("Tag filter #0B132B di #F4D6B0", "#0B132B", "#F4D6B0", "teks"),
    ("Tombol unduh: teks #0B132B di #D97706", "#0B132B", "#D97706", "teks"),
    ("Hero: judul putih di #3A506B (ujung terang gradien)", "#FFFFFF", "#3A506B", "teks"),
    ("Hero: pertanyaan #E6EAF2 di #3A506B", "#E6EAF2", "#3A506B", "teks"),
    ("Hero: subjudul/label #C9D2E0 di #3A506B", "#C9D2E0", "#3A506B", "teks"),
    ("Hero: eyebrow & label gauge #F4D6B0 di #3A506B", "#F4D6B0", "#3A506B", "teks"),
    ("Angka hari Berbahaya #B45309 di putih", "#B45309", "#FFFFFF", "teks"),
    ("Anotasi 'Batas Tidak Sehat' #B45309 di putih", "#B45309", "#FFFFFF", "teks"),
    ("Chip netral #3A506B di #F3EEE6", "#3A506B", "#F3EEE6", "teks"),
    ("Chip sorot #8A3D06 di #FFF1DE", "#8A3D06", "#FFF1DE", "teks"),
    ("Chip aksen #135B73 di #E6F6FB", "#135B73", "#E6F6FB", "teks"),
    ("Badge Kuat #1B6B3A di #E7F6EC", "#1B6B3A", "#E7F6EC", "teks"),
    ("Badge Sedang #8A3D06 di #FFF1DE", "#8A3D06", "#FFF1DE", "teks"),
    ("Badge Indikatif #3A506B di #EEF1F5", "#3A506B", "#EEF1F5", "teks"),
    ("Kalimat aksi #0B132B di #FFF6EA", "#0B132B", "#FFF6EA", "teks"),
    ("Tombol utama: teks putih di #0B132B", "#FFFFFF", "#0B132B", "teks"),
    ("Widget terpilih (primaryColor #B45309) di putih", "#B45309", "#FFFFFF", "teks"),
    ("Widget terpilih (primaryColor #B45309) di latar konten", "#B45309", "#F7F4EF", "teks"),
    ("Chip kategori Baik (teks gelap)", "#0B132B", "#2E9E5B", "teks"),
    ("Chip kategori Sedang (teks gelap)", "#0B132B", "#3B82F6", "teks"),
    ("Chip kategori Tidak Sehat (teks gelap)", "#0B132B", "#FACC15", "teks"),
    ("Chip kategori Sangat Tidak Sehat (teks putih)", "#FFFFFF", "#DC2626", "teks"),
    ("Chip kategori Berbahaya (teks putih)", "#FFFFFF", "#111111", "teks"),
    ("Batang sorotan #D97706 di putih", "#D97706", "#FFFFFF", "grafis"),
    ("Batang netral #7F8DA3 di putih", "#7F8DA3", "#FFFFFF", "grafis"),
    ("Garis tren #2A9BC4 di putih", "#2A9BC4", "#FFFFFF", "grafis"),
    ("Titik gauge #F4D6B0 di #3A506B", "#F4D6B0", "#3A506B", "grafis"),
    ("Kategori Berbahaya #111111 di putih", "#111111", "#FFFFFF", "grafis"),
    ("(tidak dipakai) #5BC0DE sebagai garis di putih", "#5BC0DE", "#FFFFFF", "grafis"),
    ("(tidak dipakai) teks putih di tag oranye #D97706", "#FFFFFF", "#D97706", "teks"),
    ("(tidak dipakai) teks #D97706 di putih", "#D97706", "#FFFFFF", "teks"),
]
PASANGAN_GELAP_LAMA = [  # tema "glass" sebelumnya (disimpan sebagai arsip, tidak dipakai lagi)
    ("Teks utama di latar", "#E6EAF2", LATAR, "teks"),
    ("Teks utama di kartu kaca", "#E6EAF2", KARTU, "teks"),
    ("Judul/angka krem di latar", "#F4D6B0", LATAR, "teks"),
    ("Judul/angka krem di kartu", "#F4D6B0", KARTU, "teks"),
    ("Teks sekunder #9AA8BF di kartu", "#9AA8BF", KARTU, "teks"),
    ("Aksen #5BC0DE (link, nav) di kartu", "#5BC0DE", KARTU, "teks"),
    ("Sorotan #D97706 di kartu", "#D97706", KARTU, "teks"),
    ("Teks #0B132B di pil aktif cyan", LATAR, "#5BC0DE", "teks"),
    ("Teks #0B132B di nav aktif krem", LATAR, "#F4D6B0", "teks"),
    ("Teks #0B132B di tombol unduh oranye", LATAR, "#D97706", "teks"),
    ("Chip sorot #F5A54A", "#F5A54A", campur("#D97706", KARTU, 0.18), "teks"),
    ("Chip status Kuat #6EE7A0", "#6EE7A0", campur("#2E9E5B", KARTU, 0.16), "teks"),
    ("Chip status Sedang #F5A54A", "#F5A54A", campur("#D97706", KARTU, 0.16), "teks"),
    ("Chip status Indikatif #C9D2E0", "#C9D2E0", campur("#9AA8BF", KARTU, 0.14), "teks"),
    ("Chip kategori Baik (teks gelap)", LATAR, "#2E9E5B", "teks"),
    ("Chip kategori Sedang (teks gelap)", LATAR, "#3B82F6", "teks"),
    ("Chip kategori Tidak Sehat (teks gelap)", LATAR, "#FACC15", "teks"),
    ("Chip kategori Sangat Tidak Sehat (teks putih)", "#FFFFFF", "#DC2626", "teks"),
    ("Chip kategori Berbahaya (teks putih)", "#FFFFFF", "#111111", "teks"),
    ("Batang netral pill bars #56708F di kartu", "#56708F", KARTU, "grafis"),
    ("Batang sorotan #D97706 di kartu", "#D97706", KARTU, "grafis"),
    ("Tepi putih penanda Berbahaya di latar", "#FFFFFF", LATAR, "grafis"),
    ("(tidak dipakai untuk teks) #3A506B di latar", "#3A506B", LATAR, "teks"),
    ("(tidak dipakai untuk teks) Teks putih di kategori Sedang", "#FFFFFF", "#3B82F6", "teks"),
]

if __name__ == "__main__":
    baris = ["| Pasangan | Depan | Latar | Rasio | Syarat | Status |", "|---|---|---|---|---|---|"]
    gagal_dipakai = 0
    for nama, fg, bg, jenis in PASANGAN_DASHBOARD:
        r = kontras(fg, bg)
        syarat = 4.5 if jenis == "teks" else 3.0
        ok = r >= syarat
        if not ok and not nama.startswith("(tidak dipakai"):
            gagal_dipakai += 1
        baris.append(f"| {nama} | `{fg}` | `{bg}` | {r:.2f}:1 | ≥ {syarat:g}:1 | {'LOLOS' if ok else 'TIDAK LOLOS'} |")
    teks = ("# Kontras WCAG tema dashboard\n\nTema: sidebar gelap (#0B132B → #1C2541), konten krem #F7F4EF, kartu putih, "
            "hero #1C2541 → #3A506B (diuji pada ujung yang lebih terang, #3A506B).\n\n" + "\n".join(baris) + "\n")
    out = ROOT / "reports" / "figures" / "ui" / "kontras_wcag.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(teks, encoding="utf-8")
    print(teks)
    print("Pasangan yang DIPAKAI dan tidak lolos:", gagal_dipakai)
