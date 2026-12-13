// Dữ liệu + hàm vẽ dùng chung cho cả tập "Bộ nhớ của AI agent".
// Ẩn dụ chủ đạo: BÀN làm việc = bộ nhớ ngắn hạn (--acc, cam); TỦ hồ sơ = dài hạn (--acc2, ngọc).
// Nạp SAU templates/lib.js. Các cảnh hero dùng chung <svg viewBox="0 0 200 120">.
window.MEM = (function () {
  const NS = "http://www.w3.org/2000/svg";

  /** Tạo phần tử SVG, đặt transform-origin về tâm để from:'pop'/'scale' phóng đúng. */
  function mk(tag, attrs, parent) {
    const el = document.createElementNS(NS, tag);
    for (const k in attrs) el.setAttribute(k, attrs[k]);
    el.style.transformBox = "fill-box";
    el.style.transformOrigin = "center";
    if (parent) parent.appendChild(el);
    return el;
  }

  /** Một tờ giấy / mẩu hồ sơ (rect bo góc + 3 dòng kẻ). color = màu dòng tiêu đề. */
  function sheet(parent, x, y, w, h, color) {
    const g = mk("g", {}, parent);
    mk("rect", { x, y, width: w, height: h, rx: 1.4, fill: "#f3efe6" }, g);
    const pad = w * 0.18;
    mk("line", { x1: x + pad, y1: y + h * 0.26, x2: x + w - pad, y2: y + h * 0.26,
      stroke: color || "#2a2f3a", "stroke-width": 1.1, "stroke-linecap": "round" }, g);
    mk("line", { x1: x + pad, y1: y + h * 0.5, x2: x + w - pad, y2: y + h * 0.5,
      stroke: "#9aa0ae", "stroke-width": 1, "stroke-linecap": "round" }, g);
    mk("line", { x1: x + pad, y1: y + h * 0.72, x2: x + w - pad * 1.8, y2: y + h * 0.72,
      stroke: "#9aa0ae", "stroke-width": 1, "stroke-linecap": "round" }, g);
    return g;
  }

  /**
   * Vẽ cái BÀN (bộ nhớ ngắn hạn) vào svg, tâm tại cx, mặt bàn ở độ cao ty.
   * Trả về { group, surface, legs, papers:[g,…] }.
   */
  function desk(svg, cx, ty, opts = {}) {
    const o = Object.assign({ w: 74, papers: 3, color: "var(--acc)" }, opts);
    const g = mk("g", {}, svg);
    const w = o.w, h = 6.5;
    const surface = mk("rect", { x: cx - w / 2, y: ty, width: w, height: h, rx: 2,
      fill: o.color, "fill-opacity": 0.92 }, g);
    const legL = mk("rect", { x: cx - w / 2 + 7, y: ty + h, width: 4.5, height: 23, rx: 1.4,
      fill: o.color, "fill-opacity": 0.45 }, g);
    const legR = mk("rect", { x: cx + w / 2 - 11.5, y: ty + h, width: 4.5, height: 23, rx: 1.4,
      fill: o.color, "fill-opacity": 0.45 }, g);
    const papers = [];
    const pw = 15, ph = 20, gap = 17;
    const startX = cx - ((o.papers - 1) * gap + pw) / 2;
    for (let i = 0; i < o.papers; i++) {
      const px = startX + i * gap;
      const py = ty - ph + (i % 2 ? -1.5 : 0.5);
      papers.push(sheet(g, px, py, pw, ph, "#2a2f3a"));
    }
    return { group: g, surface, legs: [legL, legR], papers };
  }

  /**
   * Vẽ cái TỦ hồ sơ (bộ nhớ dài hạn). Góc trên-trái (x,y), kích thước w×h, chia `n` ngăn kéo.
   * Trả về { group, body, drawers:[{g, face, handle, cx, cy, w, h}] }.
   */
  function cabinet(svg, x, y, w, h, n = 3, opts = {}) {
    const o = Object.assign({ color: "var(--acc2)" }, opts);
    const g = mk("g", {}, svg);
    const body = mk("rect", { x, y, width: w, height: h, rx: 3,
      fill: "var(--surface)", stroke: o.color, "stroke-width": 1.3, "stroke-opacity": 0.9 }, g);
    const drawers = [];
    const pad = 3.4, dgap = 2.6;
    const dh = (h - pad * 2 - dgap * (n - 1)) / n;
    for (let i = 0; i < n; i++) {
      const dy = y + pad + i * (dh + dgap);
      const dx = x + pad, dw = w - pad * 2;
      const dg = mk("g", {}, g);
      const face = mk("rect", { x: dx, y: dy, width: dw, height: dh, rx: 2,
        fill: "var(--surface2)", stroke: o.color, "stroke-width": 0.8, "stroke-opacity": 0.6 }, dg);
      const handle = mk("rect", { x: x + w / 2 - 6, y: dy + dh / 2 - 1.3, width: 12, height: 2.6, rx: 1.3,
        fill: o.color, "fill-opacity": 0.85 }, dg);
      drawers.push({ g: dg, face, handle, x: dx, y: dy, w: dw, h: dh, cx: x + w / 2, cy: dy + dh / 2 });
    }
    return { group: g, body, drawers };
  }

  return { mk, sheet, desk, cabinet };
})();
