  // ===========================================================================
  // Peta 3D "digital twin" (ECharts + ECharts-GL) — disisipkan ke dalam app.js oleh app/vinora_data.py, jadi memakai
  // variabel app.js secara langsung (KOTA, statKota, S, LAPIS, hitung, PX, setDekat, bukaPopup, …).
  //
  // - Lempengan provinsi (geo3D, GeoJSON 38 provinsi Deny Herianto, CC BY 4.0 — app/static/vinora/data/) dengan tepi neon;
  //   16 provinsi studi sedikit lebih tinggi & berwarna menurut lapisan aktif (warna kategori ISPU, saturasi diturunkan);
  //   provinsi lain gelap netral (TIDAK ada data di sana).
  // - Elemen dekoratif diberi legenda dan tidak membawa angka: garis tepi pulau beranimasi ("Batas pulau") dan cincin
  //   radar (penanda lokasi terpilih).
  // - Elemen data: ikon kota + label (sama dengan label peta 2D), kerucut Peringatan (hari ISPU > batas Berbahaya),
  //   batang 3D (rata-rata ISPU), Sebaran (lingkaran lembut per kota). Semua angka dari hitung()/statKota.
  // - Penanda, label, kerucut, cincin = HTML di atas kanvas, diposisikan dari matriks kamera ECharts-GL setiap kamera
  //   bergerak (tanpa membaca tata letak). Kamera digeser optis (lens shift) ke tengah area peta yang terlihat di antara
  //   panel kaca, sehingga Indonesia tidak tertutup panel dan rotasi tetap berporos di wilayah yang dilihat.
  // - Kinerja: pemantau fps → bila < 40 fps dua kali berturut-turut, efek dikurangi bertahap (jejak garis, ayunan
  //   kamera, blur panel). Bila WebGL / ECharts-GL tidak ada atau gagal, app.js memakai peta 2D Leaflet lama.
  // ===========================================================================
  P3 = PAKAI3D ? (() => {
    try { return buatPeta3D(); } catch (e) {
      console.warn("Peta 3D tidak dapat dibuat, memakai peta 2D:", e);
      document.getElementById("peta3d")?.remove();
      pasang2D();
      return null;
    }
  })() : null;

  function buatPeta3D() {
    const G = JSON.parse($("#geo3d").textContent);
    // RH/RH_S: tinggi lempengan (provinsi lain / studi); DIST_KOTA & ALPHA_DEKAT: zoom ke provinsi tidak terlalu dekat dan
    // lebih tegak, supaya dinding lempengan tidak menutupi pulau kecil
    const RH = 2.4, RH_S = 2.8, TINGGI_SUMBU = 24, ALPHA = 50, ALPHA_DEKAT = 57, AYUN = 7, DIST_KOTA = 44;
    const NETRAL = "#1C2541", DASAR = "#0B132B";
    const IKON_PERINGATAN = "ti-alert-triangle";
    const FITUR = G.provinsi.features;
    const GRUP_PROV = {}, BBOX = {}, PULAU_PROV = {};
    FITUR.forEach((f) => {
      const p = f.properties;
      (GRUP_PROV[p.pulau] = GRUP_PROV[p.pulau] || []).push(p.name);
      PULAU_PROV[p.name] = p.pulau;
      let b = [180, 90, -180, -90];
      f.geometry.coordinates.forEach((poly) => poly[0].forEach(([x, y]) => { b = [Math.min(b[0], x), Math.min(b[1], y), Math.max(b[2], x), Math.max(b[3], y)]; }));
      BBOX[p.name] = b;
    });
    const gabungBox = (bs) => bs.reduce((a, b) => [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[2], b[2]), Math.max(a[3], b[3])], [180, 90, -180, -90]);
    const BOX_INDONESIA = gabungBox(Object.values(BBOX));
    const PUSAT = [(BOX_INDONESIA[0] + BOX_INDONESIA[2]) / 2, (BOX_INDONESIA[1] + BOX_INDONESIA[3]) / 2];
    const KOTA_PROV = Object.fromEntries(KOTA.map((k, c) => [k.provinsi, c]));
    KOTA.forEach((k) => { if (!BBOX[k.provinsi]) throw new Error("Provinsi tidak ada di GeoJSON: " + k.provinsi); });
    const hexRgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
    const rgbHex = (a) => "#" + a.map((v) => Math.round(Math.max(0, Math.min(255, v))).toString(16).padStart(2, "0")).join("");
    const redam = (hex, sat = .62, terang = .84) => { const a = hexRgb(hex), l = .3 * a[0] + .59 * a[1] + .11 * a[2]; return rgbHex(a.map((v) => (l + (v - l) * sat) * terang)); };

    // ---- DOM: kanvas + lapisan HTML di dalam #peta; kontrol kaca di .layar ----
    document.documentElement.classList.add("mode3d");
    const wadah = document.createElement("div");
    wadah.id = "peta3d";
    wadah.innerHTML = `<div class="p3-kanvas"></div><div class="p3-lantai" aria-hidden="true"><div class="p3-radar"><b></b><i></i><i></i><i></i></div></div>
      <div class="p3-label-batang" aria-hidden="true"></div><div class="p3-kerucut"></div><div class="p3-kota" aria-hidden="true"></div>
      <div class="sorot-kota p3-sorot" aria-hidden="true"><i class="sk-cincin"></i><i class="sk-titik"></i><div class="sk-isi"><span class="sk-pil"><b class="sk-ikon"><i class="ti"></i></b><span class="sk-nama"></span><span class="sk-kat"></span></span></div></div>`;
    $("#peta").appendChild(wadah);
    L.DomEvent.disableClickPropagation(wadah);
    L.DomEvent.disableScrollPropagation(wadah);
    ["dragging", "touchZoom", "doubleClickZoom", "scrollWheelZoom", "boxZoom", "keyboard"].forEach((h) => peta[h] && peta[h].disable());
    const lapLantai = $(".p3-lantai", wadah), lapBatang = $(".p3-label-batang", wadah), lapKerucut = $(".p3-kerucut", wadah), lapKota = $(".p3-kota", wadah);
    const radar = $(".p3-radar", wadah), sorotEl = $(".p3-sorot", wadah);
    const elKota = KOTA.map(() => { const d = document.createElement("div"); d.className = "p3-k"; d.innerHTML = '<i class="p3-ikon"><i class="ti"></i></i><span class="p3-lbl"></span>'; lapKota.appendChild(d); return d; });
    const elSebar = KOTA.map(() => { const d = document.createElement("i"); d.className = "p3-sebar"; d.hidden = true; lapLantai.appendChild(d); return d; });
    const elBatang = KOTA.map(() => { const d = document.createElement("span"); d.className = "p3-bl"; d.hidden = true; lapBatang.appendChild(d); return d; });
    const elKerucut = KOTA.map((k, c) => {
      const b = document.createElement("button");
      b.type = "button"; b.className = "p3-kc"; b.hidden = true; b.dataset.c = c;
      b.innerHTML = '<span class="p3-kc-badan"></span><span class="p3-kc-tutup"></span><span class="p3-kc-tanda">!</span><span class="p3-kc-hari"></span>';
      lapKerucut.appendChild(b);
      return b;
    });

    const layar = $("#layar");
    const buat = (s) => { const t = document.createElement("template"); t.innerHTML = s.trim(); return t.content.firstChild; };
    const pulauKontrol = buat(`<div class="p3-pulau p3-kontrol"><button type="button" class="kaca p3-pulau-btn" aria-haspopup="listbox" aria-expanded="false" title="Fokus kamera & filter pulau">
        <i class="ti ti-world"></i><span class="p3-pulau-teks">Semua pulau</span><i class="ti ti-chevron-down"></i></button>
        <div class="kaca p3-pulau-menu" role="listbox" aria-label="Pilih pulau" hidden></div></div>`);
    const modeKontrol = buat(`<div class="kaca p3-mode p3-kontrol" role="group" aria-label="Mode peta">
        <button type="button" data-mode="udara" aria-pressed="true" aria-label="Kualitas Udara" title="Warna & ikon menurut lapisan aktif"><i class="ti ti-wind"></i><span>Kualitas Udara</span></button>
        <button type="button" data-mode="episode" aria-pressed="false" aria-label="Episode Ekstrem" title="Kerucut Peringatan: hari ISPU Berbahaya"><i class="ti ti-alert-triangle"></i><span>Episode Ekstrem</span></button>
        <button type="button" class="p3-kembali" data-kembali title="Kembali ke seluruh Indonesia" aria-label="Kembali">↩</button></div>`);
    const kameraKontrol = buat(`<div class="kaca p3-kamera p3-kontrol" role="group" aria-label="Kamera peta">
        <button type="button" data-k="dekat" title="Perbesar" aria-label="Perbesar"><i class="ti ti-plus"></i></button>
        <button type="button" data-k="jauh" title="Perkecil" aria-label="Perkecil"><i class="ti ti-minus"></i></button>
        <button type="button" data-k="putar" title="Putar kamera" aria-label="Putar kamera"><i class="ti ti-rotate-360"></i></button>
        <button type="button" data-k="semua" class="p3-semua" title="Seluruh Indonesia"><span aria-hidden="true">⤢</span><span class="p3-semua-teks">Seluruh Indonesia</span></button></div>`);
    const atribusi = buat(`<div class="p3-atribusi p3-kontrol">Batas wilayah: <a href="${esc(G.url)}" target="_blank" rel="noopener">${esc(G.sumber)}</a> · <a href="${esc(G.lisensi_url)}" target="_blank" rel="noopener">${esc(G.lisensi)}</a> (diolah)</div>`);
    const kartuPeringatan = buat(`<div class="kaca p3-peringatan" role="dialog" aria-label="Peringatan" hidden></div>`);
    const sebelumLegenda = $("#legenda");
    layar.insertBefore(pulauKontrol, sebelumLegenda);
    layar.insertBefore(modeKontrol, sebelumLegenda);
    layar.insertBefore(kameraKontrol, sebelumLegenda);
    layar.insertBefore(atribusi, sebelumLegenda);
    layar.appendChild(kartuPeringatan);
    // pil Batang & Sebaran di kelompok pil layer (saklar, bukan pilihan lapisan)
    $("#lapis").insertAdjacentHTML("beforeend", `<hr class="p3-pisah"><button type="button" class="p3-saklar" data-saklar="batang" aria-pressed="false" title="Batang 3D: tinggi = rata-rata ISPU"><i class="ti ti-chart-bar"></i> Batang<span class="l-ket"> · tinggi = rata-rata ISPU</span></button>`
      + `<button type="button" class="p3-saklar" data-saklar="sebaran" aria-pressed="false" title="Sebaran: lingkaran lembut per kota"><i class="ti ti-chart-bubble"></i> Sebaran<span class="l-ket"> · 16 titik kota</span></button>`);

    // ---- ECharts-GL ----
    echarts.registerMap("indonesia3d", G.provinsi);
    const ch = echarts.init($(".p3-kanvas", wadah), null, { renderer: "canvas", devicePixelRatio: Math.min(window.devicePixelRatio || 1, 2) });
    const geoM = () => ch.getModel().getComponent("geo3D");
    const cs = () => geoM().coordinateSystem;
    const ctl = () => ch.getViewOfComponentModel(geoM())._control;

    const ST = { mode: "udara", batang: false, sebaran: false, sembunyi: new Set(), peringatan: true, jejak: true, tingkat: 0,
                 pulauMenu: false, fokusLokal: null, kunci: "", amax: 0, autoMode: false };
    const garisPulau = (alt) => Object.values(G.garis_pulau).flatMap((ls) => ls.map((l) => ({ coords: l.map((p) => [p[0], p[1], alt]) })));
    let altTepi = null;

    // Ringkasan nilai per kota (lapisan aktif) — sama dengan gambarPeta()
    function nilaiKota() {
      const L_ = LAPIS[S.lapis], per = hitung();
      const nilai = statKota.map((s) => L_.nilai(s)).filter((v) => v != null), mx = Math.max(1e-9, ...nilai);
      return KOTA.map((k, c) => {
        const s = statKota[c], p = per[c];
        const katI = s.ispu == null ? null : KAT.indexOf(S.lapis === "pm25" ? kategori(s.ispu_pm25) : kategori(s.ispu));
        return { s, p, katI, warna: L_.warna(s, mx), teks: L_.teks(s), nyala: aktifPeta(c), bhy: p.bhy,
                 tampil: katI == null || !ST.sembunyi.has(katI) };
      });
    }
    let NK = [];

    // Wilayah yang disorot kamera/warna: kota (popup/fokus/validasi) → provinsinya; pulau (fokus/filter) → kelompok pulaunya
    function wilayahSorot() {
      if (ST.fokusLokal) return { prov: new Set([ST.fokusLokal]) };
      const kota = S.popup || S.fokus?.kota || (S.view === "validasi" ? "Jakarta" : null);
      if (kota) return { prov: new Set([KOTA[IDX[kota]].provinsi]) };
      const pulau = S.fokus?.pulau || (S.f.pulau.size === 1 ? [...S.f.pulau][0] : null);
      if (pulau) { const g = PULAU_PROV[KOTA.find((k) => k.pulau === pulau).provinsi]; return { prov: new Set(GRUP_PROV[g]) }; }
      return null;
    }

    function opsiWilayah() {
      const sorot = wilayahSorot(), maksBhy = Math.max(1, ...NK.map((n) => n.bhy));
      return FITUR.map((f) => {
        const nama = f.properties.name, c = KOTA_PROV[nama], redup = sorot && !sorot.prov.has(nama);
        let warna = NETRAL, tepi = "rgba(143,227,247,.75)";
        if (c != null) {
          const n = NK[c];
          if (ST.mode === "episode") warna = n.bhy > 0 ? campur("#3a1822", "#c0392b", .35 + .65 * Math.sqrt(n.bhy / maksBhy)) : "#22304f";
          else if (n.s.ispu != null && n.tampil) warna = redam(n.warna);
          else warna = "#263457";
          if (!n.nyala) warna = campur(warna, DASAR, .45);
          if (ST.mode !== "episode" && n.katI === 4 && n.tampil) tepi = "#ffffff";
        }
        if (redup) warna = campur(warna, DASAR, .6);
        return { name: nama, height: c != null ? RH_S : RH, itemStyle: { color: warna, borderColor: redup ? "rgba(143,227,247,.3)" : tepi, borderWidth: 1 },
                 emphasis: { itemStyle: { color: campur(warna, "#8fe3f7", .22) } } };
      });
    }

    function gambar() {
      tSibuk = performance.now();   // dipanggil setiap render panel → jendela fps ini tidak dinilai
      NK = nilaiKota();
      const tampilBatang = ST.batang ? NK.map((n, c) => (n.s.ispu != null && n.tampil && n.nyala ? c : null)).filter((c) => c != null) : [];
      const amax = Math.max(150, ...tampilBatang.map((c) => NK[c].s.ispu));
      const alt = (RH_S + .05 - RH) / TINGGI_SUMBU * amax;   // garis tepi pulau tepat di atas permukaan provinsi studi
      const kunci = JSON.stringify([opsiWilayah(), tampilBatang.map((c) => [c, NK[c].s.ispu]), amax, ST.jejak]);
      if (kunci !== ST.kunci) {
        ST.kunci = kunci;
        const garis = altTepi === alt ? {} : { data: garisPulau(alt) };   // geometri garis hanya dikirim ulang bila tingginya berubah
        ch.setOption({
          series: [
            { id: "sumbu", type: "scatter3D", coordinateSystem: "geo3D", data: [[PUSAT[0], PUSAT[1], 0], [PUSAT[0], PUSAT[1], amax]], symbolSize: 0, itemStyle: { opacity: 0 }, silent: true },
            { id: "halo", type: "lines3D", coordinateSystem: "geo3D", polyline: true, silent: true, ...garis,
              lineStyle: { width: 5, color: "#5BC0DE", opacity: .16 } },
            { id: "jejak", type: "lines3D", coordinateSystem: "geo3D", polyline: true, silent: true, ...garis,
              effect: { show: ST.jejak && !mqKurang.matches, trailWidth: 2.4, trailLength: .09, trailColor: "#c9f4ff", trailOpacity: .95, period: 9 },
              lineStyle: { width: 1.2, color: "#5BC0DE", opacity: .6 } },
            { id: "batang", type: "bar3D", coordinateSystem: "geo3D", shading: "lambert", barSize: 2.3, bevelSize: .3, bevelSmoothness: 2, minHeight: .4, silent: true,
              data: tampilBatang.map((c) => { const k = kategori(NK[c].s.ispu); return { value: [KOTA[c].lon, KOTA[c].lat, NK[c].s.ispu],
                itemStyle: { color: k === "Berbahaya" ? "#3a3a3a" : campur(M.warna[k], "#ffffff", .18), opacity: .95 } }; }),
              label: { show: false } },
          ],
          geo3D: { regions: opsiWilayah() },
        });
        altTepi = alt;
        ST.amax = amax;
        hitungDunia();
      }
      isiKota();
      isiLegenda();
      isiKontrol();
      aturGeser();
      kotor = true;
    }

    // Opsi dasar (sekali)
    ch.setOption({
      backgroundColor: "rgba(0,0,0,0)",
      geo3D: {
        map: "indonesia3d", regionHeight: RH, boxWidth: 140, boxHeight: RH + TINGGI_SUMBU, shading: "lambert", environment: "none",
        groundPlane: { show: false }, label: { show: false }, silent: false,
        itemStyle: { color: NETRAL, borderWidth: 1, borderColor: "rgba(143,227,247,.75)" },
        emphasis: { label: { show: false } },
        light: { main: { color: "#bdf0ff", intensity: 1.45, alpha: 16, beta: 24, shadow: false }, ambient: { color: "#ffffff", intensity: .62 } },
        postEffect: { enable: false }, temporalSuperSampling: { enable: false },
        viewControl: { projection: "perspective", alpha: 84, beta: -26, distance: 330, center: [0, 0, 0], minAlpha: 22, maxAlpha: 85,
                       minBeta: -60, maxBeta: 60, minDistance: 16, maxDistance: 340, rotateMouseButton: "left", panMouseButton: "right",
                       damping: .82, rotateSensitivity: .8, zoomSensitivity: .9, autoRotate: false, animation: false },
      },
    });

    // ---- Proyeksi dunia → layar (matriks kamera ECharts-GL) ----
    let W_KOTA = [], W_BATANG = [], TITIK3 = KOTA.map(() => ({ x: -1e4, y: -1e4 }));
    function hitungDunia() {
      const k = cs();
      W_KOTA = KOTA.map((x) => { const w = k.dataToPoint([x.lon, x.lat, 0]); return [w[0], RH_S, w[2]]; });
      W_BATANG = KOTA.map((x, c) => (NK[c] && NK[c].s.ispu != null ? k.dataToPoint([x.lon, x.lat, NK[c].s.ispu]) : null));
    }
    function proyektor() {
      const k = cs(), cam = k.viewGL.camera, V = cam.viewMatrix.array, P = cam.projectionMatrix.array, vp = k.viewGL.viewport;
      return (p) => {
        const x = p[0], y = p[1], z = p[2];
        const ex = V[0] * x + V[4] * y + V[8] * z + V[12], ey = V[1] * x + V[5] * y + V[9] * z + V[13], ez = V[2] * x + V[6] * y + V[10] * z + V[14];
        const cx = P[0] * ex + P[4] * ey + P[8] * ez + P[12], cy = P[1] * ex + P[5] * ey + P[9] * ez + P[13], cw = P[3] * ex + P[7] * ey + P[11] * ez + P[15];
        return { x: vp.x + (cx / cw + 1) / 2 * vp.width, y: vp.y + (1 - cy / cw) / 2 * vp.height, w: cw };
      };
    }
    // Elips lantai (lingkaran berjari-jari r satuan dunia di sekitar w) → matriks CSS untuk elemen 200 × 200 px
    const matriksLantai = (pr, w, r) => {
      const c = pr(w), e = pr([w[0] + r, w[1], w[2]]), n = pr([w[0], w[1], w[2] + r]);
      return c.w <= 0 ? null : `matrix(${((e.x - c.x) / 100).toFixed(4)},${((e.y - c.y) / 100).toFixed(4)},${((n.x - c.x) / 100).toFixed(4)},${((n.y - c.y) / 100).toFixed(4)},${c.x.toFixed(1)},${c.y.toFixed(1)})`;
    };

    // ---- Penanda kota, label, kerucut, batang, sebaran ----
    function kotaTerpilih() {
      const k = S.popup || S.fokus?.kota || (S.view === "validasi" ? "Jakarta" : null) || (S.f.kota.size === 1 ? [...S.f.kota][0] : null);
      return k ? IDX[k] : null;
    }
    function isiKota() {
      const istimewa = (c) => KOTA[c].kota === S.popup || KOTA[c].kota === tercemar;
      const maksBhy = Math.max(1, ...NK.map((n) => n.bhy));
      NK.forEach((n, c) => {
        const el = elKota[c], k = KOTA[c];
        const ikon = ST.mode === "episode" ? (n.bhy > 0 ? IKON_PERINGATAN : "ti-check") : n.katI == null ? "ti-map-pin" : IKON_KAT[n.katI];
        const warna = ST.mode === "episode" ? (n.bhy > 0 ? "#E5484D" : "#3B4A6B") : n.warna;
        const teks = ST.mode === "episode" ? (n.p.n ? `${fmt(n.bhy, 0)} hari Berbahaya` : "tidak ada data") : n.teks;
        el.style.setProperty("--w", warna);
        el.style.setProperty("--t", ST.mode !== "episode" && n.katI != null && S.lapis !== "ts" ? M.teks_warna[KAT[n.katI]] : "#fff");
        el.querySelector(".p3-ikon .ti").className = "ti " + ikon;
        el.querySelector(".p3-lbl").innerHTML = `<b>${esc(k.kota)}</b> · ${esc(teks)}`;
        el.dataset.label = `Peta 3D · ${k.kota}`; el.dataset.value = teks;
        el.classList.toggle("berbahaya", ST.mode !== "episode" && n.katI === 4);
        el.classList.toggle("redup", !n.nyala || (ST.mode === "episode" && n.bhy === 0));
        el.classList.toggle("sembunyi", !n.tampil);
        el.classList.toggle("istimewa", istimewa(c));
        if (infoKota[c]) infoKota[c] = { ...infoKota[c], warna, r: innerWidth < 900 ? 8 : 11, teks: `${k.kota} · ${teks}` };
        // kerucut Peringatan: kota dengan hari ISPU > batas Berbahaya pada periode & kategori terpilih
        const kc = elKerucut[c], ada = n.bhy > 0 && n.tampil && ST.peringatan;
        kc.hidden = !ada;
        if (ada) {
          kc.dataset.hari = n.bhy;
          kc.style.setProperty("--fr", (n.bhy / maksBhy).toFixed(4));
          kc.querySelector(".p3-kc-hari").textContent = (ST.mode === "episode" ? `${k.kota} · ` : "") + `${fmt(n.bhy, 0)} hari`;
          kc.querySelector(".p3-kc-hari").dataset.label = `Kerucut · ${k.kota}`;
          kc.setAttribute("aria-label", `Peringatan ${k.kota}: ${fmt(n.bhy, 0)} hari ISPU di atas ${M.batas_bhy}`);
          kc.classList.toggle("redup", !n.nyala);
        }
        // batang (label nilai) & sebaran
        const bl = elBatang[c], adaB = ST.batang && n.s.ispu != null && n.tampil && n.nyala;
        bl.hidden = !adaB;
        if (adaB) { bl.innerHTML = `<span data-label="Batang · ${esc(k.kota)}" data-value="${fmt(n.s.ispu)}">${fmt(n.s.ispu)}</span>`; }
        const sb = elSebar[c], v = LAPIS[S.lapis].nilai(n.s), adaS = ST.sebaran && v != null && n.tampil;
        sb.hidden = !adaS;
        if (adaS) { sb.style.setProperty("--w", n.warna); sb.style.opacity = n.nyala ? 1 : .35; }
      });
      if (PX.kota != null && !NK[PX.kota].tampil) setDekat(null);
      labelPerlu = true;
    }

    let kotor = true, labelPerlu = true, tGerak = 0;
    function tata() {
      if (!W_KOTA.length) return;
      const pr = proyektor(), vp = cs().viewGL.viewport;
      W_KOTA.forEach((w, c) => {
        const t = pr(w), sembunyi = !NK[c] || !NK[c].tampil || t.w <= 0;
        TITIK3[c] = sembunyi ? { x: -1e4, y: -1e4 } : { x: t.x, y: t.y };
        elKota[c].style.transform = `translate(${t.x.toFixed(1)}px,${t.y.toFixed(1)}px)`;
        if (!elKerucut[c].hidden) {   // tinggi ∝ hari (maks. 20 satuan dunia), minimal 16 px agar 1 hari tetap terlihat
          const fr = +elKerucut[c].style.getPropertyValue("--fr"), puncak = pr([w[0], w[1] + 20 * fr, w[2]]), satu = pr([w[0] + 1, w[1], w[2]]);
          const tg = Math.max(16, t.y - puncak.y), lb = Math.min(34, Math.max(12, Math.abs(satu.x - t.x) * 2.2));
          const kc = elKerucut[c];
          kc.style.transform = `translate(${t.x.toFixed(1)}px,${t.y.toFixed(1)}px)`;
          kc.style.setProperty("--tg", tg.toFixed(1) + "px"); kc.style.setProperty("--lb", lb.toFixed(1) + "px");
        }
        if (!elBatang[c].hidden && W_BATANG[c]) { const b = pr(W_BATANG[c]); elBatang[c].style.transform = `translate(${b.x.toFixed(1)}px,${b.y.toFixed(1)}px)`; }
        if (!elSebar[c].hidden) {
          const v = LAPIS[S.lapis].nilai(NK[c].s), mx = Math.max(1e-9, ...NK.map((n) => LAPIS[S.lapis].nilai(n.s) ?? 0));
          const m = matriksLantai(pr, w, 4 + 8 * Math.sqrt(Math.max(v, 0) / mx));
          if (m) elSebar[c].style.transform = m;
        }
      });
      // cincin radar: kota terpilih → provinsi yang diklik → pulau terpilih → tengah Indonesia
      const kp = kotaTerpilih(), pulau = S.f.pulau.size === 1 ? [...S.f.pulau][0] : null;
      const boxR = ST.fokusLokal ? BBOX[ST.fokusLokal] : pulau ? gabungBox(GRUP_PROV[PULAU_PROV[KOTA.find((k) => k.pulau === pulau).provinsi]].map((p) => BBOX[p])) : BOX_INDONESIA;
      let wr, rr = 7;
      if (kp != null) wr = W_KOTA[kp];
      else {
        const p = cs().dataToPoint([(boxR[0] + boxR[2]) / 2, (boxR[1] + boxR[3]) / 2, 0]), q = cs().dataToPoint([boxR[2], boxR[1], 0]);
        wr = [p[0], RH_S, p[2]]; rr = Math.max(5, Math.min(30, .62 * Math.hypot(q[0] - p[0], q[2] - p[2])));
      }
      const m = matriksLantai(pr, wr, rr);
      radar.style.transform = m || "scale(0)";
      if (PX.kota != null) taruhSorot(PX.kota);
      PX.titik = true; PX.geser = true;
      if (mqHover.matches || PX.kota != null) minta();
      if (!kartuPeringatan.hidden && ST.kc != null) posisiPeringatan(ST.kc);
      tGerak = performance.now();
      void vp;
    }
    // Label: kota istimewa → nilai tertinggi dulu; disembunyikan bila menimpa label lain atau panel kaca (dihitung saat
    // kamera diam, bukan tiap frame)
    function aturLabel() {
      labelPerlu = false;
      const pr = wadah.getBoundingClientRect();
      const halang = [...document.querySelectorAll(".kaca:not([hidden]), .p3-kontrol")].filter((e) => e.offsetParent && !wadah.contains(e)).map((e) => e.getBoundingClientRect());
      const urut = KOTA.map((k, c) => c).filter((c) => NK[c] && NK[c].tampil)
        .sort((a, b) => (elKota[b].classList.contains("istimewa") - elKota[a].classList.contains("istimewa")) || (NK[b].nyala - NK[a].nyala)
          || ((LAPIS[S.lapis].nilai(NK[b].s) ?? -1) - (LAPIS[S.lapis].nilai(NK[a].s) ?? -1)));
      const pakai = [];
      const ikon = urut.map((c) => [c, elKota[c].querySelector(".p3-ikon").getBoundingClientRect()]);   // ikon kota lain juga penghalang
      elKerucut.forEach((k) => { if (!k.hidden) ikon.push([-1, k.querySelector(".p3-kc-hari").getBoundingClientRect()], [-1, k.querySelector(".p3-kc-tanda").getBoundingClientRect()]); });
      elBatang.forEach((b) => { if (!b.hidden && b.firstChild) ikon.push([-1, b.firstChild.getBoundingClientRect()]); });
      urut.forEach((c) => {
        const el = elKota[c], lbl = el.querySelector(".p3-lbl");
        el.classList.remove("tutup", "kiri");
        let r = lbl.getBoundingClientRect();
        const bentrok = (r) => r.left < pr.left + 4 || r.right > pr.right - 4 || r.top < pr.top + 4 || r.bottom > pr.bottom - 4
          || halang.some((h) => tabrak(r, h)) || pakai.some((h) => tabrak(r, h)) || ikon.some(([j, h]) => j !== c && tabrak(r, h));
        if (bentrok(r)) { el.classList.add("kiri"); r = lbl.getBoundingClientRect(); }
        const dobel = ST.mode === "episode" && !elKerucut[c].hidden;   // label kerucut sudah memuat "Kota · N hari"
        if (dobel || bentrok(r) || (el.classList.contains("redup") && !el.classList.contains("istimewa"))) { el.classList.remove("kiri"); el.classList.add("tutup"); return; }
        pakai.push(r);
      });
    }
    function taruhSorot(c) {
      if (c == null) return;
      const t = TITIK3[c];
      sorotEl.style.transform = `translate(${t.x.toFixed(1)}px,${t.y.toFixed(1)}px)`;
      elKota.forEach((e, i) => e.classList.toggle("dekat", i === c));
    }

    // ---- Kartu Peringatan ----
    function puncakKota(c) {
      const h = H[c]; let v = -1, iv = -1;
      for (let i = S.f.mulai; i <= S.f.selesai; i++) { if (S.f.kat[h.kat[i]] && h.ispu[i] > v) { v = h.ispu[i]; iv = i; } }
      return iv < 0 ? null : { v, tgl: tglISO(iv) };
    }
    function bukaPeringatan(c) {
      const k = KOTA[c], n = NK[c], pk = puncakKota(c), mulai = tglISO(S.f.mulai), selesai = tglISO(S.f.selesai);
      const ep = D.episode.filter((e) => e.kota === k.kota && e.selesai >= mulai && e.mulai <= selesai);
      ST.kc = c;
      kartuPeringatan.innerHTML = `<div class="p3-pr-kepala"><span class="p3-pr-ikon">!</span><div><b>Peringatan · ${esc(k.kota)}</b><small>${esc(k.provinsi)} · ${esc(k.pulau)}</small></div>
          <button class="bulat" data-tutup aria-label="Tutup"><i class="ti ti-x"></i></button></div>
        <div class="sk-baris"><span>Hari Berbahaya (ISPU &gt; ${M.batas_bhy})</span><b data-label="Peringatan · hari Berbahaya ${esc(k.kota)}" data-value="${fmt(n.bhy, 0)}">${fmt(n.bhy, 0)}</b><small>hari</small></div>
        ${pk ? `<div class="sk-baris"><span>ISPU harian tertinggi</span><b data-label="Peringatan · ISPU tertinggi ${esc(k.kota)}" data-value="${fmt(pk.v, 0)}">${fmt(pk.v, 0)}</b><small>${esc(tglId(pk.tgl))}</small></div>` : ""}
        <div class="sk-baris"><span>Episode ekstrem (ISPU &gt; ${M.ambang_ep})</span><b>${fmt(ep.length, 0)}</b><small>episode</small></div>
        <p class="p3-pr-cat">${esc(ringkasFilter())} · ${esc(M.label_cams)}. Sebagian nilai &gt; 500 hasil ekstrapolasi tabel ISPU.</p>
        <div class="p3-pr-aksi"><button class="tombol" data-detail>Detail kota</button></div>`;
      kartuPeringatan.hidden = false;
      kartuPeringatan.querySelector("[data-tutup]").addEventListener("click", tutupPeringatan);
      kartuPeringatan.querySelector("[data-detail]").addEventListener("click", () => { tutupPeringatan(); bukaPopup(k.kota, true); });
      posisiPeringatan(c);
    }
    function tutupPeringatan() { kartuPeringatan.hidden = true; ST.kc = null; }
    function posisiPeringatan(c) {
      const kc = elKerucut[c], lr = layar.getBoundingClientRect(), pr = wadah.getBoundingClientRect(), t = TITIK3[c];
      const tg = parseFloat(kc.style.getPropertyValue("--tg")) || 30, kw = kartuPeringatan.offsetWidth, kh = kartuPeringatan.offsetHeight;
      let x = pr.left + t.x + 22, y = pr.top + t.y - tg - kh / 2;
      if (x + kw > lr.right - 8) x = pr.left + t.x - 22 - kw;
      x = Math.min(Math.max(x, lr.left + 8), lr.right - 8 - kw); y = Math.min(Math.max(y, lr.top + 8), lr.bottom - 8 - kh);
      kartuPeringatan.style.left = (x - lr.left + layar.scrollLeft).toFixed(1) + "px";
      kartuPeringatan.style.top = (y - lr.top + layar.scrollTop).toFixed(1) + "px";
    }
    lapKerucut.addEventListener("click", (e) => { const b = e.target.closest(".p3-kc"); if (b) { e.stopPropagation(); bukaPeringatan(+b.dataset.c); } });

    // ---- Legenda (bisa diklik), kontrol ----
    function isiLegenda() {
      const lg = $("#legenda"), L_ = LAPIS[S.lapis];
      const mx = Math.max(1e-9, ...NK.map((n) => L_.nilai(n.s) ?? 0));
      const item = KAT.map((k, i) => `<button type="button" class="p3-lg" data-kat="${i}" aria-pressed="${!ST.sembunyi.has(i)}" title="Tampilkan/sembunyikan kota berkategori ${esc(k)}">
          <i class="p3-lg-ikon${i === 4 ? " berbahaya" : ""}" style="background:${M.warna[k]};color:${M.teks_warna[k]}"><i class="ti ${IKON_KAT[i]}"></i></i>${esc(k)}</button>`).join("")
        + `<button type="button" class="p3-lg" data-kat="peringatan" aria-pressed="${ST.peringatan}" title="Kerucut merah: hari ISPU > ${M.batas_bhy}; tinggi sebanding jumlah hari">
          <i class="p3-lg-ikon kerucut"><i class="ti ${IKON_PERINGATAN}"></i></i>Peringatan</button>`;
      const catatan = [];
      if (ST.mode === "episode") catatan.push(`Kerucut & provinsi merah: hari ISPU > ${M.batas_bhy} (Berbahaya) pada periode terpilih; tinggi ∝ jumlah hari (min. 16 px)`);
      else if (S.lapis === "ts") catatan.push(`Warna ikon: <span class="gradasi"></span> 0–${fmt(mx)}% hari tidak sehat`);
      else if (S.lapis === "pm25") catatan.push("Warna: kategori sub-indeks PM2.5");
      if (ST.batang) catatan.push("Batang: tinggi = rata-rata ISPU");
      if (ST.sebaran) catatan.push("<b>Lingkaran mewakili 16 titik kota, bukan interpolasi wilayah</b>");
      catatan.push(`<span class="p3-lg-garis"></span> Batas pulau (animasi dekoratif) · <span class="p3-lg-cincin"></span> lokasi terpilih (dekoratif) · provinsi gelap = tanpa data`);
      lg.innerHTML = `<div class="p3-lg-baris">${item}<span class="cams">${esc(M.label_cams)}</span></div><div class="p3-lg-cat">${catatan.join(" · ")}</div>`;
    }
    $("#legenda").addEventListener("click", (e) => {
      const b = e.target.closest(".p3-lg");
      if (!b) return;
      const k = b.dataset.kat;
      if (k === "peringatan") { ST.peringatan = !ST.peringatan; if (!ST.peringatan) tutupPeringatan(); }
      else { const i = +k; if (ST.sembunyi.has(i)) ST.sembunyi.delete(i); else ST.sembunyi.add(i); }
      gambar();
    });
    function isiKontrol() {
      const p = S.f.pulau.size === 1 ? [...S.f.pulau][0] : null;
      $(".p3-pulau-teks", pulauKontrol).textContent = p ?? "Semua pulau";
      $(".p3-pulau-menu", pulauKontrol).innerHTML = [["", "Semua pulau"], ...M.pulau.map((x) => [x, x])].map(([v, t]) =>
        `<button type="button" role="option" data-pulau="${esc(v)}" aria-selected="${(p ?? "") === v}">${esc(t)}${v ? `<small>${KOTA.filter((k) => k.pulau === v).length} kota</small>` : ""}</button>`).join("");
      modeKontrol.querySelectorAll("[data-mode]").forEach((b) => { const a = b.dataset.mode === ST.mode; b.classList.toggle("aktif", a); b.setAttribute("aria-pressed", a); });
      $("#lapis").querySelectorAll("[data-saklar]").forEach((b) => { const a = ST[b.dataset.saklar]; b.classList.toggle("aktif", a); b.setAttribute("aria-pressed", a); });
    }
    const tombolPulau = $(".p3-pulau-btn", pulauKontrol), menuPulau = $(".p3-pulau-menu", pulauKontrol);
    const bukaMenuPulau = (v) => { menuPulau.hidden = !v; tombolPulau.setAttribute("aria-expanded", v); };
    tombolPulau.addEventListener("click", () => bukaMenuPulau(menuPulau.hidden));
    menuPulau.addEventListener("click", (e) => {
      const b = e.target.closest("[data-pulau]");
      if (!b) return;
      bukaMenuPulau(false);
      ST.fokusLokal = null;
      ST.pulauMenu = !!b.dataset.pulau;
      tutupPopup();
      setPulau(b.dataset.pulau || null);   // filter pulau (panel ikut) + kamera ke pulau itu (lihatFilter)
    });
    document.addEventListener("click", (e) => { if (!menuPulau.hidden && !pulauKontrol.contains(e.target)) bukaMenuPulau(false); });
    modeKontrol.addEventListener("click", (e) => {
      const b = e.target.closest("button");
      if (!b) return;
      if (b.dataset.kembali != null) { kembali(); return; }
      setMode(b.dataset.mode, false);
    });
    function setMode(m, otomatis) {
      if (!m || m === ST.mode) return;
      ST.mode = m; ST.autoMode = otomatis;
      if (m === "episode") ST.peringatan = true;
      tutupPeringatan();
      gambarPeta();   // memanggil gambar() di akhir
    }
    $("#lapis").addEventListener("click", (e) => {
      const b = e.target.closest("[data-saklar]");
      if (!b) return;
      ST[b.dataset.saklar] = !ST[b.dataset.saklar];
      gambar();
    });
    kameraKontrol.addEventListener("click", (e) => {
      const b = e.target.closest("button"), c = ctl();
      if (!b || !c) return;
      interaksi();
      if (b.dataset.k === "semua") { ST.fokusLokal = null; terbang(BOX_INDONESIA); gambar(); return; }
      c.stopAllAnimation();
      if (b.dataset.k === "dekat" || b.dataset.k === "jauh") {
        const d = Math.min(c.maxDistance, Math.max(c.minDistance, c.getDistance() * (b.dataset.k === "dekat" ? .75 : 1.33)));
        animasi({ distance: d }, 420);
      } else {   // putar: 0° → 35° → −35° → 0°
        const bt = c.getBeta(), tuju = bt < -10 ? 0 : bt < 10 ? 35 : -35;
        animasi({ beta: tuju }, 1000);
      }
    });
    function kembali() {
      ST.fokusLokal = null;
      tutupPeringatan();
      if (S.popup) tutupPopup();
      if (S.fokus) aturFokus(null);
      if (ST.pulauMenu && S.f.pulau.size === 1) { ST.pulauMenu = false; setPulau(null); return; }   // setPulau → lihatFilter
      terbang(BOX_INDONESIA);
      gambar();
    }

    // ---- Kamera: geser optis ke area peta terlihat, terbang, ayunan ----
    const GES = { x: 0, y: 0, tx: 0, ty: 0 };
    let bebas = null;
    function areaBebas() {
      const r = wadah.getBoundingClientRect(), W = r.width, Hh = r.height;
      const pd = padding();
      let x0 = pd.tl[0], y0 = pd.tl[1], x1 = W - pd.br[0], y1 = Hh - pd.br[1];
      if (innerWidth >= 900) {
        const lg = $("#legenda").getBoundingClientRect();
        if (lg.height && lg.bottom - r.top < Hh / 2) y0 = Math.max(y0, lg.bottom - r.top + 8);
        const pop = $("#popup");
        if (!pop.hidden) x0 = Math.max(x0, pop.getBoundingClientRect().right - r.left + 16);
        const md = modeKontrol.getBoundingClientRect();
        if (md.height) y1 = Math.min(y1, md.top - r.top - 6);
      }
      if (x1 - x0 < 160) { x0 = 12; x1 = W - 12; }
      if (y1 - y0 < 120) { y0 = 12; y1 = Hh - 12; }
      return { W, H: Hh, x0, y0, x1, y1 };
    }
    function aturGeser(langsung) {
      bebas = areaBebas();
      GES.tx = 2 * ((bebas.x0 + bebas.x1) / 2) / bebas.W - 1;
      GES.ty = 1 - 2 * ((bebas.y0 + bebas.y1) / 2) / bebas.H;
      if (langsung) { GES.x = GES.tx; GES.y = GES.ty; perbaruiKamera(); }
    }
    function pasangGeserKamera() {
      const cam = cs().viewGL.camera;
      if (cam.__geser) return;
      const asli = cam.updateProjectionMatrix;
      cam.updateProjectionMatrix = function () { asli.call(this); const a = this.projectionMatrix.array; a[8] = -GES.x; a[9] = -GES.y; };
      cam.__geser = true;
    }
    function perbaruiKamera() { pasangGeserKamera(); const c = ctl(); if (c) { c._needsUpdate = true; c.update(); } }
    // jarak kamera terkecil agar kotak wilayah (lon/lat) muat di area bebas
    function jarakPas(box, alpha, beta, pusat) {
      const k = cs(), cam = k.viewGL.camera, f = 1 / Math.tan(cam.fov / 360 * Math.PI), asp = bebas.W / bebas.H;
      const a = alpha * Math.PI / 180, b = beta * Math.PI / 180, ca = Math.cos(a), sa = Math.sin(a), cb = Math.cos(b), sb = Math.sin(b);
      const kanan = [cb, 0, -sb], atas = [-sb * sa, ca, -cb * sa], blk = [sb * ca, sa, cb * ca];
      const mx = (box[0] + box[2]) / 2;
      const titik = [[box[0], box[1]], [box[2], box[1]], [box[0], box[3]], [box[2], box[3]], [mx, box[1]], [mx, box[3]]]
        .map(([x, y]) => { const w = k.dataToPoint([x, y, 0]); return [w[0], RH_S, w[2]]; });
      const muat = (D) => {
        const mata = [pusat[0] + D * blk[0], pusat[1] + D * blk[1], pusat[2] + D * blk[2]];
        return titik.every((p) => {
          const d = [p[0] - mata[0], p[1] - mata[1], p[2] - mata[2]];
          const vx = d[0] * kanan[0] + d[1] * kanan[1] + d[2] * kanan[2], vy = d[0] * atas[0] + d[1] * atas[1] + d[2] * atas[2], vz = d[0] * blk[0] + d[1] * blk[1] + d[2] * blk[2];
          if (vz >= -1) return false;
          const nx = f / asp * vx / -vz + GES.tx, ny = f * vy / -vz + GES.ty;
          const sx = (nx + 1) / 2 * bebas.W, sy = (1 - ny) / 2 * bebas.H;
          return sx >= bebas.x0 + 10 && sx <= bebas.x1 - 10 && sy >= bebas.y0 + 10 && sy <= bebas.y1 - 10;
        });
      };
      let lo = 10, hi = 420;
      if (!muat(hi)) return hi;
      for (let i = 0; i < 26; i++) { const m = (lo + hi) / 2; if (muat(m)) hi = m; else lo = m; }
      return hi;
    }
    let akhirInteraksi = performance.now(), tarik = false;
    const interaksi = () => { akhirInteraksi = performance.now(); };
    function animasi(target, dur) {
      const c = ctl();
      if (!c) return;
      c.stopAllAnimation();
      if (dur <= 0 || mqKurang.matches) {
        if (target.alpha != null) c.setAlpha(target.alpha);
        if (target.beta != null) c.setBeta(target.beta);
        if (target.distance != null) c.setDistance(target.distance);
        if (target.center) c.setCenter(target.center);
        c.update();
      } else c.animateTo({ ...target, duration: dur, easing: "cubicInOut" });
    }
    function terbang(box, opsi = {}) {
      if (!ctl()) return;
      aturGeser();
      const { alpha = ALPHA, beta = 0, dur = 1200, distMin = 0 } = opsi;
      const p = cs().dataToPoint([(box[0] + box[2]) / 2, (box[1] + box[3]) / 2, 0]), pusat = [p[0], RH_S, p[2]];
      const D = Math.min(ctl().maxDistance, Math.max(distMin, ctl().minDistance, jarakPas(box, alpha, beta, pusat)));
      interaksi();
      animasi({ alpha, beta, distance: D, center: pusat }, dur);
    }
    const boxBatas = (b) => [Math.min(b[0][1], b[1][1]), Math.min(b[0][0], b[1][0]), Math.max(b[0][1], b[1][1]), Math.max(b[0][0], b[1][0])];
    function lihat(batas) {
      ST.fokusLokal = null;
      const b = boxBatas(batas);
      terbang(batas === INDONESIA ? BOX_INDONESIA : b);
    }
    function lihatKota(d) {
      ST.fokusLokal = null;
      if (!d.length || d.length === KOTA.length) { terbang(BOX_INDONESIA); return; }
      const grup = [...new Set(d.map((c) => PULAU_PROV[KOTA[c].provinsi]))];
      const utuh = grup.every((g) => KOTA.every((k, c) => PULAU_PROV[k.provinsi] !== g || d.includes(c)));
      const prov = utuh ? grup.flatMap((g) => GRUP_PROV[g]) : d.map((c) => KOTA[c].provinsi);
      terbang(gabungBox(prov.map((p) => BBOX[p])), { distMin: DIST_KOTA, alpha: utuh ? ALPHA : ALPHA_DEKAT });
    }
    function terbangKota(c) { ST.fokusLokal = null; terbang(BBOX[KOTA[c].provinsi], { distMin: DIST_KOTA, alpha: ALPHA_DEKAT }); }

    // ---- Interaksi peta: klik kota / provinsi / area kosong ----
    // ECharts-GL tidak mengirim event klik untuk wilayah geo3D → dipilih sendiri: sinar kamera dipotongkan dengan bidang
    // atas lempengan (provinsi studi lebih tinggi, dicoba dulu), lalu titik-dalam-poligon pada GeoJSON.
    const dalamCincin = (x, y, r) => { let d = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const [xi, yi] = r[i], [xj, yj] = r[j]; if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) d = !d; } return d; };
    const dalamFitur = (f, x, y) => { const b = BBOX[f.properties.name]; return x >= b[0] && x <= b[2] && y >= b[1] && y <= b[3]
      && f.geometry.coordinates.some((poly) => dalamCincin(x, y, poly[0]) && !poly.slice(1).some((h) => dalamCincin(x, y, h))); };
    function wilayahDi(x, y) {   // x, y: piksel relatif #peta3d
      const k = cs(), cam = k.viewGL.camera, vp = k.viewGL.viewport, Pi = cam.invProjectionMatrix.array, Wm = cam.worldTransform.array;
      const nx = (x - vp.x) / vp.width * 2 - 1, ny = 1 - (y - vp.y) / vp.height * 2;
      const ke = (z) => {   // ndc → dunia
        const v = [nx, ny, z, 1], a = [0, 0, 0, 0], b = [0, 0, 0, 0];
        for (let i = 0; i < 4; i++) a[i] = Pi[i] * v[0] + Pi[4 + i] * v[1] + Pi[8 + i] * v[2] + Pi[12 + i] * v[3];
        for (let i = 0; i < 4; i++) b[i] = Wm[i] * a[0] + Wm[4 + i] * a[1] + Wm[8 + i] * a[2] + Wm[12 + i] * a[3];
        return [b[0] / b[3], b[1] / b[3], b[2] / b[3]];
      };
      const o = ke(-1), u = ke(1), d = [u[0] - o[0], u[1] - o[1], u[2] - o[2]];
      if (Math.abs(d[1]) < 1e-9) return null;
      for (const [hh, studi] of [[RH_S, true], [RH, false]]) {
        const t = (hh - o[1]) / d[1];
        if (t < 0) continue;
        // dunia → lon/lat: pemetaan geo3D linear per sumbu (Geo3D.pointToData belum diimplementasikan ECharts-GL)
        const a = k.dataToPoint([100, 0, 0]), b = k.dataToPoint([101, 1, 0]);
        const ll = [100 + (o[0] + t * d[0] - a[0]) / (b[0] - a[0]), (o[2] + t * d[2] - a[2]) / (b[2] - a[2])];
        const f = FITUR.find((f) => (KOTA_PROV[f.properties.name] != null) === studi && dalamFitur(f, ll[0], ll[1]));
        if (f) return f.properties.name;
      }
      return null;
    }
    let turun = null;
    wadah.addEventListener("pointerdown", (e) => { turun = { x: e.clientX, y: e.clientY, t: performance.now() }; tarik = true; interaksi(); }, true);
    window.addEventListener("pointerup", () => { tarik = false; }, true);
    wadah.addEventListener("wheel", interaksi, { passive: true, capture: true });
    wadah.addEventListener("pointermove", interaksi, { passive: true, capture: true });
    wadah.addEventListener("click", (e) => {
      if (e.target.closest(".p3-kc")) return;
      const geser = turun ? Math.hypot(e.clientX - turun.x, e.clientY - turun.y) : 0;
      if (geser > 6) return;   // akhir seret-putar, bukan klik
      const r = wadah.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
      tutupPeringatan();
      if (!mqHover.matches) {   // sentuh: ketuk dekat kota = jabarkan label, ketuk lagi = popup (sama dengan peta 2D)
        const c = kotaTerdekat(x, y, 44);
        if (c != null) { if (c === PX.kota) bukaPopup(KOTA[c].kota, true); else setDekat(c); return; }
        setDekat(null);
      } else if (PX.kota != null) { klikKota(PX.kota); return; }
      const nama = wilayahDi(x, y);
      if (nama) { klikProvinsi(nama); return; }
      tutupPopup(); aturFokus(null);
    });
    function klikKota(c) {
      const k = KOTA[c].kota;
      if (S.f.kota.has(k)) { if (S.fokus?.kota !== k) aturFokus({ kota: k }); }
      else toast(`${k} di luar filter: detail tetap dibuka, tetapi tidak difokuskan.`);
      bukaPopup(k, true);
    }
    function klikProvinsi(nama) {
      const c = KOTA_PROV[nama];
      if (c != null) { klikKota(c); return; }
      tutupPopup();
      if (S.fokus) aturFokus(null);
      ST.fokusLokal = nama;
      toast(`${nama} bukan lokasi studi — tidak ada data ISPU untuk provinsi ini.`);
      terbang(BBOX[nama], { distMin: DIST_KOTA, alpha: ALPHA_DEKAT });
      gambar();
    }

    // ---- Lingkar animasi: ayunan kamera saat diam, fps, geser optis halus, tata ulang HTML ----
    let tAkhir = performance.now(), arahAyun = 1, fpsN = 0, fpsT = 0, fpsPanjang = false, fpsRendah = 0, fps = null, tSibuk = 0;
    const RIWAYAT_FPS = [];
    function turunkanEfek() {
      ST.tingkat++;
      if (ST.tingkat === 1) { ST.jejak = false; gambar(); }                                     // jejak garis berhenti
      if (ST.tingkat >= 2) document.documentElement.classList.add("p3-hemat");                    // ayunan, denyut & blur panel off
      console.info(`Peta 3D: fps ${fps?.toFixed(0)} < 40 → efek dikurangi (tingkat ${ST.tingkat})`);
    }
    function detak(t) {
      requestAnimationFrame(detak);
      const dt = t - tAkhir; tAkhir = t;
      const c = ctl();
      if (!c) return;
      // fps per jendela 2 detik. Jendela diabaikan bila ada frame > 300 ms, kamera sedang terbang, atau panel baru
      // dirender (beban sesaat, bukan beban peta). Efek dikurangi setelah 3 jendela berturut-turut < 40 fps.
      if (!document.hidden) {
        fpsN++; fpsT += dt;
        if (dt > 300 || c._isAnimating() || t - tSibuk < 600) fpsPanjang = true;
        if (fpsT >= 2000) {
          if (!fpsPanjang) {
            fps = 1000 * fpsN / fpsT; RIWAYAT_FPS.push(+fps.toFixed(1)); if (RIWAYAT_FPS.length > 30) RIWAYAT_FPS.shift();
            fpsRendah = fps < 40 ? fpsRendah + 1 : 0;
            if (fpsRendah >= 3 && ST.tingkat < 2 && PX.siap) { fpsRendah = 0; turunkanEfek(); }
          }
          fpsN = 0; fpsT = 0; fpsPanjang = false;
        }
      }
      if (Math.abs(GES.tx - GES.x) > 1e-4 || Math.abs(GES.ty - GES.y) > 1e-4) {
        const k = Math.min(1, Math.max(dt, 0) / 220);
        GES.x += (GES.tx - GES.x) * k; GES.y += (GES.ty - GES.y) * k;
        if (Math.abs(GES.tx - GES.x) < 2e-4) GES.x = GES.tx;
        if (Math.abs(GES.ty - GES.y) < 2e-4) GES.y = GES.ty;
        perbaruiKamera();
      }
      if (!mqKurang.matches && ST.tingkat < 2 && !tarik && t - akhirInteraksi > 7000 && !c._isAnimating() && PX.kota == null) {
        const b = c.getBeta();
        if (b > AYUN) arahAyun = -1; else if (b < -AYUN) arahAyun = 1;
        c.setBeta(b + arahAyun * .8 * Math.min(dt, 50) / 1000);
      }
      cekKamera();
      if (labelPerlu || (tGerak && t - tGerak > 160 && !c._isAnimating())) { tGerak = 0; aturLabel(); }
    }
    // kamera berubah (seret, zoom, animasi, ayunan)? → bandingkan matriks view & proyeksi dengan pemeriksaan sebelumnya.
    // Dipanggil juga dari frame zrender (setelah kontrol orbit memperbarui kamera) supaya HTML tidak tertinggal satu frame.
    function cekKamera() {
      const k = cs();
      if (!k) return;
      const cam = k.viewGL.camera, V = cam.viewMatrix.array, Pm = cam.projectionMatrix.array, vp = k.viewGL.viewport;
      const tanda = V[0] + 3 * V[2] + 5 * V[6] + 7 * V[12] + 11 * V[13] + 13 * V[14] + 17 * Pm[0] + 19 * Pm[5] + 23 * Pm[8] + 29 * Pm[9] + 31 * vp.width + 37 * vp.height;
      if (tanda !== tandaKamera) { tandaKamera = tanda; kotor = true; }
      if (kotor) { kotor = false; tata(); }
    }
    let tandaKamera = 0;
    ch.getZr().animation.on("frame", cekKamera);

    function mulai() {
      pasangGeserKamera();
      aturGeser(true);
      if (mqKurang.matches) terbang(BOX_INDONESIA, { dur: 0 });
      else {   // terbang masuk ±2 detik dari atas
        const c = ctl(), p = cs().dataToPoint([PUSAT[0], PUSAT[1], 0]);
        c.setAlpha(84); c.setBeta(-26); c.setDistance(330); c.setCenter([p[0], RH_S, p[2]]); c.update();
        terbang(BOX_INDONESIA, { dur: 2000 });
      }
      requestAnimationFrame(detak);
      // setelah animasi masuk panel selesai: area bebas final
      setTimeout(() => { aturGeser(); labelPerlu = true; }, 950);
    }
    function ukurUlang() { ch.resize(); hitungDunia(); aturGeser(true); kotor = true; labelPerlu = true; }
    function gantiView(v, lama) {
      if (v === "waktu") setMode("episode", true);
      else if (lama === "waktu" && ST.autoMode) setMode("udara", false);
    }

    if (statKota.length) gambar();   // biasanya belum: render() pertama (bagian Mulai) memanggil gambarPeta → gambar()
    return {
      aktif: true, ch, sorotEl, gambar, titik: () => TITIK3, taruhSorot, lihat, lihatKota, terbangKota, mulai, ukurUlang, gantiView,
      setMode, kembali, terbang, wilayahDi, turunkanEfek, BOX_INDONESIA, BBOX, ST, NK: () => NK,
      status: () => ({ fps, riwayatFps: RIWAYAT_FPS.slice(), tingkat: ST.tingkat, mode: ST.mode, alpha: ctl()?.getAlpha(), beta: ctl()?.getBeta(),
                       distance: ctl()?.getDistance(), geser: [GES.x, GES.y], bebas, animasi: ctl()?._isAnimating() }),
      kerucut: () => elKerucut.map((e, c) => (e.hidden ? null : { kota: KOTA[c].kota, hari: +e.dataset.hari })).filter(Boolean),
    };
  }
