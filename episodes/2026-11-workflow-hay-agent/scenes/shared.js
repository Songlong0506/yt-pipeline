// Bản vẽ dùng chung — tập "Workflow hay AI agent?"
// Ẩn dụ chủ đạo: WORKFLOW = ĐƯỜNG RAY vẽ sẵn (--acc2, ngọc) với các GA = nút; tàu chỉ chạy trên ray.
//                AGENT    = CHIẾC XE CÓ TÀI XẾ (--acc, cam) tự chọn đường trên BẢN ĐỒ thành phố.
//                AI/model = ga/khối TÍM (--acc3) có icon sparkle.
// Mỗi cảnh có <svg id="art"> phủ kín khung: 160×90 đơn vị ở 16:9, 90×160 ở 9:16 (1 đơn vị ≈ 1.1vmin).
// Nhãn chữ là thẻ HTML (.tag) đặt theo toạ độ SVG bằng M.place để dùng font và V.show.
// QUY ƯỚC: hàm dựng hình chạy MỘT lần ở đầu script (ngoài V.scene); trong V.scene chỉ gọi các hàm cập nhật
// (rail.reveal, M.ride, M.drive, trail.reveal, sig.set…). Thêm hàm mới thì THÊM, đừng đổi hàm đã có.
window.M = (function () {
  const NS = "http://www.w3.org/2000/svg";
  const INK = "var(--stroke)";
  const PAPER = "#fffaf0";
  const W = V.portrait ? 90 : 160, H = V.portrait ? 160 : 90;
  const C = { wf: "var(--acc2)", agent: "var(--acc)", ai: "var(--acc3)", warn: "var(--warn)", ok: "var(--ok)" };

  function mk(tag, attrs, parent) {
    const el = document.createElementNS(NS, tag);
    for (const k in attrs) el.setAttribute(k, attrs[k]);
    el.style.transformBox = "fill-box";
    el.style.transformOrigin = "center";
    if (parent) parent.appendChild(el);
    return el;
  }

  /** Khởi tạo #art đúng khung (160×90 hoặc 90×160), trả về svg. */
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

  /** Đơn vị SVG → vmin (dùng cho V.camera({on:[x,y]}) — độ lệch so với tâm khung). */
  const vm = (u) => u * 160 / 144;
  /** Điểm SVG (x,y) → độ lệch máy quay [dx, dy] tính bằng vmin so với tâm khung. */
  const camAt = (x, y) => [vm(x - W / 2), vm(y - H / 2)];

  /** Dịch/xoay/co một nhóm bằng attribute transform (không đụng translate/scale của V.show). */
  function shift(g, dx, dy, rot = 0, sc = 1) {
    g.setAttribute("transform", `translate(${dx.toFixed(3)} ${dy.toFixed(3)})` +
      (rot ? ` rotate(${rot.toFixed(2)})` : "") + (sc !== 1 ? ` scale(${sc.toFixed(3)})` : ""));
  }

  /** Icon của lib.js đặt vào SVG: tâm (x, y), cạnh s. Trả về phần tử <svg>. */
  function icon(parent, name, x, y, s, color) {
    const el = mk("svg", { x: x - s / 2, y: y - s / 2, width: s, height: s, viewBox: "0 0 24 24", fill: "none",
      stroke: color || INK, "stroke-width": 2, "stroke-linecap": "round", "stroke-linejoin": "round" }, parent);
    el.innerHTML = V.icon(name).replace(/^<svg[^>]*>/, "").replace(/<\/svg>$/, "");
    return el;
  }

  /** Lấy mẫu một đường SVG `d`: { len, at(p)→{x,y,a}, partial(p)→d, pts }. a = góc tiếp tuyến (độ). */
  function sampler(d, step = 0.6) {
    const p = mk("path", { d, fill: "none", stroke: "none" }, art());
    const len = p.getTotalLength();
    const n = Math.max(2, Math.ceil(len / step));
    const pts = [];
    for (let i = 0; i <= n; i++) { const q = p.getPointAtLength(len * i / n); pts.push([q.x, q.y]); }
    p.remove();
    const at = (u) => {
      u = Math.min(1, Math.max(0, u));
      const f = u * n, i = Math.min(n - 1, Math.floor(f)), k = f - i;
      const [x0, y0] = pts[i], [x1, y1] = pts[i + 1];
      return { x: x0 + (x1 - x0) * k, y: y0 + (y1 - y0) * k, a: Math.atan2(y1 - y0, x1 - x0) * 180 / Math.PI };
    };
    const partial = (u) => {
      u = Math.min(1, Math.max(0, u));
      if (u <= 0) return "M0 0";
      const f = u * n, i = Math.floor(f);
      let s = `M${pts[0][0].toFixed(2)} ${pts[0][1].toFixed(2)}`;
      for (let j = 1; j <= Math.min(i, n); j++) s += ` L${pts[j][0].toFixed(2)} ${pts[j][1].toFixed(2)}`;
      if (i < n) { const e = at(u); s += ` L${e.x.toFixed(2)} ${e.y.toFixed(2)}`; }
      return s;
    };
    return { d, len, n, pts, at, partial };
  }

  /**
   * ĐƯỜNG RAY dọc theo đường `d` (vd "M10 50 L150 50" hoặc cong "M10 60 C 50 20, 110 20, 150 60").
   * opts: { color (ray, mặc định --acc2), gauge (khoảng cách 2 ray, 2.2), tie (độ dài tà vẹt, 4), parent }
   * Trả về { group, path: sampler, reveal(p) } — reveal(0..1) vẽ dần ray + tà vẹt từ đầu tuyến (mặc định hiện đủ).
   */
  function rail(svg, d, opts = {}) {
    const o = Object.assign({ color: C.wf, gauge: 2.2, tie: 4, gap: 2.2, parent: svg }, opts);
    const g = mk("g", { class: "rail" }, o.parent);
    const s = sampler(d, 0.5);
    const ties = [];
    const tg = mk("g", {}, g);
    for (let L = o.gap / 2; L < s.len; L += o.gap) {
      const q = s.at(L / s.len), r = q.a * Math.PI / 180, nx = -Math.sin(r), ny = Math.cos(r);
      const h = o.tie / 2;
      ties.push([L / s.len, mk("line", { x1: q.x + nx * h, y1: q.y + ny * h, x2: q.x - nx * h, y2: q.y - ny * h,
        stroke: "color-mix(in srgb, var(--stroke) 55%, var(--bg))", "stroke-width": 0.9, "stroke-linecap": "round" }, tg)]);
    }
    const side = (k) => s.pts.map(([x, y], i) => {
      const a = s.pts[Math.min(i + 1, s.n)], b = s.pts[Math.max(i - 1, 0)];
      const r = Math.atan2(a[1] - b[1], a[0] - b[0]);
      return [x - Math.sin(r) * k, y + Math.cos(r) * k];
    });
    const toD = (pts) => "M" + pts.map(([x, y]) => `${x.toFixed(2)} ${y.toFixed(2)}`).join(" L");
    const rails = [o.gauge / 2, -o.gauge / 2].map((k) =>
      mk("path", { d: toD(side(k)), fill: "none", stroke: o.color, "stroke-width": 0.75, "stroke-linecap": "round", "stroke-linejoin": "round" }, g));
    const lens = rails.map((r) => r.getTotalLength());
    function reveal(p) {
      p = Math.min(1, Math.max(0, p));
      // p = 0: ẩn hẳn nét ray (đầu nét tròn sẽ để lại một chấm nếu chỉ dùng dashoffset)
      rails.forEach((r, i) => { r.style.strokeDasharray = lens[i]; r.style.strokeDashoffset = lens[i] * (1 - p); r.style.visibility = p > 0 ? "visible" : "hidden"; });
      ties.forEach(([u, el]) => { el.style.opacity = u <= p ? 1 : 0; });
    }
    reveal(1);
    return { group: g, path: s, rails, reveal };
  }

  /**
   * GA = một nút của workflow (khối vuông bo góc kiểu nút kéo thả, KHÔNG logo). Tâm (x, y), cạnh s (mặc định 14).
   * opts: { icon: 'doc', color (dải trên, mặc định --acc2), ai: true → khối tím có sparkle, num: số thứ tự nhỏ }
   * Trả về { group, x, y, s, body }.
   */
  function station(svg, x, y, opts = {}) {
    const o = Object.assign({ s: 14, icon: null, color: C.wf, ai: false, num: null, parent: svg }, opts);
    const g = mk("g", { class: "station" }, o.parent);
    const s = o.s, col = o.ai ? C.ai : o.color;
    mk("rect", { x: x - s / 2 + 0.9, y: y - s / 2 + 1.1, width: s, height: s, rx: s * 0.18, fill: INK, opacity: 0.85 }, g);
    const body = mk("rect", { x: x - s / 2, y: y - s / 2, width: s, height: s, rx: s * 0.18,
      fill: o.ai ? `color-mix(in srgb, ${C.ai} 22%, ${PAPER})` : PAPER, stroke: INK, "stroke-width": 0.7 }, g);
    mk("path", { d: `M${x - s / 2} ${y - s / 2 + s * 0.22} v${-s * 0.04} a${s * 0.18} ${s * 0.18} 0 0 1 ${s * 0.18} ${-s * 0.18} h${s * 0.64} a${s * 0.18} ${s * 0.18} 0 0 1 ${s * 0.18} ${s * 0.18} v${s * 0.04} z`,
      fill: col, stroke: INK, "stroke-width": 0.6 }, g);
    if (o.icon || o.ai) icon(g, o.icon || "sparkle", x, y + s * 0.1, s * 0.52, o.ai ? C.ai : INK);
    // hai chấm nối hai bên như nút kéo thả
    [[-1], [1]].forEach(([k]) => mk("circle", { cx: x + k * s / 2, cy: y + s * 0.1, r: s * 0.07, fill: PAPER, stroke: INK, "stroke-width": 0.5 }, g));
    if (o.num != null) {
      const fs = Math.max(2.9, s * 0.2);
      mk("circle", { cx: x - s / 2, cy: y - s / 2, r: fs * 0.85, fill: INK }, g);
      const tx = mk("text", { x: x - s / 2, y: y - s / 2 + fs * 0.34, "text-anchor": "middle", "font-size": fs, fill: PAPER,
        "font-weight": 700, style: "font-family: var(--font)" }, g);
      tx.textContent = o.num;
    }
    return { group: g, x, y, s, body };
  }

  /** ĐOÀN TÀU nhỏ (đầu máy + `cars` toa), dựng quanh gốc (0,0), hướng sang phải, dài ≈ 9+7·cars. Màu --acc2. */
  function train(svg, opts = {}) {
    const o = Object.assign({ cars: 1, color: C.wf, sc: 1, parent: svg }, opts);
    const outer = mk("g", { class: "train" }, o.parent);
    outer.style.transformBox = "view-box"; outer.style.transformOrigin = "0 0";
    const g = mk("g", {}, outer);
    const total = 9 + 7 * o.cars, x0 = total / 2;
    // đầu máy ở phía trước (bên phải)
    const lx = x0 - 9;
    mk("rect", { x: lx, y: -3.4, width: 8.4, height: 4.6, rx: 1, fill: o.color, stroke: INK, "stroke-width": 0.55 }, g);
    mk("rect", { x: lx + 0.6, y: -6, width: 3.6, height: 3, rx: 0.6, fill: o.color, stroke: INK, "stroke-width": 0.55 }, g);
    mk("rect", { x: lx + 1.2, y: -5.3, width: 2.4, height: 1.6, rx: 0.3, fill: PAPER, stroke: INK, "stroke-width": 0.35 }, g);
    mk("rect", { x: lx + 5.6, y: -5.6, width: 1.3, height: 2.4, rx: 0.3, fill: INK }, g);
    mk("path", { d: `M${lx + 8.4} 1.2 l1.6 0 l-1.6 -2.2 z`, fill: INK }, g);
    for (let c = 0; c < o.cars; c++) {
      const cx = lx - 7 * (c + 1);
      mk("rect", { x: cx + 0.4, y: -3, width: 6, height: 4.2, rx: 0.7, fill: `color-mix(in srgb, ${o.color} 45%, ${PAPER})`, stroke: INK, "stroke-width": 0.5 }, g);
      mk("line", { x1: cx + 6.4, y1: -0.3, x2: cx + 7, y2: -0.3, stroke: INK, "stroke-width": 0.5 }, g);
    }
    for (let x = lx - 7 * o.cars + 1.6; x < x0; x += 3.2) mk("circle", { cx: x, cy: 1.6, r: 1.05, fill: INK }, g);
    g.setAttribute("transform", `scale(${o.sc})`);
    return outer;
  }

  /** TOA HÀNG lẻ (cho rẽ nhánh, nối chuỗi): hộp có màu `color`, dựng quanh gốc. Trả về nhóm ngoài. */
  function wagon(svg, opts = {}) {
    const o = Object.assign({ color: C.wf, w: 8, parent: svg }, opts);
    const outer = mk("g", { class: "wagon" }, o.parent);
    outer.style.transformBox = "view-box"; outer.style.transformOrigin = "0 0";
    const g = mk("g", {}, outer);
    mk("rect", { x: -o.w / 2, y: -4.4, width: o.w, height: 4.8, rx: 0.8, fill: `color-mix(in srgb, ${o.color} 40%, ${PAPER})`, stroke: INK, "stroke-width": 0.55 }, g);
    mk("circle", { cx: -o.w / 2 + 1.8, cy: 1.1, r: 1.05, fill: INK }, g);
    mk("circle", { cx: o.w / 2 - 1.8, cy: 1.1, r: 1.05, fill: INK }, g);
    return outer;
  }

  /** XE CÓ TÀI XẾ (agent) — tài xế là "Hộp" đội mũ. Dựng quanh gốc, hướng sang phải, dài ≈ 12·sc. Màu --acc. */
  function car(svg, opts = {}) {
    const o = Object.assign({ color: C.agent, sc: 1, parent: svg }, opts);
    const outer = mk("g", { class: "car" }, o.parent);
    outer.style.transformBox = "view-box"; outer.style.transformOrigin = "0 0";
    const g = mk("g", {}, outer);
    // thân xe
    mk("path", { d: "M-6 0.6 L-6 -2.2 Q-5.6 -3 -4.6 -3.1 L-2.6 -3.2 L-1.2 -6 Q-0.9 -6.5 -0.2 -6.5 L3 -6.5 Q3.7 -6.5 4 -6 L5.2 -3.2 Q6 -3 6 -2 L6 0.6 Z",
      fill: o.color, stroke: INK, "stroke-width": 0.55, "stroke-linejoin": "round" }, g);
    // cửa kính + tài xế (Hộp: hộp đen nhỏ, mắt trắng, mũ tài xế)
    mk("path", { d: "M-0.6 -5.6 L3.2 -5.6 L4.2 -3.3 L-1.7 -3.3 Z", fill: PAPER, stroke: INK, "stroke-width": 0.4 }, g);
    mk("rect", { x: 0.2, y: -5.3, width: 2.6, height: 2.2, rx: 0.35, fill: "#2a241d" }, g);
    mk("circle", { cx: 1.1, cy: -4.3, r: 0.32, fill: PAPER }, g);
    mk("circle", { cx: 2.2, cy: -4.3, r: 0.32, fill: PAPER }, g);
    mk("path", { d: "M-0.1 -5.3 L3.1 -5.3 L2.8 -6.2 Q1.5 -6.9 0.2 -6.2 Z", fill: "var(--acc3)", stroke: INK, "stroke-width": 0.3 }, g);
    mk("line", { x1: -0.4, y1: -5.25, x2: 3.5, y2: -5.25, stroke: INK, "stroke-width": 0.45, "stroke-linecap": "round" }, g);
    // đèn + bánh
    mk("circle", { cx: 5.5, cy: -1.6, r: 0.5, fill: "var(--mark)", stroke: INK, "stroke-width": 0.3 }, g);
    [-3.4, 3.4].forEach((x) => {
      mk("circle", { cx: x, cy: 0.8, r: 1.5, fill: INK }, g);
      mk("circle", { cx: x, cy: 0.8, r: 0.55, fill: PAPER }, g);
    });
    g.setAttribute("transform", `scale(${o.sc})`);
    return outer;
  }

  /**
   * Đặt xe/tàu/toa (nhóm từ train/car/wagon) lên đường `path` (sampler hoặc rail.path) ở tiến độ p (0..1).
   * opts: { turn: true → xoay theo hướng đường; flip: tự lật khi đi sang trái (cho xe), lift: nhấc lên khỏi đường }
   */
  function ride(g, path, p, opts = {}) {
    const o = Object.assign({ turn: true, flip: false, lift: 0 }, opts);
    const q = path.at(p);
    let a = o.turn ? q.a : 0, sx = 1;
    if (o.flip && Math.abs(q.a) > 90.5) { sx = -1; if (o.turn) a = a > 0 ? a - 180 : a + 180; }
    g.setAttribute("transform", `translate(${q.x.toFixed(3)} ${(q.y - o.lift).toFixed(3)}) rotate(${a.toFixed(2)})` + (sx < 0 ? " scale(-1 1)" : ""));
    return q;
  }
  /** Như ride nhưng cho xe (nhìn ngang): KHÔNG xoay theo đường (đi lên/xuống vẫn nằm ngang), tự lật khi đi sang trái. */
  const drive = (g, path, p, opts = {}) => ride(g, path, p, Object.assign({ flip: true, turn: false }, opts));

  /** Đặt nhóm tại (x, y) không xoay, tuỳ chọn lật trái (flip) và co (sc). */
  function put(g, x, y, opts = {}) {
    const o = Object.assign({ flip: false, sc: 1, rot: 0 }, opts);
    g.setAttribute("transform", `translate(${x.toFixed(3)} ${y.toFixed(3)})` + (o.rot ? ` rotate(${o.rot.toFixed(2)})` : "") +
      ` scale(${(o.flip ? -o.sc : o.sc).toFixed(3)} ${o.sc.toFixed(3)})`);
  }

  /**
   * VỆT ĐƯỜNG XE ĐÃ ĐI (nét đứt cam) theo `d`. Trả về { el, path, reveal(p) } — reveal vẽ dần từ đầu.
   * opts: { color (mặc định --acc), width 0.8, dash "1.6 1.2" }
   */
  function trail(svg, d, opts = {}) {
    const o = Object.assign({ color: C.agent, width: 0.8, dash: "1.6 1.2", parent: svg }, opts);
    const s = sampler(d, 0.5);
    const el = mk("path", { d: "M0 0", fill: "none", stroke: o.color, "stroke-width": o.width, "stroke-dasharray": o.dash,
      "stroke-linecap": "round", "stroke-linejoin": "round" }, o.parent);
    const reveal = (p) => el.setAttribute("d", s.partial(p));
    reveal(1);
    return { el, path: s, reveal };
  }

  /**
   * BẢN ĐỒ THÀNH PHỐ vẽ tay: khung (x, y, w, h), lưới phố. Trả về { group, x, y, w, h }.
   * Phố là các dải màu giấy; ô phố màu nền nhạt. opts: { cols 4, rows 3 }
   */
  function cityMap(svg, x, y, w, h, opts = {}) {
    const o = Object.assign({ cols: 4, rows: 3, parent: svg }, opts);
    const g = mk("g", { class: "citymap" }, o.parent);
    mk("rect", { x: x + 1, y: y + 1.2, width: w, height: h, rx: 2, fill: INK, opacity: 0.85 }, g);
    mk("rect", { x, y, width: w, height: h, rx: 2, fill: "color-mix(in srgb, var(--acc) 7%, var(--surface2))", stroke: INK, "stroke-width": 0.7 }, g);
    const road = 2.6, bw = (w - road * (o.cols + 1)) / o.cols, bh = (h - road * (o.rows + 1)) / o.rows;
    for (let i = 0; i < o.cols; i++) for (let j = 0; j < o.rows; j++) {
      const bx = x + road + i * (bw + road), by = y + road + j * (bh + road);
      mk("rect", { x: bx, y: by, width: bw, height: bh, rx: 1, fill: "color-mix(in srgb, var(--ok) 13%, var(--surface2))",
        stroke: "color-mix(in srgb, var(--stroke) 35%, transparent)", "stroke-width": 0.35 }, g);
    }
    // vạch giữa đường (nét đứt nhạt)
    for (let i = 1; i < o.cols; i++) { const lx = x + road / 2 + i * (bw + road); mk("line", { x1: lx, y1: y + 2, x2: lx, y2: y + h - 2, stroke: PAPER, "stroke-width": 0.35, "stroke-dasharray": "1 1" }, g); }
    for (let j = 1; j < o.rows; j++) { const ly = y + road / 2 + j * (bh + road); mk("line", { x1: x + 2, y1: ly, x2: x + w - 2, y2: ly, stroke: PAPER, "stroke-width": 0.35, "stroke-dasharray": "1 1" }, g); }
    // toạ độ tâm các ngã tư/đường để đặt xe: road(i) = x của đường dọc thứ i, street(j) = y của đường ngang thứ j
    const roadX = (i) => x + road / 2 + i * (bw + road), streetY = (j) => y + road / 2 + j * (bh + road);
    return { group: g, x, y, w, h, bw, bh, road, roadX, streetY };
  }

  /** TOÀ NHÀ trên bản đồ: tâm đáy (x, y), cao h, có icon trên mặt tiền. Trả về nhóm. */
  function building(svg, x, y, opts = {}) {
    const o = Object.assign({ icon: "db", h: 12, w: 11, color: "var(--surface)", parent: svg }, opts);
    const g = mk("g", { class: "building" }, o.parent);
    const bx = x - o.w / 2, by = y - o.h;
    mk("rect", { x: bx + 0.8, y: by + 1, width: o.w, height: o.h, rx: 0.8, fill: INK, opacity: 0.85 }, g);
    mk("rect", { x: bx, y: by, width: o.w, height: o.h, rx: 0.8, fill: o.color === "var(--surface)" ? PAPER : o.color, stroke: INK, "stroke-width": 0.6 }, g);
    mk("path", { d: `M${bx - 0.8} ${by + 0.2} L${x} ${by - o.w * 0.32} L${bx + o.w + 0.8} ${by + 0.2} Z`, fill: "color-mix(in srgb, var(--stroke) 75%, var(--acc))", stroke: INK, "stroke-width": 0.5, "stroke-linejoin": "round" }, g);
    icon(g, o.icon, x, by + o.h * 0.45, o.w * 0.55, INK);
    mk("rect", { x: x - 1.2, y: y - 2.8, width: 2.4, height: 2.8, fill: "color-mix(in srgb, var(--stroke) 30%, var(--surface2))", stroke: INK, "stroke-width": 0.35 }, g);
    return g;
  }

  /** HỘP ĐỒ NGHỀ (công cụ của agent): tâm đáy (x, y), rộng w, `icons` cắm phía trên. Trả về { group, tools:[g] }. */
  function toolbox(svg, x, y, icons = ["search", "db", "chat"], opts = {}) {
    const o = Object.assign({ w: 16, parent: svg }, opts);
    const g = mk("g", { class: "toolbox" }, o.parent);
    const h = o.w * 0.48, bx = x - o.w / 2, by = y - h;
    const tools = icons.map((name, i) => {
      const tg = mk("g", {}, g);
      const tx = bx + o.w * (i + 0.5) / icons.length, s = o.w / icons.length * 0.78;
      mk("circle", { cx: tx, cy: by - s * 0.35, r: s * 0.52, fill: PAPER, stroke: INK, "stroke-width": 0.45 }, tg);
      icon(tg, name, tx, by - s * 0.35, s * 0.62, INK);
      return tg;
    });
    mk("path", { d: `M${x - o.w * 0.18} ${by} v${-h * 0.32} h${o.w * 0.36} v${h * 0.32}`, fill: "none", stroke: INK, "stroke-width": 0.8 }, g);
    mk("rect", { x: bx + 0.8, y: by + 1, width: o.w, height: h, rx: 1, fill: INK, opacity: 0.85 }, g);
    mk("rect", { x: bx, y: by, width: o.w, height: h, rx: 1, fill: "var(--warn)", stroke: INK, "stroke-width": 0.6 }, g);
    mk("line", { x1: bx, y1: by + h * 0.38, x2: bx + o.w, y2: by + h * 0.38, stroke: INK, "stroke-width": 0.5 }, g);
    mk("rect", { x: x - 1.4, y: by + h * 0.28, width: 2.8, height: h * 0.22, rx: 0.3, fill: "var(--mark)", stroke: INK, "stroke-width": 0.35 }, g);
    return { group: g, tools };
  }

  /** ĐÈN TÍN HIỆU (điều kiện kích hoạt): chân cột tại (x, y). Trả về { group, set(on) } — on=true → đèn xanh sáng. */
  function signal(svg, x, y, opts = {}) {
    const o = Object.assign({ h: 16, parent: svg }, opts);
    const g = mk("g", { class: "signal" }, o.parent);
    mk("line", { x1: x, y1: y, x2: x, y2: y - o.h + 6, stroke: INK, "stroke-width": 0.9, "stroke-linecap": "round" }, g);
    mk("rect", { x: x - 2.4, y: y - o.h - 2, width: 4.8, height: 9, rx: 1.2, fill: "#2a241d", stroke: INK, "stroke-width": 0.5 }, g);
    const red = mk("circle", { cx: x, cy: y - o.h + 0.4, r: 1.4, fill: "#5a2a22" }, g);
    const glow = mk("circle", { cx: x, cy: y - o.h + 4.4, r: 2.6, fill: "var(--ok)", opacity: 0 }, g);
    const green = mk("circle", { cx: x, cy: y - o.h + 4.4, r: 1.4, fill: "#24452c" }, g);
    const set = (on) => {
      green.setAttribute("fill", on ? "var(--ok)" : "#24452c");
      red.setAttribute("fill", on ? "#5a2a22" : "var(--warn)");
      glow.setAttribute("opacity", on ? 0.35 : 0);
    };
    set(false);
    return { group: g, set };
  }

  /** ĐỒNG XU (chi phí): tâm (x, y), bán kính r. */
  function coin(svg, x, y, r = 2.4, opts = {}) {
    const g = mk("g", { class: "coin" }, opts.parent || svg);
    mk("circle", { cx: x, cy: y, r, fill: "var(--mark)", stroke: INK, "stroke-width": 0.5 }, g);
    mk("circle", { cx: x, cy: y, r: r * 0.66, fill: "none", stroke: INK, "stroke-width": 0.35 }, g);
    const t = mk("text", { x, y: y + r * 0.38, "text-anchor": "middle", "font-size": r * 1.05, fill: INK, "font-weight": 700, style: "font-family: var(--font)" }, g);
    t.textContent = "đ";
    return g;
  }

  /** TỜ GIẤY: góc trên-trái (x, y), w×h, `lines` dòng kẻ (dòng đầu màu `color`). */
  function sheet(parent, x, y, w, h, color, lines = 3) {
    const g = mk("g", {}, parent);
    mk("rect", { x, y, width: w, height: h, rx: 0.8, fill: PAPER, stroke: INK, "stroke-width": 0.55 }, g);
    const pad = w * 0.18;
    for (let i = 0; i < lines; i++) {
      const fy = 0.22 + i * (0.6 / Math.max(1, lines - 1 || 1));
      mk("line", { x1: x + pad, y1: y + h * fy, x2: x + w - pad * (i === lines - 1 ? 1.8 : 1), y2: y + h * fy,
        stroke: i === 0 ? (color || "var(--acc)") : "#b9ad9a", "stroke-width": i === 0 ? 0.9 : 0.6, "stroke-linecap": "round" }, g);
    }
    return g;
  }

  /** MŨI TÊN nét tay từ (x1,y1) tới (x2,y2), cong `bend` (0 = thẳng). Trả về { line, head, group }. */
  function arrow(svg, x1, y1, x2, y2, opts = {}) {
    const o = Object.assign({ color: INK, width: 0.8, bend: 0, head: 2.2, parent: svg }, opts);
    const g = mk("g", { class: "arrow" }, o.parent);
    const mx = (x1 + x2) / 2, my = (y1 + y2) / 2, dx = x2 - x1, dy = y2 - y1, L = Math.hypot(dx, dy) || 1;
    const cx = mx - dy / L * o.bend, cy = my + dx / L * o.bend;
    const line = mk("path", { d: `M${x1} ${y1} Q${cx} ${cy} ${x2} ${y2}`, fill: "none", stroke: o.color, "stroke-width": o.width, "stroke-linecap": "round" }, g);
    const a = Math.atan2(y2 - cy, x2 - cx), h = o.head;
    const head = mk("path", { d: `M${x2} ${y2} L${x2 - h * Math.cos(a - 0.45)} ${y2 - h * Math.sin(a - 0.45)} M${x2} ${y2} L${x2 - h * Math.cos(a + 0.45)} ${y2 - h * Math.sin(a + 0.45)}`,
      fill: "none", stroke: o.color, "stroke-width": o.width, "stroke-linecap": "round" }, g);
    return { group: g, line, head };
  }

  /**
   * RAY TIỆM BÁNH (ví dụ cảnh 05, dùng lại ở cảnh 17 và 21): 3 ga trên một ray — form đặt bánh → AI tóm tắt (ga tím) → nhắn chủ tiệm.
   * opts: { x, y: tâm ga giữa (mặc định 80, 50) · len: khoảng cách ga 1 → ga 3 (104) · s: cạnh ga (26)
   *         ext: ray kéo dài quá ga đầu/cuối (22) · vertical: true → xếp dọc từ trên xuống (khung 9:16)
   *         signal: true → đèn tín hiệu cạnh ga 1 · parent }
   * Mặc định = đúng toạ độ cảnh 05 (ngang: ga tại x 28/80/132, y 50, ray x 6→154). Bản nhỏ: vd { x: 40, y: 40, len: 56, s: 14, ext: 10 }.
   * Trả về { group, rail, path (= rail.path), stations: [ga1, ga2, ga3] (mỗi ga {group,x,y,s,body}), pts: [[x,y]×3],
   *          p: [tiến độ của 3 ga trên path] (dùng cho M.ride tàu/toa), signal ({group,set} hoặc null), labels, icons }
   * Nhãn chữ (thẻ HTML) do cảnh tự đặt — dùng `labels` + `pts` (vd M.place(tag, pts[i][0], pts[i][1] + s / 2 + 7)).
   */
  const BAKERY = { labels: ["form đặt bánh", "AI tóm tắt", "nhắn chủ tiệm"], icons: ["doc", "sparkle", "chat"] };
  function bakeryLine(svg, opts = {}) {
    const o = Object.assign({ x: 80, y: 50, len: 104, s: 26, ext: 22, vertical: false, signal: true, parent: svg }, opts);
    const g = mk("g", { class: "bakery" }, o.parent);
    const h = o.len / 2, s = o.s;
    const pts = o.vertical ? [[o.x, o.y - h], [o.x, o.y], [o.x, o.y + h]] : [[o.x - h, o.y], [o.x, o.y], [o.x + h, o.y]];
    // ray đi qua chấm nối của các ga (ngang: thấp hơn tâm ga 0.1·s; dọc: qua tâm)
    const d = o.vertical
      ? `M${o.x} ${o.y - h - o.ext} L${o.x} ${o.y + h + o.ext}`
      : `M${o.x - h - o.ext} ${o.y + s * 0.1} L${o.x + h + o.ext} ${o.y + s * 0.1}`;
    const r = rail(svg, d, { parent: g, gauge: Math.max(1.6, s * 0.1), tie: Math.max(3, s * 0.18), gap: Math.max(1.6, s * 0.1) });
    const total = h * 2 + o.ext * 2;
    const p = [0, 1, 2].map((i) => (o.ext + i * h) / total);
    const sig = o.signal
      // dọc (lô 4 chạy thử): đèn đứng bên TRÁI ga 1, chân ngang đáy ga — không nhô cao hơn ga 1 (khung dọc chật phía trên)
      ? (o.vertical ? signal(svg, o.x - s / 2 - s * 0.32, pts[0][1] + s * 0.45, { h: s * 0.85, parent: g })
                    : signal(svg, pts[0][0] - s / 2 - s * 0.42, o.y + s * 0.1 - 2.6, { h: s * 0.85, parent: g }))
      : null;
    const stations = pts.map(([x, y], i) => station(svg, x, y, { s, parent: g, icon: i === 1 ? null : BAKERY.icons[i], ai: i === 1 }));
    return { group: g, rail: r, path: r.path, stations, pts, p, signal: sig, labels: BAKERY.labels, icons: BAKERY.icons };
  }

  return { NS, INK, PAPER, W, H, C, mk, art, place, vm, camAt, shift, icon, sampler, rail, station, train, wagon, car,
    ride, drive, put, trail, cityMap, building, toolbox, signal, coin, sheet, arrow, BAKERY, bakeryLine };
})();

