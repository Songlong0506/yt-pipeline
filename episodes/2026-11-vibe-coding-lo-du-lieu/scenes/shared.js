// Bản vẽ dùng chung của tập "Vibe coding xong app, sao dữ liệu người dùng lộ hết ra ngoài?"
// Ẩn dụ chủ đạo: TOÀ CHUNG CƯ = app · mỗi CĂN HỘ = một dòng dữ liệu · THẺ SẢNH = khoá công khai ·
// Ổ KHOÁ TỪNG CĂN = luật phân quyền từng dòng (RLS) · NGƯỜI LẠ nét đứt = kẻ đọc trộm.
// Màu (giữ nguyên ở mọi cảnh):  B.C.key = --acc3 (thẻ/khoá công khai) · B.C.lock = --acc (ổ khoá, luật, bảo vệ)
//                               B.C.data = --acc2 (dữ liệu, dòng, Supabase) · B.C.bad = --warn (người lạ, rò rỉ) · B.C.good = --ok
// Mỗi cảnh có một <svg id="art"> phủ kín khung: viewBox 160×90 ở 16:9, 90×160 ở 9:16 (1 đơn vị ≈ 1.1vmin).
// Nhãn chữ là thẻ HTML đặt theo toạ độ SVG bằng B.place(el, x, y) để dùng được font + V.show.
// Mọi hàm nhận `parent` (svg hoặc <g>) và trả về <g> hoặc { g, … } — di chuyển bằng B.shift(g, dx, dy, rot)
// (thuộc tính transform, không đụng translate/scale mà V.show dùng).
window.B = (function () {
  const NS = "http://www.w3.org/2000/svg";
  const INK = "var(--stroke)";
  const W = V.portrait ? 90 : 160, H = V.portrait ? 160 : 90;
  const C = { key: "var(--acc3)", lock: "var(--acc)", data: "var(--acc2)", bad: "var(--warn)", good: "var(--ok)", ink: INK };
  const mix = (color, pct, base = "var(--surface)") => `color-mix(in srgb, ${color} ${pct}%, ${base})`;

  function mk(tag, attrs, parent) {
    const el = document.createElementNS(NS, tag);
    for (const k in attrs) {
      if (k === "style") el.setAttribute("style", attrs[k]);
      else if (k === "text") el.textContent = attrs[k];
      else el.setAttribute(k, attrs[k]);
    }
    el.style.transformBox = "fill-box";
    el.style.transformOrigin = "center";
    if (parent) parent.appendChild(el);
    return el;
  }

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

  /** Dịch/xoay một nhóm SVG bằng thuộc tính transform (không đụng translate/scale của V.show). */
  function shift(g, dx, dy, rot = 0, scale = 1) {
    g.setAttribute("transform", `translate(${dx.toFixed(3)} ${dy.toFixed(3)})` +
      (rot ? ` rotate(${rot.toFixed(2)})` : "") + (scale !== 1 ? ` scale(${scale.toFixed(3)})` : ""));
  }

  /** Chữ trong SVG (font của kênh). opts: { size=3.2, fill=var(--ink), anchor='middle', weight=600, head=false, mono=false } */
  function text(parent, x, y, str, opts = {}) {
    const o = Object.assign({ size: 3.2, fill: "var(--ink)", anchor: "middle", weight: 600, head: false, mono: false }, opts);
    const font = o.mono ? "var(--mono)" : o.head ? "var(--head)" : "var(--font)";
    return mk("text", { x, y, text: str, "text-anchor": o.anchor, "dominant-baseline": "middle", fill: o.fill,
      style: `font-family: ${font}; font-size: ${o.size}px; font-weight: ${o.weight};` }, parent);
  }

  // ------------------------------------------------------------------ vật thể nhỏ
  /** Ổ KHOÁ: tâm thân (cx, cy), cỡ s (≈ chiều cao thân). Trả về { g, shackle, body, s }. Mở: lockOpen(lock, p). */
  function padlock(parent, cx, cy, s = 4, color = C.lock) {
    const g = mk("g", {}, parent);
    const shackle = mk("g", {}, g);
    mk("path", { d: `M${cx - s * 0.3} ${cy - s * 0.05} V${cy - s * 0.45} A${s * 0.3} ${s * 0.3} 0 0 1 ${cx + s * 0.3} ${cy - s * 0.45} V${cy - s * 0.05}`,
      fill: "none", stroke: INK, "stroke-width": Math.max(0.5, s * 0.14), "stroke-linecap": "round" }, shackle);
    const body = mk("rect", { x: cx - s * 0.5, y: cy - s * 0.1, width: s, height: s * 0.8, rx: s * 0.16, fill: color, stroke: INK, "stroke-width": Math.max(0.4, s * 0.1) }, g);
    mk("circle", { cx, cy: cy + s * 0.26, r: s * 0.1, fill: INK }, g);
    mk("rect", { x: cx - s * 0.05, y: cy + s * 0.26, width: s * 0.1, height: s * 0.2, fill: INK }, g);
    return { g, shackle, body, s, cx, cy };
  }
  /** Mở ổ khoá dần: p 0→1 (quai khoá nhấc lên và xoay ra). */
  function lockOpen(lock, p) {
    const pp = Math.max(0, Math.min(1, p));
    lock.shackle.setAttribute("transform", `translate(0 ${(-lock.s * 0.35 * pp).toFixed(3)}) rotate(${(-28 * pp).toFixed(2)} ${lock.cx + lock.s * 0.3} ${lock.cy - lock.s * 0.3})`);
  }

  /** THẺ TỪ (khoá công khai): tâm (cx, cy), rộng w. Trả về g. */
  function keycard(parent, cx, cy, w = 14, color = C.key) {
    const h = w * 0.62, x = cx - w / 2, y = cy - h / 2;
    const g = mk("g", {}, parent);
    mk("rect", { x, y, width: w, height: h, rx: w * 0.08, fill: mix(color, 28), stroke: INK, "stroke-width": 0.6 }, g);
    mk("rect", { x, y: y + h * 0.2, width: w, height: h * 0.18, fill: color }, g);
    mk("rect", { x: x + w * 0.1, y: y + h * 0.52, width: w * 0.22, height: h * 0.26, rx: w * 0.02, fill: mix(color, 60), stroke: INK, "stroke-width": 0.4 }, g);
    mk("line", { x1: x + w * 0.42, y1: y + h * 0.62, x2: x + w * 0.88, y2: y + h * 0.62, stroke: INK, "stroke-width": 0.5, "stroke-linecap": "round", opacity: 0.6 }, g);
    mk("line", { x1: x + w * 0.42, y1: y + h * 0.74, x2: x + w * 0.74, y2: y + h * 0.74, stroke: INK, "stroke-width": 0.5, "stroke-linecap": "round", opacity: 0.6 }, g);
    mk("circle", { cx: x + w * 0.9, cy: y + h * 0.1, r: w * 0.035, fill: "var(--bg)", stroke: INK, "stroke-width": 0.4 }, g);
    return g;
  }

  /** NGƯỜI: chân đặt ở (cx, baseY), cao h. opts: { dashed=false (người lạ nét đứt), color } */
  function person(parent, cx, baseY, h = 10, opts = {}) {
    const o = Object.assign({ dashed: false, color: opts.dashed ? C.bad : C.data }, opts);
    const g = mk("g", {}, parent);
    const st = { stroke: o.dashed ? o.color : INK, "stroke-width": 0.55, "stroke-linecap": "round", "stroke-linejoin": "round" };
    if (o.dashed) st["stroke-dasharray"] = "1.1 0.8";
    const fill = o.dashed ? "none" : mix(o.color, 35);
    const r = h * 0.15;
    mk("circle", Object.assign({ cx, cy: baseY - h + r, r, fill }, st), g);
    mk("path", { d: `M${cx - h * 0.2} ${baseY - h * 0.38} V${baseY - h * 0.52} q0 -${h * 0.16} ${h * 0.2} -${h * 0.16} q${h * 0.2} 0 ${h * 0.2} ${h * 0.16} V${baseY - h * 0.38} Z`, fill, ...st }, g);
    mk("path", { d: `M${cx - h * 0.1} ${baseY - h * 0.38} V${baseY} M${cx + h * 0.1} ${baseY - h * 0.38} V${baseY}`, fill: "none", ...st }, g);
    return g;
  }

  /** TỜ GIẤY: góc trên-trái (x, y), w×h, dòng đầu màu `color`. */
  function sheet(parent, x, y, w, h, color = C.data) {
    const g = mk("g", {}, parent);
    mk("rect", { x, y, width: w, height: h, rx: 0.7, fill: "var(--surface)", stroke: INK, "stroke-width": 0.5 }, g);
    const pad = w * 0.18;
    [[0.28, color, 0.8], [0.5, "var(--mute)", 0.55], [0.7, "var(--mute)", 0.55]].forEach(([fy, c, sw], i) =>
      mk("line", { x1: x + pad, y1: y + h * fy, x2: x + w - pad * (i === 2 ? 1.9 : 1), y2: y + h * fy, stroke: c, "stroke-width": sw, "stroke-linecap": "round" }, g));
    return g;
  }

  /** CHỒNG GIẤY: n tờ xếp lệch, tờ trên cùng ở đáy (cx, baseY). Trả về { g, sheets } */
  function pile(parent, cx, baseY, w, n = 4, color = C.data) {
    const g = mk("g", {}, parent);
    const h = w * 1.25, sheets = [];
    for (let i = 0; i < n; i++) {
      const sg = mk("g", {}, g);
      sheet(sg, cx - w / 2 + (i % 2 ? 0.8 : -0.6), baseY - h - i * 1.6, w, h, color);
      sheets.push(sg);
    }
    return { g, sheets };
  }

  /** DẤU TICK / DẤU X nhỏ: tâm (cx, cy), cỡ s. */
  function tick(parent, cx, cy, s = 3, color = C.good) {
    return mk("path", { d: `M${cx - s * 0.45} ${cy} l${s * 0.3} ${s * 0.32} l${s * 0.6} -${s * 0.66}`, fill: "none", stroke: color, "stroke-width": Math.max(0.5, s * 0.2), "stroke-linecap": "round", "stroke-linejoin": "round" }, parent);
  }
  function cross(parent, cx, cy, s = 3, color = C.bad) {
    return mk("path", { d: `M${cx - s * 0.4} ${cy - s * 0.4} l${s * 0.8} ${s * 0.8} M${cx + s * 0.4} ${cy - s * 0.4} l-${s * 0.8} ${s * 0.8}`, fill: "none", stroke: color, "stroke-width": Math.max(0.5, s * 0.2), "stroke-linecap": "round" }, parent);
  }

  /** BONG BÓNG CHAT: góc trên-trái (x, y), w×h, đuôi ở 'bl' | 'br' | 'tl' | 'tr'. Trả về g (chữ đặt bằng HTML). */
  function bubble(parent, x, y, w, h, tail = "bl", color = "var(--surface)") {
    const g = mk("g", {}, parent);
    const r = 2.2;
    mk("rect", { x, y, width: w, height: h, rx: r, fill: color, stroke: INK, "stroke-width": 0.6 }, g);
    const tx = tail.endsWith("l") ? x + w * 0.18 : x + w * 0.82, dir = tail.startsWith("b") ? 1 : -1, ty = dir > 0 ? y + h : y;
    mk("path", { d: `M${tx - 2} ${ty} L${tx - 0.5} ${ty + dir * 3.2} L${tx + 2.4} ${ty} Z`, fill: color, stroke: INK, "stroke-width": 0.6, "stroke-linejoin": "round" }, g);
    mk("line", { x1: tx - 1.9, y1: ty, x2: tx + 2.3, y2: ty, stroke: color, "stroke-width": 1 }, g);
    return g;
  }

  /** LAPTOP: đáy ở (cx, baseY), rộng w. Trả về { g, screen: {x, y, w, h} } (vẽ thêm vào g hoặc đặt HTML bằng place). */
  function laptop(parent, cx, baseY, w = 40) {
    const g = mk("g", {}, parent);
    const sw = w * 0.76, sh = sw * 0.6, sx = cx - sw / 2, sy = baseY - 2.4 - sh;
    mk("rect", { x: sx, y: sy, width: sw, height: sh, rx: 1.4, fill: INK, stroke: INK, "stroke-width": 0.6 }, g);
    mk("rect", { x: sx + 1.4, y: sy + 1.2, width: sw - 2.8, height: sh - 2.6, rx: 0.6, fill: "var(--surface)" }, g);
    mk("path", { d: `M${cx - w / 2} ${baseY - 2.4} H${cx + w / 2} L${cx + w / 2 - 2} ${baseY} H${cx - w / 2 + 2} Z`, fill: mix(INK, 70, "var(--surface)"), stroke: INK, "stroke-width": 0.6, "stroke-linejoin": "round" }, g);
    mk("rect", { x: cx - w * 0.1, y: baseY - 2.4, width: w * 0.2, height: 0.9, rx: 0.4, fill: "var(--surface)", opacity: 0.6 }, g);
    return { g, screen: { x: sx + 1.4, y: sy + 1.2, w: sw - 2.8, h: sh - 2.6, cx, cy: sy + sh / 2 } };
  }

  /** LƯỚI Ô VUÔNG: góc (x, y), cols×rows ô cạnh `cell`, cách `gap`. Trả về mảng rect (theo hàng). */
  function grid(parent, x, y, cols, rows, cell = 3, gap = 0.8, opts = {}) {
    const o = Object.assign({ fill: "var(--surface)", stroke: INK, rx: 0.5 }, opts);
    const cells = [];
    for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++)
      cells.push(mk("rect", { x: x + c * (cell + gap), y: y + r * (cell + gap), width: cell, height: cell, rx: o.rx, fill: o.fill, stroke: o.stroke, "stroke-width": 0.35 }, parent));
    return cells;
  }

  // ------------------------------------------------------------------ toà chung cư
  /**
   * TOÀ CHUNG CƯ mặt tiền: góc trên-trái (x, y), rộng w, cao h; `floors` tầng căn hộ (mặc định 3) × `cols` căn (3),
   * tầng trệt là SẢNH (cửa kính đôi + hộp quẹt thẻ). Mỗi căn có cửa (ổ khoá màu --acc) và cửa sổ.
   * opts: { floors=3, cols=3, locks=true (vẽ sẵn ổ khoá), lit=false (cửa sổ sáng đèn), roofTank=true }
   * Trả về { g, x, y, w, h, units:[{ g, x, y, w, h, cx, cy, row, col, door, doorPanel, win, lock, lockPt:{cx, cy, s}, walkY }],
   *          lobby:{ g, y, h, cx, doorL, doorR, reader, readerPt:{cx, cy} }, floorH, lobbyH }
   * Cửa sổ sáng: unit.win.setAttribute('fill', B.LIT) · cửa mở: B.openDoor(unit, p) · ổ khoá: V.show/V.hide(unit.lock.g, …)
   */
  function building(parent, x, y, w, h, opts = {}) {
    const o = Object.assign({ floors: 3, cols: 3, locks: true, lit: false, roofTank: true }, opts);
    const g = mk("g", {}, parent);
    const lobbyH = h / (o.floors + 1.2) * 1.2, floorH = (h - lobbyH) / o.floors;
    // thân + mái
    mk("rect", { x, y, width: w, height: h, rx: 0.8, fill: mix(C.data, 10), stroke: INK, "stroke-width": 0.8 }, g);
    mk("rect", { x: x - 1.6, y: y - 2.2, width: w + 3.2, height: 2.4, rx: 0.6, fill: "var(--surface2)", stroke: INK, "stroke-width": 0.7 }, g);
    if (o.roofTank) mk("rect", { x: x + w * 0.72, y: y - 6.2, width: w * 0.14, height: 4.2, rx: 0.8, fill: "var(--surface)", stroke: INK, "stroke-width": 0.6 }, g);
    const units = [];
    const uw = w / o.cols;
    for (let r = 0; r < o.floors; r++) {
      const fy = y + r * floorH;
      // hành lang ngoài (gờ sàn) dưới mỗi tầng
      mk("rect", { x: x - 1, y: fy + floorH - 1.3, width: w + 2, height: 1.3, fill: "var(--surface2)", stroke: INK, "stroke-width": 0.5 }, g);
      for (let c = 0; c < o.cols; c++) {
        const ux = x + c * uw, uy = fy, ug = mk("g", {}, g);
        mk("rect", { x: ux, y: uy, width: uw, height: floorH - 1.3, fill: "none", stroke: INK, "stroke-width": 0.35, opacity: 0.5 }, ug);
        // cửa
        const dw = uw * 0.3, dh = (floorH - 1.3) * 0.7, dx = ux + uw * 0.12, dy = uy + (floorH - 1.3) - dh;
        const door = mk("g", {}, ug);
        mk("rect", { x: dx - 0.5, y: dy - 0.5, width: dw + 1, height: dh + 0.5, fill: INK, opacity: 0.85 }, door); // khung cửa (lộ ra khi mở)
        const doorPanel = mk("rect", { x: dx, y: dy, width: dw, height: dh, rx: 0.4, fill: mix(C.lock, 18, "var(--surface)"), stroke: INK, "stroke-width": 0.55 }, door);
        doorPanel.style.transformOrigin = "left center";
        // cửa sổ
        const wx = ux + uw * 0.52, wy = uy + (floorH - 1.3) * 0.22, ww = uw * 0.36, wh = (floorH - 1.3) * 0.4;
        const win = mk("rect", { x: wx, y: wy, width: ww, height: wh, rx: 0.4, fill: o.lit ? LIT : "var(--surface)", stroke: INK, "stroke-width": 0.5 }, ug);
        mk("path", { d: `M${wx + ww / 2} ${wy} V${wy + wh} M${wx} ${wy + wh / 2} H${wx + ww}`, stroke: INK, "stroke-width": 0.35, opacity: 0.7 }, ug);
        // ổ khoá trên cửa
        const s = Math.min(dw * 0.62, dh * 0.3), lockPt = { cx: dx + dw * 0.66, cy: dy + dh * 0.55, s };
        const lock = o.locks ? padlock(ug, lockPt.cx, lockPt.cy, s) : null;
        units.push({ g: ug, x: ux, y: uy, w: uw, h: floorH - 1.3, cx: ux + uw / 2, cy: uy + (floorH - 1.3) / 2, row: r, col: c,
          door, doorPanel, win, lock, lockPt, walkY: fy + floorH - 1.3, dx, dy, dw, dh });
      }
    }
    // sảnh
    const ly = y + o.floors * floorH, lg = mk("g", {}, g);
    mk("rect", { x, y: ly, width: w, height: lobbyH, fill: mix(C.key, 10), stroke: INK, "stroke-width": 0.6 }, lg);
    const gdW = Math.min(w * 0.11, lobbyH * 0.55), gdH = lobbyH * 0.8, cx = x + w / 2, gdy = ly + lobbyH - gdH;
    mk("rect", { x: cx - gdW - 0.8, y: gdy - 0.8, width: gdW * 2 + 1.6, height: gdH + 0.8, fill: INK, opacity: 0.85 }, lg);
    const doorL = mk("rect", { x: cx - gdW, y: gdy, width: gdW, height: gdH, fill: mix(C.data, 22, "var(--surface)"), stroke: INK, "stroke-width": 0.55 }, lg);
    const doorR = mk("rect", { x: cx, y: gdy, width: gdW, height: gdH, fill: mix(C.data, 22, "var(--surface)"), stroke: INK, "stroke-width": 0.55 }, lg);
    doorL.style.transformOrigin = "left center"; doorR.style.transformOrigin = "right center";
    mk("path", { d: `M${cx - gdW * 0.55} ${gdy + gdH * 0.5} h${gdW * 0.3} M${cx + gdW * 0.25} ${gdy + gdH * 0.5} h${gdW * 0.3}`, stroke: INK, "stroke-width": 0.5 }, lg);
    // hộp quẹt thẻ cạnh cửa sảnh
    const rs = Math.min(5, lobbyH * 0.36), rpx = cx + gdW + 2.2 + rs * 0.5, rpy = gdy + gdH * 0.45;
    const reader = mk("g", {}, lg);
    mk("rect", { x: rpx - rs / 2, y: rpy - rs * 0.6, width: rs, height: rs * 1.2, rx: 0.5, fill: "var(--surface)", stroke: INK, "stroke-width": 0.5 }, reader);
    mk("rect", { x: rpx - rs * 0.3, y: rpy - rs * 0.35, width: rs * 0.6, height: rs * 0.42, rx: 0.3, fill: mix(C.key, 40) }, reader);
    mk("circle", { cx: rpx, cy: rpy + rs * 0.32, r: rs * 0.1, fill: C.good }, reader);
    const lobby = { g: lg, y: ly, h: lobbyH, cx, doorL, doorR, reader, readerPt: { cx: rpx, cy: rpy }, gdW, gdH, gdy, floorY: ly + lobbyH };
    return { g, x, y, w, h, units, lobby, floorH, lobbyH };
  }
  const LIT = "var(--mark, #ffd54a)";
  /** Mở cửa căn hộ dần (p 0→1): cánh cửa xoay quanh bản lề trái. */
  function openDoor(unit, p) {
    const pp = Math.max(0, Math.min(1, p));
    unit.doorPanel.style.transform = pp ? `scaleX(${(1 - 0.72 * pp).toFixed(3)}) skewY(${(-22 * pp).toFixed(2)}deg)` : "";
  }
  /** Mở cửa kính sảnh (p 0→1): hai cánh trượt sang hai bên. */
  function openLobby(lobby, p) {
    const pp = Math.max(0, Math.min(1, p));
    lobby.doorL.style.transform = `translateX(${(-lobby.gdW * 0.8 * pp).toFixed(3)}px)`;
    lobby.doorR.style.transform = `translateX(${(lobby.gdW * 0.8 * pp).toFixed(3)}px)`;
  }

  // ------------------------------------------------------------------ bảng dữ liệu
  /**
   * BẢNG DỮ LIỆU: góc trên-trái (x, y), rộng w. cols = [{ label, f }] (f = tỉ lệ rộng, tổng 1).
   * rows = [[ô, ô, …], …]. opts: { rowH=7, headH=6.5, fs=3.1, lock=true (cột ổ khoá ở đầu mỗi dòng), title }
   * Trả về { g, x, y, w, h, header, rows:[{ g, bg, cells:[text], lock (padlock|null), y, cy, h }] }
   * Dòng sáng: row.bg.setAttribute('fill', B.mix(B.C.data, 30)) · mờ: row.g.style.opacity
   */
  function table(parent, x, y, w, cols, rows, opts = {}) {
    const o = Object.assign({ rowH: 7, headH: 6.5, fs: 3.1, lock: true, title: null }, opts);
    const g = mk("g", {}, parent);
    const lw = o.lock ? o.rowH * 1.1 : 0, cw = w - lw;
    const h = o.headH + rows.length * o.rowH;
    mk("rect", { x, y, width: w, height: h, rx: 1, fill: "var(--surface)", stroke: INK, "stroke-width": 0.7 }, g);
    const header = mk("g", {}, g);
    mk("rect", { x, y, width: w, height: o.headH, rx: 1, fill: "var(--surface2)", stroke: INK, "stroke-width": 0.5 }, header);
    let cxs = [], ax = x + lw;
    cols.forEach((c) => { const cw2 = cw * c.f; cxs.push(ax + cw2 / 2); text(header, ax + cw2 / 2, y + o.headH / 2, c.label, { size: o.fs * 0.9, fill: "var(--dim)", weight: 700 }); ax += cw2; });
    const out = [];
    rows.forEach((cells, i) => {
      const ry = y + o.headH + i * o.rowH, rg = mk("g", {}, g);
      const bg = mk("rect", { x, y: ry, width: w, height: o.rowH, fill: "transparent", stroke: INK, "stroke-width": 0.3, opacity: 1 }, rg);
      mk("line", { x1: x, y1: ry, x2: x + w, y2: ry, stroke: INK, "stroke-width": 0.3, opacity: 0.6 }, rg);
      const lock = o.lock ? padlock(rg, x + lw / 2, ry + o.rowH / 2, o.rowH * 0.5) : null;
      const texts = cells.map((s, j) => text(rg, cxs[j], ry + o.rowH / 2, s, { size: o.fs }));
      out.push({ g: rg, bg, cells: texts, lock, y: ry, cy: ry + o.rowH / 2, h: o.rowH, x, w });
    });
    if (o.lock) mk("line", { x1: x + lw, y1: y, x2: x + lw, y2: y + h, stroke: INK, "stroke-width": 0.3, opacity: 0.5 }, g);
    return { g, x, y, w, h, header, rows: out, colX: cxs };
  }

  // ------------------------------------------------------------------ sơ đồ ba tầng
  /** TRÌNH DUYỆT: tâm (cx, cy), rộng w. */
  function browser(parent, cx, cy, w = 30) {
    const h = w * 0.72, x = cx - w / 2, y = cy - h / 2, g = mk("g", {}, parent);
    mk("rect", { x, y, width: w, height: h, rx: 1.4, fill: "var(--surface)", stroke: INK, "stroke-width": 0.7 }, g);
    mk("rect", { x, y, width: w, height: h * 0.18, rx: 1.4, fill: "var(--surface2)", stroke: INK, "stroke-width": 0.5 }, g);
    [0.08, 0.16, 0.24].forEach((f, i) => mk("circle", { cx: x + w * f, cy: y + h * 0.09, r: w * 0.025, fill: [C.bad, C.lock, C.good][i] }, g));
    mk("rect", { x: x + w * 0.12, y: y + h * 0.32, width: w * 0.76, height: h * 0.14, rx: 0.6, fill: "var(--surface2)" }, g);
    mk("rect", { x: x + w * 0.12, y: y + h * 0.54, width: w * 0.5, height: h * 0.1, rx: 0.5, fill: "var(--surface2)" }, g);
    mk("rect", { x: x + w * 0.12, y: y + h * 0.7, width: w * 0.3, height: h * 0.14, rx: 0.8, fill: mix(C.key, 45) }, g);
    return g;
  }
  /** MÁY CHỦ: tâm (cx, cy), rộng w (tủ rack 3 ngăn). */
  function server(parent, cx, cy, w = 22) {
    const h = w * 1.1, x = cx - w / 2, y = cy - h / 2, g = mk("g", {}, parent);
    mk("rect", { x, y, width: w, height: h, rx: 1.2, fill: "var(--surface)", stroke: INK, "stroke-width": 0.7 }, g);
    for (let i = 0; i < 3; i++) {
      const sy = y + h * (0.08 + i * 0.3);
      mk("rect", { x: x + w * 0.1, y: sy, width: w * 0.8, height: h * 0.22, rx: 0.6, fill: "var(--surface2)", stroke: INK, "stroke-width": 0.4 }, g);
      mk("circle", { cx: x + w * 0.8, cy: sy + h * 0.11, r: w * 0.035, fill: C.good }, g);
      mk("line", { x1: x + w * 0.18, y1: sy + h * 0.11, x2: x + w * 0.55, y2: sy + h * 0.11, stroke: INK, "stroke-width": 0.4, opacity: 0.5 }, g);
    }
    return g;
  }
  /** CƠ SỞ DỮ LIỆU: trụ tròn tâm (cx, cy), rộng w. */
  function db(parent, cx, cy, w = 22) {
    const h = w * 1.05, rx = w / 2, ry = w * 0.16, x = cx - rx, y = cy - h / 2, g = mk("g", {}, parent);
    mk("path", { d: `M${x} ${y + ry} V${y + h - ry} A${rx} ${ry} 0 0 0 ${x + w} ${y + h - ry} V${y + ry}`, fill: mix(C.data, 25), stroke: INK, "stroke-width": 0.7 }, g);
    mk("ellipse", { cx, cy: y + ry, rx, ry, fill: mix(C.data, 45), stroke: INK, "stroke-width": 0.7 }, g);
    [0.45, 0.7].forEach((f) => mk("path", { d: `M${x} ${y + h * f} A${rx} ${ry} 0 0 0 ${x + w} ${y + h * f}`, fill: "none", stroke: INK, "stroke-width": 0.45, opacity: 0.7 }, g));
    return g;
  }
  /** MŨ BẢO VỆ: đặt lên đỉnh (cx, topY), rộng w. Trả về g. */
  function hat(parent, cx, topY, w = 16) {
    const g = mk("g", {}, parent);
    mk("path", { d: `M${cx - w * 0.42} ${topY + w * 0.3} q0 -${w * 0.34} ${w * 0.42} -${w * 0.34} q${w * 0.42} 0 ${w * 0.42} ${w * 0.34} Z`, fill: C.lock, stroke: INK, "stroke-width": 0.6 }, g);
    mk("path", { d: `M${cx - w * 0.5} ${topY + w * 0.3} H${cx + w * 0.5} q${w * 0.08} 0 ${w * 0.04} ${w * 0.1} H${cx - w * 0.46} Z`, fill: mix(C.lock, 60, "var(--stroke)"), stroke: INK, "stroke-width": 0.6, "stroke-linejoin": "round" }, g);
    mk("circle", { cx, cy: topY + w * 0.17, r: w * 0.07, fill: "var(--surface)", stroke: INK, "stroke-width": 0.45 }, g);
    return g;
  }
  /** GÓI TIN / TỜ GIẤY NHỎ chạy trên dây: tâm (cx, cy), cạnh s, màu. */
  function packet(parent, cx, cy, s = 4, color = C.data) {
    const g = mk("g", {}, parent);
    mk("rect", { x: cx - s / 2, y: cy - s * 0.6, width: s, height: s * 1.2, rx: 0.4, fill: "var(--surface)", stroke: INK, "stroke-width": 0.5 }, g);
    mk("line", { x1: cx - s * 0.3, y1: cy - s * 0.2, x2: cx + s * 0.3, y2: cy - s * 0.2, stroke: color, "stroke-width": 0.6, "stroke-linecap": "round" }, g);
    mk("line", { x1: cx - s * 0.3, y1: cy + s * 0.15, x2: cx + s * 0.15, y2: cy + s * 0.15, stroke: "var(--mute)", "stroke-width": 0.5, "stroke-linecap": "round" }, g);
    return g;
  }
  /** DÂY NỐI có mũi tên: từ (x1,y1) tới (x2,y2), hơi cong. Trả về { path, head } — vẽ dần bằng V.draw(path) + V.show(head). */
  function wire(parent, x1, y1, x2, y2, opts = {}) {
    const o = Object.assign({ color: INK, width: 0.8, bend: 0, dashed: false }, opts);
    const mx = (x1 + x2) / 2, my = (y1 + y2) / 2 - o.bend;
    const path = mk("path", { d: `M${x1} ${y1} Q${mx} ${my} ${x2} ${y2}`, fill: "none", stroke: o.color, "stroke-width": o.width, "stroke-linecap": "round" }, parent);
    if (o.dashed) path.setAttribute("stroke-dasharray", "1.6 1.2");
    const ang = Math.atan2(y2 - my, x2 - mx) * 180 / Math.PI;
    const head = mk("path", { d: `M${x2} ${y2} l-3 -1.8 v3.6 Z`, fill: o.color, transform: `rotate(${ang.toFixed(2)} ${x2} ${y2})` }, parent);
    return { path, head };
  }

  return { NS, W, H, C, INK, LIT, mix, mk, art, place, shift, text,
    padlock, lockOpen, keycard, person, sheet, pile, tick, cross, bubble, laptop, grid,
    building, openDoor, openLobby, table, browser, server, db, hat, packet, wire };
})();
