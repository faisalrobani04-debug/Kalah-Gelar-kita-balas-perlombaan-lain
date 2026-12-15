"""Tentang & Insight — halaman ringkas: permasalahan, tujuan, dataset, 3 insight utama, 2 rekomendasi, sumber data.

Susunan (kerangka bersama components/shell.py, konsep "Vinora"):
  bar atas → rail | KIRI: panggung "3 Insight Utama" (3 kartu berdampingan) → 2 kartu Rekomendasi
                  | KANAN: Permasalahan → Tujuan → Dataset (ringkas) → daftar Sumber Data (+ link API per kota)
Teks permasalahan & tujuan diringkas dari kartu lama (tanpa klaim baru). Semua angka, insight, dan rekomendasi
dibaca dari data/processed/ (data harian & insights.json); pemilihnya ada di components/konten.py.
"""
import re

import pandas as pd
import streamlit as st

import umum
from components import konten, shell, ui
from umum import KOLOM_KONSENTRASI, KOLOM_SUBINDEKS, angka

ins = umum.muat_insights()
harian, jkt = umum.muat_harian(), umum.muat_jakarta()

kiri, kanan = shell.page_shell("tentang-insight", "Tentang & Insight",
                               "Apa masalahnya, apa temuan utamanya, dan apa yang perlu dilakukan?")


def daftar(butir: list[str], catatan: str | None = None) -> None:
    ui.tampil('<ul class="poin">' + "".join(f"<li>{ui.md_ke_html(b)}</li>" for b in butir) + "</ul>"
              + (f'<div class="poin-kecil">{ui._e(catatan)}</div>' if catatan else ""))


with kiri:
    # --- Panggung: 3 insight utama (status Kuat), berdampingan di dalam satu kartu besar
    with ui.card("panggung"):
        ui.card_header("3 Insight Utama", None, "Temuan berstatus keyakinan Kuat dari insights.json.")
        konsisten = ins["musim"]["pulau_konsisten"]
        for no, (kol, i) in enumerate(zip(st.columns(3, gap="small"), konten.pilih_insight(ins)), 1):
            if "kemarau" in i["judul"].lower():  # insight musim: kalimat pertama + pulau yang konsisten (field musim)
                teks = konten.kalimat(i["teks"], 1) + (f" Kemarau lebih buruk secara konsisten di "
                                                      f"{', '.join(konsisten[:-1])} dan {konsisten[-1]}." if konsisten else "")
            else:
                teks = konten.kalimat(i["teks"], 2)
            with kol, ui.card(f"ins_{i['id']}"):
                ui.tampil(f'<div class="ins-ringkas" data-label="Insight {no}" data-value="{i["id"]}">'
                          f'<div class="ins-kepala"><span class="nomor">{no}</span>{ui.badge(i["status_keyakinan"])}</div>'
                          f'<div class="ins-judul">{ui._e(i["judul"])}</div><div class="ins-teks">{ui._e(teks)}</div></div>')

    # --- Bawah: 2 rekomendasi
    with st.container(key="kiri_bawah"):
        IKON = {"Jawa": "location_city", "Sumatera": "local_fire_department"}  # ikon tampilan (tidak ada di insights.json)
        for kol, r in zip(st.columns([1.2, 1.2], gap="medium"), konten.pilih_rekomendasi(ins)):
            ikon = next((v for k, v in IKON.items() if k in r["wilayah"]), "task_alt")
            with kol, ui.card(f"rek_{r['id']}"):
                ui.tampil(f'<div class="rek-ringkas"><div class="rek-kepala"><div class="rek-ikon"><span>{ikon}</span></div>'
                          f'<div><div class="rek-wilayah">Rekomendasi · {ui._e(r["wilayah"])}</div>'
                          f'<div class="rek-judul">{ui._e(r["judul"])}</div>'
                          f'</div></div><dl class="rek-sasaran"><dt>Pelaksana</dt><dd>{ui._e(r["pelaksana"])}</dd>'
                          f'<dt>Kota sasaran</dt><dd>{ui._e(konten.nama_kota(r["kota_sasaran"]))}</dd></dl>'
                          f'<div class="rek-teks">{ui._e(r["aksi"][0])}</div></div>')

