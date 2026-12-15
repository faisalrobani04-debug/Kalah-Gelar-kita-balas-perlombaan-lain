/* Efek hover grafik Plotly yang tidak tersedia bawaan (dipasang sekali per halaman lewat st.html).
 *   batang  : batang yang disorot tetap penuh, batang lain memudar
 *   garis   : titik pada garis membesar dengan cincin putih; banyak seri → seri lain memudar
 *   heatmap/kalender : sel yang disorot diberi bingkai putih tebal
 *   radar   : titik sumbu membesar
 *   donut   : irisan yang disorot menonjol keluar
 * Tidak mengubah data: hanya kelas CSS & lapisan SVG g.ispu-sorot di atas grafik.
 * PENTING: jangan menulis teks mirip tag HTML (kurung sudut) di file ini — st.html membuang isi skrip yang memuatnya.
 * Jenis grafik dibaca dari layout.meta.tooltip (diisi src/plots.apply_tooltip_style). */
(() => {
  const W = window;
  const D = W.document;
  if (W.__ispuInteraksi) return;
  W.__ispuInteraksi = true;
  const NS = "http://www.w3.org/2000/svg";
  const REDUP = "ispu-redup";

  const lapisan = (gd) => {
    const svg = gd.querySelector("svg.main-svg");
    if (!svg) return null;
    let g = svg.querySelector("g.ispu-sorot");
    if (!g) {
      g = D.createElementNS(NS, "g");
      g.setAttribute("class", "ispu-sorot");
      svg.appendChild(g);
    }
    return g;
  };
  const bersihkan = (gd) => {
    gd.querySelectorAll("g.ispu-sorot").forEach((g) => g.replaceChildren());
    gd.querySelectorAll("." + REDUP).forEach((e) => e.classList.remove(REDUP));
    gd.querySelectorAll(".pielayer .slice").forEach((s) => { s.style.transform = ""; });
  };
  const posisi = (ax, v) => ax.l2p(ax.d2l(v)) + ax._offset;
  const pusat = (el, svg) => {
    const a = el.getBoundingClientRect(), b = svg.getBoundingClientRect();
    return [a.left + a.width / 2 - b.left, a.top + a.height / 2 - b.top];
  };
  const warnaTrace = (fd) => {
    const w = (fd.line && fd.line.color) || (fd.marker && fd.marker.color);
    return typeof w === "string" ? w : "#D97706";
  };
  const lingkaran = (gd, x, y, warna, r) => {
    const g = lapisan(gd);
    if (!g || !isFinite(x) || !isFinite(y)) return;
    const c = D.createElementNS(NS, "circle");
    c.setAttribute("cx", x); c.setAttribute("cy", y); c.setAttribute("r", r);
    c.setAttribute("fill", warna); c.setAttribute("class", "ispu-titik");
    g.appendChild(c);
  };
  const sel = (gd, p) => {
    const xa = p.xaxis, ya = p.yaxis, g = lapisan(gd);
    if (!xa || !ya || !g) return;
    const xi = xa.d2l(p.x), yi = ya.d2l(p.y);
    const x0 = xa.l2p(xi - 0.5) + xa._offset, x1 = xa.l2p(xi + 0.5) + xa._offset;
    const y0 = ya.l2p(yi - 0.5) + ya._offset, y1 = ya.l2p(yi + 0.5) + ya._offset;
    if (![x0, x1, y0, y1].every(isFinite)) return;
    const r = D.createElementNS(NS, "rect");
    r.setAttribute("x", Math.min(x0, x1) + 1.5); r.setAttribute("y", Math.min(y0, y1) + 1.5);
    r.setAttribute("width", Math.max(Math.abs(x1 - x0) - 3, 2)); r.setAttribute("height", Math.max(Math.abs(y1 - y0) - 3, 2));
    r.setAttribute("rx", 3); r.setAttribute("class", "ispu-sel");
    g.appendChild(r);
  };
  const urutan = (gd, fd, jenis) => gd._fullData.filter((t) => t.type === jenis && t.visible === true).indexOf(fd);

  const saatHover = (gd, ev) => {
    bersihkan(gd);
    const jenis = ((gd.layout || {}).meta || {}).tooltip || "";
    const svg = gd.querySelector("svg.main-svg");
    (ev.points || []).forEach((p) => {
      const fd = p.fullData || {}, t = fd.type;
      if (p.data && p.data.meta && p.data.meta.sorot === false) return;
      if (t === "bar") {
        const i = urutan(gd, fd, "bar");
        gd.querySelectorAll(".barlayer .trace").forEach((g, gi) =>
          g.querySelectorAll(".point").forEach((pt, pi) => {
            if (!(gi === i && pi === p.pointNumber)) pt.classList.add(REDUP);
          }));
      } else if (t === "pie") {
        const s = gd.querySelectorAll(".pielayer .slice")[p.pointNumber];
        const tr = s && s.closest(".trace");
        if (s && tr && svg) {
          const [sx, sy] = pusat(s, svg), [cx, cy] = pusat(tr, svg);
          const n = Math.hypot(sx - cx, sy - cy) || 1;
          s.style.transform = `translate(${(8 * (sx - cx)) / n}px, ${(8 * (sy - cy)) / n}px)`;
        }
      } else if (t === "scatterpolar") {
        const pt = gd.querySelectorAll(".polarlayer .points path")[p.pointNumber];
        if (pt && svg) { const [x, y] = pusat(pt, svg); lingkaran(gd, x, y, warnaTrace(fd), 8); }
      } else if (t === "heatmap" || (t === "scatter" && (jenis === "heatmap" || jenis === "kalender"))) {
        sel(gd, p);
      } else if (t === "scatter" && p.xaxis && p.yaxis) {
        if (jenis === "garis_multi") {
          const i = urutan(gd, fd, "scatter");
          gd.querySelectorAll(".scatterlayer .trace").forEach((g, gi) => { if (gi !== i) g.classList.add(REDUP); });
        }
        lingkaran(gd, posisi(p.xaxis, p.x), posisi(p.yaxis, p.y), warnaTrace(fd), jenis === "titik" ? 7 : 6.5);
      }
    });
  };

  /* MODE FOKUS: klik elemen → JSON entitas ditulis ke input tersembunyi .st-key-jembatan_wadah lalu "Enter"
   * → Streamlit menjalankan umum.terima_klik (set/lepas fokus, buka dialog). Cap waktu membuat nilai selalu baru. */
  const kirim = (obj) => {
    const inp = D.querySelector(".st-key-jembatan_wadah input");
    if (!inp) return;
    obj.t = Date.now();
    const set = Object.getOwnPropertyDescriptor(W.HTMLInputElement.prototype, "value").set;
    set.call(inp, JSON.stringify(obj));
    inp.dispatchEvent(new Event("input", { bubbles: true }));
    inp.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true }));
  };
  const fokusAktif = () => !!D.querySelector(".st-key-chip_fokus");
  const entitasTitik = (p) => {
    const m = (p.data && p.data.meta) || {};
    let e = m.entitas;
    if (Array.isArray(e)) {
      const pn = p.pointNumber;
      e = Array.isArray(pn) ? (e[pn[0]] || [])[pn[1]] : e[pn];
    }
    return e || null;
  };
  const saatKlik = (gd, ev) => {
    gd.__klik = true;
    const p = (ev.points || [])[0];
    const e = p && entitasTitik(p);
    if (!e) return;
    const lm = (gd.layout || {}).meta || {};
    const f = {};
    (lm.klik || Object.keys(e)).forEach((k) => {
      const v = e[k];
      if (v !== undefined && v !== null) f[k] = Array.isArray(v) ? v[0] : v;
    });
    if (Object.keys(f).length) kirim({ fokus: f, dialog: lm.dialog || null });
  };

  const pasang = (gd) => {
    if (gd.__ispu || typeof gd.on !== "function") return;   // Plotly belum selesai → dicoba lagi saat DOM berubah
    gd.__ispu = true;
    gd.on("plotly_hover", (ev) => { try { saatHover(gd, ev); } catch (e) { /* efek visual saja */ } });
    gd.on("plotly_unhover", () => bersihkan(gd));
    gd.on("plotly_click", (ev) => { try { saatKlik(gd, ev); } catch (e) { /* abaikan */ } });
    // klik area kosong grafik (bukan titik, legenda, atau tombol) → lepas fokus
    gd.addEventListener("click", (ev) => {
      if (ev.target.closest && ev.target.closest(".legend, .modebar, .updatemenu-container")) return;
      W.setTimeout(() => { if (!gd.__klik && fokusAktif()) kirim({ reset: true }); gd.__klik = false; }, 120);
    });
  };

  // Elemen HTML ber-atribut data-fokus (tile pulau, item episode, wilayah berisiko, peringkat): klik / Enter / Spasi
  const klikHtml = (el) => {
    try { kirim({ fokus: JSON.parse(el.dataset.fokus), dialog: el.dataset.dialog || null }); } catch (e) { /* abaikan */ }
  };
  D.addEventListener("click", (ev) => {
    const el = ev.target.closest ? ev.target.closest("[data-fokus]") : null;
    if (el && !ev.target.closest("button")) klikHtml(el);
  });
  D.addEventListener("keydown", (ev) => {
    const el = ev.target.closest ? ev.target.closest("[data-fokus]") : null;
    if (el && (ev.key === "Enter" || ev.key === " ")) { ev.preventDefault(); klikHtml(el); }
  });
  /* Sorot baris tabel st.dataframe (digambar di kanvas → tidak bisa lewat CSS): lapisan tipis position:fixed di
   * body mengikuti baris di bawah kursor. Tinggi baris & header bawaan Streamlit = 35 px. Disembunyikan saat
   * kursor keluar tabel atau halaman digulir. */
  const BARIS = 35;
  const sorot = D.createElement("div");
  sorot.className = "ispu-baris";
  D.body.appendChild(sorot);
  const sembunyi = () => { sorot.style.opacity = "0"; };
  D.addEventListener("mousemove", (ev) => {
    const df = ev.target && ev.target.closest ? ev.target.closest('[data-testid="stDataFrame"]') : null;
    const kanvas = df && df.querySelector("canvas");
    if (!kanvas) return sembunyi();
    const r = kanvas.getBoundingClientRect();
    const sc = df.querySelector(".dvn-scroller");
    const gulir = sc ? sc.scrollTop : 0;
    const y = ev.clientY - r.top;
    if (BARIS > y || y > r.height || r.left > ev.clientX || ev.clientX > r.right) return sembunyi();
    const i = Math.floor((y - BARIS + gulir) / BARIS);
    const atas = Math.max(BARIS + i * BARIS - gulir, BARIS);
    const bawah = Math.min(BARIS + (i + 1) * BARIS - gulir, r.height);
    Object.assign(sorot.style, { left: r.left + "px", width: Math.min(r.width, (sc ? sc.clientWidth : r.width)) + "px",
                                 top: r.top + atas + "px", height: Math.max(bawah - atas, 0) + "px", opacity: "1" });
  }, { passive: true });
  // gulir halaman → sembunyikan; gulir di dalam tabel diabaikan (posisi dihitung ulang pada gerakan kursor berikutnya)
  W.addEventListener("scroll", (ev) => {
    const t = ev.target;
    if (t && t.closest && t.closest('[data-testid="stDataFrame"]')) return;
    sembunyi();
  }, { passive: true, capture: true });

  /* Daftar panel kanan (.vl-list[data-potong], components/shell.kartu_daftar): saat kolom berdampingan, kartu daftar
   * mengisi sisa tinggi kolom (theme.css: wadahnya overflow hidden). Baris yang tidak muat utuh disembunyikan supaya
   * tidak ada baris terpotong; saat bertumpuk (overflow tidak hidden) semua baris dikembalikan. Hanya tampilan. */
  const SEMBUNYI = "vl-sembunyi";
  const potongSatu = (daftar) => {
    const wadah = daftar.closest('[data-testid="stElementContainer"]');
    if (!wadah) return;
    const baris = [...daftar.children];
    baris.forEach((b) => b.classList.remove(SEMBUNYI));
    if (W.getComputedStyle(wadah).overflowY !== "hidden") { daftar.dataset.sisa = "0"; return; }
    const batas = wadah.getBoundingClientRect().bottom + 0.5;
    let n = 0;
    baris.forEach((b, i) => { if (i && b.getBoundingClientRect().bottom > batas) { b.classList.add(SEMBUNYI); n += 1; } });
    daftar.dataset.sisa = String(n);
  };
  const diamati = new WeakSet();
  const ukur = new ResizeObserver((isi) => isi.forEach((e) => e.target.querySelectorAll(".vl-list[data-potong]").forEach(potongSatu)));
  const pindaiDaftar = () => D.querySelectorAll(".vl-list[data-potong]").forEach((daftar) => {
    const wadah = daftar.closest('[data-testid="stElementContainer"]');
    if (wadah && !diamati.has(wadah)) { diamati.add(wadah); ukur.observe(wadah); }
    potongSatu(daftar);
  });

  const pindai = () => { D.querySelectorAll(".js-plotly-plot").forEach(pasang); pindaiDaftar(); };
  let tunda = 0;
  new MutationObserver(() => {
    if (tunda) return;
    tunda = W.requestAnimationFrame(() => { tunda = 0; pindai(); });
  }).observe(D.body, { childList: true, subtree: true });
  pindai();
})();
