// Bản vẽ dùng chung của tập "Phòng chờ ảo".
// Ẩn dụ chủ đạo (tranh cuộn nằm ngang): ĐÁM ĐÔNG người que (cam, --acc) → SẢNH CHỜ ở rìa mạng (ngọc, --acc2)
// → CỬA QUAY (turnstile) → QUẦY BÁN VÉ (tím, --acc3) với KHO VÉ (tủ ngăn kéo) + MÁY THANH TOÁN.
// Ba lớp bảo vệ: lớp 1 giới hạn tần suất = cam · lớp 2 phòng chờ = ngọc · lớp 3 cắt bớt tải = tím.
// --warn = sự cố/sập. Mỗi cảnh có <svg id="art"> phủ kín khung: 160×90 đơn vị ở 16:9, 90×160 ở 9:16
// (1 đơn vị ≈ 1.1vmin → chữ SVG tối thiểu 3.2 đơn vị).
// Máy quay dịu hơn cho cả tập: các cảnh đặt nhiều nhãn gần mép khung, zoom/lia mạnh sẽ cắt nhãn.
// Giữ cảm giác đẩy cận nhưng giảm mức zoom còn 60% và độ lia còn 60% so với giá trị ghi trong cảnh.
(function () {
  const cam = V.camera;
  V.camera = (keys, opts) => cam((keys || []).map((k) => {
    const z = k.zoom ?? (k.on != null ? 1.25 : 1);
    return Object.assign({}, k, { zoom: 1 + (z - 1) * 0.6, strength: (k.strength ?? 0.85) * 0.6 });
  }), opts);
})();

