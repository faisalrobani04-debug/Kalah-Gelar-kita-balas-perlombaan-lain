"""Tentang & Insight — halaman ringkas: permasalahan, tujuan, dataset, 3 insight utama, 2 rekomendasi, sumber data.

Teks permasalahan & tujuan diringkas dari kartu lama (tanpa klaim baru). Semua angka, insight, dan rekomendasi
dibaca dari data/processed/ (data harian & insights.json); pemilihnya ada di components/konten.py.
"""
import re

import pandas as pd
import streamlit as st

import umum
from components import konten, ui
from umum import KOLOM_KONSENTRASI, KOLOM_SUBINDEKS, angka

ins = umum.muat_insights()
harian, jkt = umum.muat_harian(), umum.muat_jakarta()

ui.kepala_halaman("Tentang & Insight", "Apa masalahnya, apa temuan utamanya, dan apa yang perlu dilakukan?",
                  eyebrow="Ringkasan proyek")


def daftar(butir: list[str], catatan: str | None = None) -> None:
    ui.tampil('<ul class="poin">' + "".join(f"<li>{ui.md_ke_html(b)}</li>" for b in butir) + "</ul>"
              + (f'<div class="poin-kecil">{ui._e(catatan)}</div>' if catatan else ""))


# Seluruh isi dibungkus satu container ber-key supaya theme.css bisa merapatkan kartu khusus halaman ringkas ini.
with st.container(key="hal_tentang"):
    # --- Baris 1 [4,4,4]: Permasalahan · Tujuan · Dataset
    k1, k2, k3 = ui.baris("tentang", (4, 4, 4))
    with k1, ui.card("permasalahan"):
        ui.card_header("Permasalahan")
        daftar([
            "**Berbeda antarpulau:** polusi cenderung kronis di kota besar Jawa dan episodik saat kemarau di Sumatera–Kalimantan.",
            "**Dampak kesehatan:** PM2.5 dan PM10 masuk jauh ke saluran pernapasan; hari tidak sehat berisiko bagi anak, "
            "lansia, dan penderita penyakit paru atau jantung.",
            "**Data stasiun terbatas:** data SPKU belum terbuka di semua provinsi.",
        ])
    with k2, ui.card("tujuan"):
        ui.card_header("Tujuan")
        daftar([
            "Memetakan kualitas udara (ISPU) antarwilayah secara konsisten.",
            "Mengidentifikasi frekuensi hari tidak sehat, pola musiman, dan polutan kritis.",
            "Membandingkan risiko antarwilayah secara relatif dan menyusun rekomendasi untuk setiap tipe wilayah.",
        ])
    with k3, ui.card("dataset"):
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

    # --- Baris 2 [4,4,4]: 3 insight utama (status Kuat)
    ui.judul_bagian("3 Insight Utama")
    konsisten = ins["musim"]["pulau_konsisten"]
    for no, (kol, i) in enumerate(zip(ui.baris("insight", (4, 4, 4)), konten.pilih_insight(ins)), 1):
        if "kemarau" in i["judul"].lower():  # insight musim: kalimat pertama + pulau yang konsisten (field musim)
            teks = konten.kalimat(i["teks"], 1) + (f" Kemarau lebih buruk secara konsisten di "
                                                  f"{', '.join(konsisten[:-1])} dan {konsisten[-1]}." if konsisten else "")
        else:
            teks = konten.kalimat(i["teks"], 2)
        with kol, ui.card(f"ins_{i['id']}"):
            ui.tampil(f'<div class="ins-ringkas" data-label="Insight {no}" data-value="{i["id"]}">'
                      f'<div class="ins-kepala"><span class="nomor">{no}</span>{ui.badge(i["status_keyakinan"])}</div>'
                      f'<div class="ins-judul">{ui._e(i["judul"])}</div><div class="ins-teks">{ui._e(teks)}</div></div>')

    # --- Baris 3 [6,6]: 2 rekomendasi
    ui.judul_bagian("2 Rekomendasi")
    IKON = {"Jawa": "location_city", "Sumatera": "local_fire_department"}  # ikon tampilan (tidak ada di insights.json)
    for kol, r in zip(ui.baris("rekomendasi", (6, 6)), konten.pilih_rekomendasi(ins)):
        ikon = next((v for k, v in IKON.items() if k in r["wilayah"]), "task_alt")
        with kol, ui.card(f"rek_{r['id']}"):
            ui.tampil(f'<div class="rek-ringkas"><div class="rek-kepala"><div class="rek-ikon"><span>{ikon}</span></div>'
                      f'<div><div class="rek-wilayah">{ui._e(r["wilayah"])}</div><div class="rek-judul">{ui._e(r["judul"])}</div>'
                      f'</div></div><dl class="rek-sasaran"><dt>Pelaksana</dt><dd>{ui._e(r["pelaksana"])}</dd>'
                      f'<dt>Kota sasaran</dt><dd>{ui._e(konten.nama_kota(r["kota_sasaran"]))}</dd></dl>'
                      f'<div class="rek-teks">{ui._e(r["aksi"][0])}</div></div>')

    # --- Baris 4 [12]: Sumber data (link dari data/raw/daftar_link_sumber_data.txt)
    bagian = umum.muat_link_sumber()
    with ui.card("sumber_ringkas"):
        ui.card_header("Sumber Data", "Dibaca dari data/raw/daftar_link_sumber_data.txt.")
        kelompok = {}
        for l in konten.link_utama(bagian):
            if l["url"]:
                butir = f'<a href="{ui._e(l["url"])}" target="_blank" rel="noopener">{ui._e(l["label"])}</a>'
            else:  # baris tanpa URL (Permen LHK): domain yang disebut di berkas dijadikan tautan
                butir = re.sub(r"\b([\w-]+(?:\.[\w-]+)+\.go\.id)\b",
                               r'<a href="https://\1" target="_blank" rel="noopener">\1</a>', ui._e(l["teks"]))
            kelompok.setdefault(l["kelompok"], []).append(butir)
        ui.tampil('<div class="link-grid">' + "".join(
            f'<div><div class="lk-kelompok">{ui._e(k)}</div><ul>' + "".join(f"<li>{b}</li>" for b in v) + "</ul></div>"
            for k, v in kelompok.items()) + "</div>")
        api = konten.link_api_kota(bagian)
        with st.expander(f"Link API per kota ({len({a['Kota'] for a in api})} kota, {len(api)} link)"):
            st.dataframe(pd.DataFrame(api), hide_index=True, width="stretch",
                         column_config={"Link": st.column_config.LinkColumn("Link API", display_text="buka")})
