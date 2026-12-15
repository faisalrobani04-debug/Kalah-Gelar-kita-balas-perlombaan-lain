"""Pemilih isi halaman "Tentang & Insight" dari insights.json dan daftar link sumber data.

insights.json tidak punya field ringkasan pendek, ikon, atau "sasaran" untuk rekomendasi. Fungsi di sini hanya
MEMILIH dan MEMOTONG field yang ada (tidak mengarang isi):
- ringkasan insight  = 2 kalimat pertama dari `teks`;
- sasaran rekomendasi = `pelaksana` (siapa) + `kota_sasaran` (di mana);
- kalimat rekomendasi = `aksi[0]` (langkah pertama).
"""
from __future__ import annotations

import re

_AKHIR_KALIMAT = re.compile(r"(?<=\.)\s+(?=[A-Z0-9])")


def kalimat(teks: str, n: int = 2) -> str:
    """n kalimat pertama dari sebuah teks (dipotong di titik yang diikuti huruf kapital/angka)."""
    return " ".join(_AKHIR_KALIMAT.split(teks.strip())[:n])


def _cocok(kata: str, *teks: str) -> bool:
    return any(kata.lower() in t.lower() for t in teks)


def pilih_insight(ins: dict, prioritas=("Jawa", "kemarau", "PM2.5"), status: str = "Kuat", n: int = 3) -> list[dict]:
    """n insight berstatus `status`, diurutkan menurut kata kunci prioritas (dicari di judul insight).

    Jika suatu kata kunci tidak ditemukan, slot diisi insight berstatus sama berikutnya (urutan id)."""
    kandidat = [i for i in ins["insight"] if i["status_keyakinan"].startswith(status)]
    dipilih = []
    for kata in prioritas:
        i = next((i for i in kandidat if i not in dipilih and _cocok(kata, i["judul"])), None)
        if i:
            dipilih.append(i)
    dipilih += [i for i in kandidat if i not in dipilih]
    return dipilih[:n]


def pilih_rekomendasi(ins: dict, wilayah=("Jawa", "Sumatera")) -> list[dict]:
    """Satu rekomendasi per kata kunci wilayah (dicari di field `wilayah`), urutan mengikuti `wilayah`."""
    return [r for kata in wilayah for r in ins["rekomendasi"][:] if _cocok(kata, r["wilayah"])][:len(wilayah)]


def nama_kota(kota_sasaran: list[str]) -> str:
    """'Jakarta (#1, Tinggi)' → 'Jakarta' (keterangan peringkat dibuang hanya untuk tampilan ringkas)."""
    return ", ".join(re.sub(r"\s*\(.*?\)", "", k) for k in kota_sasaran)


def link_utama(bagian: list[dict]) -> list[dict]:
    """Link sumber utama dari daftar_link_sumber_data.txt (hasil umum.muat_link_sumber):
    semua link bagian A–B yang bukan link API per kota, ditambah teks referensi bagian C.

    Mengembalikan daftar {kelompok, label, url, teks}. url None jika baris di berkas tidak memuat URL."""
    hasil = []
    for b in bagian:
        kelompok = re.sub(r"\s*->.*$", "", b["judul"])  # "Satu Data Jakarta (DLH DKI Jakarta) -> file.csv" → nama sumber
        for no, l in enumerate(b["link"], 1):
            hasil.append({"kelompok": kelompok, "label": l["label"] or f"Halaman dataset {no}", "url": l["url"], "teks": None})
        for t in b["teks"]:
            hasil.append({"kelompok": kelompok, "label": None, "url": None, "teks": t})
    return hasil


def link_api_kota(bagian: list[dict]) -> list[dict]:
    """Baris tabel link API per kota (Pulau, Provinsi, Kota, Koordinat, Link)."""
    return [{"Pulau": k["pulau"], "Provinsi": k["provinsi"], "Kota": k["kota"], "Koordinat": k["koordinat"], "Link": url}
            for b in bagian for k in b["kota"] for url in k["link"]]
