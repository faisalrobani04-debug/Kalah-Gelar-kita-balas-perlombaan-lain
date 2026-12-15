/* ISPU Nusantara — logika tampilan Vinora. Semua angka berasal dari objek data (app/vinora_data.py: data/processed/ &
 * insights.json); di sini hanya agregasi sesuai filter (rata-rata, jumlah, proporsi) dengan definisi yang SAMA dengan
 * dashboard Streamlit lama, dan format angka Indonesia yang meniru Python (f"{x:,.1f}", pembulatan ke genap saat seri).
 * PENTING: berkas ini disisipkan ke dalam tag script — jangan menulis teks penutup tag script di sini. */
(() => {
  "use strict";
  const D = JSON.parse(document.getElementById("data").textContent);
  const M = D.meta;
  const KOTA = D.kota;
  const IDX = Object.fromEntries(KOTA.map((k, i) => [k.kota, i]));
  const N = M.n_hari;
  const KAT = M.kategori;
  const WARNA = KAT.map((k) => M.warna[k]);
  const NB = M.nama_bulan;
  const $ = (s, r = document) => r.querySelector(s);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  // ---------------------------------------------------------------------------
  // Format angka (meniru src/analysis.angka & persen: titik ribuan, koma desimal, pembulatan seperti Python)
  // ---------------------------------------------------------------------------
  function bulat(v, d) {
    const a = Math.abs(v), ex = a.toFixed(d + 30), t = ex.indexOf(".");
    const kepala = d ? ex.slice(0, t + 1 + d) : ex.slice(0, t), sisa = ex.slice(t + 1 + d);
    let s = a.toFixed(d);
    if (/^50*$/.test(sisa) && +kepala.replace(".", "").slice(-1) % 2 === 0) s = kepala;  // seri persis → genap
    return (v < 0 && +s !== 0 ? "-" : "") + s;
  }
  const fmt = (v, d = 1) => {
    if (v == null || !isFinite(v)) return "–";
    const [i, f] = bulat(v, d).split(".");
    return i.replace(/\B(?=(\d{3})+(?!\d))/g, ".") + (f ? "," + f : "");
  };
  const persen = (v, d = 1, tanda = false) => (v == null || !isFinite(v) ? "–" : (tanda && v > 0 ? "+" : "") + fmt(v, d) + "%");
  const round2 = (x) => { const y = x * 100, r = Math.round(y); return (Math.abs(y % 1) === 0.5 && r % 2 ? r - 1 : r) / 100; };  // numpy.round(x, 2)
  const kategori = (v) => { for (let i = 0; i < M.batas.length; i++) if (v <= M.batas[i]) return KAT[i]; return KAT[KAT.length - 1]; };
  const katIdx = (v) => KAT.indexOf(kategori(v));
  const inisial = (k) => (k.includes(" ") ? k.split(" ").slice(0, 2).map((w) => w[0]).join("") : k.slice(0, 2)).toUpperCase();

  // ---------------------------------------------------------------------------
  // Hari & data harian
  // ---------------------------------------------------------------------------
  const T0 = Date.parse(M.tgl_awal + "T00:00:00Z");
  const TH = new Int16Array(N), BL = new Int8Array(N), YM = new Int16Array(N);
  const Y0 = new Date(T0).getUTCFullYear();
  for (let i = 0; i < N; i++) { const d = new Date(T0 + i * 864e5); TH[i] = d.getUTCFullYear(); BL[i] = d.getUTCMonth() + 1; YM[i] = (TH[i] - Y0) * 12 + BL[i] - 1; }
  const NYM = YM[N - 1] + 1;
  const ymLabel = (y) => `${NB[y % 12]} ${Y0 + Math.floor(y / 12)}`;
  const ymPendek = (y) => `${NB[y % 12]} ${String(Y0 + Math.floor(y / 12)).slice(2)}`;
  const tglISO = (i) => new Date(T0 + i * 864e5).toISOString().slice(0, 10);
  const idxTgl = (s) => Math.round((Date.parse(s + "T00:00:00Z") - T0) / 864e5);
  const tglId = (s) => { const d = new Date(s + "T00:00:00Z"); return `${d.getUTCDate()} ${NB[d.getUTCMonth()]} ${d.getUTCFullYear()}`; };
  // Larik harian dikirim sebagai teks basis-36 lebar tetap (bilangan bulat; konsentrasi ×10) → didekode sekali
  const dek = (s, w) => { const n = s.length / w, a = new Int32Array(n); for (let i = 0; i < n; i++) a[i] = parseInt(s.substr(i * w, w), 36); return a; };
  const H = KOTA.map((k) => {
    const h = D.harian[k.kota], kon = h.kon.map((s, j) => dek(s, M.lebar_kon[j]));
    return { ispu: dek(h.ispu, M.lebar_ispu), kat: Uint8Array.from(h.kat, (c) => c.charCodeAt(0) - 48),
             par: Uint8Array.from(h.par, (c) => c.charCodeAt(0) - 48), sub: h.sub.map((s) => dek(s, M.lebar_ispu)),
             kon, pm25: Float64Array.from(kon[1], (v) => v / 10) };
  });

  // ---------------------------------------------------------------------------
  // State & filter (definisi sama dengan sidebar lama: periode, pulau, kota, kategori; kosong = semua)
  // ---------------------------------------------------------------------------
  const SEMUA_PULAU = M.pulau.slice();
  const filterAwal = () => ({ mulai: 0, selesai: N - 1, pulau: new Set(SEMUA_PULAU), kota: new Set(KOTA.map((k) => k.kota)),
                              kat: KAT.map(() => true) });
  const S = { view: "ringkasan", f: filterAwal(), lapis: "ispu", fokus: null, popup: null, ep: 0, rentang: "12",
              pulauDaftar: null, metrikTahun: "rata", ikutAkhir: false, modeHeat: "rata", hanyaTs: false, korKota: "" };
  const dipilih = () => KOTA.map((k, i) => i).filter((i) => S.f.kota.has(KOTA[i].kota));
  const filterAktif = () => S.f.mulai > 0 || S.f.selesai < N - 1 || S.f.pulau.size < SEMUA_PULAU.length
    || S.f.kota.size < KOTA.length || S.f.kat.some((x) => !x);

  // Agregasi per kota untuk SEMUA kota pada periode & kategori terpilih (≈ `semua` di dashboard lama); total dipilih
  // dijumlahkan dari kota terpilih (≈ data_terfilter). Disimpan per kunci filter.
  let cache = { kunci: null };
  function hitung() {
    const f = S.f, kunci = [f.mulai, f.selesai, f.kat.join()].join("|");
    if (cache.kunci === kunci) return cache.per;
    const per = H.map((h) => {
      const p = { n: 0, s: 0, ts: 0, bhy: 0, kat: [0, 0, 0, 0, 0], par: [0, 0, 0, 0, 0, 0], parTs: [0, 0, 0, 0, 0, 0], sub: [0, 0, 0, 0, 0, 0], pm: 0,
                  bkS: new Float64Array(12), bkN: new Int32Array(12), ymS: new Float64Array(NYM), ymN: new Int32Array(NYM),
                  ymTs: new Int32Array(NYM), ymBhy: new Int32Array(NYM), ymEp: new Int32Array(NYM),
                  ymPar: Array.from({ length: 6 }, () => new Int32Array(NYM)) };
      for (let i = f.mulai; i <= f.selesai; i++) {
        const k = h.kat[i];
        if (!f.kat[k]) continue;
        const v = h.ispu[i], y = YM[i], m = BL[i] - 1, pr = h.par[i];
        p.n++; p.s += v; p.kat[k]++; p.par[pr]++; p.pm += h.pm25[i];
        if (k >= 2) { p.ts++; p.ymTs[y]++; p.parTs[pr]++; }
        if (v > M.batas_bhy) { p.bhy++; p.ymBhy[y]++; }
        if (v > M.ambang_ep) p.ymEp[y]++;
        for (let j = 0; j < 6; j++) p.sub[j] += h.sub[j][i];
        p.bkS[m] += v; p.bkN[m]++; p.ymS[y] += v; p.ymN[y]++; p.ymPar[pr][y]++;
      }
      return p;
    });
    cache = { kunci, per };
    return per;
  }
  function gabung(per, idx) {
    const t = { n: 0, s: 0, ts: 0, bhy: 0, kat: [0, 0, 0, 0, 0], par: [0, 0, 0, 0, 0, 0], ymS: new Float64Array(NYM), ymN: new Int32Array(NYM),
                ymBhy: new Int32Array(NYM), ymTs: new Int32Array(NYM), ymPar: Array.from({ length: 6 }, () => new Int32Array(NYM)) };
    for (const c of idx) {
      const p = per[c];
      t.n += p.n; t.s += p.s; t.ts += p.ts; t.bhy += p.bhy;
      for (let j = 0; j < 5; j++) t.kat[j] += p.kat[j];
      for (let j = 0; j < 6; j++) t.par[j] += p.par[j];
      for (let y = 0; y < NYM; y++) {
        t.ymS[y] += p.ymS[y]; t.ymN[y] += p.ymN[y]; t.ymBhy[y] += p.ymBhy[y]; t.ymTs[y] += p.ymTs[y];
        for (let j = 0; j < 6; j++) t.ymPar[j][y] += p.ymPar[j][y];
      }
    }
    return t;
  }
  const rata = (p) => (p.n ? p.s / p.n : null);
  const modus = (arr) => arr.reduce((b, v, i) => (v > arr[b] ? i : b), 0);   // urutan URUTAN_POLUTAN saat seri
  const seriBulan = (p) => { const s = []; for (let y = 0; y < NYM; y++) if (p.ymN[y]) s.push(p.ymS[y] / p.ymN[y]); return s; };
  const ringkasFilter = () => {
    const f = S.f, b = [];
    b.push(f.pulau.size === SEMUA_PULAU.length ? "semua pulau" : f.pulau.size === 1 ? [...f.pulau][0] : `${f.pulau.size} pulau`);
    b.push(f.kota.size === KOTA.length ? "semua kota" : f.kota.size === 1 ? [...f.kota][0] : `${f.kota.size} kota`);
    b.push(`${tglId(tglISO(f.mulai))} – ${tglId(tglISO(f.selesai))}`);
    b.push(f.kat.every(Boolean) ? "semua kategori" : KAT.filter((k, i) => f.kat[i]).join(", "));
    return b.join(" · ");
  };

  // ---------------------------------------------------------------------------
  // Komponen kecil
  // ---------------------------------------------------------------------------
  const spark = (v, w = 64, h = 24, warna = "currentColor") => {
    const a = v.filter((x) => x != null && isFinite(x));
    if (a.length < 2) return "";
    const lo = Math.min(...a), hi = Math.max(...a), r = hi - lo || 1;
    const pts = a.map((x, i) => `${(1 + i * (w - 2) / (a.length - 1)).toFixed(1)},${(h - 2 - (x - lo) / r * (h - 4)).toFixed(1)}`).join(" ");
    return `<svg class="spark-svg" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" aria-hidden="true"><polyline points="${pts}" fill="none" stroke="${warna}" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"/></svg>`;
  };
  const katChip = (k) => `<span class="status kat" style="background:${M.warna[k]};color:${M.teks_warna[k]}">${esc(k)}</span>`;
  const status = (s) => { const k = ["Kuat", "Sedang", "Indikatif"].find((x) => String(s).startsWith(x)) || "Indikatif";
    return `<span class="status ${k}">${{ Kuat: "✔", Sedang: "◐", Indikatif: "?" }[k]} ${esc(s)}</span>`; };
  const info = (teks) => `<span class="info" tabindex="0" aria-label="Metode"><i class="ti ti-info-small"></i><span class="tip">${esc(teks)}</span></span>`;
  const tile = (o) => `<div class="kartu tile${o.kelas || ""}"${o.attr || ""} title="${esc(o.title || o.lbl)}">
      <div class="tile-atas"><span class="tile-lbl">${esc(o.lbl)}</span><span class="tile-ikon"><i class="ti ${o.ikon}"></i></span></div>
      <div class="tile-val"${o.dl ? ` data-label="${esc(o.dl)}" data-value="${esc(o.dv ?? o.val)}"` : ""}>${esc(o.val)}${o.sat ? `<small>${esc(o.sat)}</small>` : ""}</div>
      ${o.sub ? `<div class="tile-sub" title="${esc(o.sub)}">${esc(o.sub)}</div>` : ""}
      <div class="tile-bawah">${o.chip || ""}<span class="spark">${o.spark || ""}</span></div></div>`;
  function toast(pesan) {
    const t = $("#toast");
    t.textContent = pesan; t.hidden = false;
    clearTimeout(toast.t); toast.t = setTimeout(() => { t.hidden = true; }, 3200);
  }

  // ECharts: gaya tooltip gelap membulat, angka Indonesia
  // font cadangan: kanvas digambar sebelum font CDN termuat → tanpa cadangan jatuh ke serif
  const FJ = '"Plus Jakarta Sans", Inter, system-ui, sans-serif', FI = 'Inter, system-ui, "Segoe UI", sans-serif';
  const grafik = new Map();
  function chart(el, opsi) {
    let c = grafik.get(el);
    if (!c || c.isDisposed()) { c = echarts.init(el, null, { renderer: "canvas" }); grafik.set(el, c); }
    c.setOption(opsi, true);
    return c;
  }
  const TT = { backgroundColor: "rgba(11,19,43,.96)", borderWidth: 0, padding: [9, 12], textStyle: { color: "#fff", fontFamily: FI, fontSize: 12 },
               extraCssText: "border-radius:12px;box-shadow:0 12px 30px rgba(0,0,0,.45);" };
  const ttHtml = (judul, baris, catatan) => `<div style="font-weight:700;margin-bottom:4px">${esc(judul)}</div>` + baris.map((b) =>
    `<div style="display:flex;align-items:center;gap:8px;line-height:1.6"><span style="width:8px;height:8px;border-radius:50%;background:${b[2] || "#5BC0DE"}"></span>` +
    `<span style="color:#C9D2E0">${esc(b[0])}</span><b style="margin-left:auto;padding-left:12px">${esc(b[1])}</b></div>`).join("")
    + (catatan ? `<div style="color:#8FA0BA;font-size:11px;margin-top:4px">${esc(catatan)}</div>` : "");
  const SUMBU = { axisLine: { lineStyle: { color: "rgba(255,255,255,.14)" } }, axisTick: { show: false },
                  axisLabel: { color: "#8FA0BA", fontSize: 10, fontFamily: FI }, splitLine: { lineStyle: { color: "rgba(255,255,255,.06)" } } };

  // ---------------------------------------------------------------------------
  // Peta. Utama: peta 3D ECharts-GL (peta3d.js, disisipkan sebelum bagian "Mulai") bila WebGL & ECharts-GL tersedia.
  // Cadangan: peta 2D Leaflet + Esri World Imagery (di bawah). Objek Leaflet tetap dibuat di mode 3D (tersembunyi, tanpa
  // tile) supaya kode bersama (penanda/label untuk pengujian) tidak bercabang.
  // ---------------------------------------------------------------------------
  const PAKAI3D = (() => {
    try {
      if (window.__PETA2D || !window.echarts || !window["echarts-gl"] || !document.getElementById("geo3d")) return false;
      const c = document.createElement("canvas");
      return !!(c.getContext("webgl") || c.getContext("experimental-webgl"));
    } catch (e) { return false; }
  })();
  let P3 = null;   // API peta 3D (diisi peta3d.js); null = peta 2D
  const INDONESIA = [[-10.5, 94.5], [6, 141.5]];
  const ABU = "#9AA8BF";
  const peta = L.map("peta", { zoomControl: false, zoomSnap: 0.25, minZoom: 3, maxZoom: 12, attributionControl: true })
    .setView([-2.5, 118], 4);   // view awal wajib ada sebelum penanda & label permanen dipasang
  const tile_ = L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", {
    maxZoom: 18, attribution: "Tiles © Esri — Esri, Maxar, Earthstar Geographics, GIS User Community" });
  function pasang2D() {   // peta 2D: tile satelit dipasang hanya di sini (mode 3D tidak mengunduh tile)
    document.documentElement.classList.remove("mode3d");
    if (!peta.hasLayer(tile_)) tile_.addTo(peta);
  }
  if (!PAKAI3D) pasang2D();
  tile_.on("tileerror", (e) => {   // koneksi tile kadang terputus → coba lagi maks. 2 kali
    const t = e.tile, n = +(t.dataset.coba || 0), url = t.src;
    if (n >= 2 || !url.startsWith("http")) return;
    t.dataset.coba = n + 1;
    setTimeout(() => { if (t.isConnected && t.src === url) t.src = url.split("?")[0] + "?coba=" + (n + 1); }, 700 * (n + 1));
  });
  L.control.scale({ position: "bottomleft", imperial: false }).addTo(peta);
  L.control.zoom({ position: "bottomright" }).addTo(peta);
  const campur = (a, b, t) => {
    const h = (x) => [1, 3, 5].map((i) => parseInt(x.slice(i, i + 2), 16)), [p, q] = [h(a), h(b)];
    return "#" + p.map((v, i) => Math.round(v + (q[i] - v) * Math.min(1, Math.max(0, t))).toString(16).padStart(2, "0")).join("");
  };
  const LAPIS = {
    ispu: { judul: "ISPU", nilai: (s) => s.ispu, warna: (s) => (s.ispu == null ? ABU : M.warna[kategori(s.ispu)]),
            teks: (s) => (s.ispu == null ? "tidak ada data" : kategori(s.ispu)) },
    pm25: { judul: "PM2.5", nilai: (s) => s.pm25, warna: (s) => (s.ispu_pm25 == null ? ABU : M.warna[kategori(s.ispu_pm25)]),
            teks: (s) => (s.pm25 == null ? "tidak ada data" : fmt(s.pm25) + " µg/m³") },
    ts: { judul: "% Hari Tidak Sehat", nilai: (s) => s.pct_ts, warna: (s, mx) => (s.pct_ts == null ? ABU : campur("#F4D6B0", "#B45309", s.pct_ts / mx)),
          teks: (s) => (s.pct_ts == null ? "tidak ada data" : fmt(s.pct_ts) + "% hari") },
  };
  const penanda = KOTA.map((k, c) => {
    const m = L.circleMarker([k.lat, k.lon], { radius: 8, weight: 1.2, color: "#fff", fillOpacity: .9, className: "kota" }).addTo(peta);
    m.c = c;
    m.bindTooltip("", { permanent: true, direction: "right", offset: [10, 0], interactive: false, className: "lbl" });
    m.on("click", (e) => {
      L.DomEvent.stopPropagation(e);
      if (!mqHover.matches && PX.kota !== c) { setDekat(c); return; }   // sentuh: ketuk pertama = jabarkan label, ketuk kedua = popup
      bukaPopup(k.kota);
    });
    return m;
  });
  // Sorot kota saat kursor mendekat (lihat bagian "Interaksi kedekatan kursor"):
  // - area tiap kota: lingkaran lembut ber-radius piksel tetap di pane bawah penanda (memudar masuk/keluar sendiri-sendiri);
  // - satu penanda sorot yang berpindah ke kota terdekat, di atas label: salinan titik + cincin denyut + label terjabarkan
  //   (pil "Kota · Kategori" yang melebar + kartu rincian).
  // Semua elemen HTML ber-layer sendiri → label/SVG Leaflet tidak dianimasikan.
  peta.createPane("areaKota").style.zIndex = 390;
  peta.createPane("sorotKota").style.zIndex = 660;
  const area = KOTA.map((k) => L.marker([k.lat, k.lon], { pane: "areaKota", interactive: false, keyboard: false,
    icon: L.divIcon({ className: "area-wadah", html: '<i class="area-isi"></i>', iconSize: [0, 0] }) }).addTo(peta));
  const sorot = L.marker(INDONESIA[0], { pane: "sorotKota", interactive: false, keyboard: false,
    icon: L.divIcon({ className: "sorot-kota", iconSize: [0, 0],
      html: '<i class="sk-cincin"></i><i class="sk-titik"></i><div class="sk-isi"><span class="sk-pil"><b class="sk-ikon"><i class="ti"></i></b>'
        + '<span class="sk-nama"></span><span class="sk-kat"></span></span></div>' }) }).addTo(peta);
  const sorotEl = () => (P3 ? P3.sorotEl : sorot.getElement());   // peta 3D punya salinan penanda sorot sendiri
  // kartu rincian berada di luar peta (#sk-kartu, lapisan sendiri) supaya bisa mengambang di atas panel kaca bila
  // area peta yang terlihat terlalu sempit; posisinya mengikuti titik kota (posisiKartu)
  const infoKota = [];   // per kota: warna penanda, radius, teks label (diisi gambarPeta)
  // klik di dekat kota yang sedang menyala = klik kotanya (popup); klik area kosong = lepas fokus.
  // Sentuh (tanpa kursor): ketuk dekat kota = jabarkan labelnya, ketuk kota yang sama lagi = popup.
  peta.on("click", (e) => {
    if (!mqHover.matches) {
      const c = kotaTerdekat(e.containerPoint.x, e.containerPoint.y, 44);
      if (c != null) { if (c === PX.kota) bukaPopup(KOTA[c].kota); else setDekat(c); return; }
      setDekat(null);
    } else if (PX.kota != null) { bukaPopup(KOTA[PX.kota].kota); return; }
    tutupPopup(); aturFokus(null);
  });
  peta.on("zoomend moveend", () => labelTampil());

  let statKota = [];        // nilai per kota untuk peta & popup (periode & kategori terpilih, semua kota)
  let tercemar = null;      // kota paling tercemar di antara kota terpilih
  const aktifPeta = (c) => {
    const k = KOTA[c];
    if (S.popup) return k.kota === S.popup;
    if (S.view === "validasi") return k.kota === "Jakarta";   // validasi hanya tersedia untuk Jakarta
    if (S.fokus?.kota) return k.kota === S.fokus.kota;
    if (S.fokus?.pulau) return k.pulau === S.fokus.pulau;
    return S.f.kota.has(k.kota);
  };
  function gambarPeta() {
    const L_ = LAPIS[S.lapis];
    const nilai = statKota.map((s) => L_.nilai(s)).filter((v) => v != null);
    const mx = Math.max(1e-9, ...nilai);
    penanda.forEach((m) => {
      const s = statKota[m.c], v = L_.nilai(s), warna = L_.warna(s, mx), nyala = aktifPeta(m.c), sorot = KOTA[m.c].kota === (S.popup || tercemar);
      m.setRadius(v == null ? 5 : 6 + 12 * Math.sqrt(Math.max(v, 0) / mx));
      m.setStyle({ fillColor: warna, fillOpacity: nyala ? .92 : .2, opacity: nyala ? 1 : .3, weight: sorot ? 2.6 : 1.2,
                   color: sorot ? "#F4D6B0" : (kategori(s.ispu ?? 0) === "Berbahaya" && S.lapis === "ispu" ? "#fff" : "#fff") });
      if (nyala) m.bringToFront();
      m.setTooltipContent(`<i style="background:${warna}"></i>${esc(KOTA[m.c].kota)} · ${esc(L_.teks(s))}`);
      infoKota[m.c] = { warna, r: m.getRadius(), teks: `${KOTA[m.c].kota} · ${L_.teks(s)}` };
      const ae = area[m.c].getElement();   // area sorot: warna kategori ISPU kota, radius 40–60 px dari ukuran penanda
      if (ae) {
        ae.style.setProperty("--warna", s.ispu == null ? ABU : M.warna[kategori(s.ispu)]);
        ae.style.setProperty("--r", Math.round(Math.min(60, Math.max(40, m.getRadius() + 32))) + "px");
      }
    });
    $("#lapis").querySelectorAll("button[data-l]").forEach((b) => { b.classList.toggle("aktif", b.dataset.l === S.lapis); b.setAttribute("aria-pressed", b.dataset.l === S.lapis); });
    if (P3) P3.gambar();   // peta 3D: wilayah, penanda, kerucut, legenda yang bisa diklik
    else {
      $("#legenda").innerHTML = (S.lapis === "ts"
        ? `<span>0%</span><span class="gradasi"></span><span>${fmt(mx)}% hari tidak sehat</span>`
        : KAT.map((k) => `<span><i style="background:${M.warna[k]};${k === "Berbahaya" ? "box-shadow:0 0 0 1.5px #fff" : ""}"></i>${esc(k)}</span>`).join(""))
        + `<span class="cams">· ${esc(M.label_cams)}</span>`;
      labelTampil();
    }
    if (PX.kota != null) isiSorot(PX.kota);   // lapisan/filter berganti saat kota sedang disorot
  }
  // Label: zoom jauh (< 6) → 5 kota teratas lapisan aktif (+ kota dipilih/paling tercemar); zoom dekat → semua.
  // Ditempatkan berurutan; tiap label mencoba kanan → kiri → atas → bawah agar tidak menimpa label/panel kaca.
  const ARAH = [["right", [10, 0]], ["left", [-10, 0]], ["top", [0, -10]], ["bottom", [0, 10]]];
  const tabrak = (a, b) => !(a.right <= b.left || b.right <= a.left || a.bottom <= b.top || b.bottom <= a.top);
  let siap = false;
  function labelTampil() {
    if (!siap || P3) return;
    const L_ = LAPIS[S.lapis], jauh = peta.getZoom() < 6;
    const nilai = (m) => L_.nilai(statKota[m.c]) ?? -1;
    const lima = penanda.filter((m) => aktifPeta(m.c) && L_.nilai(statKota[m.c]) != null).sort((a, b) => nilai(b) - nilai(a)).slice(0, 5).map((m) => m.c);
    const istimewa = (m) => KOTA[m.c].kota === S.popup || KOTA[m.c].kota === tercemar;
    const urut = [...penanda].sort((a, b) => istimewa(b) - istimewa(a) || aktifPeta(b.c) - aktifPeta(a.c) || nilai(b) - nilai(a));
    const terpakai = [...document.querySelectorAll(".kaca:not([hidden])")].filter((e) => e.offsetParent).map((e) => e.getBoundingClientRect());
    const tepi = $("#peta").getBoundingClientRect();
    urut.forEach((m) => {
      if (!(!jauh || lima.includes(m.c) || istimewa(m))) { m.closeTooltip(); return; }
      const tt = m.getTooltip();
      let kotak = null;
      for (const [arah, geser] of ARAH) {
        tt.options.direction = arah; tt.options.offset = geser;
        m.closeTooltip(); m.openTooltip();
        if (!tt.getElement()) return;
        kotak = tt.getElement().getBoundingClientRect();
        const dalam = kotak.left >= tepi.left && kotak.right <= tepi.right && kotak.top >= tepi.top && kotak.bottom <= tepi.bottom;
        if (dalam && !terpakai.some((t) => tabrak(kotak, t))) break;
        if (arah === "bottom") { tt.options.direction = "right"; tt.options.offset = [10, 0]; m.closeTooltip(); m.openTooltip(); kotak = tt.getElement().getBoundingClientRect(); }
      }
      terpakai.push(kotak);
      tt.getElement().classList.toggle("redup", !aktifPeta(m.c));
      tt.getElement().classList.toggle("sorot", istimewa(m));
      tt.getElement().classList.toggle("dekat", m.c === PX.kota);
    });
  }
  // Area peta yang terlihat (di antara rail, bar atas, pil layer/panel kanan, dan panel bawah)
  function padding() {
    // rail/pil layer yang sedang terjabarkan mengambang di atas peta → pakai ukuran sempitnya
    const sempit = (el, i) => (el.classList.contains("buka") && GRUP[i].r) || el.getBoundingClientRect();
    const p = $("#peta").getBoundingClientRect(), r = sempit($("#rail"), 0), l = sempit($("#lapis"), 2),
          b = $("#bawah").getBoundingClientRect(), k = $("#kanan").getBoundingClientRect();
    if (window.innerWidth < 900) return { tl: [16, 50], br: [16, 40] };
    return { tl: [Math.max(r.right - p.left + 24, 20), 96], br: [Math.max(p.right - Math.min(l.left, k.left) + 20, 20), Math.max(p.bottom - b.top + 24, 20)] };
  }
  function lihat(batas) {
    if (P3) { P3.lihat(batas); return; }
    const pd = padding();
    peta.fitBounds(batas, { paddingTopLeft: pd.tl, paddingBottomRight: pd.br, maxZoom: 8 });
  }
  const batasKota = (daftar) => {
    const lat = daftar.map((c) => KOTA[c].lat), lon = daftar.map((c) => KOTA[c].lon);
    return [[Math.min(...lat) - .6, Math.min(...lon) - .6], [Math.max(...lat) + .6, Math.max(...lon) + .6]];
  };
  function lihatDaftar(d) {   // peta 3D: kamera ke provinsi kota-kota itu / pulau utuh
    if (P3) P3.lihatKota(d);
    else lihat(d.length && d.length < KOTA.length ? batasKota(d) : INDONESIA);
  }
  const lihatFilter = () => lihatDaftar(dipilih());

  // ---------------------------------------------------------------------------
  // Popup kota (padanan dialog "Detail Kota" lama)
  // ---------------------------------------------------------------------------
  // Ringkasan satu kota (periode & kategori terpilih) — dipakai popup kota dan kartu rincian sorot di peta
  function ringkasKota(c) {
    const p = hitung()[c];
    if (!p.n) return null;
    let bp = 0; for (let m = 1; m < 12; m++) if (p.bkN[m] && (!p.bkN[bp] || p.bkS[m] / p.bkN[m] > p.bkS[bp] / p.bkN[bp])) bp = m;
    const dom = modus(p.par);
    return { p, r: p.s / p.n, pct: 100 * p.ts / p.n, bp, dom, pctDom: round2(100 * p.par[dom] / p.n) };
  }
  function bukaPopup(kota, terbangKe = false) {
    S.popup = kota;
    const c = IDX[kota], k = KOTA[c], rk = ringkasKota(c), el = $("#popup");
    el.hidden = false;   // tampil dulu: grafik ECharts mengukur wadahnya saat dibuat
    if (!rk) {
      el.innerHTML = `<div class="popup-kepala"><div class="judul"><h2>${esc(kota)}</h2><p>${esc(k.provinsi)} · ${esc(k.pulau)}</p></div>
        <button class="bulat" data-tutup aria-label="Tutup"><i class="ti ti-x"></i></button></div><div class="kosong" style="margin-top:10px">Tidak ada data ${esc(kota)} pada periode/kategori terpilih.</div>`;
    } else {
      const { p, r, pct, bp, dom, pctDom } = rk;
      el.innerHTML = `<div class="popup-kepala"><div class="judul"><h2>${esc(kota)}</h2><p>${esc(k.provinsi)} · ${esc(k.pulau)} · ${esc(ringkasFilter())}</p></div>
          <button class="bulat" data-tutup aria-label="Tutup"><i class="ti ti-x"></i></button></div>
        <div class="grid4">
          ${tile({ lbl: "Rata-rata ISPU", ikon: "ti-gauge", val: fmt(r), chip: katChip(kategori(r)), dl: "Detail · Rata-rata ISPU", title: "Rata-rata ispu_max kota-hari terpilih" })}
          ${tile({ lbl: "% hari tidak sehat", ikon: "ti-alert-triangle", val: persen(pct), chip: `<span class="status">estimasi CAMS</span>`, dl: "Detail · % hari tidak sehat", title: M.label_cams })}
          ${tile({ lbl: "Bulan puncak", ikon: "ti-calendar-event", val: NB[bp], sub: `rata-rata ${fmt(p.bkS[bp] / p.bkN[bp])} pada bulan kalender ini`, dl: "Detail · Bulan puncak" })}
          ${tile({ lbl: "Polutan kritis", ikon: "ti-flask", val: M.polutan[dom], sub: `${persen(pctDom)} hari`, dl: "Detail · Polutan kritis" })}
        </div>
        <div class="popup-grafik">
          <div class="kartu"><div class="lbl">Tren bulanan · ${esc(M.label_cams)}</div><div class="g" id="pop-tren"></div></div>
          <div class="kartu"><div class="lbl">Profil polutan (tepi = kota terburuk)</div><div class="g" id="pop-radar"></div></div>
        </div>
        <div class="popup-aksi"><button class="tombol" data-fokus>${S.fokus?.kota === kota ? "Lepas fokus" : "Fokuskan di dashboard"}</button>
          <button class="tombol sekunder" data-tutup>Tutup</button></div>`;
      // tren bulanan (rata-rata ISPU per bulan kota ini)
      const ys = [], vs = [];
      for (let y = 0; y < NYM; y++) if (p.ymN[y]) { ys.push(ymPendek(y)); vs.push(p.ymS[y] / p.ymN[y]); }
      chart($("#pop-tren"), { grid: { left: 30, right: 8, top: 8, bottom: 20 }, tooltip: { ...TT, trigger: "axis", formatter: (a) => ttHtml(a[0].axisValue, [["Rata-rata ISPU", fmt(a[0].value), "#5BC0DE"]], M.label_cams) },
        xAxis: { type: "category", data: ys, ...SUMBU, axisLabel: { ...SUMBU.axisLabel, interval: Math.ceil(ys.length / 4) } },
        yAxis: { type: "value", ...SUMBU, splitNumber: 3 },
        series: [{ type: "line", data: vs, smooth: .5, symbol: "none", lineStyle: { color: "#5BC0DE", width: 2 }, areaStyle: { color: "rgba(91,192,222,.14)" },
                   markLine: { silent: true, symbol: "none", data: [{ yAxis: M.batas_ts }], lineStyle: { color: "#D97706", type: "dashed" }, label: { show: false } } }] });
      radarKota($("#pop-radar"), c);
    }
    el.hidden = false;
    el.querySelectorAll("[data-tutup]").forEach((b) => b.addEventListener("click", tutupPopup));
    el.querySelector("[data-fokus]")?.addEventListener("click", () => aturFokus(S.fokus?.kota === kota ? null : { kota }));
    if (terbangKe) { if (P3) P3.terbangKota(c); else peta.flyTo([k.lat, k.lon], Math.max(peta.getZoom(), 6), { duration: .6 }); }
    gambarPeta();
  }
  function tutupPopup() {
    if (!S.popup) return;
    S.popup = null;
    $("#popup").hidden = true;
    gambarPeta();
  }
  // Radar sub-indeks: rata-rata kota ÷ rata-rata kota tertinggi untuk polutan itu (semua kota, periode & kategori sama)
  function radarKota(el, c) {
    const per = hitung(), acuan = M.sub.map((_, j) => Math.max(...per.filter((p) => p.n).map((p) => p.sub[j] / p.n)));
    const p = per[c], nilai = M.sub.map((_, j) => Math.min(100, 100 * (p.sub[j] / p.n) / acuan[j]));
    chart(el, { tooltip: { ...TT, formatter: () => ttHtml(KOTA[c].kota, M.sub.map((s, j) => [s, `${fmt(nilai[j], 0)}% · ${fmt(p.sub[j] / p.n)}`, "#D97706"]), "rata-rata sub-indeks ÷ kota terburuk") },
      radar: { radius: "56%", center: ["50%", "52%"], indicator: M.sub.map((s) => ({ name: s, max: 100 })), splitNumber: 4,
               axisName: { color: "#C9D2E0", fontSize: 10 }, splitLine: { lineStyle: { color: "rgba(255,255,255,.12)" } },
               splitArea: { show: false }, axisLine: { lineStyle: { color: "rgba(255,255,255,.12)" } } },
      series: [{ type: "radar", data: [{ value: nilai, name: KOTA[c].kota }], symbolSize: 4, lineStyle: { color: "#D97706", width: 2 },
                 itemStyle: { color: "#D97706" }, areaStyle: { color: "rgba(217,119,6,.22)" } }] });
  }

  // ---------------------------------------------------------------------------
  // Fokus (klik kota/pulau/bulan) — tidak mengubah filter; klik area kosong peta = lepas
  // ---------------------------------------------------------------------------
  function aturFokus(f) {
    S.fokus = f;
    const chip = $("#fokus-chip");
    if (f) {
      const lbl = f.kota ? f.kota : f.pulau ? `Pulau ${f.pulau}` : ymLabel(f.ym);
      chip.innerHTML = `<span>Fokus: ${esc(lbl)}</span><button aria-label="Lepas fokus"><i class="ti ti-x"></i></button>`;
      chip.querySelector("button").addEventListener("click", () => aturFokus(null));
      chip.hidden = false;
    } else chip.hidden = true;
    render(false);
  }
  const cocokFokus = (o) => {
    const f = S.fokus;
    if (!f) return null;
    if (f.kota) return o.kota ? o.kota === f.kota : o.pulau ? o.pulau === KOTA[IDX[f.kota]].pulau : null;
    if (f.pulau) return o.pulau ? o.pulau === f.pulau : o.kota ? KOTA[IDX[o.kota]].pulau === f.pulau : null;
    if (f.ym != null) return o.ym != null ? o.ym === f.ym : null;
    return null;
  };
  const kelasFokus = (o) => { const c = cocokFokus(o); return c === true ? " menyala" : c === false ? " redup" : ""; };

  // ---------------------------------------------------------------------------
  // Tampilan
  // ---------------------------------------------------------------------------
  // tanya = pertanyaan kunci halaman lama (judul halaman dashboard Streamlit sebelumnya), tampil saat menu terjabarkan
  const VIEWS = [
    { id: "ringkasan", judul: "Ringkasan", ikon: "ti-layout-dashboard", tanya: "Bagaimana kualitas udara antarpulau Indonesia?" },
    { id: "kondisi", judul: "Kondisi Udara", ikon: "ti-wind", tanya: "Seberapa sering udara tidak sehat?" },
    { id: "waktu", judul: "Waktu Rawan", ikon: "ti-clock-hour-4", tanya: "Kapan udara paling berbahaya?" },
    { id: "polutan", judul: "Polutan Kritis", ikon: "ti-flask", tanya: "Polutan apa yang paling berpengaruh?" },
    { id: "validasi", judul: "Validasi Data", ikon: "ti-shield-check", tanya: "Seberapa bisa dipercaya datanya?" },
    { id: "tentang", judul: "Tentang & Insight", ikon: "ti-bulb", tanya: "Apa masalahnya, apa temuan utamanya, dan apa yang perlu dilakukan?" },
  ];
  const itemRail = (i, ikon, judul, attr, ket = "") => `<button type="button" ${attr} style="--i:${i}" aria-label="${esc(judul)}"${ket ? ` title="${esc(ket)}"` : ""}>
      <i class="ti ${ikon}"></i><span class="r-teks"><b>${esc(judul)}</b>${ket ? `<span class="r-ket"><small>${esc(ket)}</small></span>` : ""}</span></button>`;
  $("#rail").innerHTML = itemRail(0, "ti-menu-2", "Menu", 'class="r-menu" aria-expanded="false"')
    + VIEWS.map((v, i) => itemRail(i, v.ikon, v.judul, `data-v="${v.id}"`, v.tanya)).join("")
    + `<div class="r-bawah"><div class="r-bawah-isi"><hr>${itemRail(VIEWS.length, "ti-adjustments-horizontal", "Filter", 'data-aksi="filter"')}`
    + `${itemRail(VIEWS.length + 1, "ti-rotate-clockwise-2", "Reset", 'data-aksi="reset"')}</div></div>`;
  $("#rail").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    if (b.classList.contains("r-menu")) { bukaRail(!$("#rail").classList.contains("buka")); return; }
    if (b.dataset.aksi) { $(b.dataset.aksi === "filter" ? "#btn-filter" : "#btn-reset").click(); return; }
    if (b.dataset.v && b.dataset.v !== S.view) { S.view = b.dataset.v; render(true); }
  });
  const KET_LAPIS = { ispu: "rata-rata ISPU & kategori", pm25: "rata-rata µg/m³", ts: "% hari ISPU > 100 · estimasi CAMS" };
  $("#lapis").innerHTML = Object.entries(LAPIS).map(([id, l]) => `<button type="button" data-l="${id}" aria-pressed="false">${esc(l.judul)}<span class="l-ket"> · ${esc(KET_LAPIS[id])}</span></button>`).join("");
  $("#lapis").addEventListener("click", (e) => { const b = e.target.closest("button[data-l]"); if (b) { S.lapis = b.dataset.l; gambarPeta(); } });

  const TANPA_FILTER = ["validasi", "tentang"];   // tampilan yang tidak mengikuti filter (seperti halaman lama)
  let viewPeta = null;   // tampilan terakhir yang mengatur peta (Validasi menyorot Jakarta)
  function render(ganti) {
    const per = hitung(), idx = dipilih(), tot = gabung(per, idx);
    // nilai kota untuk peta & popup
    statKota = per.map((p) => p.n ? { ispu: p.s / p.n, pct_ts: 100 * p.ts / p.n, pm25: p.pm / p.n, ispu_pm25: p.sub[1] / p.n } : { ispu: null, pct_ts: null, pm25: null, ispu_pm25: null });
    const urutRata = idx.filter((c) => per[c].n).sort((a, b) => round2(per[b].s / per[b].n) - round2(per[a].s / per[a].n));
    tercemar = urutRata.length ? KOTA[urutRata[0]].kota : null;
    document.querySelectorAll("#rail button").forEach((b) => b.classList.toggle("aktif", b.dataset.v === S.view));
    const layar = $("#layar");
    layar.dataset.view = S.view;
    if (ganti) { layar.classList.remove("ganti"); void layar.offsetWidth; layar.classList.add("ganti"); }
    $("#titik-filter").hidden = !filterAktif();
    const ctx = { per, idx, tot, urutRata };
    const v = { ringkasan: viewRingkasan, kondisi: viewKondisi, waktu: viewWaktu, polutan: viewPolutan, validasi: viewValidasi, tentang: viewTentang }[S.view];
    if (!tot.n && !TANPA_FILTER.includes(S.view)) { kosong(); }
    else if (v) v(ctx);
    else belum(VIEWS.find((x) => x.id === S.view));
    grafik.forEach((c, el) => { if (!el.isConnected) { c.dispose(); grafik.delete(el); } });   // grafik tampilan lama
    if (P3 && ganti && S.view !== viewPeta) P3.gantiView(S.view, viewPeta);   // Waktu Rawan → mode Episode Ekstrem (kerucut)
    if (siap && ganti && (S.view === "validasi") !== (viewPeta === "validasi")) {
      const j = KOTA[IDX.Jakarta];
      if (S.view === "validasi") { if (P3) P3.terbangKota(IDX.Jakarta); else peta.flyTo([j.lat, j.lon], 8, { duration: .8 }); }
      else lihatFilter();
    }
    viewPeta = S.view;
    gambarPeta();
    if (S.popup) bukaPopup(S.popup);
  }
  function kosong() {
    $("#kanan").innerHTML = `<div class="pk-kepala"><div class="judul"><h2>${esc(VIEWS.find((x) => x.id === S.view).judul)}</h2><p>${esc(ringkasFilter())}</p></div></div>
      <div class="kosong">Tidak ada data yang cocok dengan filter saat ini. Ubah pulau, kota, rentang tanggal, atau kategori ISPU di panel filter.</div>`;
    $("#bawah1").innerHTML = ""; $("#bawah2").innerHTML = "";
  }
  function belum(v) {
    $("#kanan").innerHTML = `<div class="pk-kepala"><div class="judul"><h2>${esc(v.judul)}</h2><p>${esc(ringkasFilter())}</p></div></div>
      <div class="kosong">Tampilan ${esc(v.judul)} disusun pada tahap berikutnya.</div>`;
    $("#bawah1").innerHTML = `<div class="kosong" style="margin:auto">Tahap berikutnya</div>`;
    $("#bawah2").innerHTML = `<div class="kosong" style="margin:auto">Tahap berikutnya</div>`;
  }

  // ---- 1. Ringkasan (Beranda) ----
  function viewRingkasan({ per, idx, tot, urutRata }) {
    const r = tot.s / tot.n, kat = kategori(r);
    const top = urutRata.length ? urutRata[0] : null, pt = top != null ? per[top] : null;
    const dom = modus(tot.par);
    const bulanan = seriBulan(tot);
    // pulau (rata-rata semua kota pulau itu pada periode & kategori terpilih, seperti tile pulau lama)
    const pulauChip = M.pulau.map((p) => {
      const cs = KOTA.map((k, c) => c).filter((c) => KOTA[c].pulau === p), g = gabung(per, cs);
      const aktif = S.f.pulau.size === 1 && S.f.pulau.has(p);
      return `<button type="button" class="chip-pil${aktif ? " aktif" : ""}${kelasFokus({ pulau: p })}" data-pulau="${esc(p)}" title="Filter pulau ${esc(p)} (klik lagi untuk semua pulau)">${esc(p)} <b data-label="Tile ISPU ${esc(p)}" data-value="${fmt(rata(g))}">${fmt(rata(g))}</b></button>`;
    }).join("");
    // episode ekstrem (kota terpilih, beririsan dengan rentang tanggal), urut terbaru
    const mulai = tglISO(S.f.mulai), selesai = tglISO(S.f.selesai);
    const ep = D.episode.filter((e) => S.f.kota.has(e.kota) && e.selesai >= mulai && e.mulai <= selesai)
      .sort((a, b) => (a.mulai < b.mulai ? 1 : a.mulai > b.mulai ? -1 : b.puncak - a.puncak));
    S.ep = Math.min(S.ep, Math.max(ep.length - 1, 0));
    // wilayah paling berisiko: 3 teratas skor prioritas di filter, kurang → pembanding nasional
    const skor = D.skor.slice().sort((a, b) => a.peringkat - b.peringkat);
    let risiko = skor.filter((s) => S.f.kota.has(s.kota)).slice(0, 3).map((s) => ({ ...s, pembanding: false }));
    if (risiko.length < 3) risiko = risiko.concat(skor.filter((s) => !S.f.kota.has(s.kota)).slice(0, 3 - risiko.length).map((s) => ({ ...s, pembanding: true })));
    const status5 = D.insight.find((i) => i.id === "I5")?.status_keyakinan || "";

    $("#kanan").innerHTML = `
      <div class="pk-kepala"><div class="judul"><h2>Ringkasan</h2><p>${esc(ringkasFilter())}</p></div>
        <button class="bulat" data-ke="kondisi" title="Buka Kondisi Udara" aria-label="Buka Kondisi Udara"><i class="ti ti-arrow-up-right"></i></button></div>
      <div class="chips" role="group" aria-label="Filter pulau">${pulauChip}</div>
      <div class="grid4">
        ${tile({ lbl: "Rata-rata ISPU", ikon: "ti-gauge", val: fmt(r), sat: "ISPU", chip: katChip(kat), spark: spark(bulanan), dl: "Rata-rata ISPU",
                 title: `Rata-rata ispu_max seluruh kota-hari terpilih; ${M.label_cams}. Garis = rata-rata bulanan.` })}
        ${tile({ lbl: "Hari Berbahaya", ikon: "ti-flame", val: fmt(tot.bhy, 0), sat: "hari", chip: `<span class="status">estimasi CAMS</span>`,
                 spark: spark(Array.from(tot.ymBhy)), dl: "Hari Berbahaya di lokasi terpilih",
                 title: `Kota-hari dengan ISPU > ${M.batas_bhy} (kategori Berbahaya); sebagian nilai > 500 adalah hasil ekstrapolasi tabel Permen LHK P.14/2020. Garis = jumlah per bulan.` })}
        ${pt ? tile({ lbl: "Paling tercemar", ikon: "ti-map-pin", val: KOTA[top].kota, sub: `${KOTA[top].provinsi} · ${KOTA[top].pulau} · ISPU ${fmt(round2(pt.s / pt.n))}`,
                 chip: `<span class="status netral">${esc(M.polutan[modus(pt.par)])}</span>`, spark: spark(seriBulan(pt)), dl: "Paling tercemar",
                 kelas: kelasFokus({ kota: KOTA[top].kota }) + " klik", attr: ` data-kota="${esc(KOTA[top].kota)}"`,
                 title: "Kota dengan rata-rata ispu_max tertinggi pada data terfilter. Polutan kritis = polutan yang paling sering memiliki sub-indeks tertinggi." })
              + `<span hidden data-label="Rata-rata ISPU paling tercemar" data-value="${fmt(round2(pt.s / pt.n))}"></span>` : ""}
        ${tile({ lbl: "Polutan kritis dominan", ikon: "ti-flask", val: M.polutan[dom], sub: `${persen(100 * tot.par[dom] / tot.n)} hari`,
                 chip: `<span class="status">estimasi CAMS</span>`, spark: spark(Array.from(tot.ymPar[dom]).map((v, y) => (tot.ymN[y] ? 100 * v / tot.ymN[y] : null))),
                 dl: "Polutan kritis dominan", title: "% hari ketika polutan itu memiliki sub-indeks ISPU tertinggi (semua hari). Garis = % bulanan." })}
      </div>
      <div class="kartu gauge-kartu"><div class="gauge" id="g-gauge"></div>
        <div class="gauge-teks"><div class="lbl">Kategori rata-rata ISPU</div><div class="val">${esc(kat)}<small>ISPU ${fmt(r)}</small></div>
        <p>Rata-rata ispu_max seluruh kota-hari terpilih (${fmt(tot.n, 0)} kota-hari); ${esc(M.label_cams)}.</p></div></div>
      <div class="kartu baris-seg" id="ep-kartu"></div>
      <div class="kartu daftar-kartu">
        <div class="daftar-kepala"><h3>Wilayah paling berisiko</h3><button class="link" data-semua>Lihat semua</button></div>
        <div class="daftar-sub">Skor risiko relatif 0–100 (seluruh periode data) ${status(status5)}</div>
        ${risiko.map((s, i) => (s.pembanding && (i === 0 || !risiko[i - 1].pembanding) ? `<div class="pemisah">Pembanding nasional (di luar filter)</div>` : "")
          + `<div class="item${s.pembanding ? " pembanding" : kelasFokus({ kota: s.kota })}" data-kota="${esc(s.kota)}" title="Klik untuk detail ${esc(s.kota)}">
              <span class="av${s.kelompok === "Tinggi" ? " tinggi" : ""}">${esc(inisial(s.kota))}</span>
              <span class="isi"><b>${esc(s.kota)}</b><span>${esc(s.provinsi)} · ${esc(s.kelompok)}</span></span>
              <span class="spark">${spark(seriBulan(per[IDX[s.kota]]), 52, 22)}</span>
              <span class="nilai"><b data-label="Skor ${esc(s.kota)}" data-value="${fmt(100 * s.skor, 0)}">${fmt(100 * s.skor, 0)}</b><span>peringkat ${s.peringkat}</span></span></div>`).join("")}
      </div>`;
    // gauge kategori rata-rata (0–300, pita warna kategori)
    chart($("#g-gauge"), { series: [{ type: "gauge", startAngle: 215, endAngle: -35, min: 0, max: 300, radius: "96%", center: ["50%", "58%"],
      axisLine: { lineStyle: { width: 7, color: [[50 / 300, WARNA[0]], [100 / 300, WARNA[1]], [200 / 300, WARNA[2]], [1, WARNA[3]]] } },
      progress: { show: true, width: 7, itemStyle: { color: "#F4D6B0" } }, pointer: { show: false },
      anchor: { show: false }, axisTick: { show: false }, splitLine: { show: false }, axisLabel: { show: false },
      title: { show: false }, detail: { valueAnimation: false, offsetCenter: [0, "2%"], fontSize: 20, fontWeight: 800, fontFamily: FJ, color: "#fff",
        formatter: () => fmt(Math.min(r, 300)) }, data: [{ value: Math.min(r, 300) }] }] });
    // baris episode (bar bersegmen: satu segmen per hari, warna = kategori ISPU hari itu)
    const kartuEp = () => {
      const el = $("#ep-kartu");
      if (!ep.length) { el.innerHTML = `<div class="seg-atas"><span>Episode ekstrem terbaru</span></div><div class="kosong" style="margin-top:6px">Tidak ada episode pada filter ini</div>`; return; }
      const e = ep[S.ep], c = IDX[e.kota], i0 = idxTgl(e.mulai), i1 = idxTgl(e.selesai);
      const hari = []; for (let i = i0; i <= i1; i++) hari.push(H[c].kat[i]);
      const maks = 24, ukuran = Math.ceil(hari.length / maks), seg = [];
      for (let i = 0; i < hari.length; i += ukuran) seg.push(Math.max(...hari.slice(i, i + ukuran)));
      const indikatif = +e.mulai.slice(0, 4) === M.tahun_akhir;
      el.innerHTML = `<div class="seg-atas"><span>Episode ekstrem terbaru · ${S.ep + 1}/${ep.length} ${info(`Episode = rangkaian hari berurutan dengan ISPU > ${M.ambang_ep} di satu kota (minimal 1 hari), dari data/processed/episode_ekstrem.csv; ${M.label_cams}. Episode ${M.tahun_akhir} berstatus Indikatif.`)}</span>
          <span class="seg-nav"><button data-ep="-1" ${S.ep === 0 ? "disabled" : ""} aria-label="Episode lebih baru"><i class="ti ti-chevron-left"></i></button>
          <button data-ep="1" ${S.ep >= ep.length - 1 ? "disabled" : ""} aria-label="Episode lebih lama"><i class="ti ti-chevron-right"></i></button></span></div>
        <div class="seg-judul${kelasFokus({ kota: e.kota })}" data-kota="${esc(e.kota)}" style="cursor:pointer"><b>${esc(e.kota)} · ${e.durasi} hari</b>${indikatif ? status("Indikatif") : ""}
          <span class="puncak"><b>${fmt(e.puncak, 0)}</b><small>ISPU tertinggi</small></span></div>
        <div class="segmen" title="Satu segmen = ${ukuran} hari; warna = kategori ISPU harian">${seg.map((k) => `<i style="background:${WARNA[k]};${k === 4 ? "box-shadow:inset 0 0 0 1px #fff" : ""}"></i>`).join("")}</div>
        <div class="seg-bawah"><span>${tglId(e.mulai)}${e.selesai !== e.mulai ? " – " + tglId(e.selesai) : ""}</span><span>polutan ${esc(e.polutan)}</span></div>`;
      el.querySelectorAll("[data-ep]").forEach((b) => b.addEventListener("click", () => { S.ep += +b.dataset.ep; kartuEp(); }));
      el.querySelector("[data-kota]").addEventListener("click", () => bukaPopup(e.kota, true));
    };
    kartuEp();

    // panel bawah 1: ring komposisi kategori ISPU
    const pctKat = tot.kat.map((n) => 100 * n / tot.n);
    $("#bawah1").innerHTML = `<div class="panel-kepala"><div class="judul"><h3>Komposisi kategori ISPU</h3><p>% kota-hari terpilih per kategori (Permen LHK P.14/2020) · ${esc(M.label_cams)}</p></div>
        ${info("Kategori dihitung dari ambang absolut ISPU, sehingga ikut terpengaruh bias CAMS (cenderung lebih tinggi dari stasiun).")}</div>
      <div class="ring-isi"><div class="grafik" id="g-ring"></div><div class="legenda-besar">${KAT.map((k, i) =>
        `<div data-k="${i}"><i style="background:${WARNA[i]};${i === 4 ? "box-shadow:0 0 0 1.5px #fff" : ""}"></i><span>${esc(k)}</span><b data-label="Komposisi ${esc(k)}" data-value="${persen(pctKat[i])}">${persen(pctKat[i])}</b></div>`).join("")}</div></div>`;
    const ring = chart($("#g-ring"), {
      tooltip: { ...TT, formatter: (a) => ttHtml(a.name, [["% kota-hari", persen(a.value), WARNA[a.dataIndex]], ["Jumlah", fmt(tot.kat[a.dataIndex], 0) + " kota-hari"]], M.label_cams) },
      title: { text: persen(100 * tot.ts / tot.n), subtext: $("#g-ring").clientWidth < 110 ? "" : "hari tidak sehat", left: "center", top: "38%",
               textStyle: { color: "#fff", fontSize: 18, fontWeight: 800, fontFamily: FJ }, subtextStyle: { color: "#8FA0BA", fontSize: 10 }, itemGap: 2 },
      series: [{ type: "pie", radius: ["72%", "84%"], center: ["50%", "50%"], padAngle: 2, itemStyle: { borderRadius: 4 }, label: { show: false },
                 emphasis: { scale: true, scaleSize: 4 }, data: KAT.map((k, i) => ({ name: k, value: pctKat[i], itemStyle: { color: WARNA[i], borderColor: i === 4 ? "#fff" : WARNA[i], borderWidth: i === 4 ? 1 : 0 } })) }] });
    $("#bawah1").querySelectorAll(".legenda-besar div").forEach((d) => {
      d.addEventListener("mouseenter", () => ring.dispatchAction({ type: "highlight", dataIndex: +d.dataset.k }));
      d.addEventListener("mouseleave", () => ring.dispatchAction({ type: "downplay", dataIndex: +d.dataset.k }));
    });

    // panel bawah 2: batang ISPU bulanan (satu batang = bulan puncak periode tampil, disorot aksen)
    const ym = []; for (let y = 0; y < NYM; y++) if (tot.ymN[y]) ym.push(y);
    const n = S.rentang === "semua" ? ym.length : Math.min(ym.length, +S.rentang);
    const tampil = ym.slice(-n), nilai = tampil.map((y) => tot.ymS[y] / tot.ymN[y]);
    const iPk = nilai.reduce((b, v, i) => (round2(v) > round2(nilai[b]) ? i : b), 0);
    const pk = tampil[iPk];
    // paragraf musim (sama dengan kartu tren lama): rasio kemarau ÷ hujan tanpa tahun Indikatif bila ada data lain
    let kem = 0, kemN = 0, huj = 0, hujN = 0, adaLain = false;
    for (const c of idx) for (let y = 0; y < NYM; y++) if (per[c].ymN[y] && Y0 + Math.floor(y / 12) < M.tahun_akhir) adaLain = true;
    for (const c of idx) for (let y = 0; y < NYM; y++) {
      if (!per[c].ymN[y] || (adaLain && Y0 + Math.floor(y / 12) >= M.tahun_akhir)) continue;
      if (M.bulan_kemarau.includes(y % 12 + 1)) { kem += per[c].ymS[y]; kemN += per[c].ymN[y]; } else { huj += per[c].ymS[y]; hujN += per[c].ymN[y]; }
    }
    const rasio = kemN && hujN ? (kem / kemN) / (huj / hujN) : null;
    const kemarau = `${NB[M.bulan_kemarau[0] - 1]}–${NB[M.bulan_kemarau[M.bulan_kemarau.length - 1] - 1]}`;
    const teksMusim = rasio == null ? "Periode terpilih hanya mencakup satu musim, sehingga kemarau dan hujan belum bisa dibandingkan."
      : `Rata-rata ISPU musim kemarau (${kemarau}) ${fmt(rasio, 2)}× musim hujan${adaLain ? ` (tanpa ${M.tahun_akhir}, Indikatif)` : ""}.`;
    $("#bawah2").innerHTML = `<div class="panel-kepala"><div class="judul"><h3>ISPU tertinggi pada ${esc(ymLabel(pk))}: <span data-label="Puncak bulanan" data-value="${fmt(round2(nilai[iPk]))}">${fmt(round2(nilai[iPk]))}</span></h3>
        <p>Rata-rata bulanan di lokasi terpilih; garis putus-putus = batas Tidak Sehat (ISPU ${M.batas_ts}). ${esc(teksMusim)}</p></div>
        <select class="pil-pilih" id="rentang" aria-label="Rentang bulan">${[["12", "12 bulan"], ["24", "24 bulan"], ["semua", "Semua bulan"]].map(([v, t]) => `<option value="${v}"${S.rentang === v ? " selected" : ""}>${t}</option>`).join("")}</select>
        ${info(`Rata-rata ispu_max semua kota terpilih per bulan; ${M.label_cams}. Bulan pada ${M.tahun_akhir} = Indikatif (perlu konfirmasi sumber eksternal). Klik batang untuk fokus bulan.`)}</div>
      <div class="grafik" id="g-bulan"></div>`;
    $("#rentang").addEventListener("change", (e) => { S.rentang = e.target.value; render(false); });
    const fokusYm = S.fokus?.ym;
    chart($("#g-bulan"), {
      grid: { left: 34, right: 10, top: 14, bottom: 22 },
      tooltip: { ...TT, trigger: "axis", axisPointer: { type: "none" }, formatter: (a) => {
        const y = tampil[a[0].dataIndex];
        return ttHtml(ymLabel(y) + (Y0 + Math.floor(y / 12) === M.tahun_akhir ? " · Indikatif" : ""), [["Rata-rata ISPU", fmt(a[0].value), M.warna[kategori(a[0].value)]],
          ["Kategori", kategori(a[0].value)], ["Hari Berbahaya", fmt(tot.ymBhy[y], 0) + " kota-hari"]], M.label_cams + " · klik untuk fokus bulan"); } },
      xAxis: { type: "category", data: tampil.map(ymPendek), ...SUMBU, axisLabel: { ...SUMBU.axisLabel, interval: "auto", hideOverlap: true } },
      yAxis: { type: "value", ...SUMBU, splitNumber: 3 },
      series: [{ type: "bar", data: nilai.map((v, i) => ({ value: v, itemStyle: {
          color: i === iPk ? "#D97706" : (Y0 + Math.floor(tampil[i] / 12) === M.tahun_akhir ? "rgba(244,214,176,.42)" : "rgba(255,255,255,.26)"),
          opacity: fokusYm != null && tampil[i] !== fokusYm ? .3 : 1 } })),
        barWidth: "46%", itemStyle: { borderRadius: [6, 6, 6, 6] }, emphasis: { itemStyle: { color: "#F4D6B0" } },
        markLine: { silent: true, symbol: "none", data: [{ yAxis: M.batas_ts }], lineStyle: { color: "#5BC0DE", type: "dashed", width: 1 },
                    label: { formatter: `Batas Tidak Sehat (${M.batas_ts})`, color: "#5BC0DE", fontSize: 9, position: "insideEndTop" } } }],
    }).off("click").on("click", (a) => { const y = tampil[a.dataIndex]; aturFokus(S.fokus?.ym === y ? null : { ym: y }); });

    // interaksi panel kanan
    $("#kanan").querySelectorAll("[data-pulau]").forEach((b) => b.addEventListener("click", () => {
      const p = b.dataset.pulau, aktif = S.f.pulau.size === 1 && S.f.pulau.has(p);
      setPulau(aktif ? null : p);
    }));
    $("#kanan").querySelectorAll(".item[data-kota], .tile[data-kota]").forEach((b) => b.addEventListener("click", () => bukaPopup(b.dataset.kota, true)));
    $("#kanan").querySelector("[data-ke]").addEventListener("click", (e) => { S.view = e.currentTarget.dataset.ke; render(true); });
    $("#kanan").querySelector("[data-semua]").addEventListener("click", () => modalSkor(per));
  }
  // ---- Bantu tampilan 2–3 ----
  const tahunDari = (y) => Y0 + Math.floor(y / 12);
  const pctl = (a, p) => { const pos = (a.length - 1) * p, lo = Math.floor(pos), hi = Math.ceil(pos); return a[lo] + (a[hi] - a[lo]) * (pos - lo); };  // numpy linear
  const banding = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
  const urutKota = (cs) => cs.slice().sort((a, b) => M.pulau.indexOf(KOTA[a].pulau) - M.pulau.indexOf(KOTA[b].pulau) || banding(KOTA[a].kota, KOTA[b].kota));
  const median = (a) => { const r = a.slice().sort((x, y) => x - y), n = r.length; return n ? (n % 2 ? r[(n - 1) / 2] : (r[n / 2 - 1] + r[n / 2]) / 2) : null; };
  const medianNasional = (per) => median(per.filter((p) => p.n).map((p) => p.s / p.n));   // median rata-rata kota (acuan relatif)
  const daftarNama = (a) => (a.length === 1 ? a[0] : `${a.slice(0, -1).join(", ")} dan ${a[a.length - 1]}`);
  const semuaKota = KOTA.map((k, c) => c);
  const kepala = (judul, sub, kanan = "") => `<div class="panel-kepala"><div class="judul"><h3>${judul}</h3><p>${esc(sub)}</p></div>${kanan}</div>`;
  const pilih = (id, opsi, nilai, aria) => `<select class="pil-pilih" id="${id}" aria-label="${esc(aria)}">${opsi.map(([v, t]) => `<option value="${v}"${v === nilai ? " selected" : ""}>${esc(t)}</option>`).join("")}</select>`;
  const kepalaKanan = (judul, ke, keJudul) => `<div class="pk-kepala"><div class="judul"><h2>${esc(judul)}</h2><p title="${esc(ringkasFilter())}">${esc(ringkasFilter())}</p></div>
      <button class="bulat" data-ke="${ke}" title="Buka ${esc(keJudul)}" aria-label="Buka ${esc(keJudul)}"><i class="ti ti-arrow-up-right"></i></button></div>`;
  const pasangKe = () => $("#kanan").querySelector("[data-ke]")?.addEventListener("click", (e) => { S.view = e.currentTarget.dataset.ke; render(true); });
  const pasangKota = (root) => root.querySelectorAll("[data-kota]").forEach((b) => b.addEventListener("click", () => bukaPopup(b.dataset.kota, true)));
  const katBadge = (v) => (v == null ? `<span class="status netral">tidak ada data</span>` : katChip(kategori(v)));

  // ---- 2. Kondisi Udara ----
  function viewKondisi({ per, idx, tot }) {
    const r = tot.s / tot.n, pctTs = 100 * tot.ts / tot.n, med = medianNasional(per), rasio = med ? r / med : null;
    const ts = idx.filter((c) => per[c].n).map((c) => ({ c, v: 100 * per[c].ts / per[c].n, r: per[c].s / per[c].n }));
    const buruk = ts.slice().sort((a, b) => b.v - a.v)[0];
    const minV = Math.min(...ts.map((x) => x.v)), seri = ts.filter((x) => x.v === minV).sort((a, b) => a.r - b.r), baik = seri[0];
    const pctBulan = (p) => { const s = []; for (let y = 0; y < NYM; y++) if (p.ymN[y]) s.push(100 * p.ymTs[y] / p.ymN[y]); return s; };
    const rasioBulan = []; for (let y = 0; y < NYM; y++) if (tot.ymN[y] && med) rasioBulan.push(tot.ymS[y] / tot.ymN[y] / med);

    // daftar kota per pulau (seperti kartu Pulau lama: semua kota pulau itu, periode & kategori terpilih)
    const rataKota = per.map((p) => (p.n ? p.s / p.n : null));
    const skala = Math.max(150, ...rataKota.filter((v) => v != null));
    const pulauAda = M.pulau.filter((p) => idx.some((c) => KOTA[c].pulau === p && per[c].n));
    const rataPulau = (cs) => { const g = gabung(per, cs); return g.n ? g.s / g.n : null; };
    const bawaan = pulauAda.slice().sort((a, b) => rataPulau(idx.filter((c) => KOTA[c].pulau === b)) - rataPulau(idx.filter((c) => KOTA[c].pulau === a)))[0];
    const pd = pulauAda.includes(S.pulauDaftar) ? S.pulauDaftar : bawaan;
    const kotaP = semuaKota.filter((c) => KOTA[c].pulau === pd).sort((a, b) => (rataKota[b] ?? -1) - (rataKota[a] ?? -1));
    const rP = rataPulau(kotaP);
    const desk = `Mencakup ${daftarNama(kotaP.map((c) => KOTA[c].provinsi))}. ` + (rP != null && med
      ? `Rata-rata ISPU pulau ${fmt(rP)} (${fmt(rP / med, 2)}× median nasional).` : "Tidak ada data pada periode/kategori terpilih.");
    const tsAkhir = (p) => { let a = 0, s = 0; for (let y = 0; y < NYM; y++) { s += p.ymTs[y]; if (tahunDari(y) === M.tahun_akhir) a += p.ymTs[y]; } return s ? a / s : 0; };
    const barisKota = kotaP.map((c) => {
      const v = rataKota[c], w = v == null ? "#9AA8BF" : M.warna[kategori(v)];
      return `<div class="pkb${kelasFokus({ kota: KOTA[c].kota })}" data-kota="${esc(KOTA[c].kota)}" title="Hari tidak sehat ${persen(per[c].n ? 100 * per[c].ts / per[c].n : null)} · ${esc(M.label_cams)}">
        <div class="pkb-atas"><b>${esc(KOTA[c].kota)}, ${esc(KOTA[c].provinsi)}</b><span class="pkb-nilai" data-label="ISPU ${esc(KOTA[c].kota)}" data-value="${fmt(v)}">${fmt(v)}</span>
        ${katBadge(v)}${v != null && tsAkhir(per[c]) > .5 ? status("Indikatif") : ""}</div>
        <div class="pkb-bar" style="--batas:${(100 * M.batas_ts / skala).toFixed(1)}%"><i style="width:${v == null ? 0 : Math.min(100, 100 * v / skala).toFixed(1)}%;background:${w}"></i></div></div>`;
    }).join("");

    $("#kanan").innerHTML = `${kepalaKanan("Kondisi Udara", "waktu", "Waktu Rawan")}
      <div class="grid4">
        ${tile({ lbl: "% hari tidak sehat", ikon: "ti-alert-triangle", val: persen(pctTs), chip: `<span class="status">estimasi CAMS</span>`, spark: spark(pctBulan(tot)),
                 dl: "% hari tidak sehat", title: `% hari dengan ISPU > ${M.batas_ts} (kategori Tidak Sehat ke atas); ${M.label_cams}. Garis = % bulanan.` })}
        ${tile({ lbl: "Kota terburuk", ikon: "ti-trending-up", val: KOTA[buruk.c].kota, sub: `${persen(buruk.v)} hari tidak sehat`, chip: `<span class="status netral">${esc(KOTA[buruk.c].pulau)}</span>`,
                 spark: spark(pctBulan(per[buruk.c])), dl: "Kota terburuk", kelas: kelasFokus({ kota: KOTA[buruk.c].kota }), attr: ` data-kota="${esc(KOTA[buruk.c].kota)}"`,
                 title: "Kota dengan % hari tidak sehat tertinggi pada data terfilter. Garis = % bulanan." })}
        ${tile({ lbl: "Kota terbaik", ikon: "ti-trending-down", val: KOTA[baik.c].kota,
                 sub: `${persen(baik.v)} hari tidak sehat` + (seri.length > 1 ? ` · seri dengan ${seri.slice(1).map((x) => KOTA[x.c].kota).join(", ")}` : ""),
                 chip: `<span class="status netral">${esc(KOTA[baik.c].pulau)}</span>`, spark: spark(pctBulan(per[baik.c])), dl: "Kota terbaik",
                 kelas: kelasFokus({ kota: KOTA[baik.c].kota }), attr: ` data-kota="${esc(KOTA[baik.c].kota)}"`,
                 title: "Kota dengan % hari tidak sehat terendah; bila sama, rata-rata ISPU terendah. Garis = % bulanan." })}
        ${tile({ lbl: "Rasio vs median nasional", ikon: "ti-scale", val: rasio == null ? "–" : fmt(rasio, 2) + "×", chip: `<span class="status netral">median ${fmt(med)}</span>`,
                 spark: spark(rasioBulan), dl: "Rasio vs median nasional",
                 title: "Rata-rata ISPU lokasi terpilih ÷ median rata-rata 16 kota (acuan relatif) pada periode & kategori yang sama. Garis = rasio bulanan." })}
      </div>
      <div class="kartu">
        <div class="daftar-kepala"><h3>${esc(KOTA[buruk.c].kota)} paling sering tidak sehat (${persen(buruk.v)} hari)</h3>${info("Persentase hari per kategori ISPU (Permen LHK P.14/2020) untuk setiap kota pada data terfilter. Kategori dihitung dari ambang absolut, sehingga ikut terpengaruh bias CAMS.")}</div>
        <div class="daftar-sub" title="${esc(M.label_cams)}">% hari per kategori ISPU · estimasi CAMS</div>
        <div id="g-kat-kota" style="height:${Math.max(84, (innerHeight < 740 ? 6 : innerHeight < 830 ? 7 : 9) * ts.length + 22)}px"></div></div>
      <div class="kartu daftar-kartu">
        <div class="daftar-kepala"><h3>Kota per pulau</h3>${info("Rata-rata ISPU per kota pada periode & kategori terpilih (semua kota pulau itu). Panjang batang = nilai ÷ skala tetap; garis tipis = batas Tidak Sehat (ISPU 100). Chip Indikatif = lebih dari separuh hari ISPU > 100 kota ini berasal dari " + M.tahun_akhir + ".")}</div>
        <div class="chips chips-kecil">${pulauAda.map((p) => `<button type="button" class="chip-pil${p === pd ? " aktif" : ""}" data-pd="${esc(p)}">${esc(p)}</button>`).join("")}</div>
        <div class="daftar-sub" style="margin-top:6px">${esc(desk)}</div>
        <div class="pkb-list">${barisKota}</div></div>`;
    pasangKe(); pasangKota($("#kanan"));
    $("#kanan").querySelectorAll("[data-pd]").forEach((b) => b.addEventListener("click", () => { S.pulauDaftar = b.dataset.pd; render(false); }));
    // stacked bar kategori per kota (urut % tidak sehat; tertinggi di atas)
    const urutTs = ts.slice().sort((a, b) => a.v - b.v);
    chart($("#g-kat-kota"), {
      grid: { left: 82, right: 10, top: 2, bottom: 16 },
      tooltip: { ...TT, trigger: "axis", axisPointer: { type: "shadow" }, formatter: (a) => {
        const c = urutTs[a[0].dataIndex].c, p = per[c];
        return ttHtml(`${KOTA[c].kota} (${KOTA[c].pulau})`, a.map((s) => [s.seriesName, persen(s.value), WARNA[s.seriesIndex]]), `${fmt(p.n, 0)} hari · ${M.label_cams}`); } },
      xAxis: { type: "value", max: 100, ...SUMBU, axisLabel: { ...SUMBU.axisLabel, formatter: "{value}%" }, splitNumber: 4 },
      yAxis: { type: "category", data: urutTs.map((x) => KOTA[x.c].kota), ...SUMBU, axisLabel: { ...SUMBU.axisLabel, fontSize: 8, color: "#C9D2E0", interval: 0 } },
      series: KAT.map((k, i) => ({ name: k, type: "bar", stack: "kat", barWidth: "62%", data: urutTs.map((x) => ({ value: 100 * per[x.c].kat[i] / per[x.c].n,
        itemStyle: { color: WARNA[i], opacity: cocokFokus({ kota: KOTA[x.c].kota }) === false ? .3 : 1, borderColor: i === 4 ? "#fff" : undefined, borderWidth: i === 4 ? .5 : 0 } })) })),
    }).off("click").on("click", (a) => bukaPopup(KOTA[urutTs[a.dataIndex].c].kota, true));

    // panel bawah 1: boxplot ISPU harian per pulau (kuartil linear, pencilan di luar 1,5×IQR), skala log
    const nilaiPulau = Object.fromEntries(M.pulau.map((p) => [p, []]));
    for (const c of idx) { const h = H[c]; for (let i = S.f.mulai; i <= S.f.selesai; i++) if (S.f.kat[h.kat[i]]) nilaiPulau[KOTA[c].pulau].push(h.ispu[i]); }
    const pul = M.pulau.filter((p) => nilaiPulau[p].length).reverse();
    const stat = pul.map((p) => {
      const a = nilaiPulau[p].sort((x, y) => x - y), q1 = pctl(a, .25), md = pctl(a, .5), q3 = pctl(a, .75), iqr = q3 - q1;
      const dalam = a.filter((v) => v >= q1 - 1.5 * iqr && v <= q3 + 1.5 * iqr);
      const luar = [...new Set(a.filter((v) => v < q1 - 1.5 * iqr || v > q3 + 1.5 * iqr))];
      return { p, n: a.length, q1, md, q3, lo: dalam[0], hi: dalam[dalam.length - 1], maks: a[a.length - 1], luar, nLuar: a.length - dalam.length };
    });
    const tert = stat.slice().sort((a, b) => b.md - a.md)[0];
    $("#bawah1").innerHTML = kepala(`Median ISPU harian tertinggi di ${esc(tert.p)} (<span data-label="Median pulau tertinggi" data-value="${fmt(tert.md, 0)}">${fmt(tert.md, 0)}</span>)`,
        "Sebaran ISPU harian per pulau (skala logaritmik); garis = batas 100 (Tidak Sehat) & 300 (Berbahaya)",
        info("Boxplot ispu_max harian per pulau: kotak = kuartil 1–3, garis tengah = median, titik = pencilan (di luar 1,5×IQR). " + M.label_cams + "."))
      + `<div class="grafik" id="g-box"></div>`;
    const mn = Math.max(1, Math.min(...stat.map((s) => s.lo), ...stat.flatMap((s) => s.luar)) * .8);
    chart($("#g-box"), {
      grid: { left: 122, right: 16, top: 8, bottom: 22 },
      tooltip: { ...TT, formatter: (a) => { const s = stat[a.componentType === "series" && a.seriesType === "boxplot" ? a.dataIndex : a.value[1]];
        return ttHtml(s.p, [["Median", fmt(s.md, 0) + " ISPU", M.warna_pulau[s.p]], ["Kuartil 1–3", `${fmt(s.q1, 0)}–${fmt(s.q3, 0)}`], ["Maksimum", fmt(s.maks, 0)],
          ["Pencilan", fmt(s.nLuar, 0) + " hari"]], `${fmt(s.n, 0)} kota-hari · median menentukan kategori (${kategori(s.md)})`); } },
      xAxis: { type: "log", min: mn, ...SUMBU, axisLabel: { ...SUMBU.axisLabel, showMinLabel: false, formatter: (v) => fmt(v, 0) } },
      yAxis: { type: "category", data: pul, ...SUMBU, axisLabel: { ...SUMBU.axisLabel, color: "#C9D2E0", fontSize: 10.5 } },
      series: [{ type: "boxplot", data: stat.map((s) => ({ value: [s.lo, s.q1, s.md, s.q3, s.hi],
          itemStyle: { color: M.warna_pulau[s.p] + "55", borderColor: M.warna_pulau[s.p], opacity: cocokFokus({ pulau: s.p }) === false ? .3 : 1 } })), boxWidth: ["40%", "62%"],
        markLine: { silent: true, symbol: "none", data: [{ xAxis: M.batas_ts }, { xAxis: M.batas_bhy }], lineStyle: { color: "#5BC0DE", type: "dashed", width: 1 },
                    label: { formatter: (a) => fmt(a.value, 0), color: "#5BC0DE", fontSize: 9 } } },
        { type: "scatter", symbolSize: 3, data: stat.flatMap((s, i) => s.luar.map((v) => [v, i])), itemStyle: { color: (a) => M.warna_pulau[pul[a.value[1]]], opacity: .5 } }],
    }).off("click").on("click", (a) => { const s = stat[a.seriesType === "boxplot" ? a.dataIndex : a.value[1]]; aturFokus(S.fokus?.pulau === s.p ? null : { pulau: s.p }); });

    // panel bawah 2: perbandingan antartahun Jan–Okt per kota (bulan yang sama setiap tahun)
    const per_ = `Jan–${NB[M.bulan_maks - 1]}`, ky = urutKota(idx.filter((c) => per[c].n));
    const th = [...new Set(Array.from({ length: NYM }, (_, y) => y).filter((y) => tot.ymN[y] && y % 12 < M.bulan_maks).map(tahunDari))].sort();
    const agr = (c, t) => { let s = 0, n = 0, ts_ = 0; for (let y = 0; y < NYM; y++) if (tahunDari(y) === t && y % 12 < M.bulan_maks) { s += per[c].ymS[y]; n += per[c].ymN[y]; ts_ += per[c].ymTs[y]; } return { s, n, ts: ts_ }; };
    const perTh = th.map((t) => { let s = 0, n = 0; for (const c of idx) { const a = agr(c, t); s += a.s; n += a.n; } return n ? s / n : -1; });
    const thMax = th[perTh.indexOf(Math.max(...perTh))];
    const warnaTh = th.map((t, i) => (t === M.tahun_akhir ? "#D97706" : ["#3A506B", "#6B83A6", "#C9D2E0"][Math.max(0, 3 - (th.length - 1) + i)] || "#C9D2E0"));
    const rataM = S.metrikTahun === "rata";
    $("#bawah2").innerHTML = kepala(`Rata-rata ISPU ${per_} tertinggi pada <span data-label="Tahun tertinggi ${per_}" data-value="${thMax}">${thMax}</span>${thMax === M.tahun_akhir ? " " + status("Indikatif") : ""}`,
        `Perbandingan antartahun per kota · periode ${per_} setiap tahun${rataM ? "" : " · " + M.label_cams}`,
        pilih("metrik-th", [["rata", "Rata-rata ISPU"], ["ts", "Hari tidak sehat"]], S.metrikTahun, "Ukuran")
        + info(`Semua tahun dibandingkan pada bulan yang sama (${per_}) karena data ${M.tahun_akhir} hanya sampai ${NB[M.bulan_maks - 1]}. ${M.tahun_akhir} = Indikatif. Jumlah hari tidak sehat = ${M.label_cams}.`))
      + `<div class="grafik" id="g-tahun"></div>`;
    $("#metrik-th").addEventListener("change", (e) => { S.metrikTahun = e.target.value; render(false); });
    chart($("#g-tahun"), {
      grid: { left: 34, right: 8, top: 22, bottom: 40 },
      legend: { top: 0, right: 0, itemWidth: 8, itemHeight: 8, textStyle: { color: "#C9D2E0", fontSize: 10 }, icon: "roundRect" },
      tooltip: { ...TT, trigger: "axis", axisPointer: { type: "shadow" }, formatter: (a) => ttHtml(`${a[0].axisValue} · ${per_}`,
        a.map((s) => [String(s.seriesName), rataM ? fmt(s.value) + " ISPU" : fmt(s.value, 0) + " hari", warnaTh[s.seriesIndex]]), rataM ? `${M.tahun_akhir} = Indikatif` : M.label_cams) },
      xAxis: { type: "category", data: ky.map((c) => KOTA[c].kota), ...SUMBU, axisLabel: { ...SUMBU.axisLabel, rotate: 35, fontSize: 9, interval: 0 } },
      yAxis: { type: "value", ...SUMBU, splitNumber: 3 },
      series: th.map((t, i) => ({ name: String(t), type: "bar", barGap: "8%", barCategoryGap: "26%", itemStyle: { color: warnaTh[i], borderRadius: [3, 3, 0, 0] },
        data: ky.map((c) => { const a = agr(c, t); return { value: a.n ? (rataM ? a.s / a.n : a.ts) : null,
          itemStyle: { opacity: cocokFokus({ kota: KOTA[c].kota }) === false ? .25 : 1 } }; }) })),
    }).off("click").on("click", (a) => bukaPopup(KOTA[ky[a.dataIndex]].kota, true));
  }

  // ---- 3. Waktu Rawan ----
  function viewWaktu({ per, idx }) {
    const akhir = M.tahun_akhir, ikut = S.ikutAkhir, pakai = (y) => ikut || tahunDari(y) < akhir;
    const kb = (c) => { const s = new Float64Array(12), n = new Int32Array(12), ep = new Int32Array(12);
      for (let y = 0; y < NYM; y++) if (per[c].ymN[y] && pakai(y)) { const m = y % 12; s[m] += per[c].ymS[y]; n[m] += per[c].ymN[y]; ep[m] += per[c].ymEp[y]; }
      return { s, n, ep }; };
    const KB = Object.fromEntries(idx.map((c) => [c, kb(c)]));
    const jumlah = (cs) => { const s = new Float64Array(12), n = new Int32Array(12), ep = new Int32Array(12);
      for (const c of cs) for (let m = 0; m < 12; m++) { s[m] += KB[c].s[m]; n[m] += KB[c].n[m]; ep[m] += KB[c].ep[m]; } return { s, n, ep }; };
    const B = jumlah(idx), adaHeat = B.n.some((x) => x);
    let bp = -1; for (let m = 0; m < 12; m++) if (B.n[m] && (bp < 0 || B.s[m] / B.n[m] > B.s[bp] / B.n[bp])) bp = m;
    const mulai = tglISO(S.f.mulai), selesai = tglISO(S.f.selesai);
    const ep = D.episode.filter((e) => S.f.kota.has(e.kota) && e.selesai >= mulai && e.mulai <= selesai)
      .sort((a, b) => (a.mulai < b.mulai ? 1 : a.mulai > b.mulai ? -1 : b.puncak - a.puncak));
    const kem = ep.length ? 100 * ep.filter((e) => M.bulan_kemarau.includes(+e.mulai.slice(5, 7))).length / ep.length : null;
    const panjang = ep.slice().sort((a, b) => b.durasi - a.durasi || (a.mulai < b.mulai ? 1 : -1))[0];
    const kemarau = `${NB[M.bulan_kemarau[0] - 1]}–${NB[M.bulan_kemarau[M.bulan_kemarau.length - 1] - 1]}`;
    const ketPuncak = `Bulan puncak dihitung dari rata-rata ISPU per bulan kalender ${ikut ? `termasuk ${akhir} (Indikatif)` : `tanpa ${akhir} (Indikatif)`}.`;
    const epPerTahun = {}; ep.forEach((e) => { epPerTahun[e.mulai.slice(0, 4)] = (epPerTahun[e.mulai.slice(0, 4)] || 0) + 1; });

    $("#kanan").innerHTML = `${kepalaKanan("Waktu Rawan", "polutan", "Polutan Kritis")}
      <label class="saklar"><input type="checkbox" id="ikut-akhir"${ikut ? " checked" : ""}><span></span>Sertakan ${akhir} (Indikatif) pada heatmap & grafik bulanan</label>
      <div class="grid4">
        ${tile({ lbl: "Bulan puncak", ikon: "ti-calendar-event", val: bp < 0 ? "–" : NB[bp], chip: `<span class="status netral">${ikut ? "termasuk" : "tanpa"} ${akhir}</span>`,
                 spark: adaHeat ? spark(Array.from(B.s).map((s, m) => (B.n[m] ? s / B.n[m] : null))) : "", dl: "Bulan puncak", title: ketPuncak + " Garis = rata-rata Jan–Des." })}
        ${tile({ lbl: "Jumlah episode", ikon: "ti-flame", val: fmt(ep.length, 0), sat: "episode", chip: `<span class="status">ISPU > ${M.ambang_ep}</span>`,
                 spark: spark(Object.keys(epPerTahun).sort().map((k) => epPerTahun[k])), dl: "Jumlah episode",
                 title: `Episode ISPU > ${M.ambang_ep} di kota & rentang tanggal terpilih (${M.label_cams}). Garis = episode per tahun.` })}
        ${tile({ lbl: "% episode di musim kemarau", ikon: "ti-sun", val: kem == null ? "–" : persen(kem), sub: `episode yang mulai ${kemarau}`, chip: `<span class="status netral">${kemarau}</span>`,
                 dl: "% episode di musim kemarau", title: `Porsi episode ekstrem yang dimulai pada musim kemarau (${kemarau}).` })}
        ${tile({ lbl: "Kota episode terpanjang", ikon: "ti-hourglass", val: panjang ? panjang.kota : "–", sub: panjang ? `${panjang.durasi} hari · ${tglId(panjang.mulai)}` : "",
                 chip: panjang && +panjang.mulai.slice(0, 4) === akhir ? status("Indikatif") : `<span class="status netral">episode</span>`, dl: "Kota episode terpanjang",
                 attr: panjang ? ` data-kota="${esc(panjang.kota)}"` : "", title: "Episode dengan durasi terpanjang (hari berurutan ISPU > " + M.ambang_ep + ") pada filter ini." })}
      </div>
      <div class="kartu gauge-kartu"><div class="gauge" id="g-gauge"></div>
        <div class="gauge-teks"><div class="lbl">Bulan puncak</div><div class="val">${bp < 0 ? "–" : NB[bp]}<small>${bp < 0 ? "" : "rata-rata " + fmt(B.s[bp] / B.n[bp])}</small></div><p>${esc(ketPuncak)}</p></div></div>
      <div class="kartu daftar-kartu">
        <div class="daftar-kepala"><h3>Episode ekstrem terbaru</h3><button class="link" data-semua>Lihat semua (${ep.length})</button></div>
        <div class="daftar-sub" title="Dari data/processed/episode_ekstrem.csv; ${esc(M.label_cams)}. Episode ${akhir} berstatus Indikatif.">Episode = ISPU > ${M.ambang_ep} pada hari berurutan di satu kota · ${esc(M.label_cams)}</div>
        ${ep.length ? ep.slice(0, 4).map(itemEpisode).join("") : `<div class="kosong">Tidak ada episode pada filter ini</div>`}</div>`;
    pasangKe(); pasangKota($("#kanan"));
    $("#ikut-akhir").addEventListener("change", (e) => { S.ikutAkhir = e.target.checked; render(false); });
    $("#kanan").querySelector("[data-semua]").addEventListener("click", () => modalEpisode(ep));
    chart($("#g-gauge"), { series: [{ type: "gauge", startAngle: 215, endAngle: -35, min: 1, max: 12, radius: "96%", center: ["50%", "58%"],
      axisLine: { lineStyle: { width: 7, color: [[1, "rgba(255,255,255,.14)"]] } }, progress: { show: true, width: 7, itemStyle: { color: "#F4D6B0" } },
      pointer: { show: false }, anchor: { show: false }, axisTick: { show: false }, splitLine: { show: false }, axisLabel: { show: false }, title: { show: false },
      detail: { offsetCenter: [0, "2%"], fontSize: 20, fontWeight: 800, fontFamily: FJ, color: "#fff", formatter: () => (bp < 0 ? "–" : NB[bp]) },
      data: [{ value: bp < 0 ? 1 : bp + 1 }] }] });

    // panel bawah 1: heatmap kota × bulan (rata-rata ISPU) | kalender risiko
    const ky = urutKota(idx);
    const heat = S.modeHeat === "rata";
    let judul, sub, data = [];
    if (heat) {
      let pk = null;
      ky.forEach((c, r) => { for (let m = 0; m < 12; m++) if (KB[c].n[m]) { const v = KB[c].s[m] / KB[c].n[m]; data.push([m, ky.length - 1 - r, v]); } });
      // puncak: urutan pivot_table (kota alfabet, lalu bulan), nilai maksimum pertama
      idx.slice().sort((a, b) => banding(KOTA[a].kota, KOTA[b].kota)).forEach((c) => { for (let m = 0; m < 12; m++) if (KB[c].n[m]) { const v = KB[c].s[m] / KB[c].n[m]; if (!pk || v > pk.v) pk = { c, m, v }; } });
      judul = pk ? `Puncak ISPU: ${esc(KOTA[pk.c].kota)} pada bulan ${NB[pk.m]} (rata-rata <span data-label="Puncak heatmap" data-value="${fmt(pk.v, 0)}">${fmt(pk.v, 0)}</span>)` : "Rata-rata ISPU per kota per bulan kalender";
      sub = `Rata-rata ISPU per kota per bulan kalender${ikut ? "" : ` (tanpa ${akhir})`} · skala warna dibatasi 150 · klik sel untuk detail kota`;
    } else {
      const kal = D.kalender.filter((x) => S.f.kota.has(x.kota)), info_ = D.kalender_info;
      const nKronis = ky.filter((c) => kal.filter((x) => x.kota === KOTA[c].kota && x.risiko).length === 12).length;
      ky.forEach((c, r) => kal.filter((x) => x.kota === KOTA[c].kota).forEach((x) => data.push({ value: [x.bulan - 1, ky.length - 1 - r, x.risiko ? 1 : 0],
        itemStyle: { color: x.risiko ? "#2F6FD0" : "rgba(255,255,255,.06)", borderColor: x.puncak ? "#F47230" : "transparent", borderWidth: x.puncak ? 2 : 0 } })));
      judul = `<span data-label="Kota kronis 12 bulan" data-value="${nKronis}">${nKronis}</span> kota di atas kuartil atas nasional pada 12 dari 12 bulan`;
      sub = `Kalender risiko kota × bulan · periode stabil ${info_.periode}; biru = di atas kuartil atas nasional (${fmt(info_.ambang_kuartil_atas_nasional)}), bingkai oranye = 3 bulan puncak kota`;
    }
    $("#bawah1").innerHTML = kepala(judul, sub, pilih("mode-heat", [["rata", "Rata-rata ISPU"], ["kalender", "Kalender risiko"]], S.modeHeat, "Tampilan heatmap"))
      + `<div class="grafik" id="g-heat"></div>`;
    $("#mode-heat").addEventListener("change", (e) => { S.modeHeat = e.target.value; render(false); });
    chart($("#g-heat"), {
      grid: { left: 82, right: heat ? 44 : 8, top: 16, bottom: 4 },
      tooltip: { ...TT, formatter: (a) => { const c = ky[ky.length - 1 - a.value[1]], m = a.value[0];
        return heat ? ttHtml(`${KOTA[c].kota} · ${NB[m]}`, [["Rata-rata ISPU", fmt(a.value[2]), M.warna[kategori(a.value[2])]], ["Kategori", kategori(a.value[2])]], `${M.label_cams} · klik untuk detail`)
          : ttHtml(`${KOTA[c].kota} · ${NB[m]}`, [["Di atas kuartil atas nasional", a.value[2] ? "ya" : "tidak", a.value[2] ? "#2F6FD0" : "#8FA0BA"],
              ["3 bulan puncak kota", D.kalender.find((x) => x.kota === KOTA[c].kota && x.bulan === m + 1)?.puncak ? "ya" : "tidak", "#F47230"]], `periode stabil ${D.kalender_info.periode}`); } },
      xAxis: { type: "category", data: NB, position: "top", ...SUMBU, axisLine: { show: false }, axisLabel: { ...SUMBU.axisLabel, fontSize: 8.5, interval: 0 } },
      yAxis: { type: "category", data: ky.map((c) => KOTA[c].kota).reverse(), ...SUMBU, axisLine: { show: false }, axisLabel: { ...SUMBU.axisLabel, fontSize: 8.5, color: "#C9D2E0", interval: 0 } },
      visualMap: heat ? { min: 0, max: 150, calculable: false, orient: "vertical", right: 0, top: 18, itemWidth: 8, itemHeight: 90, textStyle: { color: "#8FA0BA", fontSize: 9 },
                          inRange: { color: ["#16233F", "#1F4E79", "#3B82F6", "#7FC4EA", "#F4D6B0", "#D97706"] }, formatter: (v) => fmt(v, 0) } : undefined,
      series: [{ type: "heatmap", data, itemStyle: { borderColor: "rgba(11,19,43,.8)", borderWidth: 1, borderRadius: 3 }, emphasis: { itemStyle: { borderColor: "#fff", borderWidth: 1.5 } } }],
    }).off("click").on("click", (a) => { const k = KOTA[ky[ky.length - 1 - a.value[1]]].kota; aturFokus({ kota: k }); bukaPopup(k, true); });

    // panel bawah 2: rata-rata ISPU per bulan kalender (musim kemarau disorot), kota fokus bila ada
    const kotaSel = S.fokus?.kota && idx.includes(IDX[S.fokus.kota]) ? IDX[S.fokus.kota] : null;
    const Bm = kotaSel != null ? jumlah([kotaSel]) : B;
    let kS = 0, kN = 0, hS = 0, hN = 0;
    for (let m = 0; m < 12; m++) { if (M.bulan_kemarau.includes(m + 1)) { kS += Bm.s[m]; kN += Bm.n[m]; } else { hS += Bm.s[m]; hN += Bm.n[m]; } }
    const rasio = kN && hN ? (kS / kN) / (hS / hN) : null;
    const lokasi = kotaSel != null ? KOTA[kotaSel].kota : (idx.length === 1 ? KOTA[idx[0]].kota : "lokasi terpilih");
    $("#bawah2").innerHTML = kepala(`Musim kemarau (${kemarau}) rata-rata <span data-label="Rasio kemarau hujan" data-value="${fmt(rasio, 2)}">${fmt(rasio, 2)}</span>× musim hujan di ${esc(lokasi)}`,
        `Rata-rata ISPU per bulan · oranye = musim kemarau · ⚠ n = hari ISPU > ${M.ambang_ep} · ${M.label_cams}`,
        info(`Rata-rata ispu_max per bulan kalender${ikut ? "" : ` tanpa ${akhir}`}. Musim kemarau didefinisikan ${kemarau} untuk semua pulau. Klik sel heatmap untuk melihat satu kota.`))
      + `<div class="grafik" id="g-musim"></div>`;
    chart($("#g-musim"), {
      grid: { left: 30, right: 8, top: 18, bottom: 20 },
      tooltip: { ...TT, trigger: "axis", axisPointer: { type: "none" }, formatter: (a) => { const m = a[0].dataIndex;
        return ttHtml(`${NB[m]} · musim ${M.bulan_kemarau.includes(m + 1) ? "kemarau" : "hujan"}`, [["Rata-rata ISPU", fmt(a[0].value), M.bulan_kemarau.includes(m + 1) ? "#D97706" : "#8FA0BA"],
          [`Hari ISPU > ${M.ambang_ep}`, fmt(Bm.ep[m], 0) + " hari"]], M.label_cams); } },
      xAxis: { type: "category", data: NB, ...SUMBU, axisLabel: { ...SUMBU.axisLabel, interval: 0 } },
      yAxis: { type: "value", ...SUMBU, splitNumber: 3 },
      series: [{ type: "bar", barWidth: "52%", data: NB.map((_, m) => ({ value: Bm.n[m] ? Bm.s[m] / Bm.n[m] : null,
          itemStyle: { color: M.bulan_kemarau.includes(m + 1) ? "#D97706" : "rgba(255,255,255,.26)", borderRadius: [6, 6, 6, 6] },
          label: { show: Bm.ep[m] > 0, position: "top", formatter: `⚠ ${Bm.ep[m]}`, color: "#F4D6B0", fontSize: 9 } })) }],
    });
  }
  // ---- 4. Polutan Kritis ----
  const NAMA_P = M.sub;   // PM10, PM2.5, SO2, CO, O3, NO2 (urutan kolom korelasi & radar)
  // Spearman = Pearson atas peringkat (rata-rata untuk nilai seri), seperti pandas .corr(method="spearman")
  function peringkat(a) {
    const n = a.length, o = Array.from({ length: n }, (_, i) => i).sort((x, y) => a[x] - a[y]), r = new Float64Array(n);
    for (let i = 0; i < n;) { let j = i; while (j + 1 < n && a[o[j + 1]] === a[o[i]]) j++; const rr = (i + j) / 2 + 1; for (let k = i; k <= j; k++) r[o[k]] = rr; i = j + 1; }
    return r;
  }
  function spearman(kolom) {
    const R = kolom.map(peringkat), n = R[0].length;
    const mu = R.map((r) => r.reduce((s, v) => s + v, 0) / n);
    return R.map((a, i) => R.map((b, j) => {
      let sab = 0, saa = 0, sbb = 0;
      for (let k = 0; k < n; k++) { const x = a[k] - mu[i], y = b[k] - mu[j]; sab += x * y; saa += x * x; sbb += y * y; }
      return saa && sbb ? sab / Math.sqrt(saa * sbb) : NaN;
    }));
  }
  const baris = (c) => { const h = H[c], k = [[], [], [], [], [], []]; for (let i = S.f.mulai; i <= S.f.selesai; i++) if (S.f.kat[h.kat[i]]) for (let j = 0; j < 6; j++) k[j].push(h.kon[j][i]); return k; };
  function korelasi(idx) {   // {mat, sub} atau {alasan}
    const MIN = M.min_hari_korelasi;
    if (!S.korKota) {
      const cukup = idx.filter((c) => hitung()[c].n >= MIN);
      if (!cukup.length) return { alasan: `Tidak ada kota dengan minimal ${MIN} hari data.` };
      const mats = cukup.map((c) => spearman(baris(c)));
      const mat = NAMA_P.map((_, i) => NAMA_P.map((_, j) => median(mats.map((m) => m[i][j]).filter((v) => !isNaN(v))) ?? NaN));
      return { mat, sub: `Median korelasi di dalam ${cukup.length} kota terpilih` };
    }
    const c = IDX[S.korKota], n = hitung()[c].n;
    if (n < MIN) return { alasan: `${S.korKota} hanya memiliki ${n} hari; dibutuhkan minimal ${MIN} hari.` };
    return { mat: spearman(baris(c)), sub: `Di dalam kota ${S.korKota} (${fmt(n, 0)} hari)` };
  }
  function radarNilai(el, nilai, acuan, nama) {
    const pct = M.sub.map((_, j) => Math.min(100, 100 * nilai[j] / acuan[j]));
    chart(el, { tooltip: { ...TT, formatter: () => ttHtml(nama, M.sub.map((s, j) => [s, `${fmt(pct[j], 0)}% · ${fmt(nilai[j])}`, "#D97706"]), "rata-rata sub-indeks · % dari kota terburuk") },
      radar: { radius: "60%", center: ["50%", "51%"], indicator: M.sub.map((s) => ({ name: s, max: 100 })), splitNumber: 4,
               axisName: { color: "#C9D2E0", fontSize: 10 }, splitLine: { lineStyle: { color: "rgba(255,255,255,.12)" } }, splitArea: { show: false },
               axisLine: { lineStyle: { color: "rgba(255,255,255,.12)" } } },
      series: [{ type: "radar", data: [{ value: pct, name: nama }], symbolSize: 5, lineStyle: { color: "#D97706", width: 2 },
                 itemStyle: { color: "#D97706" }, areaStyle: { color: "rgba(217,119,6,.22)" } }] });
    return pct;
  }
  function viewPolutan({ per, idx, tot }) {
    const ts = S.hanyaTs, kunci = ts ? "parTs" : "par";
    const jml = (cs) => cs.reduce((a, c) => a.map((v, j) => v + per[c][kunci][j]), [0, 0, 0, 0, 0, 0]);
    const parD = jml(idx), nD = parD.reduce((s, v) => s + v, 0);
    const pct = parD.map((v) => (nD ? 100 * v / nD : 0));
    const utama = nD ? modus(parD) : -1;
    const kedua = nD && parD.filter((v) => v > 0).length > 1 ? modus(parD.map((v, j) => (j === utama ? -1 : v))) : -1;
    const iPM = M.polutan.indexOf("PM2.5");
    const kor = korelasi(idx);
    let rentang = null, kuat = null;
    if (kor.mat) {
      const seg = []; for (let i = 0; i < 6; i++) for (let j = i + 1; j < 6; j++) if (!isNaN(kor.mat[i][j])) seg.push([kor.mat[i][j], i, j]);
      if (seg.length) { rentang = [Math.min(...seg.map((s) => s[0])), Math.max(...seg.map((s) => s[0]))]; kuat = seg.reduce((b, s) => (s[0] > b[0] ? s : b)); }
    }
    // radar: rata-rata sub-indeks lokasi terpilih ÷ rata-rata kota tertinggi (semua kota, periode & kategori sama)
    const nilai = M.sub.map((_, j) => idx.reduce((s, c) => s + per[c].sub[j], 0) / tot.n);
    const acuan = M.sub.map((_, j) => Math.max(...per.filter((p) => p.n).map((p) => p.sub[j] / p.n)));
    const pctR = M.sub.map((_, j) => 100 * nilai[j] / acuan[j]);
    const menonjol = M.sub[pctR.indexOf(Math.max(...pctR))];
    const lokasi = idx.length === 1 ? KOTA[idx[0]].kota : `${idx.length} kota terpilih`;
    const ketKomp = `% hari ketika polutan itu memiliki sub-indeks ISPU tertinggi (${ts ? "hanya hari tidak sehat" : "semua hari"}). Estimasi CAMS.`;
    const share = (j) => { if (ts || j < 0) return null; const s = []; for (let y = 0; y < NYM; y++) if (tot.ymN[y]) s.push(100 * tot.ymPar[j][y] / tot.ymN[y]); return s; };
    // daftar: pulau, lalu kota (polutan dominan & kedua)
    const urutPar = (a) => a.map((v, j) => [v, j]).filter((x) => x[0] > 0).sort((x, y) => y[0] - x[0] || x[1] - y[1]);
    const items = [];
    M.pulau.forEach((p) => {
      const cs = idx.filter((c) => KOTA[c].pulau === p), a = jml(cs), n = a.reduce((s, v) => s + v, 0);
      if (!n) return;
      const u = urutPar(a);
      items.push(`<div class="item${kelasFokus({ pulau: p })}" data-pulau-fokus="${esc(p)}"><span class="av"><i class="ti ti-map-2"></i></span>
        <span class="isi"><b>${esc(p)}</b><span>${u[1] ? `kedua: ${M.polutan[u[1][1]]} (${persen(100 * u[1][0] / n)}) · ` : ""}${fmt(n, 0)} kota-hari</span></span>
        <span class="nilai"><b>${M.polutan[u[0][1]]}</b><span>${persen(100 * u[0][0] / n)} hari</span></span></div>`);
    });
    idx.map((c) => { const a = per[c][kunci], n = a.reduce((s, v) => s + v, 0); return { c, a, n, u: urutPar(a) }; }).filter((x) => x.n)
      .sort((x, y) => y.u[0][0] / y.n - x.u[0][0] / x.n).forEach(({ c, n, u }) => items.push(`<div class="item${kelasFokus({ kota: KOTA[c].kota })}" data-kota="${esc(KOTA[c].kota)}">
        <span class="av">${esc(inisial(KOTA[c].kota))}</span><span class="isi"><b>${esc(KOTA[c].kota)}</b><span>${esc(KOTA[c].pulau)}${u[1] ? ` · kedua: ${M.polutan[u[1][1]]} (${persen(100 * u[1][0] / n)})` : ""}</span></span>
        <span class="nilai"><b>${M.polutan[u[0][1]]}</b><span>${persen(100 * u[0][0] / n)} hari</span></span></div>`));

    $("#kanan").innerHTML = `${kepalaKanan("Polutan Kritis", "validasi", "Validasi Data")}
      <label class="saklar"><input type="checkbox" id="hanya-ts"${ts ? " checked" : ""}><span></span>Hanya hari tidak sehat (ISPU > ${M.batas_ts})</label>
      <div class="grid4">
        ${tile({ lbl: "Polutan kritis dominan", ikon: "ti-flask", val: utama < 0 ? "–" : M.polutan[utama], sub: utama < 0 ? "" : `${persen(pct[utama])} hari`,
                 chip: `<span class="status">estimasi CAMS</span>`, spark: utama < 0 ? "" : spark(share(utama) || []), dl: "Polutan kritis dominan", title: ketKomp })}
        ${tile({ lbl: "% hari PM2.5 kritis", ikon: "ti-droplet", val: nD ? persen(pct[iPM]) : "–", chip: `<span class="status">estimasi CAMS</span>`,
                 spark: spark(share(iPM) || []), dl: "% hari PM2.5 kritis", title: ketKomp })}
        ${tile({ lbl: "Polutan kedua", ikon: "ti-flask-2", val: kedua < 0 ? "–" : M.polutan[kedua], sub: kedua < 0 ? "" : `${persen(pct[kedua])} hari`,
                 chip: `<span class="status">estimasi CAMS</span>`, spark: kedua < 0 ? "" : spark(share(kedua) || []), dl: "Polutan kedua", title: ketKomp })}
        ${tile({ lbl: "Rentang korelasi antarpolutan", ikon: "ti-arrows-diff", val: rentang ? `${fmt(rentang[0], 2)} – ${fmt(rentang[1], 2)}` : "–",
                 sub: kor.sub || "", chip: `<span class="status netral">Spearman ρ</span>`, dl: "Rentang korelasi",
                 title: "Korelasi terlemah dan terkuat antarpasangan polutan pada panel korelasi (pilihan kota yang sama)." })}
      </div>
      <div class="kartu">
        <div class="daftar-kepala"><h3>${esc(menonjol)} paling menonjol di lokasi terpilih</h3>${info("Rata-rata sub-indeks ISPU tiap polutan pada lokasi terpilih dibagi rata-rata kota tertinggi untuk polutan itu (semua kota, periode & kategori yang sama).")}</div>
        <div class="daftar-sub">Semakin mendekati tepi, semakin mendekati kota terburuk (tepi = 100%).</div>
        <div id="g-radar" style="height:${innerHeight < 740 ? 112 : innerHeight < 830 ? 120 : 138}px"></div></div>
      <div class="kartu daftar-kartu">
        <div class="daftar-kepala"><h3>Polutan dominan per pulau & kota</h3>${info("Parameter kritis yang paling sering per pulau, lalu per kota (% hari) pada data terfilter. " + M.label_cams + ".")}</div>
        ${items.length ? items.slice(0, innerHeight < 830 ? 2 : 3).join("") : `<div class="kosong">Tidak ada hari tidak sehat.</div>`}
        ${items.length > 2 ? `<button class="link lihat" data-semua>Lihat semua (${items.length})</button>` : ""}</div>`;
    pasangKe(); pasangKota($("#kanan"));
    $("#hanya-ts").addEventListener("change", (e) => { S.hanyaTs = e.target.checked; render(false); });
    $("#kanan").querySelectorAll("[data-pulau-fokus]").forEach((b) => b.addEventListener("click", () => aturFokus(S.fokus?.pulau === b.dataset.pulauFokus ? null : { pulau: b.dataset.pulauFokus })));
    $("#kanan").querySelector("[data-semua]")?.addEventListener("click", () => modalDaftar("Polutan dominan per pulau & kota", ketKomp, items));
    radarNilai($("#g-radar"), nilai, acuan, lokasi);

    // panel bawah 1: ring komposisi parameter kritis
    const warnaP = M.polutan.map((p) => M.warna_polutan[p] || "#9AA8BF");
    $("#bawah1").innerHTML = nD ? kepala(`${M.polutan[utama]} menjadi parameter kritis pada <span data-label="Komposisi utama" data-value="${persen(pct[utama])}">${persen(pct[utama])}</span> hari`,
        `Komposisi parameter kritis, semua kota terpilih (% hari) · estimasi CAMS`,
        info((kedua >= 0 ? `Urutan kedua: ${M.polutan[kedua]} (${persen(pct[kedua])}). ` : "") + "Porsi O3 menurut CAMS belum terkonfirmasi stasiun (lihat Validasi Data). Parameter kritis = polutan dengan sub-indeks ISPU tertinggi pada hari itu."))
      + `<div class="ring-isi"><div class="grafik" id="g-ring"></div><div class="legenda-besar">${M.polutan.map((p, j) =>
        `<div data-k="${j}"><i style="background:${warnaP[j]}"></i><span>${esc(p)}</span><b data-label="Komposisi ${esc(p)}" data-value="${persen(pct[j])}">${persen(pct[j])}</b></div>`).join("")}</div></div>`
      : kepala("Komposisi parameter kritis", "Komposisi parameter kritis (% hari)") + `<div class="kosong" style="margin:auto">Tidak ada hari tidak sehat.</div>`;
    if (nD) {
      const ring = chart($("#g-ring"), {
        tooltip: { ...TT, formatter: (a) => ttHtml(a.name, [["% hari", persen(a.value), warnaP[a.dataIndex]], ["Jumlah", fmt(parD[a.dataIndex], 0) + " kota-hari"]], "estimasi CAMS") },
        title: { text: M.polutan[utama], subtext: $("#g-ring").clientWidth < 110 ? "" : persen(pct[utama]) + " hari", left: "center", top: "38%",
                 textStyle: { color: "#fff", fontSize: 17, fontWeight: 800, fontFamily: FJ }, subtextStyle: { color: "#8FA0BA", fontSize: 10 }, itemGap: 2 },
        series: [{ type: "pie", radius: ["72%", "84%"], padAngle: 2, itemStyle: { borderRadius: 4 }, label: { show: false }, emphasis: { scale: true, scaleSize: 4 },
                   data: M.polutan.map((p, j) => ({ name: p, value: pct[j], itemStyle: { color: warnaP[j] } })) }] });
      $("#bawah1").querySelectorAll(".legenda-besar div").forEach((d) => {
        d.addEventListener("mouseenter", () => ring.dispatchAction({ type: "highlight", dataIndex: +d.dataset.k }));
        d.addEventListener("mouseleave", () => ring.dispatchAction({ type: "downplay", dataIndex: +d.dataset.k }));
      });
    }

    // panel bawah 2: korelasi antarpolutan di dalam kota (pilih kota)
    const opsi = [["", "Median di dalam kota"], ...urutKota(idx).map((c) => [KOTA[c].kota, KOTA[c].kota])];
    if (S.korKota && !idx.includes(IDX[S.korKota])) S.korKota = "";
    $("#bawah2").innerHTML = (kor.mat && kuat
      ? kepala(`Korelasi terkuat: ${NAMA_P[kuat[1]]}–${NAMA_P[kuat[2]]} (ρ = <span data-label="Korelasi terkuat" data-value="${fmt(kuat[0], 2)}">${fmt(kuat[0], 2)}</span>)`, kor.sub,
               pilih("kor-kota", opsi, S.korKota, "Kota") + info("Korelasi Spearman antar konsentrasi polutan harian, dihitung di dalam satu kota supaya perbedaan antarkota tidak mendongkrak angkanya. " + (D.keterbatasan.find((k) => k.kode === "C")?.teks || "") + " Pantau dan kendalikan setiap polutan secara terpisah."))
      : kepala("Korelasi antarpolutan di dalam kota", kor.alasan || "", pilih("kor-kota", opsi, S.korKota, "Kota")))
      + (kor.mat ? `<div class="grafik" id="g-kor"></div>` : `<div class="kosong" style="margin:auto">${esc(kor.alasan)}</div>`);
    $("#kor-kota").addEventListener("change", (e) => { S.korKota = e.target.value; render(false); });
    if (kor.mat) {
      const data = []; kor.mat.forEach((r, i) => r.forEach((v, j) => data.push([j, 5 - i, isNaN(v) ? null : v])));
      chart($("#g-kor"), {
        grid: { left: 46, right: 54, top: 18, bottom: 4 },
        tooltip: { ...TT, formatter: (a) => ttHtml(`${NAMA_P[5 - a.value[1]]} – ${NAMA_P[a.value[0]]}`, [["Korelasi Spearman (ρ)", a.value[2] == null ? "–" : fmt(a.value[2], 2), "#D97706"]],
                   S.korKota ? `di dalam ${S.korKota}` : "median di dalam kota") },
        xAxis: { type: "category", data: NAMA_P, position: "top", ...SUMBU, axisLine: { show: false }, axisLabel: { ...SUMBU.axisLabel, interval: 0, color: "#C9D2E0" } },
        yAxis: { type: "category", data: NAMA_P.slice().reverse(), ...SUMBU, axisLine: { show: false }, axisLabel: { ...SUMBU.axisLabel, interval: 0, color: "#C9D2E0" } },
        visualMap: { min: -1, max: 1, orient: "vertical", right: 0, top: 16, itemWidth: 8, itemHeight: 80, calculable: false, textStyle: { color: "#8FA0BA", fontSize: 9 },
                     inRange: { color: ["#B45309", "#F4D6B0", "#16233F", "#7FC4EA", "#2A9BC4"] }, formatter: (v) => fmt(v, 1) },
        series: [{ type: "heatmap", data, label: { show: true, fontSize: 9.5, color: "#fff", formatter: (a) => (a.value[2] == null ? "–" : fmt(a.value[2], 2)) },
                   itemStyle: { borderColor: "rgba(11,19,43,.8)", borderWidth: 2, borderRadius: 4 } }],
      });
    }
  }
  function modalDaftar(judul, sub, items) {
    const m = $("#modal");
    m.innerHTML = `<div class="pk-kepala"><div class="judul"><h2>${esc(judul)}</h2><p>${esc(sub)}</p></div>
      <button class="bulat" data-tutup aria-label="Tutup"><i class="ti ti-x"></i></button></div><div style="margin-top:8px">${items.join("")}</div>`;
    m.hidden = false;
    m.querySelector("[data-tutup]").addEventListener("click", () => { m.hidden = true; });
    m.querySelectorAll("[data-kota]").forEach((b) => b.addEventListener("click", () => { m.hidden = true; bukaPopup(b.dataset.kota, true); }));
  }

  // ---- 5. Validasi Data (CAMS vs stasiun DLH Jakarta; tidak mengikuti filter) ----
  function viewValidasi() {
    const v = D.validasi, I7 = D.insight.find((i) => i.id === "I7"), R4 = D.rekomendasi.find((r) => r.id === "R4");
    const vh = D.validasi_harian;
    const bln = {}; vh.tanggal.forEach((t, i) => { const k = t.slice(0, 7); (bln[k] = bln[k] || { c: 0, d: 0, n: 0 }); bln[k].c += vh.cams[i]; bln[k].d += vh.dlh[i]; bln[k].n++; });
    // sumbu bulanan lengkap (bulan tanpa data stasiun = celah)
    const k0 = vh.tanggal[0].slice(0, 7), k1 = vh.tanggal[vh.tanggal.length - 1].slice(0, 7), sb = [];
    for (let y = +k0.slice(0, 4), m = +k0.slice(5); `${y}-${String(m).padStart(2, "0")}` <= k1; m === 12 ? (y++, m = 1) : m++) sb.push(`${y}-${String(m).padStart(2, "0")}`);
    const lbl = (k) => `${NB[+k.slice(5) - 1]} ${k.slice(2, 4)}`;
    const faktor = fmt(v.faktor_khusus_jakarta, 2);
    const kartuTs = `<span data-label="Hari tidak sehat menurut CAMS" data-value="${fmt(v.hari_tidak_sehat_cams, 0)}">${fmt(v.hari_tidak_sehat_cams, 0)}</span><small>vs</small> <span data-label="Hari tidak sehat menurut stasiun" data-value="${fmt(v.hari_tidak_sehat_dlh, 0)}">${fmt(v.hari_tidak_sehat_dlh, 0)}</span>`;
    const tileHtml = (o) => tile({ ...o, val: "" }).replace('<div class="tile-val"></div>', `<div class="tile-val">${o.valHtml}</div>`).replace(`<div class="tile-sub" title="${esc(o.sub)}">${esc(o.sub)}</div>`, `<div class="tile-sub">${o.subHtml}</div>`);
    $("#kanan").innerHTML = `${kepalaKanan("Validasi Data", "tentang", "Tentang & Insight")}
      <div class="grid4">
        ${tileHtml({ lbl: "Korelasi bulanan (r)", ikon: "ti-chart-line", valHtml: `<span data-label="Korelasi bulanan (r)" data-value="${fmt(v.r_pearson_bulanan, 2)}">${fmt(v.r_pearson_bulanan, 2)}</span>`,
                     sub: "x", subHtml: `harian r = <span data-label="Korelasi harian (r)" data-value="${fmt(v.r_pearson_harian, 2)}">${fmt(v.r_pearson_harian, 2)}</span> · ρ ${fmt(v.rho_spearman_harian, 2)}`,
                     chip: status(I7?.status_keyakinan || ""), title: `Pearson, ${v.jumlah_bulan} bulan. Mengukur kecocokan POLA. Harian: Pearson; Spearman ρ = ${fmt(v.rho_spearman_harian, 2)}.` })}
        ${tileHtml({ lbl: "Bias rata-rata CAMS", ikon: "ti-arrow-big-up-lines", valHtml: `<span data-label="Bias rata-rata CAMS" data-value="${persen(v.bias_pct, 1, true)}">${persen(v.bias_pct, 1, true)}</span>`,
                     sub: "x", subHtml: `kategori sama <span data-label="Kategori ISPU sama" data-value="${persen(v.pct_kategori_sama)}">${persen(v.pct_kategori_sama)}</span>`,
                     chip: `<span class="status netral">vs DLH Jakarta</span>`, title: `Rata-rata CAMS ${fmt(v.rata2_cams)} vs stasiun ${fmt(v.rata2_dlh)}; MAE ${fmt(v.mae)} poin ISPU. CAMS lebih tinggi dari stasiun pada ${persen(v.pct_hari_cams_lebih_tinggi)} hari.` })}
        ${tileHtml({ lbl: "Hari tidak sehat CAMS vs stasiun", ikon: "ti-alert-triangle", valHtml: kartuTs, sub: "x",
                     subHtml: `ditandai keduanya <span data-label="Ditandai keduanya" data-value="${fmt(v.hari_tidak_sehat_keduanya, 0)}">${fmt(v.hari_tidak_sehat_keduanya, 0)}</span> hari`,
                     chip: `<span class="status">estimasi CAMS</span>`, title: `CAMS: ${M.label_cams}. Stasiun: rata-rata SPKU DLH > 100. CAMS jarang melewatkan hari buruk, tetapi sering memberi alarm berlebih.` })}
        ${tileHtml({ lbl: `Sensitivitas: CAMS × ${faktor}`, ikon: "ti-adjustments", valHtml: `<span data-label="% hari tidak sehat — CAMS × ${faktor}" data-value="${persen(v.pct_hari_tidak_sehat_cams_diskalakan_jakarta)}">${persen(v.pct_hari_tidak_sehat_cams_diskalakan_jakarta)}</span>`,
                     sub: "x", subHtml: `asli <span data-label="% hari tidak sehat — CAMS asli" data-value="${persen(v.pct_hari_tidak_sehat_cams_jakarta)}">${persen(v.pct_hari_tidak_sehat_cams_jakarta)}</span> · stasiun <span data-label="% hari tidak sehat — stasiun DLH" data-value="${persen(v.pct_hari_tidak_sehat_dlh_jakarta)}">${persen(v.pct_hari_tidak_sehat_dlh_jakarta)}</span>`,
                     chip: `<span class="status netral">khusus Jakarta</span>`, title: `% hari tidak sehat Jakarta bila CAMS dikali faktor ${faktor} (rasio rata-rata stasiun ÷ CAMS). Faktor ini TIDAK diterapkan ke kota lain karena bias CAMS di kota lain tidak diketahui.` })}
      </div>
      <div class="kartu gauge-kartu"><div class="gauge" id="g-gauge"></div>
        <div class="gauge-teks"><div class="lbl">Korelasi bulanan CAMS vs stasiun</div><div class="val">${fmt(v.r_pearson_bulanan, 2)}<small>${esc(I7?.judul || "")}</small></div>
        <p>Polanya cocok, tetapi angkanya lebih tinggi rata-rata ${persen(v.bias_pct, 1, true)} → dashboard menonjolkan perbandingan relatif (peringkat, rasio, pola musiman).</p></div></div>
      <div class="kartu daftar-kartu">
        <div class="daftar-kepala"><h3>${D.keterbatasan.length} keterbatasan data</h3><button class="link" data-semua>Lihat semua</button></div>
        ${D.keterbatasan.map((k) => `<div class="item" data-ket="${esc(k.kode)}" title="${esc(k.teks)}"><span class="av">${esc(k.kode)}</span>
          <span class="isi"><b>${esc(k.judul)}</b><span>Dampak: ${esc(k.dampak)}</span></span></div>`).slice(0, innerHeight < 830 ? 3 : innerHeight < 900 ? 4 : 6).join("")}</div>`;
    pasangKe();
    const modalKet = (fokus) => {
      const m = $("#modal");
      m.innerHTML = `<div class="pk-kepala"><div class="judul"><h2>Keterbatasan data</h2><p>Dari insights.json (notebooks/05_insights.ipynb).</p></div>
        <button class="bulat" data-tutup aria-label="Tutup"><i class="ti ti-x"></i></button></div>
        ${D.keterbatasan.map((k) => `<div class="kartu ket${k.kode === fokus ? " menyala" : ""}" style="margin-top:8px"><b>${esc(k.kode)}. ${esc(k.judul)}</b><p>${esc(k.teks)}</p><p class="dampak">Dampak: ${esc(k.dampak)}.</p></div>`).join("")}`;
      m.hidden = false;
      m.querySelector("[data-tutup]").addEventListener("click", () => { m.hidden = true; });
      m.querySelector(".menyala")?.scrollIntoView({ block: "center" });
    };
    $("#kanan").querySelector("[data-semua]").addEventListener("click", () => modalKet(null));
    $("#kanan").querySelectorAll("[data-ket]").forEach((b) => b.addEventListener("click", () => modalKet(b.dataset.ket)));
    chart($("#g-gauge"), { series: [{ type: "gauge", startAngle: 215, endAngle: -35, min: 0, max: 1, radius: "96%", center: ["50%", "58%"],
      axisLine: { lineStyle: { width: 7, color: [[1, "rgba(255,255,255,.14)"]] } }, progress: { show: true, width: 7, itemStyle: { color: "#5BC0DE" } },
      pointer: { show: false }, anchor: { show: false }, axisTick: { show: false }, splitLine: { show: false }, axisLabel: { show: false }, title: { show: false },
      detail: { offsetCenter: [0, "2%"], fontSize: 20, fontWeight: 800, fontFamily: FJ, color: "#fff", formatter: () => fmt(v.r_pearson_bulanan, 2) },
      data: [{ value: v.r_pearson_bulanan }] }] });

    // panel bawah 1: pola bulanan CAMS vs stasiun
    $("#bawah1").innerHTML = kepala(`CAMS menandai ${fmt(v.hari_tidak_sehat_cams, 0)} hari tidak sehat, stasiun hanya ${fmt(v.hari_tidak_sehat_dlh, 0)}`,
        `Rata-rata bulanan CAMS vs SPKU DLH Jakarta · ${fmt(v.jumlah_hari, 0)} hari di kedua sumber · tidak mengikuti filter`,
        info(`${I7?.teks || ""} ${R4 ? "Aksi: " + R4.aksi[2] : ""}`)) + `<div class="grafik" id="g-val-bulan"></div>`;
    const seri = (kunci) => sb.map((k) => (bln[k] ? bln[k][kunci] / bln[k].n : null));
    chart($("#g-val-bulan"), {
      grid: { left: 32, right: 10, top: 24, bottom: 22 },
      legend: { top: 0, right: 0, itemWidth: 10, itemHeight: 3, textStyle: { color: "#C9D2E0", fontSize: 10 } },
      tooltip: { ...TT, trigger: "axis", formatter: (a) => ttHtml(lbl(sb[a[0].dataIndex]), a.map((s) => [s.seriesName, s.value == null ? "tidak ada data" : fmt(s.value) + " ISPU", s.color]), "rata-rata bulanan · hari yang ada di kedua sumber") },
      xAxis: { type: "category", data: sb.map(lbl), ...SUMBU, axisLabel: { ...SUMBU.axisLabel, interval: "auto", hideOverlap: true } },
      yAxis: { type: "value", ...SUMBU, splitNumber: 3 },
      series: [{ name: "Estimasi CAMS", type: "line", data: seri("c"), symbol: "circle", symbolSize: 4, connectNulls: false, lineStyle: { color: "#D97706", width: 2 }, itemStyle: { color: "#D97706" } },
               { name: "Stasiun DLH (rata-rata SPKU)", type: "line", data: seri("d"), symbol: "circle", symbolSize: 4, connectNulls: false, lineStyle: { color: "#5BC0DE", width: 2 }, itemStyle: { color: "#5BC0DE" },
                 markLine: { silent: true, symbol: "none", data: [{ yAxis: M.batas_ts }], lineStyle: { color: "rgba(255,255,255,.35)", type: "dashed" }, label: { formatter: `Batas Tidak Sehat (${M.batas_ts})`, color: "#8FA0BA", fontSize: 9, position: "insideEndTop" } } }],
    });
    // panel bawah 2: sebaran harian (stasiun vs CAMS) + garis y = x
    const maks = Math.max(...vh.cams, ...vh.dlh);
    $("#bawah2").innerHTML = kepala(`Korelasi harian r = <span data-label="Korelasi harian scatter" data-value="${fmt(v.r_pearson_harian, 2)}">${fmt(v.r_pearson_harian, 2)}</span>; CAMS lebih tinggi pada ${persen(v.pct_hari_cams_lebih_tinggi)} hari`,
        `Sebaran harian Jakarta: stasiun DLH (sumbu-x) vs CAMS (sumbu-y) · ${fmt(v.jumlah_hari, 0)} hari · garis putus-putus = nilai sama`,
        info(`Titik di atas garis = CAMS lebih tinggi dari stasiun. Kategori ISPU sama pada ${persen(v.pct_kategori_sama)} hari. ${fmt(v.jumlah_hari, 0)} hari yang ada di kedua sumber (${tglId(v.tanggal_awal)} – ${tglId(v.tanggal_akhir)}).`))
      + `<div class="grafik" id="g-val-sebar"></div>`;
    chart($("#g-val-sebar"), {
      grid: { left: 40, right: 12, top: 10, bottom: 30 },
      tooltip: { ...TT, formatter: (a) => ttHtml(tglId(vh.tanggal[a.dataIndex]), [["Stasiun DLH", fmt(a.value[0]), "#5BC0DE"], ["CAMS", fmt(a.value[1]), "#D97706"], ["Selisih", fmt(a.value[1] - a.value[0])]], "Jakarta") },
      xAxis: { type: "value", name: "Stasiun DLH", nameLocation: "middle", nameGap: 18, nameTextStyle: { color: "#8FA0BA", fontSize: 9 }, max: Math.ceil(maks / 50) * 50, ...SUMBU, splitNumber: 4 },
      yAxis: { type: "value", name: "CAMS", nameTextStyle: { color: "#8FA0BA", fontSize: 9 }, max: Math.ceil(maks / 50) * 50, ...SUMBU, splitNumber: 4 },
      series: [{ type: "scatter", symbolSize: 4, data: vh.dlh.map((d, i) => [d, vh.cams[i]]), itemStyle: { color: "rgba(217,119,6,.45)" },
                 markLine: { silent: true, symbol: "none", lineStyle: { color: "rgba(255,255,255,.45)", type: "dashed" }, label: { show: false },
                             data: [[{ coord: [0, 0] }, { coord: [Math.ceil(maks / 50) * 50, Math.ceil(maks / 50) * 50] }]] } }],
    });
  }

  // ---- 6. Tentang & Insight ----
  const tebal = (s) => esc(s).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>");
  function viewTentang() {
    const T = D.tentang, IKON_R = { Jawa: "ti-building-skyscraper", Sumatera: "ti-flame" };
    $("#kanan").innerHTML = `${kepalaKanan("Tentang & Insight", "ringkasan", "Ringkasan")}
      <div class="sub-judul">3 Insight Utama</div>
      ${T.insight.map((i) => `<div class="kartu insight" data-label="Insight ${i.no}" data-value="${esc(i.id)}">
        <div class="ins-atas"><span class="nomor">${i.no}</span><b>${esc(i.judul)}</b>${status(i.status)}</div><p title="${esc(i.teks)}">${esc(i.teks)}</p></div>`).join("")}
      <div class="sub-judul">2 Rekomendasi</div>
      ${T.rekomendasi.map((r) => `<div class="kartu baris-seg rekom">
        <div class="seg-atas"><span>Rekomendasi · ${esc(r.wilayah)}</span><span>${esc(r.id)}</span></div>
        <div class="seg-judul"><span class="av tinggi rek-ikon"><i class="ti ${Object.entries(IKON_R).find(([k]) => r.wilayah.includes(k))?.[1] || "ti-checklist"}"></i></span><b title="${esc(r.judul)}">${esc(r.judul)}</b></div>
        <div class="segmen" title="Kota sasaran: ${esc(r.kota_teks)}">${r.kota.map((k) => `<i style="background:${S.f.kota.has(k) ? "#D97706" : "rgba(217,119,6,.35)"}" title="${esc(k)}"></i>`).join("")}</div>
        <div class="seg-bawah"><span title="${esc(r.kota_teks)}">${esc(r.kota_teks)}</span></div>
        <p class="rek-aksi" title="${esc(r.aksi)}"><b>Pelaksana:</b> ${esc(r.pelaksana)}. ${esc(r.aksi)}</p></div>`).join("")}`;
    pasangKe();
    // klik kartu → teks lengkap (panel hanya menampilkan ringkasan yang dipotong)
    const modalTeks = (judul, isi) => {
      const m = $("#modal");
      m.innerHTML = `<div class="pk-kepala"><div class="judul"><h2>${judul}</h2></div><button class="bulat" data-tutup aria-label="Tutup"><i class="ti ti-x"></i></button></div>${isi}`;
      m.hidden = false;
      m.querySelector("[data-tutup]").addEventListener("click", () => { m.hidden = true; });
    };
    $("#kanan").querySelectorAll(".kartu.insight").forEach((el, n) => el.addEventListener("click", () => {
      const i = D.insight.find((x) => x.id === T.insight[n].id);
      modalTeks(`${T.insight[n].no}. ${esc(i.judul)}`, `<div class="kartu ket" style="margin-top:8px">${status(i.status_keyakinan)}<p>${esc(i.teks)}</p>
        <p class="dampak">Status: ${esc(i.alasan_status)}</p></div>`);
    }));
    $("#kanan").querySelectorAll(".kartu.rekom").forEach((el, n) => el.addEventListener("click", () => {
      const r = T.rekomendasi[n];
      modalTeks(esc(r.judul), `<div class="kartu ket" style="margin-top:8px"><b>Rekomendasi · ${esc(r.wilayah)}</b>
        <p><b>Pelaksana:</b> ${esc(r.pelaksana)}</p><p><b>Kota sasaran:</b> ${esc(r.kota_teks)}</p><p>${esc(r.aksi)}</p></div>`);
    }));
    $("#bawah1").innerHTML = `<div class="dua-kolom"><div><h3 class="h-kecil">Permasalahan</h3><ul class="poin">${T.permasalahan.map((b) => `<li>${tebal(b)}</li>`).join("")}</ul></div>
      <div><h3 class="h-kecil">Tujuan</h3><ul class="poin">${T.tujuan.map((b) => `<li>${tebal(b)}</li>`).join("")}</ul></div></div>`;
    const grup = {};
    D.sumber.utama.forEach((l) => {
      const html = l.url ? `<a href="${esc(l.url)}" target="_blank" rel="noopener">${esc(l.label)}</a>`
        : esc(l.teks).replace(/\b([\w-]+(?:\.[\w-]+)+\.go\.id)\b/g, '<a href="https://$1" target="_blank" rel="noopener">$1</a>');
      (grup[l.kelompok] = grup[l.kelompok] || []).push(html);
    });
    // Atribusi batas provinsi peta 3D (CC BY 4.0) — dibaca dari peta3d.json, aman bila tidak ada/rusak
    try {
      const G3 = JSON.parse(document.getElementById("geo3d")?.textContent || "null");
      if (G3 && G3.sumber) grup["Batas wilayah peta"] = [`<a href="${esc(G3.url)}" target="_blank" rel="noopener">${esc(G3.sumber)}</a> · <a href="${esc(G3.lisensi_url)}" target="_blank" rel="noopener">${esc(G3.lisensi)}</a> · disederhanakan untuk peta 3D`];
    } catch (e) { /* tanpa atribusi peta bila data batas tidak tersedia */ }
    const nKota = new Set(D.sumber.api.map((a) => a.Kota)).size;
    $("#bawah2").innerHTML = `<div class="dua-kolom"><div><h3 class="h-kecil">Dataset</h3><div class="data-ringkas">${Object.entries(T.dataset).map(([k, v]) => `<div><b>${esc(k)}:</b> ${esc(v)}</div>`).join("")}</div>
        <p class="catatan">${esc(T.catatan_dataset)}</p></div>
      <div><h3 class="h-kecil">Sumber data</h3><div class="sumber">${Object.entries(grup).map(([k, v]) => `<div><span>${esc(k)}</span>${v.join(" · ")}</div>`).join("")}</div>
        <button class="tombol sekunder kecil" id="btn-api"><i class="ti ti-api"></i> Link API per kota (${nKota} kota, ${D.sumber.api.length} link)</button></div></div>`;
    $("#btn-api").addEventListener("click", () => {
      const m = $("#modal"), per = {};
      D.sumber.api.forEach((a) => { (per[a.Kota] = per[a.Kota] || { ...a, link: [] }).link.push(a.Link); });
      m.innerHTML = `<div class="pk-kepala"><div class="judul"><h2>Link API per kota</h2><p>${nKota} kota, ${D.sumber.api.length} link Open-Meteo Air Quality API (dibaca dari data/raw/daftar_link_sumber_data.txt).</p></div>
        <button class="bulat" data-tutup aria-label="Tutup"><i class="ti ti-x"></i></button></div>
        <div style="margin-top:8px">${Object.values(per).map((a) => `<div class="item api"><span class="av">${esc(inisial(a.Kota))}</span><span class="isi"><b>${esc(a.Kota)}</b><span>${esc(a.Provinsi)} · ${esc(a.Pulau)} · ${esc(a.Koordinat)}</span></span>
          <span class="api-link">${a.link.map((u) => `<a href="${esc(u)}" target="_blank" rel="noopener">${esc((u.match(/start_date=(\d{4})/) || [])[1] || "buka")}</a>`).join("")}</span></div>`).join("")}</div>`;
      m.hidden = false;
      m.querySelector("[data-tutup]").addEventListener("click", () => { m.hidden = true; });
    });
  }

  const itemEpisode = (e) => `<div class="item${kelasFokus({ kota: e.kota })}" data-kota="${esc(e.kota)}" title="Klik untuk detail ${esc(e.kota)}">
      <span class="av tinggi"><i class="ti ti-arrow-up"></i></span>
      <span class="isi"><b>${esc(e.kota)} · ${e.durasi} hari${+e.mulai.slice(0, 4) === M.tahun_akhir ? " " + status("Indikatif") : ""}</b>
        <span>${tglId(e.mulai)}${e.selesai !== e.mulai ? " – " + tglId(e.selesai) : ""} · ${esc(e.polutan)}</span></span>
      <span class="nilai"><b>${fmt(e.puncak, 0)}</b><span>tertinggi</span></span></div>`;
  function modalEpisode(ep) {
    const m = $("#modal");
    m.innerHTML = `<div class="pk-kepala"><div class="judul"><h2>Episode ekstrem (${ep.length})</h2><p>ISPU > ${M.ambang_ep} pada hari berurutan di satu kota · urut terbaru · ${esc(M.label_cams)}</p></div>
      <button class="bulat" data-tutup aria-label="Tutup"><i class="ti ti-x"></i></button></div><div style="margin-top:8px">${ep.map(itemEpisode).join("")}</div>`;
    m.hidden = false;
    m.querySelector("[data-tutup]").addEventListener("click", () => { m.hidden = true; });
    m.querySelectorAll(".item").forEach((b) => b.addEventListener("click", () => { m.hidden = true; bukaPopup(b.dataset.kota, true); }));
  }

  function modalSkor(per) {
    const m = $("#modal"), st = D.insight.find((i) => i.id === "I5")?.status_keyakinan || "";
    m.innerHTML = `<div class="pk-kepala"><div class="judul"><h2>Skor prioritas 16 kota</h2><p>Skor risiko relatif 0–100 dari insights.json (normalisasi min–max 4 komponen berbobot, seluruh periode data). ${status(st)}</p></div>
      <button class="bulat" data-tutup aria-label="Tutup"><i class="ti ti-x"></i></button></div>
      <div style="margin-top:8px">${D.skor.slice().sort((a, b) => a.peringkat - b.peringkat).map((s) => `<div class="item${S.f.kota.has(s.kota) ? "" : " pembanding"}" data-kota="${esc(s.kota)}">
        <span class="av${s.kelompok === "Tinggi" ? " tinggi" : ""}">${esc(inisial(s.kota))}</span><span class="isi"><b>${esc(s.kota)}</b><span>${esc(s.provinsi)} · ${esc(s.pulau)} · ${esc(s.kelompok)}</span></span>
        <span class="spark">${spark(seriBulan(per[IDX[s.kota]]), 52, 22)}</span><span class="nilai"><b>${fmt(100 * s.skor, 0)}</b><span>peringkat ${s.peringkat}</span></span></div>`).join("")}</div>`;
    m.hidden = false;
    m.querySelector("[data-tutup]").addEventListener("click", () => { m.hidden = true; });
    m.querySelectorAll(".item").forEach((b) => b.addEventListener("click", () => { m.hidden = true; bukaPopup(b.dataset.kota, true); }));
  }

  // ---------------------------------------------------------------------------
  // Filter (popover dari ikon filter kanan atas)
  // ---------------------------------------------------------------------------
  function setPulau(p) {
    S.f.pulau = new Set(p ? [p] : SEMUA_PULAU);
    S.f.kota = new Set(KOTA.filter((k) => S.f.pulau.has(k.pulau)).map((k) => k.kota));
    lepasFokusLuar(); render(false); lihatFilter(); isiFilter();
  }
  function lepasFokusLuar() {   // fokus pada entitas di luar filter dilepas (seperti app.py lama)
    const f = S.fokus;
    if (f && ((f.kota && !S.f.kota.has(f.kota)) || (f.pulau && !S.f.pulau.has(f.pulau)))) aturFokus(null);
  }
  function isiFilter() {
    const el = $("#filter"), f = S.f, totalBaris = KOTA.length * N;
    const p1 = f.pulau.size === 1 ? [...f.pulau][0] : "", k1 = f.kota.size === 1 ? [...f.kota][0] : "";
    const opsiKota = KOTA.filter((k) => f.pulau.has(k.pulau));
    const tot = gabung(hitung(), dipilih());
    el.innerHTML = `<h3>Filter data</h3>
      <div class="baris2"><label>Dari<input type="date" id="f-mulai" min="${tglISO(0)}" max="${tglISO(N - 1)}" value="${tglISO(f.mulai)}"></label>
        <label>Sampai<input type="date" id="f-selesai" min="${tglISO(0)}" max="${tglISO(N - 1)}" value="${tglISO(f.selesai)}"></label></div>
      <label>Pulau<select id="f-pulau"><option value="">Semua pulau</option>${M.pulau.map((p) => `<option${p === p1 ? " selected" : ""}>${esc(p)}</option>`).join("")}</select></label>
      <label>Kota<select id="f-kota"><option value="">Semua kota${p1 ? ` di ${esc(p1)}` : ""}</option>${opsiKota.map((k) => `<option value="${esc(k.kota)}"${k.kota === k1 ? " selected" : ""}>${esc(k.kota)} — ${esc(k.provinsi)}</option>`).join("")}</select></label>
      <label>Kategori ISPU<div class="kat-pil">${KAT.map((k, i) => `<button type="button" data-k="${i}" aria-pressed="${f.kat[i]}"><i style="background:${WARNA[i]}"></i>${esc(k)}</button>`).join("")}</div></label>
      <div class="kaki"><span>${fmt(tot.n, 0)} kota-hari terpilih dari ${fmt(totalBaris, 0)}.</span><button class="tombol sekunder" id="f-reset">↺ Reset filter</button></div>`;
    const ubahTgl = () => {
      const a = idxTgl($("#f-mulai").value), b = idxTgl($("#f-selesai").value);
      if (isFinite(a) && isFinite(b)) { S.f.mulai = Math.max(0, Math.min(a, b)); S.f.selesai = Math.min(N - 1, Math.max(a, b)); render(false); isiFilter(); }
    };
    $("#f-mulai").addEventListener("change", ubahTgl);
    $("#f-selesai").addEventListener("change", ubahTgl);
    $("#f-pulau").addEventListener("change", (e) => setPulau(e.target.value || null));
    $("#f-kota").addEventListener("change", (e) => {
      const v = e.target.value;
      S.f.kota = new Set(v ? [v] : KOTA.filter((k) => S.f.pulau.has(k.pulau)).map((k) => k.kota));
      lepasFokusLuar(); render(false); lihatFilter(); isiFilter();
    });
    el.querySelectorAll(".kat-pil button").forEach((b) => b.addEventListener("click", () => {
      const i = +b.dataset.k;
      S.f.kat[i] = !S.f.kat[i];
      if (!S.f.kat.some(Boolean)) S.f.kat = KAT.map(() => true);   // kosong = semua (seperti sidebar lama)
      render(false); isiFilter();
    }));
    $("#f-reset").addEventListener("click", resetSemua);
  }
  function resetSemua() {
    S.f = filterAwal(); S.fokus = null; $("#fokus-chip").hidden = true; tutupPopup();
    render(false); lihat(INDONESIA); if (!$("#filter").hidden) isiFilter();
  }
  $("#btn-filter").addEventListener("click", () => {
    const el = $("#filter"), buka = el.hidden;
    el.hidden = !buka; $("#btn-filter").setAttribute("aria-expanded", buka);
    if (buka) isiFilter();
  });
  $("#btn-reset").addEventListener("click", resetSemua);
  document.addEventListener("click", (e) => {
    if (!e.target.isConnected) return;   // elemen yang baru diganti (isi popover dirender ulang) bukan klik di luar
    const f = $("#filter");
    if (!f.hidden && !f.contains(e.target) && !e.target.closest('#btn-filter, #rail [data-aksi="filter"]')) { f.hidden = true; $("#btn-filter").setAttribute("aria-expanded", false); }
    if (!e.target.closest(".cari")) $("#saran").hidden = true;
  });

  // ---------------------------------------------------------------------------
  // Pencarian kota / provinsi / pulau
  // ---------------------------------------------------------------------------
  const OPSI = [...KOTA.map((k) => ({ jenis: "kota", nama: k.kota, label: k.kota, ket: `${k.provinsi} · ${k.pulau}`, ikon: "ti-building-community" })),
                ...KOTA.map((k) => ({ jenis: "provinsi", nama: k.provinsi, kota: k.kota, label: `Provinsi ${k.provinsi}`, ket: k.kota, ikon: "ti-map-2" })),
                ...M.pulau.map((p) => ({ jenis: "pulau", nama: p, label: `Pulau ${p}`, ket: `${KOTA.filter((k) => k.pulau === p).length} kota`, ikon: "ti-world" }))];
  let saranIdx = 0, saranList = [];
  function tampilSaran() {
    const q = $("#cari").value.trim().toLowerCase(), el = $("#saran");
    saranList = q ? OPSI.filter((o) => o.label.toLowerCase().includes(q) || o.ket.toLowerCase().includes(q)).slice(0, 8) : [];
    saranIdx = 0;
    el.innerHTML = saranList.map((o, i) => `<button type="button" role="option" data-i="${i}" class="${i === 0 ? "aktif" : ""}"><i class="ti ${o.ikon}"></i>${esc(o.label)}<small>${esc(o.ket)}</small></button>`).join("")
      || (q ? `<div class="kosong">Tidak ditemukan</div>` : "");
    el.hidden = !q;
    el.querySelectorAll("button").forEach((b) => b.addEventListener("click", () => pilihSaran(saranList[+b.dataset.i])));
  }
  function pilihSaran(o) {
    if (!o) return;
    $("#cari").value = ""; $("#saran").hidden = true;
    if (o.jenis === "pulau") {
      if (!S.f.pulau.has(o.nama)) { toast(`Pulau ${o.nama} di luar filter. Ubah filter untuk memfokuskannya.`); return; }
      tutupPopup(); aturFokus({ pulau: o.nama });
      lihatDaftar(KOTA.map((k, c) => c).filter((c) => KOTA[c].pulau === o.nama));
      return;
    }
    const kota = o.jenis === "kota" ? o.nama : o.kota;
    if (S.f.kota.has(kota)) aturFokus({ kota });
    else toast(`${kota} di luar filter: detail tetap dibuka, tetapi tidak difokuskan.`);
    bukaPopup(kota, true);
  }
  $("#cari").addEventListener("input", tampilSaran);
  $("#cari").addEventListener("keydown", (e) => {
    const bs = $("#saran").querySelectorAll("button");
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault(); saranIdx = (saranIdx + (e.key === "ArrowDown" ? 1 : -1) + bs.length) % Math.max(bs.length, 1);
      bs.forEach((b, i) => b.classList.toggle("aktif", i === saranIdx));
    } else if (e.key === "Enter") pilihSaran(saranList[saranIdx]);
    else if (e.key === "Escape") { $("#saran").hidden = true; e.target.blur(); }
  });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") { tutupPopup(); $("#modal").hidden = true; } });

  // ---------------------------------------------------------------------------
  // Interaksi kedekatan kursor (proximity): toolbar & label peta TERJABARKAN saat kursor mendekat
  // - Rail kiri: pil ikon sempit → panel menu ±224 px (ikon + nama yang masuk bergiliran, pertanyaan kunci halaman
  //   yang disorot, lalu Filter & Reset). Panel mengambang di atas peta; tata letak lain tidak bergeser.
  //   Tertutup ±250 ms setelah kursor menjauh. Tombol kanan atas & pil layer melebar menjadi pil berlabel/berketerangan.
  // - Peta: kota terdekat (< 80 px) menyala (area + glow + cincin denyut, kota lain .6) dan labelnya terjabarkan:
  //   pil "Kota · Kategori" + kartu rincian. Angka kartu = popup kota (ringkasKota), hanya satu kota sekaligus.
  // Satu listener pointermove; jarak dihitung sekali per frame (requestAnimationFrame). Animasi lewat transisi CSS
  // (width/max-width, transform, opacity). Posisi elemen dibaca hanya saat ukuran/scroll berubah.
  // Sentuh: rail dibuka lewat tombol ☰; label kota terjabarkan saat diketuk (ketuk lagi = popup).
  // prefers-reduced-motion: semua transisi/animasi dimatikan di CSS (perubahan langsung, tanpa gerak).
  // ---------------------------------------------------------------------------
  const mqHover = matchMedia("(hover: hover) and (pointer: fine)"), mqKurang = matchMedia("(prefers-reduced-motion: reduce)");
  const PX = { x: -1e4, y: -1e4, px: -1e4, py: -1e4, diPeta: false, raf: 0, ukur: true, titik: true, kota: null, siap: false, railTunda: false, geser: false };
  const lebarAktif = () => innerWidth >= 900;
  const dockAktif = () => mqHover.matches && lebarAktif();
  // R: jarak kursor ke kotak (sempit) kelompok yang membuat kelompok terjabarkan
  const GRUP = [{ el: $("#rail"), R: 100 }, { el: $(".kanan-atas"), R: 64 }, { el: $("#lapis"), R: 64 }];
  GRUP.forEach((g) => { g.buka = false; g.tunda = 0; g.fokus = false; g.kunci = false; g.r = null; });
  const G_RAIL = GRUP[0];
  const IKON_KAT = ["ti-leaf", "ti-cloud", "ti-alert-triangle", "ti-flame", "ti-skull"];   // urutan KAT (Baik … Berbahaya)
  let TITIK = [];
  const jarakKe = (r) => Math.hypot(Math.max(r.left - PX.x, 0, PX.x - r.right), Math.max(r.top - PX.y, 0, PX.y - r.bottom));

  function ukurSemua() {   // kotak sempit tiap kelompok (yang sedang terjabarkan memakai ukuran terakhirnya)
    PX.petaR = $("#peta").getBoundingClientRect();
    GRUP.forEach((g) => { if (!g.buka) g.r = g.el.getBoundingClientRect(); });
    PX.ukur = false;
  }
  function hitungTitik() { TITIK = P3 ? P3.titik().slice() : penanda.map((m) => peta.latLngToContainerPoint(m.getLatLng())); PX.titik = false; }
  function kotaTerdekat(x, y, R) {
    if (PX.titik || !TITIK.length) hitungTitik();
    let c = null, dMin = R;
    TITIK.forEach((t, i) => { const d = Math.hypot(t.x - x, t.y - y); if (d < dMin) { dMin = d; c = i; } });
    return c;
  }
  const minta = () => { if (!PX.raf) PX.raf = requestAnimationFrame(bingkai); };

  function bukaGrup(g, v) {
    clearTimeout(g.tunda); g.tunda = 0;
    if (g.buka === v) return;
    g.buka = v;
    g.el.classList.toggle("buka", v);
    if (g === G_RAIL) $("#rail .r-menu").setAttribute("aria-expanded", v);
    // setelah transisi menutup selesai: ukur ulang kotak sempit (& patok ulang rail bila layar berubah saat terbuka)
    if (!v) setTimeout(() => { if (!g.buka) { PX.ukur = true; if (g === G_RAIL && PX.railTunda) pasangRail(); } }, 320);
  }
  // tombol ☰ (layar sentuh ≥ 900 px): tetap terjabarkan sampai ditutup atau mengetuk di luar rail
  function bukaRail(v) { G_RAIL.kunci = v; bukaGrup(G_RAIL, v); }
  // ≥ 900 px: posisi tengah rail dipatok dalam piksel (.tetap) supaya panel terjabarkan tumbuh ke bawah, ikon tidak bergeser
  function pasangRail() {
    const r = G_RAIL.el;
    if (G_RAIL.buka) { PX.railTunda = true; return; }
    PX.railTunda = false;
    r.classList.remove("tetap"); r.style.top = "";
    if (lebarAktif() && PX.siap) {
      r.style.top = (r.getBoundingClientRect().top - $("#layar").getBoundingClientRect().top).toFixed(1) + "px";
      r.classList.add("tetap");
    }
    PX.ukur = true;
  }

  function bingkai() {
    PX.raf = 0;
    if (PX.ukur) ukurSemua();
    const aktif = dockAktif() && PX.siap;
    GRUP.forEach((g) => {
      if (g.kunci) return;
      const dekat = aktif && g.r
        ? g.fokus || jarakKe(g.r) < g.R || (g.buka && jarakKe(g.el.getBoundingClientRect()) < 24)
        : g.fokus && lebarAktif();
      if (dekat) bukaGrup(g, true);
      else if (g.buka && !g.tunda) g.tunda = setTimeout(() => { g.tunda = 0; bukaGrup(g, false); }, aktif ? 250 : 0);
    });
    // peta: kota terdekat dengan kursor (< 80 px) — hanya satu yang terjabarkan
    if (mqHover.matches) setDekat(PX.diPeta ? kotaTerdekat(PX.px, PX.py, 80) : null);
    // peta digeser/di-zoom saat sebuah kota terjabarkan: kartu (di luar peta) ikut titik kotanya
    if (PX.geser && PX.kota != null) { if (PX.titik) hitungTitik(); posisiKartu(PX.kota); }
    PX.geser = false;
  }

  // Kartu rincian kota — angka sama persis dengan popup kota (ringkasKota)
  function kartuKota(rk) {
    const { p, r, pct, bp, dom, pctDom } = rk, ys = [], vs = [];
    for (let y = 0; y < NYM; y++) if (p.ymN[y]) { ys.push(y); vs.push(p.ymS[y] / p.ymN[y]); }
    const n0 = Math.max(0, vs.length - 12);   // maks. 12 bulan terakhir yang ada datanya
    const baris = (lbl, kunci, val, ekor = "") => `<div class="sk-baris"><span>${esc(lbl)}</span><b data-sk="${kunci}">${esc(val)}</b>${ekor}</div>`;
    return baris("Rata-rata ISPU", "ispu", fmt(r), katChip(kategori(r)))
      + baris("% hari tidak sehat", "ts", persen(pct), `<small title="${esc(M.label_cams)}">estimasi CAMS</small>`)
      + baris("Polutan kritis", "polutan", M.polutan[dom], `<small>${esc(persen(pctDom))} hari</small>`)
      + baris("Bulan puncak", "puncak", NB[bp])
      + (vs.length - n0 > 1 ? `<div class="sk-tren"><span>Tren bulanan rata-rata ISPU · ${esc(ymPendek(ys[n0]))}–${esc(ymPendek(ys[ys.length - 1]))}</span>${spark(vs.slice(n0), 212, 30, "#5BC0DE")}</div>` : "");
  }
  function isiSorot(c) {   // isi label terjabarkan untuk kota c (warna/radius titik sesuai lapisan aktif) + arah agar tetap terlihat
    const el = sorotEl(), i = infoKota[c];
    if (!el || !i) return;
    const k = KOTA[c], rk = ringkasKota(c), kat = rk ? kategori(rk.r) : null;
    el.style.setProperty("--warna", i.warna);
    el.style.setProperty("--rt", i.r.toFixed(1) + "px");
    el.querySelector(".sk-ikon .ti").className = "ti " + (kat ? IKON_KAT[KAT.indexOf(kat)] : "ti-map-pin-filled");
    el.querySelector(".sk-nama").textContent = k.kota;
    el.querySelector(".sk-kat").textContent = " · " + (kat ?? "tidak ada data");
    $("#sk-kartu").innerHTML = rk ? kartuKota(rk) : `<div class="sk-kosong">Tidak ada data ${esc(k.kota)} pada periode/kategori terpilih.</div>`;
    posisiKartu(c);
  }
  // Posisi kartu (dan sisi pil): kanan-bawah → kanan-atas → kiri-bawah → kiri-atas. Dipilih yang pertama tidak menutupi
  // panel kaca (panel kanan/bawah, legenda, pil layer, tombol kanan atas, rail) dan tetap di dalam peta; bila area peta
  // terlalu sempit (mis. 1024 × 768), kartu mengambang di atas panel pada posisi pertama yang muat di layar.
  function posisiKartu(c) {
    const el = sorotEl(), kartu = $("#sk-kartu"), i = infoKota[c];
    if (!el || !i) return;
    if (PX.ukur || !PX.petaR) ukurSemua();
    const t = TITIK[c] ?? (P3 ? P3.titik()[c] : peta.latLngToContainerPoint(penanda[c].getLatLng())), pr = PX.petaR, lr = $("#layar").getBoundingClientRect();
    const kh = kartu.offsetHeight, kw = kartu.offsetWidth, d = i.r + 10, x = pr.left + t.x, y = pr.top + t.y;
    const halang = [...document.querySelectorAll("#kanan, #bawah, #legenda, #lapis, .kanan-atas, #rail, .p3-kontrol")]
      .filter((e) => e.getClientRects().length)
      .map((e) => (e.id === "rail" && G_RAIL.r) || e.getBoundingClientRect());
    const kotak = ([kiri, atas]) => { const l = kiri ? x - d - kw : x + d, a = atas ? y - 18 - kh : y + 18; return { l, t: a, r: l + kw, b: a + kh }; };
    const dalam = (k, r) => k.l >= r.left + 4 && k.t >= r.top + 4 && k.r <= r.right - 4 && k.b <= r.bottom - 4;
    const bebas = (k) => halang.every((h) => k.r <= h.left - 6 || h.right + 6 <= k.l || k.b <= h.top - 6 || h.bottom + 6 <= k.t);
    const ARAH = [[false, false], [false, true], [true, false], [true, true]];
    let [kiri, atas] = ARAH.find((a) => { const k = kotak(a); return dalam(k, pr) && bebas(k); })
      ?? ARAH.find((a) => dalam(kotak(a), lr)) ?? [false, null];
    let k;
    if (atas === null) {   // layar sempit (ponsel): tidak muat di sisi mana pun → di bawah/atas titik, digeser agar utuh di layar
      atas = !dalam({ ...kotak([false, false]), l: lr.left + 4, r: lr.left + 4 + kw }, lr);
      k = kotak([false, atas]);
      k.l = Math.min(Math.max(k.l, lr.left + 4), lr.right - 4 - kw); k.r = k.l + kw;
    } else k = kotak([kiri, atas]);
    const ly = $("#layar");
    el.classList.toggle("kiri", kiri);
    kartu.classList.toggle("atas", atas);
    kartu.style.left = (k.l - lr.left + ly.scrollLeft).toFixed(1) + "px";
    kartu.style.top = (k.t - lr.top + ly.scrollTop).toFixed(1) + "px";
  }
  function setDekat(c) {
    if (c === PX.kota) return;
    const lama = PX.kota, el = sorotEl(), kartu = $("#sk-kartu");
    PX.kota = c;
    if (lama != null) {
      area[lama].getElement()?.classList.remove("nyala");
      penanda[lama].getTooltip().getElement()?.classList.remove("dekat");
    }
    if (c != null) {
      if (PX.titik || !TITIK.length) hitungTitik();
      if (P3) P3.taruhSorot(c); else sorot.setLatLng(penanda[c].getLatLng());
      // pindah langsung antarkota: kembali ke label sempit seketika, lalu melebar lagi di kota baru
      [el, kartu].forEach((e) => { e.classList.add("lompat"); e.classList.remove("tampil"); });
      void el.offsetWidth;
      [el, kartu].forEach((e) => e.classList.remove("lompat"));
      isiSorot(c);
      el.classList.add("tampil"); kartu.classList.add("tampil");
      area[c].getElement()?.classList.add("nyala");
      penanda[c].getTooltip().getElement()?.classList.add("dekat");   // label asli disembunyikan, diganti label terjabarkan
    } else { el.classList.remove("tampil"); kartu.classList.remove("tampil"); }
    $("#peta").classList.toggle("ada-dekat", c != null);
  }

  document.addEventListener("pointermove", (e) => {
    if (e.pointerType === "touch") return;
    if (PX.ukur) ukurSemua();
    PX.x = e.clientX; PX.y = e.clientY;
    // hanya di atas peta itu sendiri (bukan panel kaca, kontrol zoom) dan tidak sedang menggeser peta
    PX.diPeta = !e.buttons && !!e.target.closest?.("#peta") && !e.target.closest(".leaflet-control-container");
    PX.px = e.clientX - PX.petaR.left; PX.py = e.clientY - PX.petaR.top;
    minta();
  }, { passive: true });
  document.addEventListener("mouseout", (e) => { if (!e.relatedTarget) { PX.x = PX.y = -1e4; PX.diPeta = false; minta(); } });
  peta.on("move zoom resize", () => { PX.titik = true; PX.geser = true; if (mqHover.matches || PX.kota != null) minta(); });
  $("#layar").addEventListener("scroll", () => { PX.ukur = true; PX.titik = true; }, { passive: true });
  // papan ketik: fokus (Tab) di dalam kelompok ikut menjabarkannya
  GRUP.forEach((g) => {
    g.el.addEventListener("focusin", (e) => { g.fokus = e.target.matches(":focus-visible"); minta(); });
    g.el.addEventListener("focusout", (e) => { if (!g.el.contains(e.relatedTarget)) { g.fokus = false; minta(); } });
  });
  const kelasProx = () => {
    document.documentElement.classList.toggle("prox", dockAktif());
    document.documentElement.classList.toggle("prox-peta", mqHover.matches);
  };
  kelasProx();
  [mqHover, mqKurang].forEach((mq) => mq.addEventListener?.("change", () => { kelasProx(); PX.ukur = true; minta(); }));
  // animasi masuk panel selesai → posisi rail/tombol final; baru setelah itu kelompok boleh terjabarkan
  setTimeout(() => { document.documentElement.classList.add("masuk-selesai"); PX.siap = true; pasangRail(); minta(); }, 900);

  // Efek tekan (semua perangkat): skala .92 → 1 + riak lembut dari titik sentuh
  const TEKAN = "#rail button, #lapis button, .kanan-atas .tombol-ikon, .kanan-atas .tim";
  document.addEventListener("pointerdown", (e) => {
    if (G_RAIL.kunci && !e.target.closest?.("#rail")) bukaRail(false);   // ketuk di luar rail yang dibuka lewat ☰
    const b = e.target.closest?.(TEKAN);
    if (!b) return;
    b.classList.remove("tekan"); void b.offsetWidth; b.classList.add("tekan");
    const r = b.getBoundingClientRect(), s = r.width / b.offsetWidth || 1, d = Math.max(b.offsetWidth, b.offsetHeight) * 2.2;
    let riak = b.querySelector(":scope > .riak");
    if (!riak) { riak = document.createElement("span"); riak.className = "riak"; riak.setAttribute("aria-hidden", "true"); b.appendChild(riak); }
    const g = document.createElement("span");
    g.style.cssText = `left:${((e.clientX - r.left) / s).toFixed(1)}px;top:${((e.clientY - r.top) / s).toFixed(1)}px;width:${d}px;height:${d}px`;
    g.addEventListener("animationend", () => g.remove());
    riak.appendChild(g);
    if (mqKurang.matches) g.remove();
  }, { passive: true });
  document.addEventListener("animationend", (e) => { if (e.animationName === "tekan") e.target.classList.remove("tekan"); });

/* @sisip peta3d.js */

  // ---------------------------------------------------------------------------
  // Mulai
  // ---------------------------------------------------------------------------
  document.documentElement.style.setProperty("--dummy", "0");
  render(true);
  if (P3) P3.mulai(); else lihat(INDONESIA);   // peta 3D: kamera terbang masuk ±2 detik
  siap = true;
  gambarPeta();
  // font judul termuat setelah grafik kanvas pertama digambar → gambar ulang sekali dengan font yang benar
  if (document.fonts && document.fonts.status !== "loaded") document.fonts.ready.then(() => render(false));
  let tundaResize = 0;
  window.addEventListener("resize", () => {
    clearTimeout(tundaResize);
    PX.ukur = true; PX.titik = true; kelasProx();
    tundaResize = setTimeout(() => { grafik.forEach((c) => !c.isDisposed() && c.resize()); peta.invalidateSize(); if (P3) P3.ukurUlang(); lihatFilter(); pasangRail(); }, 150);
  });
  window.__ispu = { S, hitung, gabung, dipilih, fmt, render, peta, penanda, PX, KOTA, ringkasKota, kategori, persen, GRUP, P3 };   // untuk pengujian otomatis
})();
