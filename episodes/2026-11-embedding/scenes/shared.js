// Bản đồ ý nghĩa dùng chung cho các cảnh 05, 08, 09, 11, 12 (và tham chiếu ở 19).
// Giữ TOẠ ĐỘ cố định để cùng một từ luôn nằm đúng một chỗ qua các cảnh.
// Nạp SAU templates/lib.js. viewBox chuẩn: 0 0 130 100.

window.MAP = {
  // ba vùng nghĩa, mỗi vùng một màu thương hiệu
  clusters: {
    xe:   { color: "var(--acc)",  label: "xe cộ",    lx: 24, ly: 22 },
    trai: { color: "var(--acc2)", label: "trái cây", lx: 108, ly: 12 },
    con:  { color: "var(--acc3)", label: "con vật",  lx: 74, ly: 98 },
  },
  // từng từ: toạ độ, cụm, nhãn hiển thị, và vị trí đặt nhãn chữ (ldx/ldy, anchor)
  words: {
    oto:   { x: 33, y: 47, c: "xe",   t: "ô tô",      ldx: -3, ldy: 8,  a: "middle" },
    xehoi: { x: 38, y: 42, c: "xe",   t: "xe hơi",    ldx: 4,  ldy: -5, a: "middle" },
    xemay: { x: 49, y: 55, c: "xe",   t: "xe máy",    ldx: 0,  ldy: 8,  a: "middle" },
    xetai: { x: 24, y: 37, c: "xe",   t: "xe tải",    ldx: -2, ldy: -5, a: "middle" },
    chuoi: { x: 101, y: 34, c: "trai", t: "quả chuối", ldx: 0,  ldy: 9,  a: "middle" },
    xoai:  { x: 111, y: 27, c: "trai", t: "xoài",      ldx: 7,  ldy: 2,  a: "start" },
    camtr: { x: 95,  y: 23, c: "trai", t: "cam",       ldx: -6, ldy: 0,  a: "end" },
    tao:   { x: 107, y: 40, c: "trai", t: "táo",       ldx: 7,  ldy: 2,  a: "start" },
    cho:   { x: 72,  y: 80, c: "con",  t: "chó",       ldx: -6, ldy: 1,  a: "end" },
    meo:   { x: 80,  y: 75, c: "con",  t: "mèo",       ldx: 6,  ldy: 1,  a: "start" },
    chim:  { x: 65,  y: 85, c: "con",  t: "chim",      ldx: -6, ldy: 1,  a: "end" },
  },
};

// Hình bình hành cho phép loại suy vua − đàn ông + đàn bà ≈ nữ hoàng (cảnh 16, 17).
// viewBox chuẩn: 0 0 100 100, gốc toạ độ O ở góc dưới-trái.
window.ANALOGY = {
  O: { x: 12, y: 90 },
  pts: {
    dan_ong:  { x: 34, y: 64, t: "đàn ông",  c: "var(--acc3)" },
    dan_ba:   { x: 34, y: 28, t: "đàn bà",   c: "var(--acc3)" },
    vua:      { x: 80, y: 64, t: "vua",      c: "var(--acc)" },
    nu_hoang: { x: 80, y: 28, t: "nữ hoàng", c: "var(--acc2)" },
  },
};

const MAP_NS = "http://www.w3.org/2000/svg";
window.mkSVG = function (tag, attrs) {
  const el = document.createElementNS(MAP_NS, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
  el.style.transformBox = "fill-box";
  el.style.transformOrigin = "center";
  return el;
};

/**
 * Dựng bản đồ vào <svg viewBox="0 0 130 100">.
 * opts: { dots:[tên...], halos:[cụm...], regions:[cụm...], r:2.4, labels:true }
 * Trả về { dot:{tên:{g,circle,text}}, halo:{cụm:el}, region:{cụm:text} }.
 */
window.buildMap = function (svg, opts = {}) {
  const o = Object.assign({ dots: Object.keys(MAP.words), halos: [], regions: [], r: 2.4, labels: true }, opts);
  const out = { dot: {}, halo: {}, region: {} };

  o.halos.forEach((ck) => {
    const ws = Object.values(MAP.words).filter((w) => w.c === ck && o.dots.includes(keyOf(w)));
    if (!ws.length) return;
    const xs = ws.map((w) => w.x), ys = ws.map((w) => w.y);
    const cx = (Math.min(...xs) + Math.max(...xs)) / 2, cy = (Math.min(...ys) + Math.max(...ys)) / 2;
    const rx = (Math.max(...xs) - Math.min(...xs)) / 2 + 9, ry = (Math.max(...ys) - Math.min(...ys)) / 2 + 9;
    const c = MAP.clusters[ck];
    const h = mkSVG("ellipse", { cx, cy, rx, ry, fill: c.color, "fill-opacity": 0.08,
      stroke: c.color, "stroke-opacity": 0.45, "stroke-width": 0.45, "stroke-dasharray": "1.6 1.2" });
    svg.appendChild(h); out.halo[ck] = h;
  });

  o.dots.forEach((name) => {
    const w = MAP.words[name];
    if (!w) return;
    const g = mkSVG("g", {});
    const col = MAP.clusters[w.c].color;
    const circle = mkSVG("circle", { cx: w.x, cy: w.y, r: o.r, fill: col, stroke: "var(--bg)", "stroke-width": 0.7 });
    g.appendChild(circle);
    let text = null;
    if (o.labels) {
      text = mkSVG("text", { x: w.x + w.ldx, y: w.y + w.ldy, "text-anchor": w.a, fill: "var(--ink)",
        "font-size": 4.1, "font-weight": 700, "font-family": "Be Vietnam Pro, sans-serif" });
      text.textContent = w.t;
      g.appendChild(text);
    }
    svg.appendChild(g);
    out.dot[name] = { g, circle, text };
  });

  o.regions.forEach((ck) => {
    const c = MAP.clusters[ck];
    const tt = mkSVG("text", { x: c.lx, y: c.ly, "text-anchor": "middle", fill: c.color,
      "font-size": 5.2, "font-weight": 800, "font-family": "Be Vietnam Pro, sans-serif" });
    tt.textContent = c.label;
    svg.appendChild(tt); out.region[ck] = tt;
  });

  return out;
  function keyOf(w) { return Object.keys(MAP.words).find((k) => MAP.words[k] === w); }
};
