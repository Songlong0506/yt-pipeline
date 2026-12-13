// Bản vẽ dùng chung — tập "AI vẽ ảnh bằng cách nào? (diffusion)".
// Ẩn dụ chủ đạo: KHUNG ẢNH chứa hoặc NHIỄU (tĩnh điện hạt) hoặc CON MÈO đang hiện dần.
//   nhiễu  = hạt xám lấm tấm (trung tính)      ·  con mèo / ảnh thật = --acc2 (ngọc)
//   câu chữ (prompt) lái ngòi bút = --acc (cam) ·  seed / khái niệm phụ = --acc3 (tím)
// Mỗi cảnh có <svg id="art"> phủ kín khung: 160×90 ở 16:9, 90×160 ở 9:16 (1 đơn vị ≈ 1.1vmin).
// Nhãn chữ là thẻ HTML đặt theo toạ độ SVG (M.place) để dùng font + V.show.
window.M = (function () {
  const NS = "http://www.w3.org/2000/svg";
  const INK = "var(--stroke)";
  const W = V.portrait ? 90 : 160, H = V.portrait ? 160 : 90;
  let clipSeq = 0;

  function mk(tag, attrs, parent) {
    const el = document.createElementNS(NS, tag);
    for (const k in attrs) {
      if (k === "style") el.setAttribute("style", attrs[k]);
      else el.setAttribute(k, attrs[k]);
    }
    el.style.transformBox = "fill-box";
    el.style.transformOrigin = "center";
    if (parent) parent.appendChild(el);
    return el;
  }

  function art() {
    const svg = document.getElementById("art");
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    return svg;
  }

  function place(el, x, y) {
    el = typeof el === "string" ? document.querySelector(el) : el;
    el.style.position = "absolute";
    el.style.left = (x / W * 100) + "%";
    el.style.top = (y / H * 100) + "%";
    el.style.transform = "translate(-50%, -50%)";
    return el;
  }

  function shift(g, dx, dy, rot = 0) {
    g.setAttribute("transform", `translate(${dx.toFixed(3)} ${dy.toFixed(3)})` + (rot ? ` rotate(${rot.toFixed(2)})` : ""));
  }

  function defs(svg) {
    let d = svg.querySelector("defs");
    if (!d) d = mk("defs", {}, svg);
    return d;
  }

  /** KHUNG ẢNH: viền mực + nền tối bên trong (như màn hình). Trả về { group, inner (đã cắt), x,y,w,h, cx,cy }. */
  function frame(svg, x, y, w, h, opts = {}) {
    const o = Object.assign({ r: 1.6 }, opts);
    const g = mk("g", {}, svg);
    mk("rect", { x: x - 1.6, y: y - 1.6, width: w + 3.2, height: h + 3.2, rx: o.r + 0.8,
      fill: "var(--surface)", stroke: INK, "stroke-width": 0.9, style: "filter:none" }, g);
    const id = "clip" + (clipSeq++);
    const cp = mk("clipPath", { id }, defs(svg));
    mk("rect", { x, y, width: w, height: h, rx: o.r }, cp);
    const inner = mk("g", { "clip-path": `url(#${id})` }, g);
    mk("rect", { x, y, width: w, height: h, rx: o.r, fill: "#17140f" }, inner);
    return { group: g, inner, x, y, w, h, cx: x + w / 2, cy: y + h / 2, clipId: id };
  }

  /** NHIỄU: hạt lấm tấm phủ kín vùng (x,y,w,h). Tất định theo seed. Trả về <g> (chỉnh opacity để đổi độ nhiễu). */
  function noise(parent, x, y, w, h, opts = {}) {
    const o = Object.assign({ n: 230, seed: 7, color: null, r: 0.78 }, opts);
    const g = mk("g", {}, parent);
    const rnd = V.rand(o.seed);
    for (let i = 0; i < o.n; i++) {
      const px = x + rnd() * w, py = y + rnd() * h, light = rnd(), rr = o.r * (0.55 + rnd() * 0.85);
      let fill;
      if (o.color && rnd() > 0.82) fill = o.color;
      else { const v = Math.round(70 + light * 175); fill = `rgb(${v},${v},${v})`; }
      mk("circle", { cx: px, cy: py, r: rr, fill, opacity: (0.45 + light * 0.55).toFixed(2) }, g);
    }
    return g;
  }

  /** Lưới "điểm ảnh": các ô vuông (gợi pixel). */
  function grid(parent, x, y, w, h, cols, rows, opts = {}) {
    const o = Object.assign({ stroke: "rgba(255,255,255,.22)", sw: 0.25 }, opts);
    const g = mk("g", {}, parent);
    for (let i = 1; i < cols; i++) mk("line", { x1: x + w * i / cols, y1: y, x2: x + w * i / cols, y2: y + h, stroke: o.stroke, "stroke-width": o.sw }, g);
    for (let j = 1; j < rows; j++) mk("line", { x1: x, y1: y + h * j / rows, x2: x + w, y2: y + h * j / rows, stroke: o.stroke, "stroke-width": o.sw }, g);
    return g;
  }

  /** CON MÈO (vẽ SVG). cx,cy tâm · s tỉ lệ. opts.helmet = đội mũ phi hành gia. Màu nhấn opts.fill (mặc định ngọc). */
  function cat(parent, cx, cy, s, opts = {}) {
    const o = Object.assign({ helmet: false, fill: "var(--acc2)" }, opts);
    const g = mk("g", {}, parent);
    const face = `color-mix(in srgb, ${o.fill} 30%, var(--surface))`;
    mk("path", { d: "M-11 -7 L-14.5 -18 L-3.5 -11 Z", fill: face, stroke: INK, "stroke-width": 0.6 }, g);
    mk("path", { d: "M11 -7 L14.5 -18 L3.5 -11 Z", fill: face, stroke: INK, "stroke-width": 0.6 }, g);
    mk("path", { d: "M-10 -8.5 L-11.8 -15 L-5.6 -11 Z", fill: o.fill, opacity: 0.5 }, g);
    mk("path", { d: "M10 -8.5 L11.8 -15 L5.6 -11 Z", fill: o.fill, opacity: 0.5 }, g);
    mk("ellipse", { cx: 0, cy: 0, rx: 13, ry: 11.5, fill: face, stroke: INK, "stroke-width": 0.75 }, g);
    [[-5, -1], [5, -1]].forEach(([ex, ey]) => {
      mk("ellipse", { cx: ex, cy: ey, rx: 2.2, ry: 3, fill: "#2a241d" }, g);
      mk("circle", { cx: ex - 0.7, cy: ey - 1.1, r: 0.8, fill: "#fff8ec" }, g);
    });
    mk("path", { d: "M-1.7 3 L1.7 3 L0 4.9 Z", fill: o.fill, stroke: INK, "stroke-width": 0.4 }, g);
    mk("path", { d: "M0 4.9 Q-2.5 6.8 -4.2 5.3 M0 4.9 Q2.5 6.8 4.2 5.3", fill: "none", stroke: INK, "stroke-width": 0.5, "stroke-linecap": "round" }, g);
    mk("path", { d: "M-6 2 L-13.5 1 M-6 3.6 L-13 4.6 M6 2 L13.5 1 M6 3.6 L13 4.6", stroke: INK, "stroke-width": 0.4, "stroke-linecap": "round", fill: "none" }, g);
    if (o.helmet) {
      mk("circle", { cx: 0, cy: -1, r: 17.5, fill: "color-mix(in srgb, var(--acc3) 12%, transparent)", stroke: "var(--acc3)", "stroke-width": 0.85 }, g);
      mk("path", { d: "M-10 -11 Q-1 -18 11 -9", fill: "none", stroke: "#fff8ec", "stroke-width": 1, "stroke-linecap": "round", opacity: 0.65 }, g);
      mk("rect", { x: -1.2, y: -20.5, width: 2.4, height: 3.2, rx: 0.6, fill: "var(--acc3)" }, g);
      mk("circle", { cx: 0, cy: -21.5, r: 1.5, fill: "var(--acc)" }, g);
    }
    g.setAttribute("transform", `translate(${cx} ${cy}) scale(${s})`);
    return g;
  }

  /** MÁY (bộ não/chip): hộp bo góc với hoạ tiết chip. Trả về { group, cx, cy, w, h }. */
  function machine(parent, cx, cy, w, h, opts = {}) {
    const o = Object.assign({ color: "var(--acc3)" }, opts);
    const g = mk("g", {}, parent);
    const x = cx - w / 2, y = cy - h / 2;
    mk("rect", { x, y, width: w, height: h, rx: 2.4, style: `fill: color-mix(in srgb, ${o.color} 16%, var(--surface))`, stroke: INK, "stroke-width": 0.9 }, g);
    // chân chip
    for (let i = 0; i < 4; i++) {
      const fx = x + w * (0.22 + i * 0.19);
      mk("line", { x1: fx, y1: y, x2: fx, y2: y - 2.4, stroke: INK, "stroke-width": 0.7, "stroke-linecap": "round" }, g);
      mk("line", { x1: fx, y1: y + h, x2: fx, y2: y + h + 2.4, stroke: INK, "stroke-width": 0.7, "stroke-linecap": "round" }, g);
    }
    // lõi chip
    const ir = Math.min(w, h) * 0.26;
    mk("rect", { x: cx - ir, y: cy - ir, width: ir * 2, height: ir * 2, rx: 1.2, fill: "none", stroke: o.color, "stroke-width": 0.8 }, g);
    mk("circle", { cx, cy, r: ir * 0.4, style: `fill:${o.color}` }, g);
    return { group: g, cx, cy, w, h };
  }

  /** Mũi tên đơn giản giữa (x1,y1)→(x2,y2). Trả về <path> (dùng V.draw để vẽ dần). */
  function arrow(parent, x1, y1, x2, y2, opts = {}) {
    const o = Object.assign({ color: "var(--acc)", sw: 0.8, curve: 0 }, opts);
    const mx = (x1 + x2) / 2, my = (y1 + y2) / 2 - o.curve;
    const ang = Math.atan2(y2 - my, x2 - mx);
    const ah = 2.2;
    const g = mk("g", {}, parent);
    const p = mk("path", { d: `M${x1} ${y1} Q${mx} ${my} ${x2} ${y2}`, fill: "none", stroke: o.color, "stroke-width": o.sw, "stroke-linecap": "round" }, g);
    mk("path", { d: `M${x2} ${y2} L${x2 - ah * Math.cos(ang - 0.5)} ${y2 - ah * Math.sin(ang - 0.5)} M${x2} ${y2} L${x2 - ah * Math.cos(ang + 0.5)} ${y2 - ah * Math.sin(ang + 0.5)}`,
      fill: "none", stroke: o.color, "stroke-width": o.sw, "stroke-linecap": "round" }, g);
    g.__path = p;
    return g;
  }

  return { NS, W, H, INK, mk, art, place, shift, defs, frame, noise, grid, cat, machine, arrow };
})();