// (lô 3) Hàm thêm cho phần AGENT — gắn thêm vào M, không đổi hàm cũ.
Object.assign(M, (function () {
  const { mk, INK, PAPER } = M;
  /** Ô phố (i, j) của bản đồ `map` (từ M.cityMap): { x, y, w, h, cx, cy, base } — base = y mép dưới ô (đặt M.building). */
  function block(map, i, j) {
    const x = map.x + map.road + i * (map.bw + map.road), y = map.y + map.road + j * (map.bh + map.road);
    return { x, y, w: map.bw, h: map.bh, cx: x + map.bw / 2, cy: y + map.bh / 2, base: y + map.bh - 1 };
  }
  /** CỜ ĐÍCH: chân cột tại (x, y), cao h. opts { color (mặc định --ok), h 12, parent }. Trả về nhóm (V.show from pop/drop). */
  function flag(svg, x, y, opts = {}) {
    const o = Object.assign({ color: "var(--ok)", h: 12, parent: svg }, opts);
    const g = mk("g", { class: "flag" }, o.parent);
    mk("ellipse", { cx: x, cy: y, rx: o.h * 0.16, ry: o.h * 0.05, fill: INK, opacity: 0.35 }, g);
    mk("line", { x1: x, y1: y, x2: x, y2: y - o.h, stroke: INK, "stroke-width": Math.max(0.5, o.h * 0.055), "stroke-linecap": "round" }, g);
    mk("path", { d: `M${x} ${y - o.h} l${o.h * 0.5} ${o.h * 0.17} l${-o.h * 0.5} ${o.h * 0.19} z`, fill: o.color, stroke: INK,
      "stroke-width": Math.max(0.35, o.h * 0.035), "stroke-linejoin": "round" }, g);
    return g;
  }
  /** Đường tròn khép kín tâm (cx, cy), bán kính r, đi THEO chiều kim đồng hồ từ góc `startDeg` (−90 = đỉnh). Trả về chuỗi d
   *  (dùng với M.sampler / M.trail; tiến độ p của điểm ở góc a: ((a − startDeg + 360) % 360) / 360). */
  function circleD(cx, cy, r, startDeg = -90) {
    const a = startDeg * Math.PI / 180, x0 = cx + r * Math.cos(a), y0 = cy + r * Math.sin(a);
    const x1 = cx - r * Math.cos(a), y1 = cy - r * Math.sin(a);
    return `M${x0.toFixed(2)} ${y0.toFixed(2)} A${r} ${r} 0 1 1 ${x1.toFixed(2)} ${y1.toFixed(2)} A${r} ${r} 0 1 1 ${x0.toFixed(2)} ${y0.toFixed(2)}`;
  }
  /** Nhóm bọc có transform-box view-box (để M.put/M.shift bằng attribute transform mà V.show vẫn điều khiển nhóm cha). */
  function wrap(parent) {
    const g = mk("g", {}, parent);
    g.style.transformBox = "view-box"; g.style.transformOrigin = "0 0";
    return g;
  }
  /** Như M.camAt nhưng KẸP điểm nhắm để khung nhìn ở mức `zoom` không lộ ra ngoài khung 160×90 (máy quay không tự kẹp).
   *  Dùng: { at, on: M.camIn(x, y, 1.15), strength: 1, zoom: 1.15 }. Ở khung dọc tự tính theo mức zoom đã giảm 60%. */
  function camIn(x, y, zoom) {
    const z = V.portrait ? 1 + (zoom - 1) * 0.6 : zoom;
    const hw = M.W / 2 / z, hh = M.H / 2 / z;
    const cx = Math.min(M.W - hw, Math.max(hw, x)), cy = Math.min(M.H - hh, Math.max(hh, y));
    return M.camAt(cx, cy);
  }
  return { block, flag, circleD, wrap, camIn };
})());

