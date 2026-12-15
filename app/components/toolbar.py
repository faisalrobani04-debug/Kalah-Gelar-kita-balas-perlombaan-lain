"""Bar atas semua halaman: logo + nama dashboard · judul halaman + pertanyaan kunci · pencarian kota/provinsi/pulau ·
reset filter + identitas tim.

Pencarian memakai st.selectbox asli (index=None, bisa diketik) yang di-styling menjadi pil (theme.css .st-key-toolbar):
- kota      → dialog "Detail Kota" (components/dialog.py, dibuka di akhir app.py lewat st.session_state["_dialog"])
              + mode fokus kota bila kota itu termasuk filter sidebar;
- provinsi  → mode fokus kota provinsi itu (setiap provinsi diwakili satu kota);
- pulau     → mode fokus pulau.
Wilayah di luar filter sidebar tidak bisa difokuskan (app.py melepas fokus semacam itu) → muncul toast; dialog kota tetap
dibuka karena dialog memakai semua kota pada periode & kategori terpilih.
"""
from __future__ import annotations

import base64
import re
from pathlib import Path

import streamlit as st

import umum
from components import filters, ui
from components.ui import _e

KUNCI = "cari_wilayah"
NAMA_DASHBOARD = "ISPU Nusantara."
NAMA_TIM, INISIAL_TIM = "[NAMA TIM]", "NT"  # placeholder: isi nama tim sebelum dikumpulkan
LOGO = Path(__file__).resolve().parents[1] / "assets" / "logo.svg"


@st.cache_data(show_spinner=False)
def _logo_uri() -> str:
    """Hanya lambang bulat dari assets/logo.svg (teks "ISPU Antarpulau" dibuang; nama tampil di sebelahnya)."""
    svg = re.sub(r"<text\b.*?</text>", "", LOGO.read_text(encoding="utf-8"), flags=re.S)
    svg = re.sub(r'width="\d+" height="\d+" viewBox="[^"]+"', 'width="48" height="48" viewBox="0 0 48 48"', svg, count=1)
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def _opsi() -> list[tuple[str, str]]:
    w = filters.urut_geografis()  # urut barat → timur
    return ([("kota", k) for k in w["kota"]] + [("provinsi", p) for p in w["provinsi"]]
            + [("pulau", p) for p in dict.fromkeys(w["pulau"])])


def _label(o: tuple[str, str]) -> str:
    jenis, nama = o
    w = filters.urut_geografis()
    if jenis == "kota":
        r = w[w["kota"] == nama].iloc[0]
        return f"{nama} — {r['provinsi']} · {r['pulau']}"
    return f"{'Provinsi' if jenis == 'provinsi' else 'Pulau'} {nama}"


def _pilih() -> None:
    """Callback pencarian: dialog/fokus sesuai jenis wilayah, lalu kotak pencarian dikosongkan lagi."""
    pilihan = st.session_state.get(KUNCI)
    st.session_state[KUNCI] = None
    if not pilihan:
        return
    jenis, nama = pilihan
    f = umum.filter_aktif()
    w = filters.urut_geografis()
    if jenis == "kota":
        st.session_state["_dialog"] = {"tipe": "kota", "fokus": {"kota": nama}}
        if nama in f["kota"]:
            umum.atur_fokus({"kota": nama})
        return
    if jenis == "provinsi":
        kota = w.loc[w["provinsi"] == nama, "kota"].iloc[0]
        if kota in f["kota"]:
            umum.atur_fokus({"kota": kota})
            return
    elif nama in f["pulau"]:
        umum.atur_fokus({"pulau": nama})
        return
    st.session_state["_toast_cari"] = f"{_label(pilihan)} di luar filter sidebar. Ubah filter untuk memfokuskannya."


def tampilkan(judul: str = "", pertanyaan: str = "") -> None:
    """judul + pertanyaan kunci halaman (dulu di hero) tampil di antara merek dan kotak pencarian."""
    if pesan := st.session_state.pop("_toast_cari", None):
        st.toast(pesan, icon=":material/filter_alt_off:")
    with st.container(key="toolbar", horizontal=True, vertical_alignment="center", gap="small"):
        ui.tampil(f'<div class="tb-merek"><img src="{_logo_uri()}" alt="" aria-hidden="true">'
                  f'<span>{_e(NAMA_DASHBOARD)}</span></div>')
        if judul:
            ui.tampil(f'<div class="tb-judul" title="{_e(judul)} · {_e(pertanyaan)}"><div class="tb-h" role="heading" aria-level="1">{_e(judul)}</div>'
                      + (f'<span>{_e(pertanyaan)}</span>' if pertanyaan else "") + "</div>")
        st.selectbox("Cari kota, provinsi, atau pulau", _opsi(), index=None, key=KUNCI, format_func=_label,
                     placeholder="Cari kota, provinsi, atau pulau…", label_visibility="collapsed", on_change=_pilih)
        with st.container(key="tb_kanan", horizontal=True, vertical_alignment="center", gap="small"):
            st.button("Reset filter", key="tb_reset", icon=":material/restart_alt:", on_click=filters.reset,
                      help="Reset filter: periode, pulau, provinsi, kota, dan kategori kembali ke \"Semua\".")
            ui.tampil(f'<div class="tb-tim"><span class="tb-avatar" aria-hidden="true">{_e(INISIAL_TIM)}</span>'
                      f'<span class="tb-nama">{_e(NAMA_TIM)}</span></div>')
