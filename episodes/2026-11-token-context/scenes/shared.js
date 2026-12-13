// Ngôn ngữ hình ảnh dùng chung cho cả tập "Token & cửa sổ ngữ cảnh".
// Nạp SAU templates/lib.js. Quy ước màu nhất quán toàn tập:
//   token / token vào  -> --acc2 (ngọc)       cửa sổ ngữ cảnh    -> --acc3 (tím)
//   token ra / tiền    -> --acc  (cam)         cảnh báo / lạc giữa -> --warn (đỏ)
// Mỗi "viên token" là một .tok. Khung cửa sổ ngữ cảnh là .win.

(function () {
  const css = `
  .tok { display:inline-flex; align-items:center; justify-content:center;
         padding:.5vmin 1.4vmin; border-radius:1vmin; background:var(--surface2);
         border:.25vmin solid var(--line); font-family:var(--mono); font-weight:600;
         font-size:3.2vmin; line-height:1.1; color:var(--ink); white-space:nowrap; }
  .tok.in  { border-color:color-mix(in srgb,var(--acc2) 70%,transparent); color:var(--acc2); }
  .tok.out { border-color:color-mix(in srgb,var(--acc) 70%,transparent);  color:var(--acc); }
  .tok.dim { color:var(--dim); }
  .toklabel { font-size:2.7vmin; font-weight:700; letter-spacing:.12em; text-transform:uppercase; }
  .win { position:relative; border:.5vmin solid color-mix(in srgb,var(--acc3) 75%,transparent);
         border-radius:2vmin; background:color-mix(in srgb,var(--acc3) 8%,var(--surface)); }
  @media (orientation: portrait) {
    .tok { font-size:3.6vmin; }
  }`;
  const s = document.createElement("style");
  s.textContent = css;
  document.head.appendChild(s);

  // Tạo một hàng viên token từ mảng {t, cls}. cls: '', 'in', 'out', 'dim'.
  window.tokRow = function (arr) {
    return arr.map((o) => `<span class="tok ${o.cls || ""}">${o.t}</span>`).join("");
  };

  // Vẽ đường cong chữ U (độ chính xác theo vị trí) vào <svg viewBox="0 0 100 60">.
  // Trả về { path, pts:[{x,y}] } với 7 điểm: cao hai đầu, võng ở giữa.
  window.buildUCurve = function (svg) {
    const NS = "http://www.w3.org/2000/svg";
    const ys = [12, 20, 34, 44, 34, 20, 12]; // y nhỏ = cao (chính xác cao)
    const xs = ys.map((_, i) => 8 + (i * 84) / (ys.length - 1));
    const pts = xs.map((x, i) => ({ x, y: ys[i] }));
    let d = `M ${pts[0].x} ${pts[0].y}`;
    for (let i = 1; i < pts.length; i++) {
      const p0 = pts[i - 1], p1 = pts[i];
      const mx = (p0.x + p1.x) / 2;
      d += ` C ${mx} ${p0.y} ${mx} ${p1.y} ${p1.x} ${p1.y}`;
    }
    const path = document.createElementNS(NS, "path");
    path.setAttribute("d", d);
    path.setAttribute("fill", "none");
    path.setAttribute("stroke", "var(--acc2)");
    path.setAttribute("stroke-width", "1.4");
    path.setAttribute("stroke-linecap", "round");
    svg.appendChild(path);
    return { path, pts };
  };
})();