with kanan:
    with ui.card("permasalahan"):
        ui.card_header("Permasalahan")
        daftar([
            "**Berbeda antarpulau:** polusi cenderung kronis di kota besar Jawa dan episodik saat kemarau di Sumatera–Kalimantan.",
            "**Dampak kesehatan:** PM2.5 dan PM10 masuk jauh ke saluran pernapasan; hari tidak sehat berisiko bagi anak, "
            "lansia, dan penderita penyakit paru atau jantung.",
            "**Data stasiun terbatas:** data SPKU belum terbuka di semua provinsi.",
        ])
    with ui.card("tujuan"):
        ui.card_header("Tujuan")
        daftar([
            "Memetakan kualitas udara (ISPU) antarwilayah secara konsisten.",
            "Mengidentifikasi frekuensi hari tidak sehat, pola musiman, dan polutan kritis.",
            "Membandingkan risiko antarwilayah secara relatif dan menyusun rekomendasi untuk setiap tipe wilayah.",
        ])
    with ui.card("dataset"):
        ui.card_header("Dataset")
        ISI = {  # label → nilai (angka dihitung dari data; periode dari kolom tanggal)
            "Sumber": "CAMS via Open-Meteo, diolah menjadi ISPU (Permen LHK P.14/2020). Validasi: SPKU DLH DKI Jakarta.",
            "Periode": f"{umum.tanggal_id(harian['tanggal'].min())} – {umum.tanggal_id(harian['tanggal'].max())} "
                       f"({angka(harian['tanggal'].nunique(), 0)} hari)",
            "Jumlah data": f"{angka(len(harian), 0)} kota-hari ({harian['kota'].nunique()} kota, {harian['pulau'].nunique()} pulau); "
                           f"validasi {angka(len(jkt), 0)} stasiun-hari ({jkt['stasiun'].nunique()} SPKU)",
            "Variabel": f"{len(KOLOM_KONSENTRASI)} konsentrasi polutan, {len(KOLOM_SUBINDEKS)} sub-indeks ISPU, ISPU harian, "
                        "parameter kritis, kategori",
        }
        ui.tampil('<div class="data-ringkas">' + "".join(f"<div><b>{k}:</b> {ui._e(v)}</div>" for k, v in ISI.items()) + "</div>"
                  '<div class="poin-kecil">Estimasi model, bukan hasil ukur stasiun – disajikan sebagai perbandingan relatif.</div>')

    # --- Daftar Sumber Data (data/raw/daftar_link_sumber_data.txt) + link API per kota
    bagian = umum.muat_link_sumber()
    IKON_SUMBER = {"Satu Data": "database", "Copernicus": "satellite_alt", "Dasar": "gavel"}
    items = []
    for l in konten.link_utama(bagian):
        ikon = next((i for k, i in IKON_SUMBER.items() if l["kelompok"].startswith(k)), "link")
        if l["url"]:
            items.append(shell.item_daftar(l["kelompok"], l["label"], ikon=ikon, href=l["url"]))
        else:  # baris tanpa URL (Permen LHK): domain yang disebut di berkas dijadikan tautan
            dom = re.search(r"\b([\w-]+(?:\.[\w-]+)+\.go\.id)\b", l["teks"] or "")
            items.append(shell.item_daftar(l["kelompok"], l["teks"], ikon=ikon, href=f"https://{dom.group(1)}" if dom else None))
    api = konten.link_api_kota(bagian)

    def _api() -> None:
        with st.expander(f"Link API per kota ({len({a['Kota'] for a in api})} kota, {len(api)} link)"):
            st.dataframe(pd.DataFrame(api), hide_index=True, width="stretch",
                         column_config={"Link": st.column_config.LinkColumn("Link API", display_text="buka")})

    shell.kartu_daftar("sumber_ringkas", "Sumber Data", "Dibaca dari data/raw/daftar_link_sumber_data.txt.", None, items,
                       potong=False, bawah=_api)
