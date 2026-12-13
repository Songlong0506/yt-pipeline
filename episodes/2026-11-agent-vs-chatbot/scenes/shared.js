// Bản vẽ dùng chung — tập "AI agent khác chatbot ở điểm nào".
// Ẩn dụ chủ đạo: VÒNG LẶP (làm → quan sát → quyết định) = thứ làm nên agent (--acc, cam).
//   Chatbot = một đường thẳng, một nhịp rồi DỪNG (--acc3, tím). Kết quả/quan sát = --acc2 (ngọc).
// Mỗi cảnh có một <svg id="art"> phủ kín khung: 160×90 ở 16:9, 90×160 ở 9:16 (1 đơn vị ≈ 1.1vmin).
// Nhãn chữ là thẻ HTML đặt theo toạ độ SVG (M.place) để dùng font + V.show.
window.M = (function () {
  const NS = "http://www.w3.org/2000/svg";
  const INK = "var(--stroke)";
  const W = V.portrait ? 90 : 160, H = V.portrait ? 160 : 90;
  const DEG = Math.PI / 180;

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

  /** Dịch một nhóm SVG bằng attribute transform (không đụng translate/scale của V.show). */
  function shift(g, dx, dy, rot = 0, sc = 1) {
    g.setAttribute("transform",
      `translate(${dx.toFixed(3)} ${dy.toFixed(3)})` +
      (rot ? ` rotate(${rot.toFixed(2)})` : "") +
      (sc !== 1 ? ` scale(${sc.toFixed(3)})` : ""));
  }

  /** Hộp/node bo góc, có nền màu nhạt + viền mực. Trả về group (căn tâm tại x,y). */
  function node(svg, x, y, w, h, opts = {}) {
    const o = Object.assign({ color: "var(--acc)", fillMix: 16, rx: 2.4 }, opts);
    const g = mk("g", {}, svg);
    mk("rect", {
      x: x - w / 2, y: y - h / 2, width: w, height: h, rx: o.rx,
      style: `fill: color-mix(in srgb, ${o.color} ${o.fillMix}%, var(--surface))`,
      stroke: INK, "stroke-width": 0.7,
    }, g);
    g._cx = x; g._cy = y; g._w = w; g._h = h; g._color = o.color;
    return g;
  }

  /** Mũi tên thẳng từ (x1,y1) tới (x2,y2). Trả về {g, line, head}. */
  function arrow(svg, x1, y1, x2, y2, opts = {}) {
    const o = Object.assign({ color: INK, sw: 0.8, head: 2.6 }, opts);
    const g = mk("g", {}, svg);
    const line = mk("line", { x1, y1, x2, y2, stroke: o.color, "stroke-width": o.sw, "stroke-linecap": "round" }, g);
    const a = Math.atan2(y2 - y1, x2 - x1);
    const h = o.head;
    const p = (ang) => `${(x2 - h * Math.cos(a + ang)).toFixed(2)},${(y2 - h * Math.sin(a + ang)).toFixed(2)}`;
    const head = mk("polyline", {
      points: `${p(0.5)} ${x2.toFixed(2)},${y2.toFixed(2)} ${p(-0.5)}`,
      fill: "none", stroke: o.color, "stroke-width": o.sw, "stroke-linecap": "round", "stroke-linejoin": "round",
    }, g);
    return { g, line, head };
  }

  const polar = (cx, cy, r, deg) => [cx + r * Math.cos(deg * DEG), cy + r * Math.sin(deg * DEG)];

  /** Cung tròn từ góc a0 → a1 (độ, chiều kim đồng hồ) bán kính r quanh (cx,cy). */
  function arcPath(cx, cy, r, a0, a1) {
    const [x0, y0] = polar(cx, cy, r, a0);
    const [x1, y1] = polar(cx, cy, r, a1);
    const large = Math.abs(a1 - a0) > 180 ? 1 : 0;
    return `M ${x0.toFixed(2)} ${y0.toFixed(2)} A ${r} ${r} 0 ${large} 1 ${x1.toFixed(2)} ${y1.toFixed(2)}`;
  }

  /** Mũi chevron (đầu mũi tên) tại góc `a` trên vòng tròn, hướng theo chiều kim đồng hồ. */
  function arcHead(svg, cx, cy, r, a, opts = {}) {
    const o = Object.assign({ color: "var(--acc)", sw: 1, size: 3 }, opts);
    const [x, y] = polar(cx, cy, r, a);
    const tang = a + 90;                      // tiếp tuyến chiều kim đồng hồ
    const back = (off) => [
      x - o.size * Math.cos((tang + off) * DEG),
      y - o.size * Math.sin((tang + off) * DEG),
    ];
    const [ax, ay] = back(32), [bx, by] = back(-32);
    return mk("polyline", {
      points: `${ax.toFixed(2)},${ay.toFixed(2)} ${x.toFixed(2)},${y.toFixed(2)} ${bx.toFixed(2)},${by.toFixed(2)}`,
      fill: "none", stroke: o.color, "stroke-width": o.sw, "stroke-linecap": "round", "stroke-linejoin": "round",
    }, svg);
  }

  /**
   * VÒNG LẶP ba chặng: LÀM (đỉnh) → QUAN SÁT (phải dưới) → QUYẾT ĐỊNH (trái dưới) → về LÀM.
   * Trả về { group, cx, cy, r, nodes:[{g,x,y}], arcs:[path…], heads:[…], angs:[…] }.
   * Mỗi node là một hình tròn nhỏ (icon đặt riêng); nhãn chữ do cảnh tự đặt tại nodes[i].x/y.
   */
  function loop(svg, opts = {}) {
    const port = V.portrait;
    const o = Object.assign({
      cx: port ? 45 : 80, cy: port ? 66 : 45, r: port ? 30 : 26, nodeR: port ? 11 : 10,
      color: "var(--acc)",
    }, opts);
    const g = mk("g", {}, svg);
    const angs = [-90, 30, 150];              // đỉnh, phải-dưới, trái-dưới
    // vòng nền mờ
    mk("circle", { cx: o.cx, cy: o.cy, r: o.r, fill: "none", stroke: INK, "stroke-width": 0.4, "stroke-dasharray": "1.6 2.4", opacity: 0.35 }, g);
    // ba cung mũi tên giữa các node
    const gap = 26;
    const arcs = [], heads = [];
    for (let i = 0; i < 3; i++) {
      const a0 = angs[i] + gap, a1 = angs[(i + 1) % 3] + (i === 2 ? 360 : 0) - gap;
      const p = mk("path", {
        d: arcPath(o.cx, o.cy, o.r, a0, a1),
        fill: "none", stroke: o.color, "stroke-width": 1.4, "stroke-linecap": "round",
      }, g);
      arcs.push(p);
      heads.push(arcHead(svg, o.cx, o.cy, o.r, a1, { color: o.color, sw: 1.4, size: 3.4 }));
      g.appendChild(heads[i]);
    }
    // ba node tròn
    const nodes = angs.map((a, i) => {
      const [x, y] = polar(o.cx, o.cy, o.r, a);
      const ng = mk("g", {}, g);
      mk("circle", { cx: x, cy: y, r: o.nodeR,
        style: `fill: color-mix(in srgb, ${o.color} 16%, var(--surface))`, stroke: INK, "stroke-width": 0.8 }, ng);
      ng._cx = x; ng._cy = y;
      return { g: ng, x, y };
    });
    return { group: g, cx: o.cx, cy: o.cy, r: o.r, nodeR: o.nodeR, nodes, arcs, heads, angs, color: o.color };
  }

  return { NS, W, H, INK, mk, art, place, shift, node, arrow, polar, arcPath, arcHead, loop };
})();
