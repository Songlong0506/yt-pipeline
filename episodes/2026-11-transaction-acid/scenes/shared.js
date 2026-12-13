// Bản vẽ dùng chung của tập "Transaction và ACID".
// Ẩn dụ chủ đạo: hai KÉT SẮT An (1.000.000) và Bình (200.000) — chuyển 500.000 bằng một chồng xu bay;
// THÙNG GIAO DỊCH các-tông (cam) = transaction: thẻ lệnh rơi vào thùng, băng keo = một khối, dấu "CHỐT" = commit;
// mũi tên vòng = rollback; SỔ NHẬT KÝ (tím) = write-ahead log; TOA TÀU còn một ghế 12A = isolation.
// Màu: cam (--acc) = giao dịch · ngọc (--acc2) = tiền/kết quả · tím (--acc3) = luật/sổ · --warn = sự cố.
// Mỗi cảnh có <svg id="art"> phủ kín khung: 160×90 đơn vị ở 16:9, 90×160 ở 9:16 (1 đơn vị ≈ 1.1vmin).
window.G = (function () {
  const NS = "http://www.w3.org/2000/svg";
  const INK = "var(--stroke)";
  const W = V.portrait ? 90 : 160, H = V.portrait ? 160 : 90;
  const C = {
    tx: "var(--acc)", money: "var(--acc2)", log: "var(--acc3)",
    coin: "color-mix(in srgb, var(--acc) 30%, #f2c14e)",
    carton: "color-mix(in srgb, var(--acc) 20%, #d9ab6e)",
    cartonDark: "color-mix(in srgb, #b9864a 80%, var(--stroke))",
    steel: "color-mix(in srgb, var(--dim) 26%, var(--surface))",
    tape: "color-mix(in srgb, #e8d9a8 80%, var(--surface))",
  };

  const css = document.createElement("style");
  css.textContent = `
    #art { position: absolute; inset: 0; width: 100%; height: 100%; overflow: visible; }
    .lbl { font-family: var(--head); font-size: 4.2vmin; line-height: 1.15; padding: 1vmin 2.2vmin; white-space: nowrap;
           background: var(--surface); color: var(--ink); border: .35vmin solid var(--stroke); border-radius: .8vmin;
           box-shadow: var(--shadow, none); text-align: center; }
    .lbl.big { font-size: 5.4vmin; }
    .lbl.sm { font-size: 3.4vmin; padding: .7vmin 1.6vmin; }
    .lbl.acc { border-color: var(--acc); color: var(--acc); }
    .lbl.acc2 { border-color: var(--acc2); color: var(--acc2); }
    .lbl.acc3 { border-color: var(--acc3); color: var(--acc3); }
    .lbl.warn { border-color: var(--warn); color: var(--warn); }
    .lbl.ok { border-color: var(--ok); color: var(--ok); }
    .chp { font-family: var(--font); font-size: 3.2vmin; font-weight: 700; padding: .6vmin 1.6vmin; white-space: nowrap;
           border-radius: 99vmin; background: var(--surface); border: .3vmin solid var(--stroke); color: var(--ink); }
    .chp.acc { background: var(--acc); color: var(--surface); }
    .chp.acc2 { background: var(--acc2); color: var(--surface); }
    .chp.acc3 { background: var(--acc3); color: var(--surface); }
    .chp.warn { background: var(--warn); color: var(--surface); }
    .chp.ok { background: var(--ok); color: var(--surface); }
    .chp.dim { color: var(--dim); }
    .hd { font-family: var(--head); font-size: 6vmin; line-height: 1.1; white-space: nowrap; color: var(--ink); }
    .hd b { font-weight: 400; color: var(--acc); }
    .mono { font-family: var(--mono); }
    .sheet { background: var(--surface); border: .35vmin solid var(--stroke); border-radius: 1vmin; box-shadow: var(--shadow, none);
             padding: 2vmin 2.6vmin; font-family: var(--mono); font-size: 3vmin; line-height: 1.6; white-space: pre; color: var(--code-ink); }
    .sheet .k { color: var(--acc); font-weight: 700; }
    .sheet .s { color: var(--acc2); }
    .sheet .c { color: var(--mute); }
    .phone { width: 24vmin; height: 40vmin; border-radius: 3.4vmin; border: .6vmin solid var(--stroke); background: var(--surface);
             box-shadow: var(--shadow, none); display: flex; flex-direction: column; align-items: center; justify-content: center;
             gap: 2vmin; padding: 2vmin; text-align: center; }
    .phone .scr { font-family: var(--head); font-size: 3.6vmin; line-height: 1.2; color: var(--ink); }
    .phone .btn { font-family: var(--font); font-weight: 800; font-size: 3.4vmin; padding: 1vmin 2.4vmin; border-radius: 1.4vmin;
                  background: var(--acc); color: var(--surface); border: .3vmin solid var(--stroke); white-space: nowrap; }
    #dark { position: absolute; inset: -40%; pointer-events: none; opacity: 0; background: color-mix(in srgb, var(--stroke) 86%, transparent); }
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
  /** Nhóm toạ độ cục bộ (transform của SVG) — không dùng helper V.* trên nhóm này. */
  function local(parent, x, y, s = 1, rot = 0) {
    const g = document.createElementNS(NS, "g");
    setLocal(g, x, y, s, rot);
    parent.appendChild(g);
    return g;
  }
  function setLocal(g, x, y, s = 1, rot = 0) {
    g.setAttribute("transform", `translate(${(+x).toFixed(3)} ${(+y).toFixed(3)}) scale(${(+s).toFixed(4)})` + (rot ? ` rotate(${(+rot).toFixed(2)})` : ""));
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
  function shift(g, dx, dy, rot = 0, s = 1) {
    g.setAttribute("transform", `translate(${dx.toFixed(3)} ${dy.toFixed(3)})` + (rot ? ` rotate(${rot.toFixed(2)})` : "") + (s !== 1 ? ` scale(${s.toFixed(4)})` : ""));
  }
  function text(parent, x, y, str, o = {}) {
    return mk("text", {
      x, y, text: str, "text-anchor": o.anchor || "middle", "dominant-baseline": "central",
      style: `font-family: ${o.font || "var(--head)"}; font-size: ${o.size || 3.6}px; font-weight: ${o.weight || 400}; fill: ${o.fill || "var(--ink)"}`,
    }, parent);
  }
  const fmt = (v) => String(Math.round(v)).replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  const arc = (p, x1, y1, x2, y2, lift = 8) => {
    const mx = (x1 + x2) / 2, my = Math.min(y1, y2) - lift, u = 1 - p;
    return [u * u * x1 + 2 * u * p * mx + p * p * x2, u * u * y1 + 2 * u * p * my + p * p * y2];
  };

  /** Chồng xu: đáy giữa tại (x, y), n đồng. */
  function coins(parent, x, y, n = 5, s = 1) {
    const g = mk("g", {}, parent);
    const L = local(g, x, y, s);
    for (let i = 0; i < n; i++) {
      const yy = -i * 1.7;
      mk("rect", { x: -4, y: yy - 1.5, width: 8, height: 1.5, fill: "color-mix(in srgb, #b88a2a 80%, var(--stroke))", stroke: INK, "stroke-width": 0.3 }, L);
      mk("ellipse", { cx: 0, cy: yy - 1.5, rx: 4, ry: 1.3, fill: C.coin, stroke: INK, "stroke-width": 0.3 }, L);
    }
    return { g, L };
  }

  /**
   * Két sắt — tâm (x, y), tỉ lệ s (s=1: 32×34 đơn vị). Số dư hiện trên ô kính ở cửa két.
   * Trả về { g, L, bal, set(v, color), name, top, bottom, left, right, x, y, s }.
   */
  function safe(parent, x, y, s = 1, o = {}) {
    const g = mk("g", {}, parent);
    const L = local(g, x, y, s);
    const sw = 0.6 / Math.sqrt(s);
    mk("rect", { x: -13, y: 17, width: 5, height: 3, rx: 0.6, fill: INK }, L);
    mk("rect", { x: 8, y: 17, width: 5, height: 3, rx: 0.6, fill: INK }, L);
    const body = mk("rect", { x: -16, y: -16, width: 32, height: 34, rx: 2.6, fill: C.steel, stroke: INK, "stroke-width": sw * 1.2 }, L);
    mk("rect", { x: -13.5, y: -13.5, width: 27, height: 29, rx: 1.6, fill: "var(--surface)", stroke: INK, "stroke-width": sw }, L);
    mk("rect", { x: -15.6, y: -9, width: 2.2, height: 5, rx: 0.6, fill: INK }, L);
    mk("rect", { x: -15.6, y: 6, width: 2.2, height: 5, rx: 0.6, fill: INK }, L);
    const win = mk("rect", { x: -12, y: -11.5, width: 24, height: 8, rx: 1, fill: "color-mix(in srgb, var(--acc2) 10%, var(--surface))", stroke: INK, "stroke-width": sw * 0.8 }, L);
    const bal = text(L, 0, -7.3, fmt(o.value ?? 0), { font: "var(--mono)", size: o.size || 4.1, weight: 700, fill: "var(--ink)" });
    const dial = mk("g", {}, L);
    mk("circle", { cx: 0, cy: 6, r: 5.2, fill: C.steel, stroke: INK, "stroke-width": sw }, dial);
    for (let i = 0; i < 4; i++) mk("line", { x1: 0, y1: 6, x2: Math.cos(i * Math.PI / 2) * 7.4, y2: 6 + Math.sin(i * Math.PI / 2) * 7.4, stroke: INK, "stroke-width": sw * 1.3, "stroke-linecap": "round" }, dial);
    mk("circle", { cx: 0, cy: 6, r: 2, fill: INK }, dial);
    dial.style.transformBox = "view-box"; dial.style.transformOrigin = "0px 6px";
    let name = null;
    if (o.name) name = text(L, 0, -21.5, o.name, { size: o.nameSize || 5.4, fill: "var(--ink)" });
    const api = { g, L, body, win, bal, dial, name, x, y, s,
      top: y - (o.name ? 25 : 16) * s, bottom: y + 20 * s, left: x - 16 * s, right: x + 16 * s, winY: y - 7.3 * s };
    api.set = (v, color) => { bal.textContent = typeof v === "string" ? v : fmt(v); bal.style.fill = color || "var(--ink)"; };
    return api;
  }

  /**
   * Thùng giao dịch (các-tông) — tâm mặt trước (x, y), tỉ lệ s (s=1: rộng 40, cao 30).
   * Thứ tự lớp: lòng thùng → api.inside (thẻ rơi vào nằm ở đây, bị mặt trước che) → mặt trước → nắp → băng keo → mặt.
   * api.lid(k): 0 = đóng, 1 = mở. api.tapeH / tapeV: đường băng keo (V.draw).
   */
  function box(parent, x, y, s = 1, o = {}) {
    const g = mk("g", {}, parent);
    const L = local(g, x, y, s);
    const sw = 0.6 / Math.sqrt(s);
    const cavity = mk("path", { d: "M-19.5 -14 L-15 -20 H15 L19.5 -14 Z", fill: C.cartonDark, stroke: INK, "stroke-width": sw }, L);
    const inside = mk("g", {}, L);
    const front = mk("rect", { x: -20, y: -14, width: 40, height: 30, rx: 1.2, fill: C.carton, stroke: INK, "stroke-width": sw * 1.2 }, L);
    mk("path", { d: "M-16 12 H-9 M10 12 H16", stroke: "color-mix(in srgb, var(--stroke) 45%, transparent)", "stroke-width": sw * 0.8, "stroke-linecap": "round" }, L);
    const flapL = mk("rect", { x: -20.4, y: -16.2, width: 20.4, height: 2.6, rx: 0.6, fill: C.carton, stroke: INK, "stroke-width": sw }, L);
    const flapR = mk("rect", { x: 0, y: -16.2, width: 20.4, height: 2.6, rx: 0.6, fill: C.carton, stroke: INK, "stroke-width": sw }, L);
    [flapL, flapR].forEach((f) => { f.style.transformBox = "view-box"; f.style.transformOrigin = "0 0"; });
    const tapeH = mk("path", { d: "M-21 -14.9 H21", fill: "none", stroke: C.tape, "stroke-width": 3.2, "stroke-linecap": "butt", opacity: 0 }, L);
    const tapeV = mk("path", { d: "M0 -16 V15.8", fill: "none", stroke: C.tape, "stroke-width": 4.6, "stroke-linecap": "butt", opacity: 0 }, L);
    const face = mk("g", {}, L);
    const pupils = [];
    if (o.face !== false) {
      [-7, 7].forEach((ex) => {
        mk("ellipse", { cx: ex, cy: -3, rx: 3.3, ry: 3.8, fill: "var(--surface)", stroke: INK, "stroke-width": sw * 0.8 }, face);
        pupils.push(mk("circle", { cx: ex, cy: -3, r: 1.6, fill: INK }, face));
      });
      mk("path", { d: "M-3 4 Q0 6.2 3 4", fill: "none", stroke: INK, "stroke-width": sw * 1.1, "stroke-linecap": "round" }, face);
    }
    const api = { g, L, front, cavity, inside, flapL, flapR, tapeH, tapeV, face, pupils, x, y, s,
      top: y - 16 * s, bottom: y + 16 * s, left: x - 20 * s, right: x + 20 * s };
    api.lid = (k) => {
      k = V.clamp(k);
      flapL.setAttribute("transform", `rotate(${(-128 * k).toFixed(2)} -20.4 -14.9)`);
      flapR.setAttribute("transform", `rotate(${(128 * k).toFixed(2)} 20.4 -14.9)`);
      cavity.style.opacity = k > 0.02 ? 1 : 0;
    };
    api.look = (lx, ly) => pupils.forEach((p, i) => { p.setAttribute("cx", (i ? 7 : -7) + lx * 1.4); p.setAttribute("cy", -3 + ly * 1.6); });
    api.lid(o.open ? 1 : 0);
    return api;
  }

  /** Thẻ lệnh ("− 500.000 An"). Đặt bằng api.at(x, y, rot, s). */
  function chit(parent, label, o = {}) {
    const g = mk("g", {}, parent);
    const L = local(g, 0, 0);
    const fs = o.size || 3.6;
    const w = label.length * fs * 0.6 + 4.4, h = fs + 3;
    const rect = mk("rect", { x: -w / 2, y: -h / 2, width: w, height: h, rx: 0.8, fill: "var(--surface)", stroke: o.border || INK, "stroke-width": 0.5 }, L);
    const t = text(L, 0, 0.15, label, { font: "var(--mono)", size: fs, weight: 700, fill: o.color || "var(--ink)" });
    const api = { g, L, rect, text: t, w, h, x: 0, y: 0 };
    api.at = (x, y, rot = 0, s = 1) => { api.x = x; api.y = y; setLocal(L, x, y, s, rot); return api; };
    return api;
  }

  /** Con dấu (chồng lấn có chủ ý — đã gắn data-lint-ignore). api.at(x, y, rot). */
  function stamp(parent, word, o = {}) {
    const g = mk("g", { "data-lint-ignore": "" }, parent);
    const L = local(g, 0, 0);
    const fs = o.size || 6, col = o.color || "var(--warn)";
    const w = Math.max(word.length * fs * 0.62 + 6, o.sub ? o.sub.length * fs * 0.3 + 5 : 0), h = fs + 4 + (o.sub ? fs * 0.6 : 0);
    mk("rect", { x: -w / 2, y: -h / 2, width: w, height: h, rx: 1.2, fill: "color-mix(in srgb, var(--surface) 70%, transparent)", stroke: col, "stroke-width": 0.9 }, L);
    mk("rect", { x: -w / 2 + 1, y: -h / 2 + 1, width: w - 2, height: h - 2, rx: 0.8, fill: "none", stroke: col, "stroke-width": 0.35 }, L);
    text(L, 0, o.sub ? -fs * 0.32 : 0.3, word, { size: fs, fill: col, font: "var(--head)" });
    if (o.sub) text(L, 0, fs * 0.62, o.sub, { size: fs * 0.52, fill: col, font: "var(--font)", weight: 700 });
    const api = { g, L, w, h };
    api.at = (x, y, rot = -10, s = 1) => { setLocal(L, x, y, s, rot); return api; };
    return api;
  }

  /** Tia sét: đầu nhọn chạm (x, y). */
  function bolt(parent, x, y, s = 1, col = "var(--warn)") {
    const g = mk("g", {}, parent);
    const L = local(g, x, y, s);
    mk("path", { d: "M3 -26 L-6 -10 L0 -10 L-5 0 L8 -15 L2 -15 L8 -26 Z", fill: col, stroke: INK, "stroke-width": 0.5, "stroke-linejoin": "round" }, L);
    return { g, L };
  }

  /** Mũi tên (đường + đầu tách riêng). d = path, hoặc [x1,y1,x2,y2] (uốn theo bend). */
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
  function drawArrow(a, at, dur = 0.6) {
    const p = V.draw(a.line, at, dur);
    if (a.dash && p >= 1) { a.line.style.strokeDasharray = ""; a.line.setAttribute("stroke-dasharray", a.dash); }
    a.head.style.opacity = p > 0.92 ? 1 : 0;
    return p;
  }
  /** Mũi tên vòng quay lui quanh tâm (cx, cy), bán kính rx×ry, chạy ngược chiều kim đồng hồ ~300°. */
  function loopArrow(parent, cx, cy, rx, ry, o = {}) {
    const a0 = (o.start ?? -60) * Math.PI / 180, a1 = a0 - (o.sweep ?? 300) * Math.PI / 180;
    const n = 48, pts = [];
    for (let i = 0; i <= n; i++) { const a = a0 + (a1 - a0) * i / n; pts.push(`${(cx + Math.cos(a) * rx).toFixed(2)} ${(cy + Math.sin(a) * ry).toFixed(2)}`); }
    return arrow(parent, "M" + pts.join(" L"), Object.assign({ color: "var(--acc)", width: 1.4, head: 3.6 }, o));
  }

  /** Sổ (một trang, gáy lò xo ở trên): góc trên trái (x, y), kích thước w×h. */
  function notebook(parent, x, y, w, h, o = {}) {
    const g = mk("g", {}, parent);
    const col = o.color || C.log;
    mk("rect", { x: x + 1.2, y: y + 1.4, width: w, height: h, rx: 1.2, fill: col, stroke: INK, "stroke-width": 0.6 }, g);
    const page = mk("rect", { x, y, width: w, height: h, rx: 1.2, fill: "var(--surface)", stroke: INK, "stroke-width": 0.7 }, g);
    const lines = [];
    for (let yy = y + 9; yy < y + h - 3; yy += o.gap || 6.5) lines.push(mk("line", { x1: x + 3, x2: x + w - 3, y1: yy, y2: yy, stroke: "color-mix(in srgb, var(--acc3) 22%, transparent)", "stroke-width": 0.35 }, g));
    mk("line", { x1: x + 7, x2: x + 7, y1: y + 4, y2: y + h - 1, stroke: "color-mix(in srgb, var(--warn) 35%, transparent)", "stroke-width": 0.35 }, g);
    const rings = Math.max(3, Math.floor(w / 7));
    for (let i = 0; i < rings; i++) {
      const rx = x + 4 + i * ((w - 8) / (rings - 1));
      mk("rect", { x: rx - 0.8, y: y - 2.4, width: 1.6, height: 4.6, rx: 0.8, fill: "var(--surface)", stroke: INK, "stroke-width": 0.45 }, g);
    }
    return { g, page, lines, x, y, w, h };
  }

  /** Bút chì: đầu bút ở (0,0) của nhóm; dùng shift để di chuyển. */
  function pencil(parent, s = 1) {
    const g = mk("g", {}, parent);
    const L = local(g, 0, 0, s);
    const R = local(L, 0, 0, 1, -35);
    mk("path", { d: "M0 0 L2.2 -4 H-2.2 Z", fill: "color-mix(in srgb, #e9c79a 80%, var(--surface))", stroke: INK, "stroke-width": 0.4, "stroke-linejoin": "round" }, R);
    mk("path", { d: "M0 0 L0.8 -1.5 H-0.8 Z", fill: INK }, R);
    mk("rect", { x: -2.2, y: -18, width: 4.4, height: 14, fill: "var(--acc)", stroke: INK, "stroke-width": 0.4 }, R);
    mk("rect", { x: -2.2, y: -21, width: 4.4, height: 3, rx: 0.8, fill: "var(--warn)", stroke: INK, "stroke-width": 0.4 }, R);
    return { g, L };
  }

  /** Ổ khoá: tâm (x, y). api.set(k): 1 = khoá, 0 = mở (càng nhấc lên). */
  function lock(parent, x, y, s = 1, col = "var(--acc)") {
    const g = mk("g", {}, parent);
    const L = local(g, x, y, s);
    const sh = mk("path", { d: "M-2.6 -1 V-3.6 A2.6 2.6 0 0 1 2.6 -3.6 V-1", fill: "none", stroke: INK, "stroke-width": 1 }, L);
    mk("rect", { x: -3.8, y: -1.4, width: 7.6, height: 6, rx: 1, fill: col, stroke: INK, "stroke-width": 0.5 }, L);
    mk("circle", { cx: 0, cy: 1.3, r: 0.8, fill: INK }, L);
    const api = { g, L };
    api.set = (k) => sh.setAttribute("transform", `translate(0 ${(-(1 - V.clamp(k)) * 2.2).toFixed(2)})`);
    api.set(1);
    return api;
  }

  /** Người dùng (đầu + vai): tâm (x, y). */
  function user(parent, x, y, s = 1, col = "var(--acc3)") {
    const g = mk("g", {}, parent);
    const L = local(g, x, y, s);
    mk("path", { d: "M-6 7 C-6 1 -3 -0.5 0 -0.5 C3 -0.5 6 1 6 7 Z", fill: col, stroke: INK, "stroke-width": 0.5, "stroke-linejoin": "round" }, L);
    mk("circle", { cx: 0, cy: -4.4, r: 3.6, fill: "var(--surface)", stroke: INK, "stroke-width": 0.5 }, L);
    mk("circle", { cx: -1.2, cy: -4.6, r: 0.45, fill: INK }, L);
    mk("circle", { cx: 1.2, cy: -4.6, r: 0.45, fill: INK }, L);
    return { g, L };
  }

  /** Đồng hồ: tâm (x, y), bán kính r. api.set(vòng) quay kim. */
  function clock(parent, x, y, r = 8, col = "var(--acc)") {
    const g = mk("g", {}, parent);
    mk("rect", { x: x - r * 0.18, y: y - r * 1.32, width: r * 0.36, height: r * 0.3, rx: 0.4, fill: INK }, g);
    mk("circle", { cx: x, cy: y, r, fill: "var(--surface)", stroke: INK, "stroke-width": 0.7 }, g);
    for (let i = 0; i < 12; i++) {
      const a = i / 12 * Math.PI * 2;
      mk("line", { x1: x + Math.sin(a) * r * 0.8, y1: y - Math.cos(a) * r * 0.8, x2: x + Math.sin(a) * r * 0.93, y2: y - Math.cos(a) * r * 0.93, stroke: INK, "stroke-width": 0.4 }, g);
    }
    const hand = mk("line", { x1: x, y1: y, x2: x, y2: y - r * 0.72, stroke: col, "stroke-width": 0.9, "stroke-linecap": "round" }, g);
    mk("circle", { cx: x, cy: y, r: 0.9, fill: INK }, g);
    const api = { g, hand };
    api.set = (turns) => hand.setAttribute("transform", `rotate(${(turns * 360).toFixed(1)} ${x} ${y})`);
    return api;
  }

  /** Ổ đĩa (hình trụ): tâm (x, y). */
  function disk(parent, x, y, s = 1, col = "var(--acc3)") {
    const g = mk("g", {}, parent);
    const L = local(g, x, y, s);
    mk("path", { d: "M-8 -6 V6 A8 2.8 0 0 0 8 6 V-6", fill: `color-mix(in srgb, ${col} 30%, var(--surface))`, stroke: INK, "stroke-width": 0.6 }, L);
    mk("path", { d: "M-8 0 A8 2.8 0 0 0 8 0", fill: "none", stroke: INK, "stroke-width": 0.45 }, L);
    mk("ellipse", { cx: 0, cy: -6, rx: 8, ry: 2.8, fill: `color-mix(in srgb, ${col} 15%, var(--surface))`, stroke: INK, "stroke-width": 0.6 }, L);
    return { g, L };
  }

  /** Phong bì: tâm (x, y). */
  function envelope(parent, x, y, s = 1) {
    const g = mk("g", {}, parent);
    const L = local(g, x, y, s);
    mk("rect", { x: -7, y: -4.5, width: 14, height: 9, rx: 0.8, fill: "var(--surface)", stroke: INK, "stroke-width": 0.55 }, L);
    mk("path", { d: "M-7 -4.5 L0 1 L7 -4.5", fill: "none", stroke: INK, "stroke-width": 0.55, "stroke-linejoin": "round" }, L);
    return { g, L };
  }

  /**
   * Toa tàu nhìn từ trên: góc trên trái (x, y). Dãy ghế chạy theo chiều dài; 4 ghế mỗi hàng (A B | lối đi | C D).
   * o.vertical: toa dựng dọc (khung 9:16). Trả về { g, seats, seat (ghế trống), sx, sy (tâm ghế trống), w, h }.
   */
  function train(parent, x, y, o = {}) {
    const g = mk("g", {}, parent);
    const n = o.rows || 8, sw = o.seat || 8, gap = 1.8, aisle = 5, pad = 3;
    const along = n * (sw + gap) - gap + pad * 2 + 6, across = 4 * sw + 3 * gap + aisle + pad * 2;
    const vert = !!o.vertical;
    const w = vert ? across : along, h = vert ? along : across;
    mk("rect", { x, y, width: w, height: h, rx: 6, fill: "color-mix(in srgb, var(--acc3) 8%, var(--surface))", stroke: INK, "stroke-width": 0.8 }, g);
    const seats = [];
    let seat = null, sx = 0, sy = 0;
    const free = o.free || [1, 0];
    for (let i = 0; i < n; i++) {
      for (let j = 0; j < 4; j++) {
        const a = pad + 3 + i * (sw + gap), b = pad + j * (sw + gap) + (j >= 2 ? aisle : 0);
        const px = vert ? x + b : x + a, py = vert ? y + a : y + b;
        const isFree = i === free[0] && j === free[1];
        const r = mk("rect", { x: px, y: py, width: sw, height: sw * 0.88, rx: 1.4,
          fill: isFree ? "var(--surface)" : "color-mix(in srgb, var(--dim) 32%, var(--surface))", stroke: INK, "stroke-width": isFree ? 0.7 : 0.4 }, g);
        seats.push(r);
        if (isFree) { seat = r; sx = px + sw / 2; sy = py + sw * 0.44; }
      }
    }
    return { g, seats, seat, sx, sy, w, h, x, y };
  }

  /** Con bọ vẽ tay: tâm (x, y). */
  function bug(parent, x, y, s = 1) {
    const g = mk("g", {}, parent);
    const L = local(g, x, y, s);
    for (let i = -1; i <= 1; i++) {
      mk("path", { d: `M-2 ${i * 2} L-6 ${i * 2.6 - 1}`, stroke: INK, "stroke-width": 0.5, "stroke-linecap": "round" }, L);
      mk("path", { d: `M2 ${i * 2} L6 ${i * 2.6 - 1}`, stroke: INK, "stroke-width": 0.5, "stroke-linecap": "round" }, L);
    }
    mk("ellipse", { cx: 0, cy: 0.6, rx: 3.4, ry: 4.4, fill: "var(--warn)", stroke: INK, "stroke-width": 0.5 }, L);
    mk("line", { x1: 0, y1: -3.6, x2: 0, y2: 5, stroke: INK, "stroke-width": 0.4 }, L);
    mk("circle", { cx: 0, cy: -4.4, r: 2, fill: INK }, L);
    mk("path", { d: "M-0.8 -6 Q-2 -8.5 -3.4 -8.8 M0.8 -6 Q2 -8.5 3.4 -8.8", fill: "none", stroke: INK, "stroke-width": 0.4, "stroke-linecap": "round" }, L);
    return { g, L };
  }

  /** Dấu ✓ / ✗ trong vòng tròn: tâm (x, y). */
  function badge(parent, x, y, r = 4, kind = "ok") {
    const g = mk("g", {}, parent);
    mk("circle", { cx: x, cy: y, r, fill: kind === "ok" ? "var(--ok)" : "var(--warn)", stroke: INK, "stroke-width": 0.5 }, g);
    const k = r / 4;
    if (kind === "ok") mk("path", { d: `M${x - 2 * k} ${y} l${1.5 * k} ${1.6 * k} l${2.8 * k} ${-3.2 * k}`, fill: "none", stroke: "var(--surface)", "stroke-width": 0.9 * k, "stroke-linecap": "round", "stroke-linejoin": "round" }, g);
    else mk("path", { d: `M${x - 1.6 * k} ${y - 1.6 * k} l${3.2 * k} ${3.2 * k} M${x + 1.6 * k} ${y - 1.6 * k} l${-3.2 * k} ${3.2 * k}`, fill: "none", stroke: "var(--surface)", "stroke-width": 0.9 * k, "stroke-linecap": "round" }, g);
    return g;
  }

  /** Mờ / tối một lớp phủ #dark (k: 0→1). spot = [x, y] toạ độ SVG để chừa một vùng sáng. */
  function darkness(k, spot = null, r = 14) {
    const el = document.getElementById("dark");
    if (!el) return;
    el.style.opacity = V.clamp(k).toFixed(3);
    if (spot) {
      // #dark tràn 40% mỗi phía (inset: -40%) → đổi toạ độ SVG sang phần trăm của lớp phủ
      const vm = Math.min(innerWidth, innerHeight) / 100;
      const cx = (spot[0] / W + 0.4) / 1.8 * 100, cy = (spot[1] / H + 0.4) / 1.8 * 100;
      el.style.background = `radial-gradient(circle at ${cx.toFixed(2)}% ${cy.toFixed(2)}%, transparent ${(r * 1.1 * vm).toFixed(0)}px, color-mix(in srgb, var(--stroke) 86%, transparent) ${(r * 1.9 * vm).toFixed(0)}px)`;
    }
  }

  /** Đặt độ mờ cho phần tử không do helper V.* điều khiển. */
  const op = (el, v) => { (typeof el === "string" ? document.querySelector(el) : el).style.opacity = V.clamp(v).toFixed(3); };

  return { NS, W, H, C, INK, mk, local, setLocal, art, place, shift, text, fmt, arc, coins, safe, box, chit, stamp, bolt,
    arrow, drawArrow, loopArrow, notebook, pencil, lock, user, clock, disk, envelope, train, bug, badge, darkness, op };
})();