window.Q = (function () {
  const NS = "http://www.w3.org/2000/svg";
  const INK = "var(--stroke)";
  const W = V.portrait ? 90 : 160, H = V.portrait ? 160 : 90;
  const C = {
    crowd: "var(--acc)", hall: "var(--acc2)", shop: "var(--acc3)",
    steel: "color-mix(in srgb, var(--dim) 24%, var(--surface))",
    steelD: "color-mix(in srgb, var(--dim) 45%, var(--surface))",
    hallF: "color-mix(in srgb, var(--acc2) 22%, var(--surface))",
    shopF: "color-mix(in srgb, var(--acc3) 20%, var(--surface))",
    wood: "color-mix(in srgb, #b9864a 55%, var(--surface))",
    sand: "color-mix(in srgb, #e3b04b 80%, var(--surface))",
  };

  const css = document.createElement("style");
  css.textContent = `
    #art { position: absolute; inset: 0; width: 100%; height: 100%; overflow: visible; }
    .lbl { font-family: var(--head); font-size: 4.2vmin; line-height: 1.15; padding: 1vmin 2.2vmin; white-space: nowrap;
           background: var(--surface); color: var(--ink); border: .35vmin solid var(--stroke); border-radius: .8vmin;
           box-shadow: var(--shadow, none); text-align: center; }
    .lbl.big { font-size: 5.4vmin; }
    .lbl.sm { font-size: 3.5vmin; padding: .7vmin 1.6vmin; }
    .lbl.acc { border-color: var(--acc); color: var(--acc); }
    .lbl.acc2 { border-color: var(--acc2); color: var(--acc2); }
    .lbl.acc3 { border-color: var(--acc3); color: var(--acc3); }
    .lbl.warn { border-color: var(--warn); color: var(--warn); }
    .lbl.ok { border-color: var(--ok); color: var(--ok); }
    .chp { font-family: var(--font); font-size: 3.3vmin; font-weight: 700; padding: .6vmin 1.6vmin; white-space: nowrap;
           border-radius: 99vmin; background: var(--surface); border: .3vmin solid var(--stroke); color: var(--ink);
           display: inline-flex; align-items: center; gap: .8vmin; }
    .chp.acc { background: var(--acc); color: var(--surface); }
    .chp.acc2 { background: var(--acc2); color: var(--surface); }
    .chp.acc3 { background: var(--acc3); color: var(--surface); }
    .chp.warn { background: var(--warn); color: var(--surface); }
    .chp.ok { background: var(--ok); color: var(--surface); }
    .chp.dim { color: var(--dim); }
    .hd { font-family: var(--head); font-size: 6vmin; line-height: 1.1; white-space: nowrap; color: var(--ink); }
    .hd b { font-weight: 400; color: var(--acc); }
    .note { font-family: var(--font); font-size: 3vmin; font-weight: 600; color: var(--dim); white-space: nowrap; }
    .ex { font-family: var(--head); font-size: 3.4vmin; color: var(--dim); white-space: nowrap; padding: .3vmin 1.4vmin;
          border: .28vmin dashed var(--dim); border-radius: .8vmin; background: var(--surface); }
    .mono { font-family: var(--mono); }
    .phone { width: 30vmin; height: 52vmin; border-radius: 3.6vmin; border: .7vmin solid var(--stroke); background: var(--surface);
             box-shadow: var(--shadow, none); position: absolute; overflow: hidden; }
    .phone .scr { position: absolute; inset: 3vmin 1.8vmin; display: flex; flex-direction: column; align-items: center;
                  justify-content: center; gap: 2vmin; text-align: center; }
    .phone .scr .icon { font-size: 9vmin; }
    .phone .t1 { font-family: var(--head); font-size: 4.2vmin; line-height: 1.15; color: var(--ink); }
    .phone .t2 { font-family: var(--font); font-size: 3.2vmin; font-weight: 600; line-height: 1.25; color: var(--dim); }
    .phone .bar { width: 22vmin; height: 1.6vmin; border-radius: 1vmin; background: var(--surface2); border: .25vmin solid var(--stroke); overflow: hidden; }
    .phone .bar i { display: block; height: 100%; width: 10%; background: var(--acc2); }
    .phone .notch { position: absolute; left: 50%; top: 1vmin; width: 9vmin; height: 1.4vmin; border-radius: 1vmin; background: var(--stroke); transform: translateX(-50%); }
  `;
  document.head.appendChild(css);

  // ------------------------------------------------------------------ nền tảng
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
  /** Nhóm toạ độ cục bộ (thuộc tính transform của SVG) — không dùng helper V.* trên nhóm này. */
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
  const op = (el, v) => { (typeof el === "string" ? document.querySelector(el) : el).style.opacity = V.clamp(v).toFixed(3); };
  const lerp = V.lerp;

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

  /** Con dấu (chồng lấn có chủ ý — đã gắn data-lint-ignore). api.at(x, y, rot, s). */
  function stamp(parent, word, o = {}) {
    const g = mk("g", { "data-lint-ignore": "" }, parent);
    const L = local(g, 0, 0);
    const fs = o.size || 6, col = o.color || "var(--warn)";
    const w = word.length * fs * 0.58 + 6, h = fs + 4;
    mk("rect", { x: -w / 2, y: -h / 2, width: w, height: h, rx: 1.2, fill: "color-mix(in srgb, var(--surface) 75%, transparent)", stroke: col, "stroke-width": 0.9 }, L);
    mk("rect", { x: -w / 2 + 1, y: -h / 2 + 1, width: w - 2, height: h - 2, rx: 0.8, fill: "none", stroke: col, "stroke-width": 0.35 }, L);
    text(L, 0, 0.3, word, { size: fs, fill: col, font: "var(--head)" });
    const api = { g, L, w, h };
    api.at = (x, y, rot = -10, s = 1) => { setLocal(L, x, y, s, rot); return api; };
    return api;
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

  // ------------------------------------------------------------------ nhân vật & đám đông
  /** Người que (con tốt): chân ở (x, y), cao ≈ 9·s. api.at(x, y, s, rot). */
  function person(parent, x, y, s = 1, col = C.crowd) {
    const g = mk("g", {}, parent);
    const L = local(g, x, y, s);
    const body = mk("path", { d: "M-2.9 0 L-2.9 -2.4 Q-2.9 -5 0 -5 Q2.9 -5 2.9 -2.4 L2.9 0 Z", fill: col, stroke: INK, "stroke-width": 0.4, "stroke-linejoin": "round" }, L);
    const head = mk("circle", { cx: 0, cy: -7.1, r: 1.9, fill: col, stroke: INK, "stroke-width": 0.4 }, L);
    const api = { g, L, body, head, x, y, s };
    api.at = (xx, yy, ss = api.s, rot = 0) => { api.x = xx; api.y = yy; setLocal(L, xx, yy, ss, rot); return api; };
    api.color = (c) => { body.setAttribute("fill", c); head.setAttribute("fill", c); };
    return api;
  }
  /**
   * Đám đông: n người rải trong hình chữ nhật (cx, cy) w×h, xếp theo chiều sâu (y nhỏ vẽ trước).
   * Trả về mảng { p (person), bx, by, r (số ngẫu nhiên 0..1 riêng) }.
   */
  function crowd(parent, cx, cy, w, h, n, seed = 1, s = 1, col = C.crowd) {
    const R = V.rand(seed);
    const pts = [];
    for (let i = 0; i < n; i++) pts.push({ bx: cx + (R() - 0.5) * w, by: cy + (R() - 0.5) * h, r: R() });
    pts.sort((a, b) => a.by - b.by);
    const g = mk("g", {}, parent);
    pts.forEach((q) => { q.p = person(g, q.bx, q.by, s * (0.9 + q.r * 0.2), col); });
    pts.g = g;
    return pts;
  }

  /** Robot nhỏ (bot): chân ở (x, y). */
  function robot(parent, x, y, s = 1) {
    const g = mk("g", {}, parent);
    const L = local(g, x, y, s);
    mk("line", { x1: 0, y1: -11, x2: 0, y2: -14, stroke: INK, "stroke-width": 0.5 }, L);
    mk("circle", { cx: 0, cy: -14.4, r: 1, fill: "var(--warn)", stroke: INK, "stroke-width": 0.35 }, L);
    mk("rect", { x: -4.5, y: -11, width: 9, height: 7, rx: 1.4, fill: C.steel, stroke: "var(--warn)", "stroke-width": 0.6 }, L);
    mk("rect", { x: -3, y: -9.2, width: 6, height: 2.6, rx: 0.8, fill: "var(--stroke)" }, L);
    mk("circle", { cx: -1.4, cy: -7.9, r: 0.6, fill: "var(--warn)" }, L);
    mk("circle", { cx: 1.4, cy: -7.9, r: 0.6, fill: "var(--warn)" }, L);
    mk("rect", { x: -3.6, y: -4, width: 7.2, height: 3.4, rx: 0.8, fill: C.steel, stroke: INK, "stroke-width": 0.45 }, L);
    mk("line", { x1: -2, y1: -0.6, x2: -2, y2: 0, stroke: INK, "stroke-width": 0.8 }, L);
    mk("line", { x1: 2, y1: -0.6, x2: 2, y2: 0, stroke: INK, "stroke-width": 0.8 }, L);
    const api = { g, L };
    api.at = (xx, yy, ss = s, rot = 0) => { setLocal(L, xx, yy, ss, rot); return api; };
    return api;
  }

  // ------------------------------------------------------------------ máy móc
  /** Tủ máy chủ: đáy giữa ở (x, y), cao 26·s. api.load(k) (0..1) · api.led(i, on) · api.at(x, y, s, rot). */
  function server(parent, x, y, s = 1, o = {}) {
    const g = mk("g", {}, parent);
    const L = local(g, x, y, s);
    mk("rect", { x: -6.5, y: -26, width: 13, height: 26, rx: 1.2, fill: C.steel, stroke: INK, "stroke-width": 0.6 }, L);
    const leds = [];
    for (let i = 0; i < 4; i++) {
      mk("rect", { x: -5, y: -23.6 + i * 5.8, width: 10, height: 4.4, rx: 0.6, fill: "var(--surface)", stroke: INK, "stroke-width": 0.4 }, L);
      mk("line", { x1: -3.6, y1: -21.4 + i * 5.8, x2: 1.4, y2: -21.4 + i * 5.8, stroke: "var(--mute)", "stroke-width": 0.5, "stroke-linecap": "round" }, L);
      leds.push(mk("circle", { cx: 3.2, cy: -21.4 + i * 5.8, r: 0.8, fill: "var(--ok)", stroke: INK, "stroke-width": 0.25 }, L));
    }
    // thanh tải trên nóc
    const barBg = mk("rect", { x: -6.5, y: -30.4, width: 13, height: 2.6, rx: 0.8, fill: "var(--surface)", stroke: INK, "stroke-width": 0.4 }, L);
    const bar = mk("rect", { x: -6.1, y: -30, width: 0, height: 1.8, rx: 0.5, fill: "var(--ok)" }, L);
    const api = { g, L, leds, bar, barBg, x, y, s };
    api.load = (k, col) => {
      k = V.clamp(k);
      bar.setAttribute("width", (12.2 * k).toFixed(2));
      bar.setAttribute("fill", col || (k < 0.5 ? "var(--ok)" : k < 0.8 ? "color-mix(in srgb, var(--acc) 55%, #e8b400)" : k < 0.95 ? "var(--acc)" : "var(--warn)"));
    };
    api.led = (i, c) => leds[i].setAttribute("fill", c);
    api.at = (xx, yy, ss = s, rot = 0) => setLocal(L, xx, yy, ss, rot);
    if (o.noBar) { barBg.style.display = "none"; bar.style.display = "none"; }
    api.load(o.load ?? 0.2);
    return api;
  }

  /** Cửa quay (turnstile) nhìn nghiêng: chân ở (x, y). api.set(gócĐộ) quay ba cánh. */
  function turnstile(parent, x, y, s = 1, col = C.hall) {
    const g = mk("g", {}, parent);
    const L = local(g, x, y, s);
    mk("rect", { x: -3, y: -15, width: 6, height: 15, rx: 1, fill: C.steelD, stroke: INK, "stroke-width": 0.55 }, L);
    mk("rect", { x: -4.2, y: -17, width: 8.4, height: 3, rx: 1, fill: col, stroke: INK, "stroke-width": 0.5 }, L);
    const arms = mk("g", {}, L);
    const hub = mk("circle", { cx: 0, cy: -10, r: 1.6, fill: "var(--surface)", stroke: INK, "stroke-width": 0.5 }, L);
    const lines = [0, 1, 2].map(() => mk("line", { x1: 0, y1: -10, x2: 0, y2: -10, stroke: INK, "stroke-width": 1.1, "stroke-linecap": "round" }, arms));
    const api = { g, L, hub };
    api.set = (deg) => {
      lines.forEach((ln, i) => {
        const a = (deg + i * 120) * Math.PI / 180;
        ln.setAttribute("x2", (Math.cos(a) * 9).toFixed(2));
        ln.setAttribute("y2", (-10 + Math.sin(a) * 3 + 2.2).toFixed(2));
        ln.setAttribute("stroke-width", (0.8 + 0.5 * (Math.sin(a) + 1) / 2).toFixed(2));
      });
    };
    api.set(-30);
    return api;
  }

  /**
   * Quầy bán vé (tím): đáy giữa ở (x, y), rộng 46·s, cao ≈ 36·s. Có biển tên, 3 ô cửa quầy, cửa chính.
   * api.sign (thẻ biển) · api.wins[] · api.door · api.light(k) (0 tối → 1 sáng đèn).
   */
  function shop(parent, x, y, s = 1, o = {}) {
    const g = mk("g", {}, parent);
    const L = local(g, x, y, s);
    mk("rect", { x: -23, y: -26, width: 46, height: 26, rx: 1, fill: C.shopF, stroke: INK, "stroke-width": 0.7 }, L);
    mk("path", { d: "M-26 -26 L0 -37 L26 -26 Z", fill: C.shop, stroke: INK, "stroke-width": 0.7, "stroke-linejoin": "round" }, L);
    const sign = mk("g", {}, L);
    mk("rect", { x: -15, y: -24, width: 30, height: 6.4, rx: 1, fill: "var(--surface)", stroke: INK, "stroke-width": 0.5 }, sign);
    const signTxt = text(sign, 0, -20.7, o.label || "Quầy bán vé", { size: 4.2, fill: "var(--acc3)" });
    const wins = [];
    [-15, 0, 15].forEach((wx, i) => {
      if (i === 1) return;
      const wg = mk("g", {}, L);
      mk("rect", { x: wx - 5, y: -15.5, width: 10, height: 8, rx: 0.8, fill: "color-mix(in srgb, #ffe08a 30%, var(--surface))", stroke: INK, "stroke-width": 0.5 }, wg);
      mk("line", { x1: wx - 5.6, y1: -7.5, x2: wx + 5.6, y2: -7.5, stroke: INK, "stroke-width": 0.9, "stroke-linecap": "round" }, wg);
      wins.push(wg);
    });
    const door = mk("rect", { x: -4.5, y: -14, width: 9, height: 14, rx: 0.8, fill: "color-mix(in srgb, var(--acc3) 45%, var(--surface))", stroke: INK, "stroke-width": 0.55 }, L);
    const api = { g, L, sign, signTxt, wins, door, x, y, s, top: y - 37 * s, left: x - 26 * s, right: x + 26 * s };
    return api;
  }

  /**
   * Sảnh chờ (ngọc): đáy giữa ở (x, y), rộng w·s, cao 22·s, mái hiên lượn sóng + nhãn trên mái.
   */
  function hall(parent, x, y, s = 1, o = {}) {
    const g = mk("g", {}, parent);
    const w = o.w || 44;
    const L = local(g, x, y, s);
    mk("rect", { x: -w / 2, y: -20, width: w, height: 20, rx: 1, fill: C.hallF, stroke: INK, "stroke-width": 0.7 }, L);
    // mái hiên sọc
    const n = Math.round(w / 6);
    const sw = (w + 4) / n;
    let d = `M${-w / 2 - 2} -27 H${w / 2 + 2} V-21`;
    for (let i = n - 1; i >= 0; i--) d += ` Q${(-w / 2 - 2 + (i + 0.5) * sw).toFixed(2)} -17.6 ${(-w / 2 - 2 + i * sw).toFixed(2)} -21`;
    d += " Z";
    mk("path", { d, fill: C.hall, stroke: INK, "stroke-width": 0.6, "stroke-linejoin": "round" }, L);
    for (let i = 1; i < n; i += 2) mk("rect", { x: -w / 2 - 2 + i * sw, y: -27, width: sw, height: 6, fill: "color-mix(in srgb, var(--surface) 70%, transparent)" }, L);
    let label = null;
    if (o.label !== false) {
      mk("rect", { x: -17, y: -33.5, width: 34, height: 6.2, rx: 1, fill: "var(--surface)", stroke: INK, "stroke-width": 0.5 }, L);
      label = text(L, 0, -30.4, o.label || "Phòng chờ", { size: 4.2, fill: "var(--acc2)" });
    }
    return { g, L, label, x, y, s, w };
  }

  /** Tủ kho vé (tím): góc trên trái (x, y), rows×cols ngăn có nhãn ghế. Trả về { g, drawers:[{g, rect, label, cx, cy, id}] }. */
  function stock(parent, x, y, o = {}) {
    const rows = o.rows || 3, cols = o.cols || 3, dw = o.dw || 12, dh = o.dh || 7, pad = 2, gap = 1.4;
    const w = cols * dw + (cols - 1) * gap + pad * 2, h = rows * dh + (rows - 1) * gap + pad * 2;
    const g = mk("g", {}, parent);
    mk("rect", { x: x + 1.5, y: y + h, width: 3, height: 2, rx: 0.5, fill: INK }, g);
    mk("rect", { x: x + w - 4.5, y: y + h, width: 3, height: 2, rx: 0.5, fill: INK }, g);
    const body = mk("rect", { x, y, width: w, height: h, rx: 1.4, fill: "color-mix(in srgb, var(--acc3) 32%, var(--surface))", stroke: INK, "stroke-width": 0.75 }, g);
    const drawers = [];
    const ids = o.ids || [];
    for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
      const dx = x + pad + c * (dw + gap), dy = y + pad + r * (dh + gap);
      const dg = mk("g", {}, g);
      const rect = mk("rect", { x: dx, y: dy, width: dw, height: dh, rx: 0.8, fill: "color-mix(in srgb, var(--acc3) 10%, var(--surface))", stroke: INK, "stroke-width": 0.5 }, dg);
      const id = ids[r * cols + c] || (String.fromCharCode(65 + r) + (c + 1));
      const label = text(dg, dx + dw / 2, dy + dh * 0.42, id, { font: "var(--mono)", size: o.fs || 3.3, weight: 700, fill: "var(--ink)" });
      mk("rect", { x: dx + dw / 2 - 2.4, y: dy + dh - 1.6, width: 4.8, height: 0.9, rx: 0.4, fill: INK }, dg);
      drawers.push({ g: dg, rect, label, cx: dx + dw / 2, cy: dy + dh / 2, x: dx, y: dy, w: dw, h: dh, id });
    }
    return { g, body, drawers, x, y, w, h };
  }

  /** Máy quẹt thẻ thanh toán: đáy giữa (x, y), cao 24·s. api.screen (rect) · api.led. */
  function payTerm(parent, x, y, s = 1) {
    const g = mk("g", {}, parent);
    const L = local(g, x, y, s);
    mk("path", { d: "M-7 0 L-8 -20 Q-8 -24 -4 -24 H4 Q8 -24 8 -20 L7 0 Z", fill: C.steel, stroke: INK, "stroke-width": 0.65, "stroke-linejoin": "round" }, L);
    const screen = mk("rect", { x: -5.5, y: -21.5, width: 11, height: 7, rx: 0.8, fill: "color-mix(in srgb, var(--acc2) 30%, var(--surface))", stroke: INK, "stroke-width": 0.45 }, L);
    for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) mk("rect", { x: -4.6 + c * 3.4, y: -12.5 + r * 3.2, width: 2.4, height: 2, rx: 0.5, fill: "var(--surface)", stroke: INK, "stroke-width": 0.3 }, L);
    mk("rect", { x: -5.5, y: -25.6, width: 11, height: 1.4, rx: 0.6, fill: INK }, L); // khe thẻ
    const led = mk("circle", { cx: 5.6, cy: -2.2, r: 0.8, fill: "var(--ok)", stroke: INK, "stroke-width": 0.25 }, L);
    return { g, L, screen, led };
  }

  /** Máy phát số kiểu ngân hàng: đáy giữa (x, y), cao 40·s. api.btn · api.slotY (toạ độ khe trong hệ cục bộ). */
  function dispenser(parent, x, y, s = 1) {
    const g = mk("g", {}, parent);
    const L = local(g, x, y, s);
    mk("rect", { x: -4, y: -14, width: 8, height: 14, fill: C.steelD, stroke: INK, "stroke-width": 0.6 }, L);
    mk("rect", { x: -8, y: -1.4, width: 16, height: 1.6, rx: 0.6, fill: INK }, L);
    mk("rect", { x: -11, y: -40, width: 22, height: 27, rx: 2.4, fill: C.hallF, stroke: INK, "stroke-width": 0.75 }, L);
    mk("rect", { x: -8.5, y: -37.5, width: 17, height: 8, rx: 1, fill: "var(--surface)", stroke: INK, "stroke-width": 0.45 }, L);
    text(L, 0, -33.4, "LẤY SỐ", { size: 3.6, fill: "var(--acc2)", font: "var(--font)", weight: 800 });
    const btn = mk("circle", { cx: 0, cy: -24, r: 3.4, fill: "var(--acc)", stroke: INK, "stroke-width": 0.6 }, L);
    mk("rect", { x: -6, y: -17.6, width: 12, height: 1.6, rx: 0.7, fill: INK }, L);
    return { g, L, btn, slotY: -16.8, x, y, s };
  }

  /** Đồng hồ treo: tâm (x, y), bán kính r. api.set(phútQuay, giờQuay) — đơn vị vòng. */
  function clock(parent, x, y, r = 8, col = "var(--acc)") {
    const g = mk("g", {}, parent);
    mk("circle", { cx: x, cy: y, r: r + 0.8, fill: col, stroke: INK, "stroke-width": 0.6 }, g);
    mk("circle", { cx: x, cy: y, r, fill: "var(--surface)", stroke: INK, "stroke-width": 0.5 }, g);
    for (let i = 0; i < 12; i++) {
      const a = i / 12 * Math.PI * 2;
      mk("line", { x1: x + Math.sin(a) * r * 0.78, y1: y - Math.cos(a) * r * 0.78, x2: x + Math.sin(a) * r * 0.92, y2: y - Math.cos(a) * r * 0.92, stroke: INK, "stroke-width": i % 3 ? 0.35 : 0.7 }, g);
    }
    const hh = mk("line", { x1: x, y1: y, x2: x, y2: y - r * 0.5, stroke: INK, "stroke-width": 1.1, "stroke-linecap": "round" }, g);
    const mh = mk("line", { x1: x, y1: y, x2: x, y2: y - r * 0.76, stroke: INK, "stroke-width": 0.7, "stroke-linecap": "round" }, g);
    mk("circle", { cx: x, cy: y, r: 0.9, fill: INK }, g);
    [hh, mh].forEach((h) => { h.style.transformBox = "view-box"; h.style.transformOrigin = "0 0"; });
    const api = { g, mh, hh, x, y, r };
    api.set = (m, h) => {
      mh.setAttribute("transform", `rotate(${(m * 360).toFixed(1)} ${x} ${y})`);
      hh.setAttribute("transform", `rotate(${((h ?? m / 12) * 360).toFixed(1)} ${x} ${y})`);
    };
    api.set(0, 10 / 12);
    return api;
  }

  /** Đồng hồ cát: tâm (x, y), cao 20·s. api.set(p) — p: 0 đầy trên → 1 chảy hết. api.at(x, y, s, rot). */
  function hourglass(parent, x, y, s = 1) {
    const g = mk("g", {}, parent);
    const L = local(g, x, y, s);
    mk("rect", { x: -7, y: -11, width: 14, height: 1.8, rx: 0.6, fill: C.wood, stroke: INK, "stroke-width": 0.45 }, L);
    mk("rect", { x: -7, y: 9.2, width: 14, height: 1.8, rx: 0.6, fill: C.wood, stroke: INK, "stroke-width": 0.45 }, L);
    const top = mk("path", { d: "", fill: C.sand }, L);
    const bot = mk("path", { d: "", fill: C.sand }, L);
    const stream = mk("line", { x1: 0, y1: 0, x2: 0, y2: 8, stroke: C.sand, "stroke-width": 0.5 }, L);
    mk("path", { d: "M-5.5 -9.2 Q-5.5 -3 -0.8 0 Q-5.5 3 -5.5 9.2 H5.5 Q5.5 3 0.8 0 Q5.5 -3 5.5 -9.2 Z", fill: "color-mix(in srgb, var(--surface) 35%, transparent)", stroke: INK, "stroke-width": 0.55 }, L);
    const api = { g, L };
    api.set = (p) => {
      p = V.clamp(p);
      const ht = 8 * (1 - p), hb = 8 * p;
      const wt = 0.8 + 4.6 * (ht / 8);
      top.setAttribute("d", ht > 0.1 ? `M${-wt} ${-ht} L-0.6 -0.4 L0.6 -0.4 L${wt} ${-ht} Z` : "");
      bot.setAttribute("d", hb > 0.1 ? `M-5.4 9.2 Q0 ${9.2 - hb * 1.5} 5.4 9.2 Z` : "");
      stream.style.opacity = p > 0.01 && p < 0.99 ? 1 : 0;
    };
    api.at = (xx, yy, ss = s, rot = 0) => setLocal(L, xx, yy, ss, rot);
    api.set(0);
    return api;
  }

  /** Nút tải lại tròn (mũi tên xoay): tâm (x, y), bán kính r. */
  function reloadBtn(parent, x, y, r = 3.2, col = "var(--acc)") {
    const g = mk("g", {}, parent);
    const L = local(g, x, y, 1);
    mk("circle", { cx: 0, cy: 0, r, fill: "var(--surface)", stroke: col, "stroke-width": 0.6 }, L);
    const k = r / 3.2;
    mk("path", { d: `M${1.8 * k} ${-1.4 * k} A${2 * k} ${2 * k} 0 1 0 ${2 * k} ${0.6 * k}`, fill: "none", stroke: col, "stroke-width": 0.7, "stroke-linecap": "round" }, L);
    mk("path", { d: `M${2.3 * k} ${-2.6 * k} L${2 * k} ${-0.9 * k} L${0.4 * k} ${-1.6 * k}`, fill: "none", stroke: col, "stroke-width": 0.7, "stroke-linecap": "round", "stroke-linejoin": "round" }, L);
    const api = { g, L };
    api.at = (xx, yy, ss = 1, rot = 0) => setLocal(L, xx, yy, ss, rot);
    return api;
  }

  /** Phiếu số thứ tự: tâm (x, y). api.num (text) · api.at(). */
  function slip(parent, num, sub, o = {}) {
    const g = mk("g", {}, parent);
    const L = local(g, 0, 0);
    const w = o.w || 26, h = o.h || 15;
    let d = `M${-w / 2} ${-h / 2} H${w / 2} V${h / 2}`;
    const n = 8;
    for (let i = n; i > 0; i--) d += ` L${(-w / 2 + (i - 0.5) * w / n).toFixed(2)} ${h / 2 - 1} L${(-w / 2 + (i - 1) * w / n).toFixed(2)} ${h / 2}`;
    d += " Z";
    mk("path", { d, fill: "var(--surface)", stroke: INK, "stroke-width": 0.5, "stroke-linejoin": "round" }, L);
    mk("rect", { x: -w / 2, y: -h / 2, width: w, height: 3, fill: C.hall }, L);
    const numT = text(L, 0, sub ? -1.2 : 0.6, num, { font: "var(--mono)", size: o.fs || 6, weight: 800, fill: "var(--ink)" });
    const subT = sub ? text(L, 0, h / 2 - 3.4, sub, { font: "var(--font)", size: 3.3, weight: 600, fill: "var(--dim)" }) : null;
    const api = { g, L, numT, subT, w, h };
    api.at = (x, y, s = 1, rot = 0) => { setLocal(L, x, y, s, rot); return api; };
    return api;
  }

  /** Thẻ vào cửa có con dấu chữ ký: tâm (x, y). */
  function pass(parent, o = {}) {
    const g = mk("g", {}, parent);
    const L = local(g, 0, 0);
    const w = o.w || 30, h = o.h || 19;
    mk("rect", { x: -w / 2, y: -h / 2, width: w, height: h, rx: 1.6, fill: "var(--surface)", stroke: INK, "stroke-width": 0.6 }, L);
    mk("rect", { x: -w / 2, y: -h / 2, width: w, height: 4.4, rx: 1.6, fill: C.hall, stroke: INK, "stroke-width": 0.45 }, L);
    text(L, -w / 2 + 3, -h / 2 + 2.3, "VÉ VÀO CỬA", { anchor: "start", size: 3.2, font: "var(--font)", weight: 800, fill: "var(--surface)" });
    const seal = mk("g", {}, L);
    mk("circle", { cx: w / 2 - 7, cy: 2.5, r: 5, fill: "color-mix(in srgb, var(--acc) 15%, var(--surface))", stroke: "var(--acc)", "stroke-width": 0.6 }, seal);
    mk("circle", { cx: w / 2 - 7, cy: 2.5, r: 3.8, fill: "none", stroke: "var(--acc)", "stroke-width": 0.3, "stroke-dasharray": "0.8 0.6" }, seal);
    mk("path", { d: `M${w / 2 - 9} 2.6 l1.4 1.5 l2.8 -3`, fill: "none", stroke: "var(--acc)", "stroke-width": 0.75, "stroke-linecap": "round", "stroke-linejoin": "round" }, seal);
    [0, 1, 2].forEach((i) => mk("line", { x1: -w / 2 + 3, x2: -w / 2 + (i === 2 ? 9 : 13), y1: -1 + i * 3, y2: -1 + i * 3, stroke: "var(--mute)", "stroke-width": 0.7, "stroke-linecap": "round" }, L));
    const api = { g, L, seal, w, h };
    api.at = (x, y, s = 1, rot = 0) => { setLocal(L, x, y, s, rot); return api; };
    return api;
  }

  /** Tủ hồ sơ nhỏ / hộp chồng giấy việc: chồng n tờ, đáy giữa (x, y). */
  function papers(parent, x, y, n, s = 1) {
    const g = mk("g", {}, parent);
    const L = local(g, x, y, s);
    const R = V.rand(n * 7 + 3);
    const sheets = [];
    for (let i = 0; i < n; i++) {
      const r = mk("rect", { x: -5 + (R() - 0.5) * 1.6, y: -(i + 1) * 1.5, width: 10, height: 1.4, rx: 0.3, fill: "var(--surface)", stroke: INK, "stroke-width": 0.3 }, L);
      sheets.push(r);
    }
    return { g, L, sheets };
  }

  /** Hàng rào cọc (nhìn nghiêng) có cổng ở giữa: chân ở y, tâm x, cao h. Trả về { g, gateX }. */
  function fence(parent, x, y, h, col, o = {}) {
    const g = mk("g", {}, parent);
    const n = o.n || 6, gap = o.gap || 9, sp = o.sp || 3.2;
    const half = (n / 2) * sp;
    const xs = [];
    for (let i = 0; i < n; i++) xs.push(i < n / 2 ? x - gap / 2 - half + i * sp + sp / 2 : x + gap / 2 + (i - n / 2) * sp + sp / 2);
    [-1, 1].forEach((s) => {
      const a = s < 0 ? x - gap / 2 - half : x + gap / 2, b = a + half;
      mk("rect", { x: a, y: y - h * 0.72, width: half, height: 1.3, rx: 0.4, fill: col, stroke: INK, "stroke-width": 0.35 }, g);
      mk("rect", { x: a, y: y - h * 0.35, width: half, height: 1.3, rx: 0.4, fill: col, stroke: INK, "stroke-width": 0.35 }, g);
    });
    xs.forEach((px) => mk("path", { d: `M${px - 1} ${y} V${y - h + 1.4} L${px} ${y - h} L${px + 1} ${y - h + 1.4} V${y} Z`, fill: col, stroke: INK, "stroke-width": 0.4, "stroke-linejoin": "round" }, g));
    // hai trụ cổng
    [x - gap / 2, x + gap / 2].forEach((px) => mk("rect", { x: px - 1, y: y - h - 2, width: 2, height: h + 2, rx: 0.5, fill: col, stroke: INK, "stroke-width": 0.45 }, g));
    return { g, gateX: x };
  }

  return { NS, W, H, C, INK, mk, fence, local, setLocal, art, place, shift, text, fmt, op, lerp, arrow, drawArrow, stamp, badge,
    person, crowd, robot, server, turnstile, shop, hall, stock, payTerm, dispenser, clock, hourglass, reloadBtn, slip, pass, papers };
})();
