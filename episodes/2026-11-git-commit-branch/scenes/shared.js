// Bản vẽ dùng chung của tập "Git: commit, branch thực ra là gì".
// Ẩn dụ chủ đạo: COMMIT = tấm ảnh polaroid chụp cả dự án; mũi tên "cha" chỉ NGƯỢC từ ảnh mới về ảnh trước.
// BRANCH = nhãn dán (main cam, testing tím, feature ngọc) dán ở góc ảnh; HEAD = biển ghim "bạn đang ở đây".
// Bên trong ảnh: tròn = commit, tam giác = tree, vuông = blob (quy ước của blog GitHub).
// Mỗi cảnh có <svg id="art"> phủ kín khung: 160×90 đơn vị ở 16:9, 90×160 ở 9:16 (1 đơn vị ≈ 1.1vmin).
window.G = (function () {
  const NS = "http://www.w3.org/2000/svg";
  const INK = "var(--stroke)";
  const W = V.portrait ? 90 : 160, H = V.portrait ? 160 : 90;
  const C = {
    main: "var(--acc)", testing: "var(--acc3)", feature: "var(--acc2)",
    commit: "var(--acc)", tree: "var(--acc3)", blob: "var(--acc2)",
  };

  const css = document.createElement("style");
  css.textContent = `
    #art { position: absolute; inset: 0; width: 100%; height: 100%; overflow: visible; }
    .lbl { font-family: var(--head); font-size: 4.2vmin; line-height: 1.15; padding: 1vmin 2.2vmin; white-space: nowrap;
           background: var(--surface); color: var(--ink); border: .35vmin solid var(--stroke); border-radius: .8vmin;
           box-shadow: var(--shadow, none); }
    .lbl.big { font-size: 5.4vmin; }
    .lbl.sm { font-size: 3.4vmin; padding: .7vmin 1.6vmin; }
    .lbl.acc { border-color: var(--acc); color: var(--acc); }
    .lbl.acc2 { border-color: var(--acc2); color: var(--acc2); }
    .lbl.acc3 { border-color: var(--acc3); color: var(--acc3); }
    .lbl.warn { border-color: var(--warn); color: var(--warn); }
    .lbl.ok { border-color: var(--ok); color: var(--ok); }
    .chp { font-family: var(--font); font-size: 3.2vmin; font-weight: 700; padding: .6vmin 1.6vmin; white-space: nowrap;
           border-radius: 99vmin; background: var(--surface); border: .3vmin solid var(--stroke); color: var(--ink); }
    .chp.acc { background: var(--acc); color: var(--surface); border-color: var(--stroke); }
    .chp.acc2 { background: var(--acc2); color: var(--surface); }
    .chp.acc3 { background: var(--acc3); color: var(--surface); }
    .chp.warn { background: var(--warn); color: var(--surface); }
    .chp.ok { background: var(--ok); color: var(--surface); }
    .chp.dim { color: var(--dim); }
    .mono { font-family: var(--mono); }
  `;
  document.head.appendChild(css);

  function mk(tag, attrs, parent) {
    const el = document.createElementNS(NS, tag);
    for (const k in attrs) {
      if (k === "text") el.textContent = attrs[k];
      else el.setAttribute(k, attrs[k]);
    }
    el.style.transformBox = "fill-box";
    el.style.transformOrigin = "center";
    if (parent) parent.appendChild(el);
    return el;
  }
  /** Nhóm toạ độ cục bộ (transform của SVG, gốc 0 0) — không dùng helper V.* trên nhóm này. */
  function local(parent, x, y, s = 1, rot = 0) {
    const g = document.createElementNS(NS, "g");
    g.setAttribute("transform", `translate(${x} ${y}) scale(${s})` + (rot ? ` rotate(${rot})` : ""));
    parent.appendChild(g);
    return g;
  }
  function setLocal(g, x, y, s = 1, rot = 0) {
    g.setAttribute("transform", `translate(${x.toFixed(3)} ${y.toFixed(3)}) scale(${s.toFixed(4)})` + (rot ? ` rotate(${rot.toFixed(2)})` : ""));
  }

  function art() {
    const svg = document.getElementById("art");
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    return svg;
  }
  /** Đặt thẻ HTML tại toạ độ SVG (x, y) — tâm thẻ nằm đúng điểm đó. */
  function place(el, x, y) {
    el = typeof el === "string" ? document.querySelector(el) : el;
    el.style.position = "absolute";
    el.style.left = (x / W * 100) + "%";
    el.style.top = (y / H * 100) + "%";
    el.style.transform = "translate(-50%, -50%)";
    return el;
  }
  /** Dịch một nhóm (thuộc tính transform — cộng dồn với translate/scale CSS của V.show). */
  function shift(g, dx, dy, rot = 0) {
    g.setAttribute("transform", `translate(${dx.toFixed(3)} ${dy.toFixed(3)})` + (rot ? ` rotate(${rot.toFixed(2)})` : ""));
  }

  function text(parent, x, y, str, o = {}) {
    return mk("text", {
      x, y, text: str, "text-anchor": o.anchor || "middle", "dominant-baseline": "central",
      style: `font-family: ${o.font || "var(--head)"}; font-size: ${o.size || 3.6}px; font-weight: ${o.weight || 400}; fill: ${o.fill || "var(--ink)"}`,
    }, parent);
  }

  /** Biểu tượng file (góc gấp) — tâm (cx, cy), kích thước w×h. */
  function doc(parent, cx, cy, w, h, fill = "var(--surface)", o = {}) {
    const g = mk("g", {}, parent);
    const x = cx - w / 2, y = cy - h / 2, f = Math.min(w, h) * 0.3;
    const sw = o.sw ?? 0.45;
    const body = mk("path", { d: `M${x} ${y} H${x + w - f} L${x + w} ${y + f} V${y + h} H${x} Z`, fill, stroke: INK, "stroke-width": sw, "stroke-linejoin": "round" }, g);
    mk("path", { d: `M${x + w - f} ${y} V${y + f} H${x + w}`, fill: "none", stroke: INK, "stroke-width": sw * 0.8, "stroke-linejoin": "round" }, g);
    const lines = [];
    if (o.lines !== false) {
      [0.45, 0.62, 0.79].forEach((k, i) => lines.push(mk("line", {
        x1: x + w * 0.2, y1: y + h * k, x2: x + w * (i === 2 ? 0.6 : 0.8), y2: y + h * k,
        stroke: o.lineColor || "var(--mute)", "stroke-width": Math.max(0.3, h * 0.05), "stroke-linecap": "round",
      }, g)));
    }
    return { g, body, lines };
  }

  /** Thư mục dự án — tâm (cx, cy), rộng w. */
  function folder(parent, cx, cy, w, o = {}) {
    const h = w * 0.72, x = cx - w / 2, y = cy - h / 2;
    const g = mk("g", {}, parent);
    const col = o.color || "var(--acc)";
    mk("path", { d: `M${x} ${y + h * 0.12} V${y} H${x + w * 0.36} L${x + w * 0.44} ${y + h * 0.12} Z`,
      style: `fill: color-mix(in srgb, ${col} 70%, var(--stroke))`, stroke: INK, "stroke-width": o.sw ?? 0.6, "stroke-linejoin": "round" }, g);
    const back = mk("rect", { x, y: y + h * 0.1, width: w, height: h * 0.9, rx: w * 0.04,
      style: `fill: color-mix(in srgb, ${col} 70%, var(--stroke))`, stroke: INK, "stroke-width": o.sw ?? 0.6 }, g);
    const files = [];
    if (o.files) {
      for (let i = 0; i < o.files; i++) {
        const fx = x + w * (0.25 + i * 0.25), fy = y + h * 0.36;
        files.push(doc(g, fx, fy, w * 0.2, h * 0.42, "var(--surface)", { sw: o.sw ? o.sw * 0.7 : 0.4 }));
      }
    }
    mk("path", { d: `M${x} ${y + h * 0.3} H${x + w} V${y + h - w * 0.04} Q${x + w} ${y + h} ${x + w - w * 0.04} ${y + h} H${x + w * 0.04} Q${x} ${y + h} ${x} ${y + h - w * 0.04} Z`,
      style: `fill: color-mix(in srgb, ${col} 85%, var(--surface))`, stroke: INK, "stroke-width": o.sw ?? 0.6, "stroke-linejoin": "round" }, g);
    return { g, files, x, y, w, h, back };
  }

  /**
   * Tấm ảnh polaroid = một commit. Tâm (x, y), tỉ lệ s (s=1: 22×26 đơn vị).
   * o.files: số file trong ảnh (mặc định 3) · o.cap: chữ ở lề dưới (mã băm ngắn) · o.tint: màu nền ảnh
   * o.pin: kẹp phơi ở mép trên · o.fileColors: màu từng file.
   * Trả về { g (V.show/shift), L, frame, pic, files, cap, x, y, s, top, bottom, left, right }.
   */
  function photo(parent, x, y, s = 1, o = {}) {
    const g = mk("g", {}, parent);
    const L = local(g, x, y, s);
    const sw = (o.sw ?? 0.6) / Math.sqrt(s);
    const frame = mk("rect", { x: -11, y: -13, width: 22, height: 26, rx: 0.7,
      style: `fill: var(--photo-bg, var(--surface)); stroke: var(--photo-line, var(--stroke))`, "stroke-width": sw }, L);
    const pic = mk("rect", { x: -9.2, y: -11.2, width: 18.4, height: 16.2,
      style: `fill: color-mix(in srgb, ${o.tint || "var(--acc2)"} 16%, var(--photo-bg, var(--surface))); stroke: var(--photo-line, var(--stroke))`, "stroke-width": sw * 0.7 }, L);
    const files = [];
    const n = o.files ?? 3;
    for (let i = 0; i < n; i++) {
      const fx = n === 1 ? 0 : -5.6 + i * (11.2 / (n - 1));
      const fc = (o.fileColors && o.fileColors[i]) || "var(--photo-bg, var(--surface))";
      files.push(doc(L, fx, -3.1, 4.6, 6.2, fc, { sw: sw * 0.75 }));
    }
    let cap = null;
    if (o.cap) {
      const size = o.capSize || Math.min(5.2, Math.max(3.6, (V.portrait ? 3.3 : 3.0) / s));
      cap = text(L, 0, 9.1, o.cap, { font: o.capFont || "var(--mono)", size, weight: 600, fill: "var(--photo-ink, var(--ink))" });
    }
    if (o.pin) mk("rect", { x: -1.4, y: -15.2, width: 2.8, height: 4.4, rx: 0.6, style: "fill: color-mix(in srgb, var(--acc) 45%, var(--surface))", stroke: INK, "stroke-width": sw * 0.7 }, L);
    return { g, L, frame, pic, files, cap, x, y, s, top: y - 13 * s, bottom: y + 13 * s, left: x - 11 * s, right: x + 11 * s };
  }

  /**
   * Nhãn dán = một branch. Đặt bằng tag.at(x, y, rot) (tâm nhãn). V.show/V.hide dùng trên tag.g.
   */
  function tag(parent, label, color = "var(--acc)", o = {}) {
    const g = mk("g", {}, parent);
    const L = local(g, 0, 0);
    const fs = o.size || 3.6;
    const w = label.length * fs * 0.5 + 5.4, h = fs + 2.6;
    const body = mk("path", {
      d: `M${-w / 2} 0 L${-w / 2 + 2.2} ${-h / 2} H${w / 2} V${h / 2} H${-w / 2 + 2.2} Z`,
      fill: color, stroke: INK, "stroke-width": 0.5, "stroke-linejoin": "round",
    }, L);
    mk("circle", { cx: -w / 2 + 2.4, cy: 0, r: 0.6, fill: "var(--surface)", stroke: INK, "stroke-width": 0.3 }, L);
    const t = text(L, 1.3, 0.15, label, { size: fs, fill: o.ink || "var(--surface)", font: "var(--head)" });
    const api = { g, L, body, text: t, w, h, x: 0, y: 0, rot: 0 };
    api.at = (x, y, rot = 0, s = 1) => { api.x = x; api.y = y; api.rot = rot; setLocal(L, x, y, s, rot); return api; };
    return api;
  }
  /** Vị trí chuẩn của nhãn trên một tấm ảnh: k = thứ tự nhãn (0, 1…), side = 'top' | 'right'. */
  function tagSpot(ph, tg, k = 0, side = "top") {
    if (side === "right") return [ph.right + tg.w / 2 - 1.2, ph.top + 5 + k * (tg.h + 1.4), 0];
    return [ph.right - tg.w / 2 + 3, ph.top - tg.h / 2 - 0.4 - k * (tg.h + 1.2), -4 + k * 3];
  }

  /** Biển ghim HEAD: mũi ghim ở (x, y), biển nằm phía trên. head.at(x, y, rot). */
  function headPin(parent, o = {}) {
    const g = mk("g", {}, parent);
    const L = local(g, 0, 0);
    const pole = o.pole ?? 6;
    mk("line", { x1: 0, y1: 0, x2: 0, y2: -pole, stroke: INK, "stroke-width": 0.7, "stroke-linecap": "round" }, L);
    mk("circle", { cx: 0, cy: 0, r: 0.9, fill: "var(--warn)", stroke: INK, "stroke-width": 0.35 }, L);
    const sw = 15.5, sh = 6.6;
    const board = mk("rect", { x: -sw / 2, y: -pole - sh, width: sw, height: sh, rx: 1.1, fill: "var(--ink)", stroke: INK, "stroke-width": 0.4 }, L);
    const t = text(L, 0, -pole - sh / 2 + 0.15, o.label || "HEAD", { font: "var(--mono)", size: 3.9, weight: 800, fill: "var(--bg)" });
    const api = { g, L, board, text: t, pole, x: 0, y: 0, rot: 0, top: -pole - sh };
    api.at = (x, y, rot = 0) => { api.x = x; api.y = y; api.rot = rot; setLocal(L, x, y, 1, rot); return api; };
    return api;
  }

  /** Mũi tên (đường + đầu mũi tên tách riêng). d = path, hoặc [x1,y1,x2,y2] (tự uốn nhẹ theo bend). */
  function arrow(parent, d, o = {}) {
    if (Array.isArray(d)) {
      const [x1, y1, x2, y2] = d, b = o.bend ?? 0;
      const mx = (x1 + x2) / 2, my = (y1 + y2) / 2, len = Math.hypot(x2 - x1, y2 - y1) || 1;
      const nx = -(y2 - y1) / len, ny = (x2 - x1) / len;
      d = `M${x1} ${y1} Q${mx + nx * b} ${my + ny * b} ${x2} ${y2}`;
    }
    const g = mk("g", {}, parent);
    const col = o.color || INK, w = o.width ?? 0.6;
    const line = mk("path", { d, fill: "none", stroke: col, "stroke-width": w, "stroke-linecap": "round" }, g);
    if (o.dash) line.setAttribute("stroke-dasharray", o.dash);
    const len = line.getTotalLength();
    const a = line.getPointAtLength(len), b2 = line.getPointAtLength(Math.max(0, len - 1.2));
    const ang = Math.atan2(a.y - b2.y, a.x - b2.x), hs = o.head ?? 2.2;
    const p = (k, r) => `${(a.x + Math.cos(ang + k) * r).toFixed(2)},${(a.y + Math.sin(ang + k) * r).toFixed(2)}`;
    const head = mk("polygon", { points: `${a.x},${a.y} ${p(Math.PI - 0.45, hs)} ${p(Math.PI + 0.45, hs)}`, fill: col, stroke: col, "stroke-width": 0.3, "stroke-linejoin": "round" }, g);
    return { g, line, head, dash: o.dash || null };
  }
  /** Vẽ dần mũi tên (đầu mũi tên hiện khi nét tới nơi). Trả về tiến độ. */
  function drawArrow(a, at, dur = 0.6) {
    const p = V.draw(a.line, at, dur);
    if (a.dash && p >= 1) { a.line.style.strokeDasharray = ""; a.line.setAttribute("stroke-dasharray", a.dash); }
    a.head.style.opacity = p > 0.92 ? 1 : 0;
    return p;
  }
  /** Mũi tên "cha": từ mép trái ảnh con tới mép phải ảnh cha (luôn chỉ về cha). */
  function parentArrow(parent, child, par, o = {}) {
    let x1, y1, x2, y2;
    if (o.vertical) {
      const down = par.y > child.y;
      x1 = child.x; y1 = down ? child.bottom + 0.8 : child.top - 0.8;
      x2 = par.x; y2 = down ? par.top - 1 : par.bottom + 1;
    } else {
      x1 = child.left - 0.8; y1 = child.y + (o.dy1 ?? 0);
      x2 = par.right + 1.2; y2 = par.y + (o.dy2 ?? 0);
    }
    return arrow(parent, [x1, y1, x2, y2], Object.assign({ bend: o.bend ?? 0, width: 0.7, head: 2.4 }, o));
  }

  /** Dây phơi ảnh: đường võng nhẹ từ x1 tới x2 ở độ cao y (hoặc dọc nếu o.vertical). */
  function line(parent, x1, x2, y, sag = 2.5, o = {}) {
    const d = o.vertical
      ? `M${y} ${x1} Q${y + sag} ${(x1 + x2) / 2} ${y} ${x2}`
      : `M${x1} ${y} Q${(x1 + x2) / 2} ${y + sag} ${x2} ${y}`;
    return mk("path", { d, fill: "none", stroke: "var(--dim)", "stroke-width": 0.45, "stroke-linecap": "round", "stroke-dasharray": o.dash || "" }, parent);
  }

  /** Ba loại đồ vật: tròn = commit, tam giác = tree, vuông = blob (tâm x, y; kích thước r). */
  function commitShape(parent, x, y, r = 5, fill = C.commit) {
    return mk("circle", { cx: x, cy: y, r, fill, stroke: INK, "stroke-width": 0.6 }, parent);
  }
  function treeShape(parent, x, y, r = 5, fill = C.tree) {
    return mk("polygon", { points: `${x},${y - r} ${x + r * 1.08},${y + r * 0.8} ${x - r * 1.08},${y + r * 0.8}`, fill, stroke: INK, "stroke-width": 0.6, "stroke-linejoin": "round" }, parent);
  }
  function blobShape(parent, x, y, r = 4.5, fill = C.blob) {
    return mk("rect", { x: x - r, y: y - r, width: r * 2, height: r * 2, rx: r * 0.15, fill, stroke: INK, "stroke-width": 0.6 }, parent);
  }

  /** Ổ khoá nhỏ (tâm x, y). */
  function lock(parent, x, y, s = 1) {
    const g = mk("g", {}, parent);
    const L = local(g, x, y, s);
    mk("path", { d: "M-2.2 -1 V-3 A2.2 2.2 0 0 1 2.2 -3 V-1", fill: "none", stroke: INK, "stroke-width": 0.8 }, L);
    mk("rect", { x: -3.2, y: -1.2, width: 6.4, height: 5, rx: 0.8, fill: "var(--acc)", stroke: INK, "stroke-width": 0.5 }, L);
    mk("circle", { cx: 0, cy: 1.1, r: 0.7, fill: INK }, L);
    return g;
  }

  /** Nội suy vị trí theo đường cong bậc hai (để nhãn trượt theo đường cong). */
  function arc(p, x1, y1, x2, y2, lift = 8) {
    const mx = (x1 + x2) / 2, my = Math.min(y1, y2) - lift;
    const u = 1 - p;
    return [u * u * x1 + 2 * u * p * mx + p * p * x2, u * u * y1 + 2 * u * p * my + p * p * y2];
  }

  /** Mờ đi một phần tử theo thời gian mà không đụng helper V.show (đặt trên thẻ cha). */
  function dim(el, k) { el.style.opacity = (1 - k).toFixed(3); }

  return { NS, W, H, C, INK, mk, local, setLocal, art, place, shift, text, doc, folder, photo, tag, tagSpot, headPin,
    arrow, drawArrow, parentArrow, line, commitShape, treeShape, blobShape, lock, arc, dim };
})();