// (lô 4) CÁI THANG chọn mức phức tạp (cảnh 19, 20) — gắn thêm vào M, không đổi hàm cũ.
Object.assign(M, (function () {
  const { mk, INK, PAPER, C } = M;
  const WOOD = "color-mix(in srgb, var(--mark) 62%, var(--acc))";
  /** Nhãn 3 bậc (thấp → cao) — cảnh tự đặt thẻ HTML cạnh `rungs[i].sign`. */
  const LADDER = { labels: ["một lần gọi model", "workflow", "agent"], colors: [C.ai, C.wf, C.agent] };
  /**
   * CÁI THANG vẽ tay: chân thang tại tâm (x, y) (y = mặt đất), cao h, rộng w ở chân (đầu thang hẹp hơn chút).
   * opts: { x 62, y 86, h 74, w 28, steps 3, signs true (biển tròn bên phải mỗi bậc: sparkle tím / ray ngọc / xe cam), parent }
   * Trả về { group, x, y, top, rungs: [{ y, xl, xr, group, plank, glow, sign: {group, x, y, r} | null }] (bậc 0 = thấp nhất),
   *          light(i, color, k) — tô sáng bậc i (k 0..1, màu nền quầng + mặt bậc), dim(i, k) — làm mờ cả bậc + biển (k 0..1) }
   * rungs[i].group (bậc + biển) dùng V.show được (from pop/scale/fade); dim() ghi lên nhóm con riêng nên không đụng V.show.
   * Biển nằm TRONG bậc — muốn hiện biển riêng thì V.show(rungs[i].sign.group) và đừng V.show bậc đó.
   */
  function ladder(svg, opts = {}) {
    const o = Object.assign({ x: 62, y: 86, h: 74, w: 28, steps: 3, signs: true, parent: svg }, opts);
    const g = mk("g", { class: "ladder" }, o.parent);
    const top = o.y - o.h, wb = o.w / 2, wt = o.w / 2 * 0.8;
    const railX = (side, yy) => o.x + side * (wb + (wt - wb) * (o.y - yy) / o.h);
    const sp = o.steps > 1 ? (0.88 - 0.17) / (o.steps - 1) : 0;
    const ys = Array.from({ length: o.steps }, (_, i) => o.y - o.h * (0.17 + i * sp));
    const glowG = mk("g", {}, g), railG = mk("g", {}, g), rungG = mk("g", {}, g);
    // hai thanh dọc (khối gỗ có bóng cứng)
    [-1, 1].forEach((side) => {
      const x0 = railX(side, o.y), x1 = railX(side, top), d = `M${x0 - 2} ${o.y} L${x1 - 1.6} ${top} L${x1 + 1.6} ${top} L${x0 + 2} ${o.y} Z`;
      mk("path", { d, fill: INK, opacity: 0.85, transform: "translate(0.8 1)" }, railG);
      mk("path", { d, fill: WOOD, stroke: INK, "stroke-width": 0.6, "stroke-linejoin": "round" }, railG);
    });
    const rungs = ys.map((yy, i) => {
      const xl = railX(-1, yy) - 2.2, xr = railX(1, yy) + 2.2;
      const glow = mk("rect", { x: xl - 3, y: yy - 5, width: xr - xl + 6, height: 10, rx: 5, fill: C.ok, opacity: 0 }, glowG);
      const rgShow = mk("g", {}, rungG);                 // V.show
      const rg = mk("g", {}, rgShow);                    // dim()
      mk("rect", { x: xl + 0.7, y: yy - 2.1 + 0.9, width: xr - xl, height: 4.2, rx: 1, fill: INK, opacity: 0.85 }, rg);
      const plank = mk("rect", { x: xl, y: yy - 2.1, width: xr - xl, height: 4.2, rx: 1, fill: WOOD, stroke: INK, "stroke-width": 0.6 }, rg);
      let sign = null;
      if (o.signs && i < 3) {
        const r = 6, sx = xr + 4 + r, sgG = mk("g", {}, rg);
        mk("line", { x1: xr, y1: yy, x2: sx - r, y2: yy, stroke: INK, "stroke-width": 0.7, "stroke-linecap": "round" }, sgG);
        mk("circle", { cx: sx + 0.7, cy: yy + 0.9, r, fill: INK, opacity: 0.85 }, sgG);
        mk("circle", { cx: sx, cy: yy, r, fill: PAPER, stroke: INK, "stroke-width": 0.6 }, sgG);
        if (i === 0) M.icon(sgG, "sparkle", sx, yy, r * 1.15, C.ai);
        if (i === 1) {
          M.rail(svg, `M${sx - r * 0.75} ${yy + 2.2} L${sx + r * 0.75} ${yy + 2.2}`, { parent: sgG, gauge: 1, tie: 1.9, gap: 1.2 });
          const tr = M.train(svg, { cars: 1, sc: 0.45, parent: sgG });
          M.put(tr, sx, yy + 1.6);
        }
        if (i === 2) { const c = M.car(svg, { sc: 0.68, parent: sgG }); M.put(c, sx, yy + 2); }
        sign = { group: sgG, x: sx, y: yy, r };
      }
      return { y: yy, xl, xr, group: rgShow, inner: rg, plank, glow, sign };
    });
    function light(i, color, k) {
      const r = rungs[i];
      k = Math.min(1, Math.max(0, k));
      r.glow.setAttribute("fill", color);
      r.glow.setAttribute("opacity", (0.38 * k).toFixed(3));
      r.plank.setAttribute("fill", k > 0 ? `color-mix(in srgb, ${color} ${Math.round(55 * k)}%, ${WOOD})` : WOOD);
    }
    function dim(i, k) { rungs[i].inner.style.opacity = (1 - 0.6 * Math.min(1, Math.max(0, k))).toFixed(3); }
    return { group: g, x: o.x, y: o.y, top, rungs, light, dim };
  }
  return { LADDER, ladder };
})());

