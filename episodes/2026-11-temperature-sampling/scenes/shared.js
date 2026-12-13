// Bản vẽ dùng chung — tập "Vì sao hỏi một câu mà AI trả lời mỗi lần một khác?" (temperature / sampling).
// Ẩn dụ chủ đạo: BÁNH XE XÁC SUẤT cho từ kế tiếp của câu "Hôm nay trời rất …".
//   đẹp = --acc (cam) · nóng = --acc2 (ngọc) · xanh = --acc3 (tím) · buồn = xám · "…" (hàng vạn từ khác) = giấy
//   NÚM temperature = viền mực, vạch màu cam · phần cố định = ổ khoá ngọc · phần ngẫu nhiên = xúc xắc cam
// Mỗi cảnh có <svg id="art"> phủ kín khung: 160×90 ở 16:9, 90×160 ở 9:16 (1 đơn vị ≈ 1.1vmin).
// Nhãn chữ HTML đặt theo toạ độ SVG bằng T.place để dùng font + V.show.
window.T = (function () {
  const NS = "http://www.w3.org/2000/svg";
  const INK = "var(--stroke)";
  const W = V.portrait ? 90 : 160, H = V.portrait ? 160 : 90;

  const css = document.createElement("style");
  css.textContent = `
    #art { position: absolute; inset: 0; width: 100%; height: 100%; }
    .note { font-family: var(--head); font-size: 3.8vmin; padding: .7vmin 1.8vmin; white-space: nowrap;
            background: var(--surface); color: var(--ink); border: .3vmin solid var(--stroke); border-radius: .7vmin;
            box-shadow: var(--shadow, none); display: inline-flex; align-items: center; gap: 1vmin; }
    .note .icon { font-size: 1.1em; }
    .note.ok .icon { color: var(--ok); } .note.warn .icon { color: var(--warn); }
    .note.a1 { border-color: var(--acc); } .note.a2 { border-color: var(--acc2); }
    .stamp { font-family: var(--head); font-size: 4.6vmin; padding: .6vmin 2vmin; white-space: nowrap;
             border: .55vmin solid var(--warn); color: var(--warn); border-radius: 1vmin; background: var(--surface);
             display: inline-flex; align-items: center; gap: 1.2vmin; }
    .stamp.ok { border-color: var(--acc2); color: var(--acc2); }
    .bub { font-size: 3.4vmin; font-weight: 500; line-height: 1.35; padding: 1.4vmin 2vmin; border-radius: 2vmin;
           border: .3vmin solid var(--stroke); background: var(--surface); max-width: 46vmin; }
    .bub.me { background: color-mix(in srgb, var(--acc3) 14%, var(--surface)); border-bottom-right-radius: .4vmin; }
    .bub.ai { border-bottom-left-radius: .4vmin; }
    .bub b { font-weight: 800; }
    @media (orientation: portrait) {
      .note { font-size: 4.4vmin; }
      .stamp { font-size: 5.4vmin; }
    }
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

  /** Nhóm dùng thuộc tính transform kiểu SVG cổ điển (gốc toạ độ 0,0 — không bị transform-origin: center làm lệch). */
  function classic(el) {
    el.style.transformBox = "view-box";
    el.style.transformOrigin = "0 0";
    return el;
  }
  /** Nhóm ngoài (để V.show bật/thu quanh tâm) + nhóm trong đặt ở (x,y) với tỉ lệ s. */
  function holder(parent, x, y, s) {
    const g = mk("g", {}, parent);
    const inner = classic(mk("g", { transform: `translate(${x} ${y}) scale(${s})` }, g));
    g.__inner = inner;
    return [g, inner];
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

  function shift(g, dx, dy, rot = 0, s = 1) {
    g.setAttribute("transform", `translate(${dx.toFixed(3)} ${dy.toFixed(3)})` +
      (rot ? ` rotate(${rot.toFixed(2)})` : "") + (s !== 1 ? ` scale(${s.toFixed(4)})` : ""));
  }

  function text(parent, x, y, str, opts = {}) {
    const o = Object.assign({ size: 3.6, fill: "var(--ink)", anchor: "middle", weight: 400, head: true }, opts);
    const el = mk("text", { x, y, "text-anchor": o.anchor, "dominant-baseline": "central", "font-size": o.size,
      style: `font-family: ${o.head ? "var(--head)" : "var(--font)"}; font-weight: ${o.weight}; fill: ${o.fill}` }, parent);
    el.textContent = str;
    return el;
  }

  // ------------------------------------------------------------ dữ liệu: bảng xác suất từ kế tiếp
  const WORDS = [
    { w: "đẹp", p: 0.42, c: "var(--acc)" },
    { w: "nóng", p: 0.27, c: "var(--acc2)" },
    { w: "xanh", p: 0.15, c: "var(--acc3)" },
    { w: "buồn", p: 0.06, c: "var(--mute)" },
    { w: "…", p: 0.10, c: "var(--surface2)" },
  ];
  const BASE = WORDS.map((x) => x.p);

  /** Bánh xe sau khi vặn temperature: p_i^(1/T) rồi chuẩn hoá. T ≤ 0.02 → chỉ còn ô lớn nhất. */
  function temp(T, base = BASE) {
    if (T <= 0.02) return base.map((p, i) => (i === 0 ? 1 : 0));
    const q = base.map((p) => Math.pow(p, 1 / T));
    const s = q.reduce((a, b) => a + b, 0);
    return q.map((x) => x / s);
  }
  const mixP = (a, b, k) => a.map((x, i) => x + (b[i] - x) * k);

  // ------------------------------------------------------------ BÁNH XE XÁC SUẤT
  const pt = (cx, cy, r, deg) => {
    const a = (deg * Math.PI) / 180;
    return [cx + r * Math.sin(a), cy - r * Math.cos(a)];
  };
  function arcPath(cx, cy, r, a0, a1) {
    if (a1 - a0 >= 359.99) return `M${cx} ${cy - r} A${r} ${r} 0 1 1 ${cx - 0.001} ${cy - r} Z`;
    if (a1 - a0 < 0.05) return "";
    const [x0, y0] = pt(cx, cy, r, a0), [x1, y1] = pt(cx, cy, r, a1);
    return `M${cx} ${cy} L${x0.toFixed(3)} ${y0.toFixed(3)} A${r} ${r} 0 ${a1 - a0 > 180 ? 1 : 0} 1 ${x1.toFixed(3)} ${y1.toFixed(3)} Z`;
  }

  /**
   * Bánh xe: wheel(parent, cx, cy, r, { words, pct, size }) → { g, set(probs, rot, opts), mid(i, probs) }.
   * set(): opts.dim = [chỉ số ô bị làm mờ], opts.hl = chỉ số ô được nhấn, opts.minShow = ô nhỏ hơn mức này ẩn nhãn.
   * Nhãn luôn đứng thẳng dù bánh xe quay.
   */
  function wheel(parent, cx, cy, r, opts = {}) {
    const o = Object.assign({ words: WORDS, pct: false, size: 4.2, minShow: 0.055, labelR: 0.62 }, opts);
    const g = mk("g", {}, parent);
    mk("circle", { cx, cy: cy + 1.2, r: r + 0.6, fill: "rgba(42,36,29,.85)" }, g);
    mk("circle", { cx, cy, r: r + 0.6, fill: "var(--surface)", stroke: INK, "stroke-width": 0.9 }, g);
    const slices = o.words.map((wd) => mk("path", { fill: wd.c, stroke: INK, "stroke-width": 0.55, "stroke-linejoin": "round" }, g));
    const hub = mk("circle", { cx, cy, r: r * 0.1, fill: "var(--surface)", stroke: INK, "stroke-width": 0.7 }, g);
    const labels = o.words.map((wd, i) => {
      const lg = mk("g", {}, g);
      const fill = i >= 3 ? "var(--ink)" : "var(--surface)";
      const t1 = text(lg, 0, 0, wd.w, { size: o.size, fill, weight: 700, head: false });
      const t2 = o.pct ? text(lg, 0, o.size * 1.05, "", { size: o.size * 0.82, fill, weight: 600, head: false }) : null;
      return { lg, t1, t2 };
    });
    const obj = { g, cx, cy, r, slices, labels, hub, probs: BASE.slice(), rot: 0 };
    obj.mid = (i, probs = obj.probs) => {
      let a = 0;
      for (let k = 0; k < i; k++) a += probs[k] * 360;
      return a + (probs[i] * 360) / 2;
    };
    // so.sweep (0…1): chỉ vẽ tới góc sweep·360 (hiện dần) · so.explode = { chỉ số: khoảng tách ra (đv SVG) }
    obj.set = (probs, rot = 0, so = {}) => {
      obj.probs = probs; obj.rot = rot;
      const sw = (so.sweep ?? 1) * 360;
      let a = 0;
      probs.forEach((p, i) => {
        const e0 = Math.min(a, sw), e1 = Math.min(a + p * 360, sw);
        const a0 = a + rot, a1 = a + rot + p * 360;
        const ex = (so.explode && so.explode[i]) || 0;
        const [ox, oy] = pt(0, 0, ex, (a0 + a1) / 2);
        slices[i].setAttribute("d", arcPath(cx + ox, cy + oy, r, e0 + rot, e1 + rot));
        const dim = so.dim && so.dim.includes(i);
        slices[i].style.opacity = dim ? 0.18 : 1;
        slices[i].setAttribute("stroke-width", so.hl === i ? 1.2 : 0.55);
        const L = labels[i];
        const show = p >= (so.minShow ?? o.minShow) && !dim && e1 >= a + p * 360 - 0.01;
        L.lg.style.opacity = show ? 1 : 0;
        if (show) {
          const lr = p > 0.6 ? 0.42 : o.labelR;
          const [lx, ly] = pt(cx + ox, cy + oy, r * lr, (a0 + a1) / 2);
          const dy = L.t2 ? -o.size * 0.5 : 0;
          L.lg.setAttribute("transform", `translate(${lx.toFixed(2)} ${(ly + dy).toFixed(2)})`);
          if (L.t2) L.t2.textContent = Math.round(p * 100) + "%";
        }
        a += p * 360;
      });
    };
    obj.set(BASE, 0);
    return obj;
  }

  /** Góc quay để ô i nằm ngay dưới kim (đỉnh bánh xe), quay thêm ít nhất `turns` vòng kể từ `from`. off = lệch trong ô (-.5….5). */
  function landRot(w, i, probs, from, turns = 2, off = 0.15) {
    const base = -(w.mid(i, probs) + off * probs[i] * 360);
    const k = Math.ceil((from + turns * 360 - base) / 360);
    return base + 360 * k;
  }
  /** Tiến độ một cú quay: nhanh lúc đầu, chậm dần rồi dừng (kèm tiếng lách cách). */
  function spinP(at, dur) {
    if (V.t >= at) V.sfx("tick", at, 0.35, dur * 0.8);
    const x = V.clamp((V.t - at) / dur);
    return 1 - Math.pow(1 - x, 3.2);
  }

  /** Kim chỉ ở đỉnh bánh xe (mũi nhọn chĩa xuống). */
  function pointer(parent, cx, top, s = 1) {
    const g = mk("g", {}, parent);
    mk("path", { d: `M${cx - 3.4 * s} ${top - 5.2 * s} L${cx + 3.4 * s} ${top - 5.2 * s} L${cx} ${top + 2.6 * s} Z`,
      fill: "var(--ink)", stroke: INK, "stroke-width": 0.6, "stroke-linejoin": "round" }, g);
    mk("circle", { cx, cy: top - 5.2 * s, r: 1.6 * s, fill: "var(--surface)", stroke: INK, "stroke-width": 0.6 }, g);
    return g;
  }

  // ------------------------------------------------------------ NÚM temperature
  /**
   * knob(parent, cx, cy, r, { lo, hi }) → { g, set(v) } — v từ 0 (thấp) đến 1 (cao), quét -135°…135°.
   * Vạch cam chạy theo giá trị; hai đầu thang có nhãn lo/hi.
   */
  function knob(parent, cx, cy, r, opts = {}) {
    const o = Object.assign({ lo: "thấp", hi: "cao", size: 3.6, labels: true }, opts);
    const g = mk("g", {}, parent);
    const R = r * 1.42;
    mk("path", { d: arcStroke(cx, cy, R, -135, 135), fill: "none", stroke: "var(--surface2)", "stroke-width": r * 0.22, "stroke-linecap": "round" }, g);
    const val = mk("path", { fill: "none", stroke: "var(--acc)", "stroke-width": r * 0.22, "stroke-linecap": "round" }, g);
    for (let k = 0; k <= 10; k++) {
      const a = -135 + k * 27;
      const [x0, y0] = pt(cx, cy, R + r * 0.2, a), [x1, y1] = pt(cx, cy, R + r * (k % 5 ? 0.32 : 0.45), a);
      mk("line", { x1: x0, y1: y0, x2: x1, y2: y1, stroke: INK, "stroke-width": 0.5, "stroke-linecap": "round" }, g);
    }
    mk("circle", { cx, cy: cy + 0.9, r, fill: "rgba(42,36,29,.85)" }, g);
    const face = mk("g", {}, g);
    mk("circle", { cx, cy, r, fill: "var(--surface)", stroke: INK, "stroke-width": 0.9 }, face);
    mk("circle", { cx, cy, r: r * 0.72, fill: "none", stroke: "var(--line)", "stroke-width": 0.5 }, face);
    const ind = mk("line", { x1: cx, y1: cy - r * 0.2, x2: cx, y2: cy - r * 0.86, stroke: "var(--acc)", "stroke-width": r * 0.16, "stroke-linecap": "round" }, face);
    classic(ind);
    let lo = null, hi = null;
    if (o.labels) {
      const [lx, ly] = pt(cx, cy, R + r * 0.55, -135), [hx, hy] = pt(cx, cy, R + r * 0.55, 135);
      lo = text(g, lx - 1.2, ly + 2.2, o.lo, { size: o.size, fill: "var(--ink)" });
      hi = text(g, hx + 1.2, hy + 2.2, o.hi, { size: o.size, fill: "var(--ink)" });
    }
    const obj = { g, cx, cy, r, lo, hi, v: 0.5 };
    obj.set = (v) => {
      obj.v = v = V.clamp(v);
      const a = -135 + 270 * v;
      val.setAttribute("d", v > 0.004 ? arcStroke(cx, cy, R, -135, a) : "");
      ind.setAttribute("transform", `rotate(${a.toFixed(2)} ${cx} ${cy})`);
    };
    obj.set(0.5);
    return obj;
  }
  function arcStroke(cx, cy, r, a0, a1) {
    const [x0, y0] = pt(cx, cy, r, a0), [x1, y1] = pt(cx, cy, r, a1);
    return `M${x0.toFixed(3)} ${y0.toFixed(3)} A${r} ${r} 0 ${a1 - a0 > 180 ? 1 : 0} 1 ${x1.toFixed(3)} ${y1.toFixed(3)}`;
  }

  // ------------------------------------------------------------ đồ vật nhỏ
  /** Ổ khoá (phần cố định). */
  function lock(parent, x, y, s = 1, opts = {}) {
    const o = Object.assign({ fill: "color-mix(in srgb, var(--acc2) 30%, var(--surface))", line: INK }, opts);
    const [g, b] = holder(parent, x, y, s);
    const sh = classic(mk("path", { d: "M-6 -2 V-8 A6 6 0 0 1 6 -8 V-2", fill: "none", stroke: o.line, "stroke-width": 2.2, "stroke-linecap": "round" }, b));
    mk("rect", { x: -9, y: -2.5, width: 18, height: 15, rx: 2.4, fill: o.fill, stroke: o.line, "stroke-width": 1 }, b);
    mk("circle", { cx: 0, cy: 3.4, r: 2, fill: o.line }, b);
    mk("path", { d: "M-0.9 4 L-1.4 8.6 L1.4 8.6 L0.9 4 Z", fill: o.line }, b);
    g.__shackle = sh;
    return g;
  }
  /** Xúc xắc (phần ngẫu nhiên). face = số chấm 1…6. */
  function dice(parent, x, y, s = 1, face = 5, opts = {}) {
    const o = Object.assign({ fill: "color-mix(in srgb, var(--acc) 26%, var(--surface))", line: INK }, opts);
    const [g, b] = holder(parent, x, y, s);
    mk("rect", { x: -9, y: -9, width: 18, height: 18, rx: 3.4, fill: o.fill, stroke: o.line, "stroke-width": 1 }, b);
    const P = { 1: [[0, 0]], 2: [[-4, -4], [4, 4]], 3: [[-4, -4], [0, 0], [4, 4]], 4: [[-4, -4], [4, -4], [-4, 4], [4, 4]],
      5: [[-4, -4], [4, -4], [0, 0], [-4, 4], [4, 4]], 6: [[-4, -4.5], [4, -4.5], [-4, 0], [4, 0], [-4, 4.5], [4, 4.5]] };
    (P[face] || P[5]).forEach(([px, py]) => mk("circle", { cx: px, cy: py, r: 1.7, fill: o.line }, b));
    return g;
  }
  /** Cái kéo (top-p cắt đuôi). Mũi kéo chĩa xuống. */
  function scissors(parent, x, y, s = 1) {
    const [g, inner] = holder(parent, x, y, s);
    mk("path", { d: "M-2.2 -3 L3.2 14", stroke: INK, "stroke-width": 1.4, "stroke-linecap": "round" }, inner);
    mk("path", { d: "M2.2 -3 L-3.2 14", stroke: INK, "stroke-width": 1.4, "stroke-linecap": "round" }, inner);
    mk("circle", { cx: -3.6, cy: -6, r: 3.6, fill: "color-mix(in srgb, var(--warn) 28%, var(--surface))", stroke: INK, "stroke-width": 1.1 }, inner);
    mk("circle", { cx: 3.6, cy: -6, r: 3.6, fill: "color-mix(in srgb, var(--warn) 28%, var(--surface))", stroke: INK, "stroke-width": 1.1 }, inner);
    mk("circle", { cx: 0, cy: 3.9, r: 0.9, fill: INK }, inner);
    return g;
  }
  /** Mũi tên cong (x1,y1)→(x2,y2). Trả về <g> có __path để V.draw. */
  function arrow(parent, x1, y1, x2, y2, opts = {}) {
    const o = Object.assign({ color: "var(--ink)", sw: 0.8, curve: 0 }, opts);
    const mx = (x1 + x2) / 2, my = (y1 + y2) / 2 - o.curve;
    const ang = Math.atan2(y2 - my, x2 - mx), ah = 2.4;
    const g = mk("g", {}, parent);
    const p = mk("path", { d: `M${x1} ${y1} Q${mx} ${my} ${x2} ${y2}`, fill: "none", stroke: o.color, "stroke-width": o.sw, "stroke-linecap": "round" }, g);
    const head = mk("path", { d: `M${x2} ${y2} L${x2 - ah * Math.cos(ang - 0.5)} ${y2 - ah * Math.sin(ang - 0.5)} M${x2} ${y2} L${x2 - ah * Math.cos(ang + 0.5)} ${y2 - ah * Math.sin(ang + 0.5)}`,
      fill: "none", stroke: o.color, "stroke-width": o.sw, "stroke-linecap": "round", "stroke-linejoin": "round" }, g);
    g.__path = p; g.__head = head;
    return g;
  }
  /** Vẽ mũi tên: thân vẽ dần, đầu hiện khi thân gần xong. */
  function drawArrow(a, at, dur = 0.6) {
    const p = V.draw(a.__path, at, dur);
    a.__head.style.opacity = p > 0.85 ? 1 : 0;
    return p;
  }

  return { NS, W, H, INK, mk, classic, holder, art, place, shift, text, WORDS, BASE, temp, mixP, pt, wheel, landRot, spinP, pointer,
    knob, lock, dice, scissors, arrow, drawArrow };
})();
