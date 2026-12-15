"""Dashboard ISPU Antarpulau Indonesia — tampilan "Vinora" (satu aplikasi HTML/CSS/JS di app/static/vinora/).

Jalankan dari root proyek:  streamlit run app/app.py

app.py hanya: (1) memuat & mengagregasi data (app/vinora_data.py, memakai fungsi src/ & data/processed/, di-cache),
(2) menyuntikkan JSON + style.css + app.js ke templat index.html, (3) menampilkannya selayar penuh.
Semua elemen Streamlit disembunyikan; filter & interaksi berjalan di JavaScript tanpa memuat ulang.

Catatan: ditampilkan dengan st.iframe (srcdoc), bukan streamlit.components.v1.html — fungsi itu sudah deprecated di
Streamlit 1.67 dan menulis peringatan ke log terminal. Sandbox & perilakunya sama.
"""
import streamlit as st

st.set_page_config(page_title="ISPU Nusantara — Kualitas Udara Antarpulau Indonesia", page_icon=":material/air:",
                   layout="wide", initial_sidebar_state="collapsed")

import vinora_data  # noqa: E402  (setelah set_page_config)

# Sembunyikan semua elemen Streamlit; iframe aplikasi memenuhi viewport (tanpa scroll ganda)
st.markdown("""<style>
#MainMenu, header, footer, [data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stStatusWidget"], [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
[data-testid="stExpandSidebarButton"], [data-testid="stAppDeployButton"] { display: none !important; }
html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] { background: #05080F !important; overflow: hidden !important; }
[data-testid="stMainBlockContainer"], .block-container { padding: 0 !important; max-width: none !important; }
[data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"] { gap: 0 !important; }
[data-testid="stElementContainer"]:has(style) { display: none !important; }
[data-testid="stElementContainer"]:has(iframe) { height: 100vh !important; flex: 0 0 100vh !important; width: 100vw !important; }
iframe { display: block; width: 100vw !important; height: 100vh !important; border: 0 !important; }
</style>""", unsafe_allow_html=True)

st.iframe(vinora_data.rakit_html(), height=920, alt="Dashboard ISPU Nusantara: peta satelit 16 kota dengan panel ringkasan kualitas udara")
