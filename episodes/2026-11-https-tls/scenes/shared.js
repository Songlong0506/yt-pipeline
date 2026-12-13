// Bản vẽ dùng chung cho tập "HTTPS / TLS" — giao diện paper.
// Ẩn dụ chủ đạo & MÀU cố định cho cả tập:
//   Linh vật "Hộp" + laptop (trái)   = TRÌNH DUYỆT
//   Tủ máy chủ (phải)                = MÁY CHỦ
//   Kẻ Rình (giữa đường)             = kẻ nghe lén / người đứng giữa (nhân vật tự vẽ, không phải người thật)
//   Ổ khoá mở sẵn (--acc, cam)       = khoá công khai
//   Chìa tím (--acc3)                = khoá riêng — chỉ máy chủ giữ
//   Ngôi sao / chìa ngọc / ống (--acc2) = bí mật chung, cặp chìa đối xứng, đường ống mã hoá
//   Ổ khoá đỏ (--warn)               = ổ khoá giả của kẻ ở giữa
//   Con dấu vàng                     = chữ ký của tổ chức cấp chứng chỉ
// Mỗi cảnh có <svg id="art"> phủ kín khung: 160×90 ở 16:9, 90×160 ở 9:16 (1 đơn vị ≈ 1.1vmin).
// Nhãn chữ là thẻ HTML đặt theo toạ độ SVG (S.place).
window.S = (function () {
  const NS = "http://www.w3.org/2000/svg";
  const INK = "var(--stroke)";
  const PAPER = "#fffaf0";
  const GOLD = "#e3a62b";
  const WOOD = "#c98f55";
  const P = V.portrait;
  const W = P ? 90 : 160, H = P ? 160 : 90;

  // V.show trượt/rơi bằng CSS `translate` theo vmin; trên phần tử SVG độ dài đó bị hiểu là đơn vị viewBox
  // (≈ 12 lần quá xa). Quy đổi `dist` để hình SVG trượt đúng bấy nhiêu vmin trên màn hình.
  const MOVES = { up: 1, down: 1, left: 1, right: 1, drop: 1, swing: 1 };
  const show0 = V.show;
  V.show = (el, at, until = null, opts = {}) => {
    if (until !== null && typeof until === "object") { opts = until; until = null; }
    const n = typeof el === "string" ? document.querySelector(el) : el;
    const from = opts.from || "up";
    if (n instanceof SVGElement && !(n instanceof SVGSVGElement) && MOVES[from]) {
      const root = n.ownerSVGElement;
      const k = root && root.clientWidth ? root.clientWidth / W : 12;
      opts = Object.assign({}, opts, { from, dist: (opts.dist ?? 4) / k });
    }
    return show0(n || el, at, until, opts);
  };

  // CSS chung của tập
  const css = document.createElement("style");
  css.textContent = `
    #art { position: absolute; inset: 0; width: 100%; height: 100%; }
    .tag { position: absolute; font-family: var(--head); font-size: 4vmin; line-height: 1.15; white-space: nowrap;
           padding: .7vmin 1.9vmin; background: var(--surface); border: .35vmin solid var(--stroke); border-radius: .8vmin;
           box-shadow: var(--shadow, none); }
    .tag.acc { border-color: var(--acc); color: var(--acc); box-shadow: .5vmin .6vmin 0 var(--acc); }
    .tag.acc2 { border-color: var(--acc2); color: var(--acc2); box-shadow: .5vmin .6vmin 0 var(--acc2); }
    .tag.acc3 { border-color: var(--acc3); color: var(--acc3); box-shadow: .5vmin .6vmin 0 var(--acc3); }
    .tag.warn { border-color: var(--warn); color: var(--warn); box-shadow: .5vmin .6vmin 0 var(--warn); }
    .tag.sm { font-size: 3.4vmin; padding: .5vmin 1.5vmin; }
    .tag.lg { font-size: 5.4vmin; padding: 1vmin 2.6vmin; }
    .lbl { position: absolute; font-size: 3.2vmin; font-weight: 800; color: var(--dim); white-space: nowrap; letter-spacing: .02em; }
    .bub { position: absolute; font-size: 3.4vmin; font-weight: 600; line-height: 1.3; white-space: nowrap; padding: 1.1vmin 2vmin;
           background: var(--surface); border: .35vmin solid var(--stroke); border-radius: 2.2vmin; box-shadow: var(--shadow, none); }
    .url { position: absolute; font-family: var(--mono); font-size: 3.2vmin; font-weight: 700; white-space: nowrap; color: var(--ink); }
    .mascot { width: 27vmin; }
    @media (orientation: portrait) { .tag { font-size: 4.4vmin; } .tag.sm { font-size: 3.8vmin; } .lbl { font-size: 3.6vmin; }
      .bub, .url { font-size: 3.8vmin; } }
  `;
  document.head.appendChild(css);

  function mk(tag, attrs, parent) {
    const el = document.createElementNS(NS, tag);
    for (const k in attrs) el.setAttribute(k, attrs[k]);
    el.style.transformBox = "fill-box";
    el.style.transformOrigin = "center";
    if (parent) parent.appendChild(el);
    return el;
  }
  const tint = (c, pct, base = "var(--surface)") => `color-mix(in srgb, ${c} ${pct}%, ${base})`;

  /** Khởi tạo #art đúng khung, trả về svg. */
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

  /** Nhóm tự biến đổi bằng thuộc tính transform: trả gốc toạ độ về 0 0 (CSS transform-origin của mk sẽ làm lệch tâm xoay/phóng).
   *  Đừng V.show chính nhóm này — bọc cha bằng wrap(). */
  function free(el) {
    el.style.transformBox = "view-box";
    el.style.transformOrigin = "0 0";
    return el;
  }

  /** Dịch/xoay/phóng một nhóm SVG bằng attribute transform (không đụng translate/scale của V.show). */
  function shift(g, dx, dy, rot = 0, sc = 1) {
    if (!g.__free) { free(g); g.__free = true; }
    const cx = g.__cx ?? 0, cy = g.__cy ?? 0;
    let tr = `translate(${(+dx).toFixed(3)} ${(+dy).toFixed(3)})`;
    if (rot || sc !== 1) tr += ` rotate(${(+rot).toFixed(2)} ${cx} ${cy}) translate(${cx} ${cy}) scale(${(+sc).toFixed(4)}) translate(${-cx} ${-cy})`;
    g.setAttribute("transform", tr);
  }

  /** Bọc g vào một nhóm cha (để một helper V.show điều khiển cha, còn shift điều khiển con). */
  function wrap(g, id) {
    const p = mk("g", {}, g.parentNode);
    g.parentNode.insertBefore(p, g);
    p.appendChild(g);
    if (id) p.id = id;
    return p;
  }

  /** ỔKHOÁ treo. cx,cy = tâm thân; s = rộng thân. Trả về { g, setOpen(p) } — p=1 quai bật mở. */
  function padlock(parent, cx, cy, s, color = "var(--acc)", opts = {}) {
    const g = mk("g", {}, parent);
    g.__cx = cx; g.__cy = cy;
    const bh = s * 0.8, by = cy - bh / 2, sr = s * 0.3;
    const sh = free(mk("g", {}, g));
    mk("path", { d: `M${cx - sr} ${by + 1} v${-s * 0.22} a${sr} ${sr} 0 0 1 ${sr * 2} 0 v${s * 0.22}`,
      fill: "none", stroke: INK, "stroke-width": s * 0.16, "stroke-linecap": "round" }, sh);
    mk("path", { d: `M${cx - sr} ${by + 1} v${-s * 0.22} a${sr} ${sr} 0 0 1 ${sr * 2} 0 v${s * 0.22}`,
      fill: "none", stroke: opts.shackle || "#b9b2a6", "stroke-width": s * 0.08, "stroke-linecap": "round" }, sh);
    mk("rect", { x: cx - s / 2, y: by, width: s, height: bh, rx: s * 0.14, fill: tint(color, 78, PAPER), stroke: INK, "stroke-width": Math.max(0.5, s * 0.035) }, g);
    mk("rect", { x: cx - s / 2 + s * 0.08, y: by + bh * 0.1, width: s * 0.14, height: bh * 0.7, rx: s * 0.06, fill: "rgba(255,255,255,.35)" }, g);
    mk("circle", { cx, cy: cy - bh * 0.06, r: s * 0.1, fill: INK }, g);
    mk("path", { d: `M${cx - s * 0.05} ${cy - bh * 0.04} L${cx - s * 0.08} ${cy + bh * 0.24} L${cx + s * 0.08} ${cy + bh * 0.24} L${cx + s * 0.05} ${cy - bh * 0.04} Z`, fill: INK }, g);
    const setOpen = (p) => {
      p = V.clamp(p);
      sh.setAttribute("transform", `translate(0 ${(-p * s * 0.2).toFixed(3)}) rotate(${(p * 16).toFixed(2)} ${cx + sr} ${by})`);
    };
    setOpen(opts.open ?? 0);
    return { g, setOpen, cx, cy, s };
  }

  /** CHÌA KHOÁ: tâm vòng tay cầm ở (cx,cy); dài `len` sang phải. */
  function key(parent, cx, cy, len, color = "var(--acc3)") {
    const g = mk("g", {}, parent);
    g.__cx = cx + len * 0.4; g.__cy = cy;
    const rb = len * 0.19, sh = len * 0.11;
    mk("rect", { x: cx + rb * 0.6, y: cy - sh / 2, width: len * 0.74, height: sh, rx: sh * 0.4, fill: color, stroke: INK, "stroke-width": 0.45 }, g);
    const bx = cx + len * 0.8;
    [0, 1].forEach((i) => mk("rect", { x: bx - i * len * 0.14, y: cy + sh / 2 - 0.2, width: len * 0.08, height: sh * (i ? 1.2 : 0.9), rx: 0.3, fill: color, stroke: INK, "stroke-width": 0.45 }, g));
    mk("circle", { cx, cy, r: rb, fill: color, stroke: INK, "stroke-width": 0.55 }, g);
    mk("circle", { cx, cy, r: rb * 0.42, fill: PAPER, stroke: INK, "stroke-width": 0.45 }, g);
    return g;
  }

  /** NGÔI SAO = bí mật. */
  function star(parent, cx, cy, r, color = "var(--acc2)", opts = {}) {
    const g = mk("g", {}, parent);
    g.__cx = cx; g.__cy = cy;
    let d = "";
    for (let i = 0; i < 10; i++) {
      const a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? r * 0.45 : r;
      d += (i ? "L" : "M") + (cx + Math.cos(a) * rr).toFixed(2) + " " + (cy + Math.sin(a) * rr).toFixed(2);
    }
    if (opts.half) { // nửa ngôi sao: cắt theo trục dọc
      const id = "clip" + Math.round(cx * 100 + cy * 7 + r * 13) + opts.half;
      const cp = mk("clipPath", { id }, g);
      mk("rect", { x: opts.half === "l" ? cx - r - 1 : cx, y: cy - r - 1, width: r + 1, height: r * 2 + 2 }, cp);
      const s = mk("g", { "clip-path": `url(#${id})` }, g);
      mk("path", { d: d + "Z", fill: color, stroke: INK, "stroke-width": Math.max(0.4, r * 0.08), "stroke-linejoin": "round" }, s);
      mk("line", { x1: cx, y1: cy - r * 0.95, x2: cx, y2: cy + r * 0.8, stroke: INK, "stroke-width": Math.max(0.4, r * 0.08), "stroke-dasharray": "0.8 0.8" }, g);
      return g;
    }
    mk("path", { d: d + "Z", fill: color, stroke: INK, "stroke-width": Math.max(0.4, r * 0.08), "stroke-linejoin": "round" }, g);
    mk("circle", { cx: cx - r * 0.18, cy: cy - r * 0.2, r: r * 0.13, fill: "rgba(255,255,255,.55)" }, g);
    return g;
  }

  /** TỦ MÁY CHỦ: tâm đáy (cx, baseY). Trả về { g, leds, cx, top }. */
  function server(parent, cx, baseY, w, h) {
    const g = mk("g", {}, parent);
    const x = cx - w / 2, y = baseY - h;
    g.__cx = cx; g.__cy = y + h / 2;
    mk("rect", { x: x + w * 0.08, y: baseY - 1, width: w * 0.84, height: 2.2, rx: 0.8, fill: INK }, g);
    mk("rect", { x, y, width: w, height: h - 0.6, rx: w * 0.07, fill: tint("var(--acc3)", 14), stroke: INK, "stroke-width": 0.9 }, g);
    const n = 4, pad = w * 0.1, uh = (h - pad * 2.4) / n;
    const leds = [];
    for (let i = 0; i < n; i++) {
      const uy = y + pad + i * uh;
      mk("rect", { x: x + pad, y: uy, width: w - pad * 2, height: uh * 0.78, rx: 0.8, fill: PAPER, stroke: INK, "stroke-width": 0.55 }, g);
      [0, 1, 2].forEach((k) => mk("line", { x1: x + pad + w * 0.1, y1: uy + uh * (0.22 + k * 0.17), x2: x + w * 0.56, y2: uy + uh * (0.22 + k * 0.17), stroke: INK, "stroke-width": 0.4, opacity: 0.55 }, g));
      leds.push(mk("circle", { cx: x + w - pad - w * 0.12, cy: uy + uh * 0.39, r: Math.min(1.3, uh * 0.16), fill: "var(--acc2)", stroke: INK, "stroke-width": 0.3 }, g));
    }
    return { g, leds, cx, top: y, x, y, w, h };
  }
  /** Đèn máy chủ nhấp nháy (thuần theo t). */
  function blink(srv, t) {
    srv.leds.forEach((l, i) => l.setAttribute("opacity", (0.45 + 0.55 * (Math.sin(t * (3 + i * 1.3) + i * 2) > -0.2 ? 1 : 0)).toFixed(2)));
  }

  /** LAPTOP: tâm đáy (cx, baseY), rộng w. Trả về { g, scr: {x,y,w,h}, bar: {x,y,w,h} }. */
  function laptop(parent, cx, baseY, w) {
    const g = mk("g", {}, parent);
    const sh = w * 0.64, sx = cx - w / 2, sy = baseY - sh - w * 0.06;
    g.__cx = cx; g.__cy = sy + sh / 2;
    mk("path", { d: `M${sx - w * 0.08} ${baseY} L${sx + w + w * 0.08} ${baseY} L${sx + w} ${baseY - w * 0.06} L${sx} ${baseY - w * 0.06} Z`, fill: tint("var(--ink)", 22), stroke: INK, "stroke-width": 0.7, "stroke-linejoin": "round" }, g);
    mk("rect", { x: sx, y: sy, width: w, height: sh, rx: w * 0.04, fill: tint("var(--ink)", 70), stroke: INK, "stroke-width": 0.8 }, g);
    const ix = sx + w * 0.05, iy = sy + w * 0.05, iw = w * 0.9, ih = sh - w * 0.1;
    mk("rect", { x: ix, y: iy, width: iw, height: ih, rx: w * 0.015, fill: PAPER, stroke: INK, "stroke-width": 0.4 }, g);
    const bh = Math.max(3.2, ih * 0.2);
    const bar = { x: ix + iw * 0.05, y: iy + ih * 0.08, w: iw * 0.9, h: bh };
    mk("rect", { x: bar.x, y: bar.y, width: bar.w, height: bar.h, rx: bh / 2, fill: tint("var(--ink)", 8, PAPER), stroke: INK, "stroke-width": 0.4 }, g);
    // nội dung trang giả
    const cy0 = bar.y + bh + ih * 0.1;
    [0, 1, 2].forEach((k) => mk("rect", { x: ix + iw * 0.08, y: cy0 + k * ih * 0.16, width: iw * (k === 0 ? 0.5 : 0.78), height: ih * 0.07, rx: 0.4, fill: tint("var(--ink)", k ? 14 : 26, PAPER) }, g));
    return { g, scr: { x: ix, y: iy, w: iw, h: ih }, bar, cx, baseY };
  }

  /** KẺ RÌNH: bóng người trùm mũ cầm kính lúp. Tâm đáy (cx, baseY), cao s. dir=1 cầm kính bên phải.
   *  Trả về { g, glass, glassAt: [x,y], head: [x,y] }. glass là nhóm kính lúp (shift được). */
  function spy(parent, cx, baseY, s, dir = 1) {
    const g = mk("g", {}, parent);
    g.__cx = cx; g.__cy = baseY - s / 2;
    const cloak = tint("var(--ink)", 86, "var(--bg)");
    const hy = baseY - s * 0.78, hr = s * 0.15;
    mk("ellipse", { cx, cy: baseY, rx: s * 0.3, ry: s * 0.035, fill: "rgba(0,0,0,.18)" }, g);
    // áo choàng
    mk("path", { d: `M${cx - s * 0.13} ${hy + hr * 0.6} C ${cx - s * 0.3} ${hy + s * 0.25}, ${cx - s * 0.3} ${baseY - s * 0.1}, ${cx - s * 0.27} ${baseY}
      L ${cx + s * 0.27} ${baseY} C ${cx + s * 0.3} ${baseY - s * 0.1}, ${cx + s * 0.3} ${hy + s * 0.25}, ${cx + s * 0.13} ${hy + hr * 0.6} Z`,
      fill: cloak, stroke: INK, "stroke-width": 0.7, "stroke-linejoin": "round" }, g);
    // cánh tay cầm kính
    const ax = cx + dir * s * 0.2, ay = hy + s * 0.3;
    const gx = cx + dir * s * 0.42, gy = hy + s * 0.12;
    mk("path", { d: `M${cx + dir * s * 0.1} ${hy + s * 0.32} Q ${ax + dir * s * 0.08} ${ay + s * 0.04} ${gx - dir * s * 0.08} ${gy + s * 0.12}`, fill: "none", stroke: cloak, "stroke-width": s * 0.09, "stroke-linecap": "round" }, g);
    // mũ trùm + khuôn mặt tối
    mk("path", { d: `M${cx - hr * 1.15} ${hy + hr * 0.9} C ${cx - hr * 1.3} ${hy - hr * 1.2}, ${cx + hr * 1.3} ${hy - hr * 1.2}, ${cx + hr * 1.15} ${hy + hr * 0.9} Z`, fill: cloak, stroke: INK, "stroke-width": 0.7 }, g);
    mk("ellipse", { cx: cx + dir * hr * 0.12, cy: hy + hr * 0.15, rx: hr * 0.72, ry: hr * 0.6, fill: tint("var(--ink)", 96, "#000") }, g);
    const eyes = mk("g", {}, g);
    [-1, 1].forEach((k) => mk("ellipse", { cx: cx + dir * hr * 0.12 + k * hr * 0.3, cy: hy + hr * 0.08, rx: hr * 0.13, ry: hr * 0.09, fill: "#ffe9a8" }, eyes));
    // kính lúp
    const glass = mk("g", {}, g);
    glass.__cx = gx; glass.__cy = gy;
    const lr = s * 0.12;
    mk("line", { x1: gx - dir * lr * 0.7, y1: gy + lr * 0.7, x2: gx - dir * lr * 1.7, y2: gy + lr * 1.7, stroke: INK, "stroke-width": s * 0.045, "stroke-linecap": "round" }, glass);
    mk("circle", { cx: gx, cy: gy, r: lr, fill: "rgba(200,235,255,.35)", stroke: INK, "stroke-width": s * 0.035 }, glass);
    mk("path", { d: `M${gx - lr * 0.5} ${gy - lr * 0.35} a${lr * 0.6} ${lr * 0.6} 0 0 1 ${lr * 0.45} ${-lr * 0.3}`, fill: "none", stroke: "#fff", "stroke-width": s * 0.016, "stroke-linecap": "round" }, glass);
    return { g, glass, eyes, glassAt: [gx, gy], head: [cx, hy], cx, baseY, s };
  }

  /** HỘP GỖ chở thư/bí mật: tâm (cx,cy), rộng w. Trả về { g, lid, body, cx, cy, top }. */
  function crate(parent, cx, cy, w) {
    const g = mk("g", {}, parent);
    g.__cx = cx; g.__cy = cy;
    const h = w * 0.66, x = cx - w / 2, y = cy - h / 2 + w * 0.08;
    const body = mk("g", {}, g);
    mk("rect", { x, y, width: w, height: h, rx: w * 0.05, fill: WOOD, stroke: INK, "stroke-width": 0.7 }, body);
    [1, 2].forEach((k) => mk("line", { x1: x + 0.6, y1: y + h * k / 3, x2: x + w - 0.6, y2: y + h * k / 3, stroke: INK, "stroke-width": 0.35, opacity: 0.6 }, body));
    mk("rect", { x: cx - w * 0.07, y: y + h * 0.08, width: w * 0.14, height: h * 0.32, rx: 0.4, fill: "#8a8478", stroke: INK, "stroke-width": 0.4 }, body);
    const lid = free(mk("g", {}, g));
    lid.__cx = x; lid.__cy = y;
    mk("rect", { x: x - w * 0.04, y: y - w * 0.16, width: w * 1.08, height: w * 0.18, rx: w * 0.04, fill: tint(WOOD, 80, "#fff"), stroke: INK, "stroke-width": 0.7 }, lid);
    return { g, lid, body, cx, cy, top: y, lidPivot: [x - w * 0.04, y], w, h };
  }
  /** Mở nắp hộp: p=1 nắp bật nghiêng sang trái. */
  function lidOpen(c, p) {
    const [px, py] = c.lidPivot;
    c.lid.setAttribute("transform", `rotate(${(-V.clamp(p) * 70).toFixed(2)} ${px} ${py})`);
  }

  /** CHỨNG CHỈ: tấm giấy khen viền hoa văn, tâm (cx,cy), rộng w cao h. Trả về { g, sealAt: [x,y] }. */
  function cert(parent, cx, cy, w, h) {
    const g = mk("g", {}, parent);
    g.__cx = cx; g.__cy = cy;
    const x = cx - w / 2, y = cy - h / 2;
    mk("rect", { x, y, width: w, height: h, rx: 1, fill: PAPER, stroke: INK, "stroke-width": 0.8 }, g);
    mk("rect", { x: x + w * 0.04, y: y + w * 0.04, width: w * 0.92, height: h - w * 0.08, rx: 0.6, fill: "none", stroke: GOLD, "stroke-width": 0.9 }, g);
    mk("rect", { x: x + w * 0.065, y: y + w * 0.065, width: w * 0.87, height: h - w * 0.13, rx: 0.4, fill: "none", stroke: INK, "stroke-width": 0.3, "stroke-dasharray": "1 0.8" }, g);
    // hoa văn 4 góc
    [[x, y, 1, 1], [x + w, y, -1, 1], [x, y + h, 1, -1], [x + w, y + h, -1, -1]].forEach(([qx, qy, sx, sy]) => {
      const px = qx + sx * w * 0.04, py = qy + sy * w * 0.04, d = w * 0.022;
      mk("path", { d: `M${px} ${py - d} L${px + d} ${py} L${px} ${py + d} L${px - d} ${py} Z`, fill: GOLD, stroke: INK, "stroke-width": 0.3 }, g);
    });
    return { g, sealAt: [x + w * 0.8, y + h * 0.76], x, y, w, h };
  }

  /** CON DẤU tròn răng cưa (chữ ký của tổ chức cấp chứng chỉ). */
  function seal(parent, cx, cy, r, color = GOLD) {
    const g = mk("g", {}, parent);
    g.__cx = cx; g.__cy = cy;
    let d = "";
    const n = 18;
    for (let i = 0; i < n * 2; i++) {
      const a = i * Math.PI / n, rr = i % 2 ? r * 0.86 : r;
      d += (i ? "L" : "M") + (cx + Math.cos(a) * rr).toFixed(2) + " " + (cy + Math.sin(a) * rr).toFixed(2);
    }
    mk("path", { d: d + "Z", fill: color, stroke: INK, "stroke-width": 0.5 }, g);
    mk("circle", { cx, cy, r: r * 0.62, fill: "none", stroke: "#fff8e6", "stroke-width": r * 0.08 }, g);
    mk("path", { d: `M${cx - r * 0.3} ${cy + r * 0.02} l${r * 0.2} ${r * 0.22} l${r * 0.4} ${-r * 0.42}`, fill: "none", stroke: "#fff8e6", "stroke-width": r * 0.13, "stroke-linecap": "round", "stroke-linejoin": "round" }, g);
    return g;
  }

  /** ĐƯỜNG ỐNG mã hoá từ (x1,y) đến (x2,y), bán kính r. Trả về { g, body, e1, e2, mid } — mid là path tâm để V.along. */
  function pipe(parent, x1, x2, y, r, color = "var(--acc2)") {
    const g = mk("g", {}, parent);
    g.__cx = (x1 + x2) / 2; g.__cy = y;
    const body = mk("path", { d: `M${x1} ${y} L${x2} ${y}`, fill: "none", stroke: tint(color, 30, PAPER), "stroke-width": r * 2, "stroke-linecap": "butt" }, g);
    const shine = mk("path", { d: `M${x1} ${y - r * 0.5} L${x2} ${y - r * 0.5}`, fill: "none", stroke: "rgba(255,255,255,.6)", "stroke-width": r * 0.25 }, g);
    const e1 = mk("path", { d: `M${x1} ${y - r} L${x2} ${y - r}`, fill: "none", stroke: INK, "stroke-width": 0.7, "stroke-linecap": "round" }, g);
    const e2 = mk("path", { d: `M${x1} ${y + r} L${x2} ${y + r}`, fill: "none", stroke: INK, "stroke-width": 0.7, "stroke-linecap": "round" }, g);
    const bandL = mk("rect", { x: x1 - 1.2, y: y - r - 0.8, width: 2.4, height: r * 2 + 1.6, rx: 0.6, fill: color, stroke: INK, "stroke-width": 0.5 }, g);
    const bandR = mk("rect", { x: x2 - 1.2, y: y - r - 0.8, width: 2.4, height: r * 2 + 1.6, rx: 0.6, fill: color, stroke: INK, "stroke-width": 0.5 }, g);
    const mid = mk("path", { d: `M${x1} ${y} L${x2} ${y}`, fill: "none", stroke: "none" }, g);
    return { g, body, shine, e1, e2, bandL, bandR, mid, x1, x2, y, r };
  }
  /** Vẽ dần ống. */
  function drawPipe(pp, at, dur = 0.9) {
    [pp.body, pp.shine, pp.e1, pp.e2].forEach((p) => V.draw(p, at, dur));
    V.show(pp.bandL, at, { from: "pop", sfx: false });
    V.show(pp.bandR, at + dur, { from: "pop", sfx: false });
  }

  /** CON ĐƯỜNG nét đứt giữa hai đầu. */
  function road(parent, x1, x2, y, w = 6) {
    const g = mk("g", {}, parent);
    g.__cx = (x1 + x2) / 2; g.__cy = y;
    mk("path", { d: `M${x1} ${y} L${x2} ${y}`, stroke: tint("var(--ink)", 10, "var(--bg)"), "stroke-width": w, "stroke-linecap": "round", fill: "none" }, g);
    mk("path", { d: `M${x1} ${y - w / 2} L${x2} ${y - w / 2} M${x1} ${y + w / 2} L${x2} ${y + w / 2}`, stroke: INK, "stroke-width": 0.45, opacity: 0.5, fill: "none" }, g);
    mk("path", { d: `M${x1 + 2} ${y} L${x2 - 2} ${y}`, stroke: INK, "stroke-width": 0.5, "stroke-dasharray": "2.4 2", opacity: 0.55, fill: "none" }, g);
    return g;
  }

  /** Mũi tên cong/thẳng (x1,y1)→(x2,y2). Trả về { group, line, head }. */
  function arrow(parent, x1, y1, x2, y2, opts = {}) {
    const color = opts.color || "var(--dim)";
    const sw = opts.width || 0.8;
    const g = mk("g", {}, parent);
    const mx = (x1 + x2) / 2, my = (y1 + y2) / 2;
    const dx = x2 - x1, dy = y2 - y1, len = Math.hypot(dx, dy) || 1;
    const nx = -dy / len, ny = dx / len, bend = opts.bend || 0;
    const qx = mx + nx * bend, qy = my + ny * bend;
    const line = mk("path", { d: `M${x1} ${y1} Q${qx} ${qy} ${x2} ${y2}`, fill: "none", stroke: color, "stroke-width": sw, "stroke-linecap": "round", ...(opts.dash ? { "stroke-dasharray": opts.dash } : {}) }, g);
    const tdx = x2 - qx, tdy = y2 - qy, tl = Math.hypot(tdx, tdy) || 1;
    const ux = tdx / tl, uy = tdy / tl, a = opts.head || 2.6;
    const head = mk("polygon", {
      points: `${x2},${y2} ${x2 - ux * a - uy * a * 0.6},${y2 - uy * a + ux * a * 0.6} ${x2 - ux * a + uy * a * 0.6},${y2 - uy * a - ux * a * 0.6}`,
      fill: color, stroke: color, "stroke-width": 0.2, "stroke-linejoin": "round"
    }, g);
    return { group: g, line, head };
  }

  function check(parent, cx, cy, r, color = "var(--ok)") {
    const g = mk("g", {}, parent);
    g.__cx = cx; g.__cy = cy;
    mk("circle", { cx, cy, r, fill: tint(color, 22, PAPER), stroke: INK, "stroke-width": 0.6 }, g);
    mk("path", { d: `M${cx - r * 0.42} ${cy + r * 0.02} l${r * 0.3} ${r * 0.34} l${r * 0.56} ${-r * 0.6}`, fill: "none", stroke: color, "stroke-width": r * 0.22, "stroke-linecap": "round", "stroke-linejoin": "round" }, g);
    return g;
  }
  function cross(parent, cx, cy, r, color = "var(--warn)") {
    const g = mk("g", {}, parent);
    g.__cx = cx; g.__cy = cy;
    mk("circle", { cx, cy, r, fill: tint(color, 20, PAPER), stroke: INK, "stroke-width": 0.6 }, g);
    const d = r * 0.42;
    mk("path", { d: `M${cx - d} ${cy - d} L${cx + d} ${cy + d} M${cx + d} ${cy - d} L${cx - d} ${cy + d}`, fill: "none", stroke: color, "stroke-width": r * 0.2, "stroke-linecap": "round" }, g);
    return g;
  }

  /** Dấu hỏi to vẽ bằng chữ SVG (font tiêu đề). */
  function qmark(parent, cx, cy, size, color = "var(--acc3)") {
    const g = mk("g", {}, parent);
    g.__cx = cx; g.__cy = cy;
    const t = mk("text", { x: cx, y: cy + size * 0.35, "text-anchor": "middle", "font-size": size, fill: color, stroke: INK, "stroke-width": size * 0.03, style: "font-family: var(--head)" }, g);
    t.textContent = "?";
    t.style.transformBox = "";
    return g;
  }

  /** Thanh địa chỉ trình duyệt to (cảnh cận): góc trái-trên (x,y), rộng w, cao h. Trả về { g, lockAt: [x,y] }. */
  function addrBar(parent, x, y, w, h) {
    const g = mk("g", {}, parent);
    g.__cx = x + w / 2; g.__cy = y + h / 2;
    mk("rect", { x, y, width: w, height: h, rx: h / 2, fill: PAPER, stroke: INK, "stroke-width": 0.8 }, g);
    return { g, lockAt: [x + h * 0.7, y + h / 2], textX: x + h * 1.35, x, y, w, h };
  }

  /** Lớp SVG thứ hai (đặt sau các thẻ HTML trong <body>) để vẽ đè lên chữ — cùng hệ toạ độ với #art. */
  function layer(id) {
    const svg = document.getElementById(id);
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.style.position = "absolute"; svg.style.inset = "0"; svg.style.width = "100%"; svg.style.height = "100%";
    return svg;
  }

  /** Toạ độ SVG → độ lệch vmin khỏi tâm khung (dùng cho V.camera on: [x, y] khi theo vật đang di chuyển). */
  const vm = (x, y) => [(x - W / 2) * 100 / 90, (y - H / 2) * 100 / 90];

  /** Nội suy theo mốc: keys = [[t, v], …] (v là số hoặc mảng số), chuyển mượt (inOut) giữa hai mốc. */
  function track(keys, t, ease = V.ease.inOut) {
    if (t <= keys[0][0]) return keys[0][1];
    for (let i = 1; i < keys.length; i++) {
      const [t0, a] = keys[i - 1], [t1, b] = keys[i];
      if (t < t1) {
        const p = ease((t - t0) / (t1 - t0 || 1e-6));
        return Array.isArray(a) ? a.map((v, k) => V.lerp(v, b[k], p)) : V.lerp(a, b, p);
      }
    }
    return keys[keys.length - 1][1];
  }

  /** Bố cục ẩn dụ chuẩn: Hộp + laptop (trái) — con đường — Kẻ Rình (giữa) — máy chủ (phải).
   *  svg = lớp nền, ov = lớp phủ (Kẻ Rình đứng trước chữ). Cần sẵn #hop, #tB, #tS (và #tSpy nếu có).
   *  Trả về toạ độ để cảnh đặt đồ vật: L.hop, L.srv, L.spy, L.road. */
  function stage(svg, ov, opts = {}) {
    const L = P
      ? { hop: [17, 84], lap: null, srv: [76, 96, 15, 30], spy: [46, 96, 25], road: [24, 68, 96], tB: [20, 102.5], tS: [75, 102.5], tSpy: [46, 102.5] }
      : { hop: [17, 56.5], lap: [35, 76, 16], srv: [142, 76, 22, 44], spy: [80, 76, 40], road: [40, 128, 76], tB: [19, 84], tS: [142, 84], tSpy: [80, 84] };
    if (opts.spyX) L.spy[0] = opts.spyX;
    if (opts.spyS) L.spy[2] = opts.spyS;
    const road1 = road(svg, L.road[0], L.road[1], L.road[2], P ? 4 : 5);
    road1.id = "road";
    const srv = server(svg, ...L.srv);
    srv.g.id = "srv";
    let lap = null;
    if (L.lap) { lap = laptop(svg, ...L.lap); lap.g.id = "lap"; }
    let sp = null;
    if (opts.spy !== false) { sp = spy(ov || svg, L.spy[0], L.spy[1], L.spy[2], opts.spyDir || -1); sp.g.id = "spy"; }
    place("#hop", ...L.hop);
    if (document.querySelector("#tB")) place("#tB", ...L.tB);
    if (document.querySelector("#tS")) place("#tS", ...L.tS);
    if (document.querySelector("#tSpy")) place("#tSpy", ...L.tSpy);
    return { L, srv, lap, spy: sp, road: road1, srvTop: L.srv[1] - L.srv[3] };
  }

  return { NS, W, H, P, PAPER, GOLD, WOOD, INK, mk, free, tint, art, layer, stage, vm, track, place, shift, wrap, padlock, key, star, server, blink, laptop, spy,
    crate, lidOpen, cert, seal, pipe, drawPipe, road, arrow, check, cross, qmark, addrBar };
})();
