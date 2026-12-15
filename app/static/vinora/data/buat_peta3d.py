"""Menyiapkan data batas wilayah untuk peta 3D Vinora (dijalankan SEKALI; hasilnya disimpan di folder ini).

Sumber: "Indonesia GeoJSON & TopoJSON Maps (38 Provinces)" — Deny Herianto,
https://github.com/denyherianto/indonesia-geojson-topojson-maps-with-38-provinces
Lisensi data: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Lihat README.md di folder ini.

Perubahan yang dilakukan skrip ini (dicatat sesuai syarat atribusi CC BY 4.0):
- TopoJSON didekode menjadi GeoJSON (koordinat dibulatkan 3 desimal ≈ 100 m) — tanpa penyederhanaan tambahan,
  sumbernya sudah ringan (± 2.400 titik).
- Ditambahkan atribut `pulau` (pengelompokan pulau dashboard; Maluku sebagai kelompok tersendiri).
- Dibuat garis tepi per kelompok pulau: busur (arc) TopoJSON yang hanya dipakai satu provinsi di kelompok itu = tepi
  luar kelompok (garis pantai + batas darat dengan negara tetangga). Busur disambung menjadi garis panjang.

Tidak ada nilai ISPU di sini; berkas ini hanya geometri. Jalankan:  python app/static/vinora/data/buat_peta3d.py
(tanpa internet: memakai indonesia-38-provinces.topo.json yang sudah tersimpan).
"""
import json
from pathlib import Path

DIR = Path(__file__).resolve().parent
TOPO = DIR / "indonesia-38-provinces.topo.json"
URL = ("https://raw.githubusercontent.com/denyherianto/indonesia-geojson-topojson-maps-with-38-provinces/"
       "main/TopoJSON/indonesia-38-provinces.topo.json")
KELUAR = DIR / "peta3d.json"

PULAU = {
    "Sumatera": ["Aceh", "Sumatera Utara", "Sumatera Barat", "Riau", "Kepulauan Riau", "Jambi", "Bengkulu",
                 "Sumatera Selatan", "Kepulauan Bangka Belitung", "Lampung"],
    "Jawa": ["Banten", "DKI Jakarta", "Jawa Barat", "Jawa Tengah", "Daerah Istimewa Yogyakarta", "Jawa Timur"],
    "Bali & Nusa Tenggara": ["Bali", "Nusa Tenggara Barat", "Nusa Tenggara Timur"],
    "Kalimantan": ["Kalimantan Barat", "Kalimantan Tengah", "Kalimantan Selatan", "Kalimantan Timur", "Kalimantan Utara"],
    "Sulawesi": ["Sulawesi Utara", "Gorontalo", "Sulawesi Tengah", "Sulawesi Barat", "Sulawesi Selatan", "Sulawesi Tenggara"],
    "Maluku": ["Maluku", "Maluku Utara"],
    "Papua": ["Papua", "Papua Barat", "Papua Barat Daya", "Papua Tengah", "Papua Pegunungan", "Papua Selatan"],
}
PULAU_DARI = {p: k for k, ps in PULAU.items() for p in ps}


def baca_topo():
    if not TOPO.exists():
        import requests
        r = requests.get(URL, timeout=60)
        r.raise_for_status()
        TOPO.write_bytes(r.content)
    return json.loads(TOPO.read_text(encoding="utf-8"))


def main():
    t = baca_topo()
    sx, sy = t["transform"]["scale"]
    tx, ty = t["transform"]["translate"]
    # busur: delta-encoded & terkuantisasi → koordinat bulat (kunci titik) dan lon/lat
    busur_q = []
    for a in t["arcs"]:
        x = y = 0
        q = []
        for dx, dy in a:
            x += dx
            y += dy
            q.append((x, y))
        busur_q.append(q)
    ll = lambda p: [round(p[0] * sx + tx, 3), round(p[1] * sy + ty, 3)]  # noqa: E731

    def busur(i):   # indeks negatif = busur dibalik (~i)
        return busur_q[i] if i >= 0 else busur_q[~i][::-1]

    def cincin(idx):
        pts = []
        for i in idx:
            b = busur(i)
            pts.extend(b if not pts else b[1:])
        return [ll(p) for p in pts]

    geoms = next(iter(t["objects"].values()))["geometries"]
    fitur, pakai = [], {k: {} for k in PULAU}
    for g in geoms:
        nama = g["properties"]["PROVINSI"]
        pulau = PULAU_DARI[nama]
        polys = g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]
        koor = [[cincin(r) for r in poly] for poly in polys]
        for poly in polys:
            for r in poly:
                for i in r:
                    j = i if i >= 0 else ~i
                    pakai[pulau][j] = pakai[pulau].get(j, 0) + 1
        fitur.append({"type": "Feature", "properties": {"name": nama, "kode": g["properties"]["KODE_PROV"], "pulau": pulau},
                      "geometry": {"type": "MultiPolygon", "coordinates": koor}})
    assert len(fitur) == 38, len(fitur)

    # garis tepi kelompok pulau: busur yang dipakai tepat sekali di kelompok itu, disambung lewat titik ujung
    garis = {}
    for pulau, hit in pakai.items():
        sisa = {j: busur_q[j] for j, n in hit.items() if n == 1}
        rantai = []
        while sisa:
            j, b = sisa.popitem()
            jalur = list(b)
            sambung = True
            while sambung:
                sambung = False
                for k, c in list(sisa.items()):
                    if c[0] == jalur[-1]:
                        jalur.extend(c[1:])
                    elif c[-1] == jalur[-1]:
                        jalur.extend(c[::-1][1:])
                    elif c[-1] == jalur[0]:
                        jalur = c[:-1] + jalur
                    elif c[0] == jalur[0]:
                        jalur = c[::-1][:-1] + jalur
                    else:
                        continue
                    del sisa[k]
                    sambung = True
            if len(jalur) >= 6:   # pulau sangat kecil tidak diberi garis (tetap digambar sebagai wilayah)
                rantai.append([ll(p) for p in jalur])
        garis[pulau] = sorted(rantai, key=len, reverse=True)

    hasil = {
        "sumber": "Indonesia GeoJSON & TopoJSON Maps (38 Provinces) — Deny Herianto",
        "url": "https://github.com/denyherianto/indonesia-geojson-topojson-maps-with-38-provinces",
        "lisensi": "CC BY 4.0",
        "lisensi_url": "https://creativecommons.org/licenses/by/4.0/",
        "perubahan": "TopoJSON didekode ke GeoJSON (3 desimal), atribut pulau ditambahkan, garis tepi per kelompok pulau dibuat",
        "provinsi": {"type": "FeatureCollection", "features": fitur},
        "garis_pulau": garis,
    }
    KELUAR.write_text(json.dumps(hasil, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{KELUAR.name}: {KELUAR.stat().st_size / 1024:.0f} KB, 38 provinsi, garis pulau:",
          {k: (len(v), sum(map(len, v))) for k, v in garis.items()})


if __name__ == "__main__":
    main()