// (lô 5) BÚT CHÌ + KÍNH LÚP (cảnh 22, 23) — gắn thêm vào M, không đổi hàm cũ.
Object.assign(M, (function () {
  const { mk, INK, PAPER } = M;
  /**
   * BÚT CHÌ dựng quanh MŨI BÚT tại gốc (0,0), thân chĩa xuống (+y), dài ≈ 17·sc.
   * Trả về { group, inner } — group (transform-box view-box) để M.put(group, x, y, {rot}) đặt mũi bút; inner dùng V.show.
   * Cầm bằng tay phải của Hộp (arm 'wave'): xoay rot ≈ 16.6°, tay nằm ở tip + (−3.1, 10.3)·sc.
   */
  function pencil(svg, opts = {}) {
    const o = Object.assign({ color: "var(--mark)", sc: 1, parent: svg }, opts);
    const g = mk("g", { class: "pencil" }, o.parent);
    g.style.transformBox = "view-box"; g.style.transformOrigin = "0 0";
    const inner = mk("g", {}, g);
    const k = mk("g", { transform: `scale(${o.sc})` }, inner);
    k.style.transformBox = "view-box"; k.style.transformOrigin = "0 0";
    mk("polygon", { points: "0,0 -1.5,3.6 1.5,3.6", fill: "#f2d2a0", stroke: INK, "stroke-width": 0.35, "stroke-linejoin": "round" }, k);
    mk("polygon", { points: "0,0 -0.55,1.3 0.55,1.3", fill: INK }, k);
    mk("rect", { x: -1.5, y: 3.6, width: 3, height: 10, fill: o.color, stroke: INK, "stroke-width": 0.35 }, k);
    mk("line", { x1: 0, y1: 3.8, x2: 0, y2: 13.4, stroke: INK, "stroke-width": 0.2, opacity: 0.5 }, k);
    mk("rect", { x: -1.5, y: 13.6, width: 3, height: 1.3, fill: "#b9ad9a", stroke: INK, "stroke-width": 0.35 }, k);
    mk("rect", { x: -1.5, y: 14.9, width: 3, height: 2, rx: 0.6, fill: "#f29b9b", stroke: INK, "stroke-width": 0.35 }, k);
    return { group: g, inner };
  }
  /**
   * KÍNH LÚP: tâm tròn kính tại gốc (0,0), bán kính r, cán chéo xuống-phải. Trả về { group, inner, glass }
   * — group (view-box) để M.put; inner dùng V.show (from pop/scale/fade).
   */
  function lens(svg, opts = {}) {
    const o = Object.assign({ r: 5, parent: svg }, opts);
    const g = mk("g", { class: "lens" }, o.parent);
    g.style.transformBox = "view-box"; g.style.transformOrigin = "0 0";
    const inner = mk("g", {}, g);
    const r = o.r, a = r * 0.72;
    mk("line", { x1: a + 0.6, y1: a + 0.8, x2: r * 1.9 + 0.6, y2: r * 1.9 + 0.8, stroke: INK, "stroke-width": r * 0.36, "stroke-linecap": "round", opacity: 0.85 }, inner);
    mk("line", { x1: a, y1: a, x2: r * 1.9, y2: r * 1.9, stroke: INK, "stroke-width": r * 0.32, "stroke-linecap": "round" }, inner);
    const glass = mk("circle", { cx: 0, cy: 0, r, fill: "color-mix(in srgb, var(--acc2) 14%, transparent)", stroke: INK, "stroke-width": r * 0.18 }, inner);
    mk("path", { d: `M${-r * 0.55} ${-r * 0.15} A${r * 0.6} ${r * 0.6} 0 0 1 ${-r * 0.1} ${-r * 0.58}`, fill: "none", stroke: PAPER, "stroke-width": r * 0.1, "stroke-linecap": "round" }, inner);
    return { group: g, inner, glass };
  }
  return { pencil, lens };
})());
