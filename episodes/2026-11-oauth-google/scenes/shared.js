// Bản vẽ dùng chung cho tập "Đăng nhập bằng Google / OAuth" — giao diện paper.
// Ẩn dụ chủ đạo & MÀU cố định cho cả tập:
//   CHÌA KHOÁ (--acc, cam)      = mật khẩu — chiếc "chìa vạn năng", mở được mọi thứ. Nguy hiểm nếu lọt.
//   TẤM VÉ / token (--acc2, ngọc)= quyền có giới hạn, hết hạn. Thứ app thật sự nhận được.
//   KÉT SẮT (--acc3 nhạt)        = nơi Google cất mật khẩu, không bao giờ rời đi.
//   Ô CỬA HÀNG / booth (--acc)   = ỨNG DỤNG — bên xin phép.
//   TOÀ NHÀ bank (--acc3)        = GOOGLE — bên giữ tài khoản.
//   Linh vật "Hộp" (lib.js)      = BẠN — chủ tài khoản.
// Mỗi cảnh có <svg id="art"> phủ kín khung: 160×90 ở 16:9, 90×160 ở 9:16 (1 đơn vị ≈ 1.1vmin).
// Nhãn chữ là thẻ HTML đặt theo toạ độ SVG (M.place).
window.M = (function () {
  const NS = "http://www.w3.org/2000/svg";
  const INK = "var(--stroke)";
  const PAPER = "#fffaf0";
  const W = V.portrait ? 90 : 160, H = V.portrait ? 160 : 90;

  function mk(tag, attrs, parent) {
    const el = document.createElementNS(NS, tag);
    for (const k in attrs) el.setAttribute(k === "style" ? "style" : k, attrs[k]);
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

  /** Dịch/xoay một nhóm SVG bằng attribute transform (không đụng translate/scale của V.show). */
  function shift(g, dx, dy, rot = 0, sc = 1) {
    const cx = g.__cx ?? 0, cy = g.__cy ?? 0;
    let tr = `translate(${(+dx).toFixed(3)} ${(+dy).toFixed(3)})`;
    if (rot || sc !== 1) tr += ` rotate(${(+rot).toFixed(2)} ${cx} ${cy}) translate(${cx} ${cy}) scale(${sc}) translate(${-cx} ${-cy})`;
    g.setAttribute("transform", tr);
  }

  /** CHÌA KHOÁ = mật khẩu. Tâm vòng tay cầm ở (cx,cy); dài `len` sang phải. */
  function key(parent, cx, cy, len, color = "var(--acc)") {
    const g = mk("g", {}, parent);
    g.__cx = cx; g.__cy = cy;
    const rb = len * 0.17, sh = len * 0.1;
    mk("rect", { x: cx + rb * 0.5, y: cy - sh / 2, width: len * 0.72, height: sh, rx: sh * 0.4, fill: color, stroke: INK, "stroke-width": 0.5 }, g);
    // răng cưa ở đầu phải
    const bx = cx + len * 0.78;
    [0, 1].forEach((i) => mk("rect", { x: bx - i * len * 0.12, y: cy + sh / 2, width: len * 0.07, height: sh * (i ? 1.1 : 0.8), rx: 0.3, fill: color, stroke: INK, "stroke-width": 0.5 }, g));
    // tay cầm hình vòng
    mk("circle", { cx, cy, r: rb, fill: color, stroke: INK, "stroke-width": 0.6 }, g);
    mk("circle", { cx, cy, r: rb * 0.42, fill: PAPER, stroke: INK, "stroke-width": 0.5 }, g);
    return g;
  }

  /** TẤM VÉ / token: hình chữ nhật bo góc, có đường đục lỗ dọc + hai khía tròn hai bên. */
  function ticket(parent, cx, cy, w, h, color = "var(--acc2)") {
    const g = mk("g", {}, parent);
    g.__cx = cx; g.__cy = cy;
    const x = cx - w / 2, y = cy - h / 2;
    mk("rect", { x, y, width: w, height: h, rx: h * 0.16, fill: `color-mix(in srgb, ${color} 26%, ${PAPER})`, stroke: INK, "stroke-width": 0.7 }, g);
    // khía răng cưa trái/phải (cắt vé)
    const notch = h * 0.16, px = x + w * 0.34;
    mk("circle", { cx: px, cy: y, r: notch, fill: "var(--bg)", stroke: INK, "stroke-width": 0.5 }, g);
    mk("circle", { cx: px, cy: y + h, r: notch, fill: "var(--bg)", stroke: INK, "stroke-width": 0.5 }, g);
    mk("line", { x1: px, y1: y + notch * 1.4, x2: px, y2: y + h - notch * 1.4, stroke: INK, "stroke-width": 0.45, "stroke-dasharray": "0.9 0.9", "stroke-linecap": "round" }, g);
    // nét trang trí trên cuống vé
    [0.34, 0.5, 0.66].forEach((fy) => mk("line", { x1: px + w * 0.08, y1: y + h * fy, x2: x + w - w * 0.08, y2: y + h * fy, stroke: color, "stroke-width": 0.7, "stroke-linecap": "round" }, g));
    return g;
  }

  /** KÉT SẮT: thân w×h góc trên-trái (x,y). Trả về { group, door, dial }. */
  function vault(parent, x, y, w, h, color = "var(--acc3)") {
    const g = mk("g", {}, parent);
    g.__cx = x + w / 2; g.__cy = y + h / 2;
    mk("rect", { x, y, width: w, height: h, rx: w * 0.06, fill: `color-mix(in srgb, ${color} 22%, var(--surface))`, stroke: INK, "stroke-width": 0.9 }, g);
    const dpad = w * 0.12, dx = x + dpad, dy = y + dpad, dw = w - dpad * 2, dh = h - dpad * 2;
    const door = mk("g", {}, g);
    door.__cx = dx + dw / 2; door.__cy = dy + dh / 2;
    mk("rect", { x: dx, y: dy, width: dw, height: dh, rx: w * 0.04, fill: `color-mix(in srgb, ${color} 34%, var(--surface))`, stroke: INK, "stroke-width": 0.7 }, door);
    const cx = dx + dw * 0.6, cy = dy + dh / 2, r = Math.min(dw, dh) * 0.26;
    const dial = mk("g", {}, door);
    dial.__cx = cx; dial.__cy = cy;
    mk("circle", { cx, cy, r, fill: PAPER, stroke: INK, "stroke-width": 0.7 }, dial);
    mk("circle", { cx, cy, r: r * 0.5, fill: color, stroke: INK, "stroke-width": 0.5 }, dial);
    for (let i = 0; i < 8; i++) { const a = i / 8 * Math.PI * 2; mk("line", { x1: cx + Math.cos(a) * r * 0.72, y1: cy + Math.sin(a) * r * 0.72, x2: cx + Math.cos(a) * r, y2: cy + Math.sin(a) * r, stroke: INK, "stroke-width": 0.45 }, dial); }
    mk("line", { x1: cx, y1: cy, x2: cx, y2: cy - r * 0.85, stroke: INK, "stroke-width": 0.6, "stroke-linecap": "round" }, dial);
    // tay nắm
    mk("rect", { x: dx + dw * 0.08, y: cy - dh * 0.03, width: dw * 0.22, height: dh * 0.06, rx: 0.6, fill: INK }, door);
    return { group: g, door, dial, x, y, w, h, cx: x + w / 2, cy: y + h / 2 };
  }

  /** Ổ KHOÁ treo. cx,cy = tâm thân khoá; s = cỡ. opts.open = mở quai. */
  function lock(parent, cx, cy, s, color = "var(--acc2)", opts = {}) {
    const g = mk("g", {}, parent);
    g.__cx = cx; g.__cy = cy;
    const bw = s, bh = s * 0.82, by = cy - bh / 2;
    const sr = s * 0.34; // bán kính quai
    const shackle = mk("path", {
      d: opts.open
        ? `M${cx - sr} ${by} v${-s * 0.18} a${sr} ${sr} 0 0 1 ${sr * 2} 0`
        : `M${cx - sr} ${by} v${-s * 0.2} a${sr} ${sr} 0 0 1 ${sr * 2} 0 v${s * 0.2}`,
      fill: "none", stroke: INK, "stroke-width": s * 0.14, "stroke-linecap": "round"
    }, g);
    mk("rect", { x: cx - bw / 2, y: by, width: bw, height: bh, rx: s * 0.14, fill: `color-mix(in srgb, ${color} 30%, ${PAPER})`, stroke: INK, "stroke-width": 0.6 }, g);
    mk("circle", { cx, cy: cy - bh * 0.06, r: s * 0.1, fill: INK }, g);
    mk("rect", { x: cx - s * 0.04, y: cy - bh * 0.06, width: s * 0.08, height: bh * 0.26, fill: INK }, g);
    g.__shackle = shackle;
    return g;
  }

  /** Ô CỬA HÀNG = ỨNG DỤNG. Tâm đáy (cx, baseY), rộng w cao h. opts.color. Trả về { group, body, cx, cy }. */
  function booth(parent, cx, baseY, w, h, opts = {}) {
    const color = opts.color || "var(--acc)";
    const g = mk("g", {}, parent);
    const x = cx - w / 2, y = baseY - h;
    g.__cx = cx; g.__cy = y + h / 2;
    const body = mk("g", {}, g);
    mk("rect", { x, y: y + h * 0.26, width: w, height: h * 0.74, rx: w * 0.05, fill: `color-mix(in srgb, ${color} 14%, var(--surface))`, stroke: INK, "stroke-width": 0.85 }, body);
    // mái hiên sọc
    const aw = w * 1.08, ax = cx - aw / 2, ah = h * 0.2;
    mk("rect", { x: ax, y: y + h * 0.08, width: aw, height: ah, rx: 0.8, fill: PAPER, stroke: INK, "stroke-width": 0.7 }, g);
    const n = 6, sw = aw / n;
    for (let i = 0; i < n; i++) if (i % 2) mk("rect", { x: ax + i * sw, y: y + h * 0.08, width: sw, height: ah, fill: `color-mix(in srgb, ${color} 60%, ${PAPER})` }, g);
    mk("rect", { x: ax, y: y + h * 0.08, width: aw, height: ah, rx: 0.8, fill: "none", stroke: INK, "stroke-width": 0.7 }, g);
    // cửa + ô cửa sổ
    mk("rect", { x: cx - w * 0.14, y: baseY - h * 0.4, width: w * 0.28, height: h * 0.4, rx: 0.8, fill: PAPER, stroke: INK, "stroke-width": 0.6 }, body);
    return { group: g, body, cx, cy: y + h / 2, x, y, w, h };
  }

  /** TOÀ NHÀ GOOGLE: tâm đáy (cx, baseY), rộng w cao h. Mặt tiền kiểu ngân hàng (cột + nóc tam giác). */
  function google(parent, cx, baseY, w, h, opts = {}) {
    const color = opts.color || "var(--acc3)";
    const g = mk("g", {}, parent);
    const x = cx - w / 2, y = baseY - h;
    g.__cx = cx; g.__cy = y + h / 2;
    const bodyY = y + h * 0.28;
    mk("rect", { x, y: bodyY, width: w, height: baseY - bodyY, fill: `color-mix(in srgb, ${color} 15%, var(--surface))`, stroke: INK, "stroke-width": 0.9 }, g);
    // nóc tam giác (pediment)
    mk("path", { d: `M${x - w * 0.04} ${bodyY} L${cx} ${y} L${x + w + w * 0.04} ${bodyY} Z`, fill: `color-mix(in srgb, ${color} 26%, var(--surface))`, stroke: INK, "stroke-width": 0.9, "stroke-linejoin": "round" }, g);
    // cột
    const cols = 4, pad = w * 0.12, span = w - pad * 2, cw = span / (cols * 2 - 1), colTop = bodyY + h * 0.06, colBot = baseY - h * 0.08;
    for (let i = 0; i < cols; i++) { const px = x + pad + i * cw * 2; mk("rect", { x: px, y: colTop, width: cw, height: colBot - colTop, rx: cw * 0.3, fill: PAPER, stroke: INK, "stroke-width": 0.55 }, g); }
    mk("rect", { x: x + pad * 0.5, y: colBot, width: w - pad, height: h * 0.07, fill: `color-mix(in srgb, ${color} 30%, var(--surface))`, stroke: INK, "stroke-width": 0.6 }, g);
    return { group: g, cx, cy: y + h / 2, x, y, w, h, color };
  }

  /** Mũi tên cong/thẳng từ (x1,y1) đến (x2,y2). bend = độ cong (vmin lệch khỏi trung điểm, 0 = thẳng).
   *  Trả về { group, line, head }. line là <path> để V.draw; head bật ở cuối. */
  function arrow(parent, x1, y1, x2, y2, opts = {}) {
    const color = opts.color || "var(--dim)";
    const sw = opts.width || 0.8;
    const g = mk("g", {}, parent);
    const mx = (x1 + x2) / 2, my = (y1 + y2) / 2;
    const dx = x2 - x1, dy = y2 - y1, len = Math.hypot(dx, dy) || 1;
    const nx = -dy / len, ny = dx / len, bend = opts.bend || 0;
    const qx = mx + nx * bend, qy = my + ny * bend;
    const line = mk("path", { d: `M${x1} ${y1} Q${qx} ${qy} ${x2} ${y2}`, fill: "none", stroke: color, "stroke-width": sw, "stroke-linecap": "round" }, g);
    // hướng mũi tên tại đầu cuối (tiếp tuyến của Bézier ở p=1): từ Q tới điểm cuối
    const tdx = x2 - qx, tdy = y2 - qy, tl = Math.hypot(tdx, tdy) || 1;
    const ux = tdx / tl, uy = tdy / tl, a = (opts.head || 2.6);
    const head = mk("polygon", {
      points: `${x2},${y2} ${x2 - ux * a - uy * a * 0.6},${y2 - uy * a + ux * a * 0.6} ${x2 - ux * a + uy * a * 0.6},${y2 - uy * a - ux * a * 0.6}`,
      fill: color, stroke: color, "stroke-width": 0.2, "stroke-linejoin": "round"
    }, g);
    return { group: g, line, head };
  }

  /** Dấu check tròn. */
  function check(parent, cx, cy, r, color = "var(--ok)") {
    const g = mk("g", {}, parent);
    g.__cx = cx; g.__cy = cy;
    mk("circle", { cx, cy, r, fill: `color-mix(in srgb, ${color} 24%, ${PAPER})`, stroke: INK, "stroke-width": 0.6 }, g);
    mk("path", { d: `M${cx - r * 0.42} ${cy + r * 0.02} l${r * 0.3} ${r * 0.34} l${r * 0.56} ${-r * 0.6}`, fill: "none", stroke: color, "stroke-width": r * 0.22, "stroke-linecap": "round", "stroke-linejoin": "round" }, g);
    return g;
  }

  /** Dấu x tròn (từ chối / chặn). */
  function cross(parent, cx, cy, r, color = "var(--warn)") {
    const g = mk("g", {}, parent);
    g.__cx = cx; g.__cy = cy;
    mk("circle", { cx, cy, r, fill: `color-mix(in srgb, ${color} 22%, ${PAPER})`, stroke: INK, "stroke-width": 0.6 }, g);
    const d = r * 0.42;
    mk("path", { d: `M${cx - d} ${cy - d} L${cx + d} ${cy + d} M${cx + d} ${cy - d} L${cx - d} ${cy + d}`, fill: "none", stroke: color, "stroke-width": r * 0.2, "stroke-linecap": "round" }, g);
    return g;
  }

  /** ĐỒNG HỒ CÁT: khung + cát trên/dưới. Trả về { group, top, bot } (scale 2 khối cát theo t). */
  function hourglass(parent, cx, cy, s, color = "var(--acc)") {
    const g = mk("g", {}, parent);
    g.__cx = cx; g.__cy = cy;
    const w = s, h = s * 1.3;
    mk("line", { x1: cx - w / 2, y1: cy - h / 2, x2: cx + w / 2, y2: cy - h / 2, stroke: INK, "stroke-width": s * 0.1, "stroke-linecap": "round" }, g);
    mk("line", { x1: cx - w / 2, y1: cy + h / 2, x2: cx + w / 2, y2: cy + h / 2, stroke: INK, "stroke-width": s * 0.1, "stroke-linecap": "round" }, g);
    mk("path", { d: `M${cx - w * 0.4} ${cy - h / 2} L${cx + w * 0.4} ${cy - h / 2} L${cx} ${cy} L${cx - w * 0.4} ${cy - h / 2} Z`, fill: "none", stroke: INK, "stroke-width": 0.55 }, g);
    mk("path", { d: `M${cx - w * 0.4} ${cy + h / 2} L${cx + w * 0.4} ${cy + h / 2} L${cx} ${cy} L${cx - w * 0.4} ${cy + h / 2} Z`, fill: "none", stroke: INK, "stroke-width": 0.55 }, g);
    const top = mk("path", { d: `M${cx - w * 0.34} ${cy - h * 0.44} L${cx + w * 0.34} ${cy - h * 0.44} L${cx} ${cy - h * 0.04} Z`, fill: color }, g);
    const bot = mk("path", { d: `M${cx - w * 0.2} ${cy + h * 0.46} L${cx + w * 0.2} ${cy + h * 0.46} L${cx} ${cy + h * 0.2} Z`, fill: color }, g);
    return { group: g, top, bot, cx, cy };
  }

  return { NS, W, H, PAPER, mk, art, place, shift, key, ticket, vault, lock, booth, google, arrow, check, cross, hourglass };
})();
