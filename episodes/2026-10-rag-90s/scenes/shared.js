// Dữ liệu + hàm vẽ dùng chung cho cảnh 05 và 06 (không gian vector), để hai cảnh khớp nhau.
// Nạp SAU templates/lib.js.
window.SCATTER = (function () {
  const clusters = [
    { name: "Nghỉ phép", color: "var(--acc2)", cx: 34, cy: 40, sx: 13, sy: 9.5, lx: 34, ly: 19 },
    { name: "Lương thưởng", color: "var(--acc3)", cx: 98, cy: 33, sx: 13, sy: 9.5, lx: 98, ly: 12 },
    { name: "IT & tài khoản", color: "#e6c86e", cx: 68, cy: 76, sx: 14, sy: 9, lx: 68, ly: 98 },
  ];
  const rnd = V.rand(11);
  const pts = [];
  clusters.forEach((c, ci) => {
    for (let i = 0; i < 9; i++) {
      const a = rnd() * Math.PI * 2;
      const r = 0.35 + 0.65 * Math.sqrt(rnd());
      pts.push({ id: pts.length, c: ci, x: c.cx + Math.cos(a) * r * c.sx, y: c.cy + Math.sin(a) * r * c.sy });
    }
  });
  return { clusters, pts };
})();

/** Vẽ biểu đồ vào <svg viewBox="0 0 130 100">. Trả về {dots, halos, labels}. */
window.buildScatter = function (svg) {
  const NS = "http://www.w3.org/2000/svg";
  const mk = (tag, attrs) => {
    const el = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
    // để hiệu ứng scale/pop phóng từ tâm của chính phần tử (trong SVG chỉ dùng from: 'pop' | 'scale' | 'fade')
    el.style.transformBox = "fill-box";
    el.style.transformOrigin = "center";
    return el;
  };
  const halos = [], dots = [], labels = [];
  SCATTER.clusters.forEach((c) => {
    const h = mk("ellipse", { cx: c.cx, cy: c.cy, rx: c.sx * 1.45, ry: c.sy * 1.55, fill: c.color, "fill-opacity": 0.08,
      stroke: c.color, "stroke-opacity": 0.45, "stroke-width": 0.45, "stroke-dasharray": "1.6 1.2" });
    svg.appendChild(h); halos.push(h);
  });
  SCATTER.pts.forEach((p) => {
    const d = mk("circle", { cx: p.x, cy: p.y, r: 2.1, fill: SCATTER.clusters[p.c].color });
    svg.appendChild(d); dots.push(d);
  });
  SCATTER.clusters.forEach((c) => {
    const t = mk("text", { x: c.lx, y: c.ly, "text-anchor": "middle", fill: c.color, "font-size": 5.4, "font-weight": 700,
      "font-family": "Be Vietnam Pro, sans-serif" });
    t.textContent = c.name;
    svg.appendChild(t); labels.push(t);
  });
  return { halos, dots, labels };
};
