// Bản vẽ dùng chung — phiên bản 2 (giao diện mới: hình to, nét mực, linh vật "Hộp" đóng vai agent).
// Ẩn dụ chủ đạo: BÀN làm việc = bộ nhớ ngắn hạn (--acc); TỦ hồ sơ = dài hạn (--acc2).
// Mỗi cảnh có một <svg id="art"> phủ kín khung: 160×90 đơn vị ở 16:9, 90×160 ở 9:16 (1 đơn vị ≈ 1.1vmin).
// Nhãn chữ là thẻ HTML đặt theo toạ độ của SVG (M.place) để dùng được font và V.show.
window.M = (function () {
  const NS = "http://www.w3.org/2000/svg";
  const INK = "var(--stroke)";
  const W = V.portrait ? 90 : 160, H = V.portrait ? 160 : 90;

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

  /** Một tờ giấy: nền giấy, viền mực, 3 dòng kẻ (dòng đầu màu nhấn). */
  function sheet(parent, x, y, w, h, color) {
    const g = mk("g", {}, parent);
    mk("rect", { x, y, width: w, height: h, rx: 0.8, fill: "#fffaf0", stroke: INK, "stroke-width": 0.55 }, g);
    const pad = w * 0.2;
    [[0.28, color || "var(--acc)", 0.9], [0.5, "#b9ad9a", 0.6], [0.7, "#b9ad9a", 0.6]].forEach(([fy, c, sw], i) =>
      mk("line", { x1: x + pad, y1: y + h * fy, x2: x + w - pad * (i === 2 ? 1.8 : 1), y2: y + h * fy,
        stroke: c, "stroke-width": sw, "stroke-linecap": "round" }, g));
    return g;
  }

  /** BÀN: tâm cx, mặt bàn ở độ cao ty, rộng w. Trả về { group, top, papers }. */
  function desk(svg, cx, ty, w, opts = {}) {
    const o = Object.assign({ papers: 3, legH: w * 0.36, color: "var(--acc)" }, opts);
    const g = mk("g", {}, svg);
    const legW = w * 0.06;
    const legStyle = `fill: color-mix(in srgb, ${o.color} 55%, #3a2214)`;
    mk("rect", { x: cx - w / 2 + w * 0.08, y: ty + 3, width: legW, height: o.legH, rx: 0.8, style: legStyle, stroke: INK, "stroke-width": 0.6 }, g);
    mk("rect", { x: cx + w / 2 - w * 0.08 - legW, y: ty + 3, width: legW, height: o.legH, rx: 0.8, style: legStyle, stroke: INK, "stroke-width": 0.6 }, g);
    mk("rect", { x: cx - w / 2 + 2, y: ty + 3.2, width: w - 4, height: 2.6, style: `fill: color-mix(in srgb, ${o.color} 75%, #3a2214)`, stroke: INK, "stroke-width": 0.5 }, g);
    const top = mk("rect", { x: cx - w / 2, y: ty, width: w, height: 4, rx: 1.2, fill: o.color, stroke: INK, "stroke-width": 0.7 }, g);
    const papers = [];
    const pw = w * 0.17, ph = pw * 1.3, gap = pw * 1.15;
    const x0 = cx - ((o.papers - 1) * gap + pw) / 2;
    for (let i = 0; i < o.papers; i++) {
      const pg = mk("g", {}, g);
      sheet(pg, x0 + i * gap, ty - ph + (i % 2 ? -0.8 : 0.3), pw, ph);
      papers.push(pg);
    }
    return { group: g, top, papers, cx, ty, w };
  }

  /** TỦ hồ sơ: góc trên-trái (x, y), w×h, n ngăn. Trả về { group, drawers:[{g, cx, cy, w, h}] }. */
  function cabinet(svg, x, y, w, h, n = 3, opts = {}) {
    const o = Object.assign({ color: "var(--acc2)" }, opts);
    const g = mk("g", {}, svg);
    mk("rect", { x: x + 1.2, y: y + h, width: 3, height: 2.2, rx: 0.5, fill: INK }, g);
    mk("rect", { x: x + w - 4.2, y: y + h, width: 3, height: 2.2, rx: 0.5, fill: INK }, g);
    mk("rect", { x, y, width: w, height: h, rx: 1.6, style: `fill: color-mix(in srgb, ${o.color} 32%, var(--surface))`, stroke: INK, "stroke-width": 0.8 }, g);
    const drawers = [];
    const pad = w * 0.09, dgap = w * 0.07;
    const dh = (h - pad * 2 - dgap * (n - 1)) / n;
    for (let i = 0; i < n; i++) {
      const dy = y + pad + i * (dh + dgap), dx = x + pad, dw = w - pad * 2;
      const dg = mk("g", {}, g);
      mk("rect", { x: dx, y: dy, width: dw, height: dh, rx: 1, style: `fill: color-mix(in srgb, ${o.color} 14%, var(--surface))`, stroke: INK, "stroke-width": 0.6 }, dg);
      mk("rect", { x: x + w / 2 - w * 0.16, y: dy + dh * 0.32, width: w * 0.32, height: Math.max(1.4, dh * 0.16), rx: 0.7, fill: INK }, dg);
      mk("rect", { x: x + w / 2 - w * 0.11, y: dy + dh * 0.62, width: w * 0.22, height: dh * 0.2, rx: 0.4, fill: "#fffaf0", stroke: INK, "stroke-width": 0.35 }, dg);
      drawers.push({ g: dg, x: dx, y: dy, w: dw, h: dh, cx: x + w / 2, cy: dy + dh / 2 });
    }
    return { group: g, drawers, x, y, w, h };
  }

  /** Dịch một nhóm SVG (dùng attribute transform để không đụng tới translate/scale của V.show). */
  function shift(g, dx, dy, rot = 0) {
    g.setAttribute("transform", `translate(${dx.toFixed(3)} ${dy.toFixed(3)})` + (rot ? ` rotate(${rot.toFixed(2)})` : ""));
  }

  return { NS, W, H, mk, art, place, sheet, desk, cabinet, shift };
})();
