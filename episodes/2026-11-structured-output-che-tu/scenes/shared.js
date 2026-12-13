// Bản vẽ dùng chung — tập "Vì sao AI luôn trả về đúng JSON? Cơ chế 'che từ' khi sinh chữ".
// Ẩn dụ chủ đạo: BĂNG CHUYỀN viết chữ + TẤM KHUÔN chắn giữa băng + NẮP SẬP che token sai.
//   gạch token đúng / kết quả = --acc2 (ngọc) · nắp sập = --acc (cam) · tấm khuôn = --acc3 (tím) · lỗi = --warn
// Mỗi cảnh có <svg id="art"> phủ kín khung: 160×90 ở 16:9, 90×160 ở 9:16 (1 đơn vị ≈ 1.1vmin).
// Nhãn chữ HTML đặt theo toạ độ SVG bằng T.place để dùng font + V.show.
window.T = (function () {
  const NS = "http://www.w3.org/2000/svg";
  const INK = "var(--stroke)";
  const W = V.portrait ? 90 : 160, H = V.portrait ? 160 : 90;
  const TEAL = "color-mix(in srgb, var(--acc2) 26%, var(--surface))";
  const PURPLE = "color-mix(in srgb, var(--acc3) 26%, var(--surface))";
  const ORANGE = "color-mix(in srgb, var(--acc) 26%, var(--surface))";
  const RED = "color-mix(in srgb, var(--warn) 22%, var(--surface))";

  const css = document.createElement("style");
  css.textContent = `
    #art { position: absolute; inset: 0; width: 100%; height: 100%; }
    .note { font-family: var(--head); font-size: 3.8vmin; padding: .7vmin 1.8vmin; white-space: nowrap;
            background: var(--surface); color: var(--ink); border: .3vmin solid var(--stroke); border-radius: .7vmin;
            box-shadow: var(--shadow, none); display: inline-flex; align-items: center; gap: 1vmin; }
    .note .icon { font-size: 1.1em; }
    .note.a1 { border-color: var(--acc); } .note.a2 { border-color: var(--acc2); } .note.a3 { border-color: var(--acc3); }
    .note.w { border-color: var(--warn); color: var(--warn); }
    .stamp { font-family: var(--head); font-size: 5vmin; padding: .6vmin 2.2vmin; white-space: nowrap;
             border: .6vmin solid var(--warn); color: var(--warn); border-radius: 1vmin; background: var(--surface);
             display: inline-flex; align-items: center; gap: 1.2vmin; }
    .stamp.ok { border-color: var(--acc2); color: var(--acc2); }
    .json { font-family: var(--mono); font-weight: 600; font-size: 4.6vmin; line-height: 1.5; white-space: pre;
            background: var(--surface); color: var(--ink); border: .4vmin solid var(--stroke); border-radius: 1.4vmin;
            padding: 1.8vmin 3vmin; box-shadow: var(--shadow, none); }
    .json .k { color: var(--acc3); } .json .s { color: var(--acc2); } .json .e { color: var(--warn); }
    .paper { font-family: var(--head); font-size: 4vmin; line-height: 1.3; padding: 1.6vmin 2.4vmin; white-space: nowrap;
             background: var(--surface); color: var(--ink); border: .35vmin solid var(--stroke); border-radius: .5vmin;
             box-shadow: var(--shadow, none); }
    @media (orientation: portrait) {
      .note { font-size: 4.4vmin; }
      .stamp { font-size: 5.6vmin; }
      .json { font-size: 4.6vmin; padding: 1.6vmin 2.2vmin; }
      .paper { font-size: 4.4vmin; }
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
  /** Nhóm dùng thuộc tính transform kiểu SVG cổ điển (gốc toạ độ 0,0). */
  function classic(el) {
    el.style.transformBox = "view-box";
    el.style.transformOrigin = "0 0";
    return el;
  }
  /** Nhóm ngoài (để V.show bật/thu quanh tâm) + nhóm trong đặt ở (x,y) với tỉ lệ s. */
  function holder(parent, x, y, s = 1) {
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
  function text(parent, x, y, str, opts = {}) {
    const o = Object.assign({ size: 3.6, fill: "var(--ink)", anchor: "middle", weight: 400, font: "var(--head)" }, opts);
    const el = mk("text", { x, y, "text-anchor": o.anchor, "dominant-baseline": "central", "font-size": o.size,
      style: `font-family: ${o.font}; font-weight: ${o.weight}; fill: ${o.fill}` }, parent);
    el.textContent = str;
    return el;
  }
  const line = (p, x1, y1, x2, y2, o = {}) => mk("line", { x1, y1, x2, y2, stroke: o.c || INK, "stroke-width": o.sw ?? 0.8, "stroke-linecap": "round" }, p);

  function arrow(parent, x1, y1, x2, y2, opts = {}) {
    const o = Object.assign({ color: "var(--ink)", sw: 0.9, curve: 0, head: 2.6 }, opts);
    const mx = (x1 + x2) / 2 + (o.curveX || 0), my = (y1 + y2) / 2 - o.curve;
    const ang = Math.atan2(y2 - my, x2 - mx), ah = o.head;
    const g = mk("g", {}, parent);
    const p = mk("path", { d: `M${x1} ${y1} Q${mx} ${my} ${x2} ${y2}`, fill: "none", stroke: o.color, "stroke-width": o.sw, "stroke-linecap": "round" }, g);
    const head = mk("path", { d: `M${x2} ${y2} L${x2 - ah * Math.cos(ang - 0.5)} ${y2 - ah * Math.sin(ang - 0.5)} M${x2} ${y2} L${x2 - ah * Math.cos(ang + 0.5)} ${y2 - ah * Math.sin(ang + 0.5)}`,
      fill: "none", stroke: o.color, "stroke-width": o.sw, "stroke-linecap": "round", "stroke-linejoin": "round" }, g);
    g.__path = p; g.__head = head;
    return g;
  }
  function drawArrow(a, at, dur = 0.6) {
    const p = V.draw(a.__path, at, dur);
    a.__head.style.opacity = p > 0.85 ? 1 : 0;
    return p;
  }

  // ------------------------------------------------------------ BĂNG CHUYỀN
  /**
   * belt(parent, a, b, c, {h, vert, legs}) → { g, set(s) }.
   * Ngang: chạy từ x=a tới x=b, mặt băng ở y=c. Dọc (vert): chạy từ y=a xuống y=b, mép băng ở x=c.
   * set(s): s = quãng đường đã chạy (đơn vị SVG) — vạch băng và con lăn chạy theo.
   */
  function belt(parent, a, b, c, opts = {}) {
    const o = Object.assign({ h: 7, vert: false, legs: !opts.vert }, opts);
    const len = b - a, h = o.h;
    const g = mk("g", {}, parent);
    const inner = classic(mk("g", { transform: o.vert ? `translate(${c + h / 2} ${a}) rotate(90)` : `translate(${a} ${c})` }, g));
    if (o.legs) [0.1, 0.9].forEach((k) => {
      const lx = len * k;
      mk("path", { d: `M${lx - 2.6} ${h} L${lx - 4.2} ${h + 7} L${lx + 4.2} ${h + 7} L${lx + 2.6} ${h} Z`, fill: "var(--surface2)", stroke: INK, "stroke-width": 0.7, "stroke-linejoin": "round" }, inner);
    });
    mk("rect", { x: 0, y: 0, width: len, height: h, rx: h / 2, fill: "var(--surface2)", stroke: INK, "stroke-width": 0.9 }, inner);
    const dash = mk("line", { x1: h / 2, y1: 0.05, x2: len - h / 2, y2: 0.05, stroke: "var(--ink)", "stroke-width": 1.1, "stroke-dasharray": "2.4 4.6" }, inner);
    const n = Math.max(3, Math.round(len / 13));
    const spokes = [];
    for (let i = 0; i < n; i++) {
      const rx = h / 2 + 1 + (len - h - 2) * i / (n - 1), ry = h * 0.56;
      mk("circle", { cx: rx, cy: ry, r: h * 0.3, fill: "var(--surface)", stroke: INK, "stroke-width": 0.6 }, inner);
      const sp = classic(mk("line", { x1: rx - h * 0.3, y1: ry, x2: rx + h * 0.3, y2: ry, stroke: INK, "stroke-width": 0.5 }, inner));
      spokes.push([sp, rx, ry]);
    }
    return {
      g,
      set(s) {
        dash.setAttribute("stroke-dashoffset", (-s).toFixed(2));
        spokes.forEach(([sp, rx, ry]) => sp.setAttribute("transform", `rotate(${(s * 28).toFixed(1)} ${rx} ${ry})`));
      },
    };
  }

  // ------------------------------------------------------------ GẠCH TOKEN
  /** brick(parent, x, y, label, {w,h,size,fill}) → g; g.at(x,y,rot,s) dời gạch; g.fill(màu) đổi màu nền. */
  function brick(parent, x, y, label, opts = {}) {
    const o = Object.assign({ size: 4.6, h: 10, ink: "var(--ink)" }, opts);
    if (!o.fill) o.fill = "var(--surface)";
    const w = o.w || Math.max(o.h, label.length * o.size * 0.62 + 5);
    const [g, inner] = holder(parent, x, y);
    mk("rect", { x: -w / 2 + 0.8, y: -o.h / 2 + 1, width: w, height: o.h, rx: 1.6, fill: INK }, inner);
    const body = mk("rect", { x: -w / 2, y: -o.h / 2, width: w, height: o.h, rx: 1.6, fill: o.fill, stroke: INK, "stroke-width": 0.8 }, inner);
    const tx = text(inner, 0, 0.2, label, { size: o.size, font: "var(--mono)", weight: 700, fill: o.ink });
    g.w = w; g.h = o.h; g.body = body; g.tx = tx;
    g.at = (nx, ny, rot = 0, s = 1) => inner.setAttribute("transform", `translate(${nx.toFixed(2)} ${ny.toFixed(2)})` +
      (rot ? ` rotate(${rot.toFixed(2)})` : "") + (s !== 1 ? ` scale(${s.toFixed(3)})` : ""));
    g.fill = (c) => body.setAttribute("fill", c);
    return g;
  }

  // ------------------------------------------------------------ ỨNG VIÊN + THANH ĐIỂM + NẮP
  /**
   * cand(parent, x, y, label, {dir:'v'|'h', len, w, h, size}) — một token ứng viên có thanh điểm.
   *   dir 'v': thanh điểm đứng trên gạch · dir 'h': thanh điểm nằm bên phải gạch.
   * .set(score 0…1, lid 0…1, {swing}) — lid: 0 = nắp mở (không thấy), 1 = nắp sập che kín gạch.
   * swing: nắp xoay quanh bản lề bên trái (lúc bật mở); mặc định nắp đập thẳng xuống.
   */
  function cand(parent, x, y, label, opts = {}) {
    const o = Object.assign({ dir: "v", len: 24, h: 10, size: 4.6, bar: "var(--acc2)" }, opts);
    const g = mk("g", {}, parent);
    const b0 = brick(g, x, y, label, { w: o.w, h: o.h, size: o.size, fill: o.fill });
    const w = b0.w;
    const v = o.dir === "v";
    const bw = v ? Math.min(w * 0.6, 8) : 5.4;
    const tx0 = v ? x - bw / 2 : x + w / 2 + 3, ty0 = v ? y - o.h / 2 - 2.4 - o.len : y - bw / 2;
    mk("rect", { x: tx0, y: ty0, width: v ? bw : o.len, height: v ? o.len : bw, rx: 1, fill: "var(--surface2)", stroke: INK, "stroke-width": 0.6 }, g);
    const bar = mk("rect", { x: tx0, y: ty0, width: bw, height: bw, rx: 1, fill: o.bar, stroke: INK, "stroke-width": 0.6 }, g);
    const lid = classic(mk("g", { opacity: 0 }, g));
    const lw = w + 2.4, lh = o.h + 2.4;
    mk("rect", { x: -lw / 2 + 0.9, y: -lh / 2 + 1.1, width: lw, height: lh, rx: 1.6, fill: INK }, lid);
    mk("rect", { x: -lw / 2, y: -lh / 2, width: lw, height: lh, rx: 1.6, fill: "var(--acc)", stroke: INK, "stroke-width": 0.9 }, lid);
    mk("rect", { x: -3.4, y: -lh / 2 - 1.8, width: 6.8, height: 2.4, rx: 0.9, fill: "var(--surface)", stroke: INK, "stroke-width": 0.7 }, lid);
    const k = Math.min(lw, lh) * 0.2;
    mk("path", { d: `M${-k} ${-k} L${k} ${k} M${k} ${-k} L${-k} ${k}`, stroke: "var(--surface)", "stroke-width": 1.3, "stroke-linecap": "round", fill: "none" }, lid);
    const obj = { g, brick: b0, w, x, y, h: o.h, score: 0 };
    obj.set = (score, lidP = 0, so = {}) => {
      obj.score = score;
      const s = V.clamp(score);
      if (v) { const hh = Math.max(0.01, o.len * s); bar.setAttribute("height", hh); bar.setAttribute("y", ty0 + o.len - hh); }
      else bar.setAttribute("width", Math.max(0.01, o.len * s));
      bar.setAttribute("opacity", s > 0.004 ? 1 : 0);
      if (lidP <= 0.001) { lid.setAttribute("opacity", 0); return; }
      lid.setAttribute("opacity", 1);
      if (so.swing) lid.setAttribute("transform", `translate(${x - lw / 2} ${y}) rotate(${(-(1 - lidP) * 105).toFixed(2)}) translate(${lw / 2} 0)`);
      else lid.setAttribute("transform", `translate(${x} ${(y - (1 - lidP) * (so.dy ?? 26)).toFixed(2)})`);
    };
    obj.set(0, 0);
    return obj;
  }

  /** Tiến độ một cú sập nắp: rơi nhanh dần, kèm tiếng đập lúc chạm. */
  function slam(at, dur = 0.26, gain = 0.5) {
    V.sfx("thud", at + dur * 0.9, gain);
    const x = V.clamp((V.t - at) / dur);
    return x * x;
  }

  // ------------------------------------------------------------ TẤM KHUÔN
  /** mold(parent, x, y, w, h, {slot, size, slotH}) — tấm khuôn tím có khe hình JSON ở giữa. */
  function mold(parent, x, y, w, h, opts = {}) {
    const o = Object.assign({ slot: '{ " " : " " }', size: 4.4, slotH: Math.min(h * 0.42, 13), slotY: 0, fill: PURPLE }, opts);
    const [g, b] = holder(parent, x, y);
    mk("rect", { x: -w / 2 + 1.1, y: -h / 2 + 1.4, width: w, height: h, rx: 3, fill: INK }, b);
    mk("rect", { x: -w / 2, y: -h / 2, width: w, height: h, rx: 3, fill: o.fill, stroke: INK, "stroke-width": 1.1 }, b);
    [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(([i, j]) => {
      const bx = i * (w / 2 - 3.4), by = j * (h / 2 - 3.4);
      mk("circle", { cx: bx, cy: by, r: 1.3, fill: "var(--surface)", stroke: INK, "stroke-width": 0.6 }, b);
      mk("line", { x1: bx - 0.7, y1: by, x2: bx + 0.7, y2: by, stroke: INK, "stroke-width": 0.4 }, b);
    });
    if (o.slot) {
      const sw = Math.min(w - 12, o.slot.length * o.size * 0.62 + 8);
      mk("rect", { x: -sw / 2, y: o.slotY - o.slotH / 2, width: sw, height: o.slotH, rx: 2, fill: "var(--bg2)", stroke: INK, "stroke-width": 0.9 }, b);
      g.slotText = text(b, 0, o.slotY + 0.2, o.slot, { size: o.size, font: "var(--mono)", weight: 700, fill: "var(--acc3)" });
    }
    g.body = b;
    return g;
  }

  // ------------------------------------------------------------ ĐỒ VẬT NHỎ
  function hourglass(parent, x, y, s = 1) {
    const [g, b] = holder(parent, x, y, s);
    mk("path", { d: "M-5 -7 H5 L1 0 L5 7 H-5 L-1 0 Z", fill: "var(--surface)", stroke: INK, "stroke-width": 0.8, "stroke-linejoin": "round" }, b);
    mk("path", { d: "M-3.6 6 L0 2.4 L3.6 6 Z", fill: "var(--acc)" }, b);
    mk("line", { x1: -6, y1: -7.4, x2: 6, y2: -7.4, stroke: INK, "stroke-width": 1.2, "stroke-linecap": "round" }, b);
    mk("line", { x1: -6, y1: 7.4, x2: 6, y2: 7.4, stroke: INK, "stroke-width": 1.2, "stroke-linecap": "round" }, b);
    return g;
  }
  function coin(parent, x, y, s = 1) {
    const [g, b] = holder(parent, x, y, s);
    mk("circle", { cx: 0, cy: 0, r: 5, fill: "color-mix(in srgb, var(--mark, var(--acc)) 80%, var(--surface))", stroke: INK, "stroke-width": 0.8 }, b);
    mk("circle", { cx: 0, cy: 0, r: 3.4, fill: "none", stroke: INK, "stroke-width": 0.45 }, b);
    return g;
  }
  function magnifier(parent, x, y, s = 1) {
    const [g, b] = holder(parent, x, y, s);
    mk("line", { x1: 6, y1: 6, x2: 13, y2: 13, stroke: INK, "stroke-width": 2.2, "stroke-linecap": "round" }, b);
    mk("circle", { cx: 0, cy: 0, r: 8.4, fill: "color-mix(in srgb, var(--surface) 40%, transparent)", stroke: INK, "stroke-width": 1.2 }, b);
    g.at = (nx, ny, sc = s) => b.setAttribute("transform", `translate(${nx.toFixed(2)} ${ny.toFixed(2)}) scale(${sc})`);
    return g;
  }
  /** Máy nhỏ: thân hộp + đèn. */
  function machine(parent, x, y, w, h, opts = {}) {
    const o = Object.assign({ fill: "var(--surface)" }, opts);
    const [g, b] = holder(parent, x, y);
    mk("rect", { x: -w / 2 + 1, y: -h / 2 + 1.2, width: w, height: h, rx: 2.2, fill: INK }, b);
    g.body = mk("rect", { x: -w / 2, y: -h / 2, width: w, height: h, rx: 2.2, fill: o.fill, stroke: INK, "stroke-width": 1 }, b);
    g.lamp = mk("circle", { cx: w / 2 - 4, cy: -h / 2 + 4, r: 1.5, fill: "var(--acc2)", stroke: INK, "stroke-width": 0.5 }, b);
    g.inner = b;
    return g;
  }

  return { NS, W, H, INK, TEAL, PURPLE, ORANGE, RED, mk, classic, holder, art, place, text, line, arrow, drawArrow,
    belt, brick, cand, slam, mold, hourglass, coin, magnifier, machine };
})();
