// Bản vẽ dùng chung cho tập "RAG: tìm kết hợp + xếp lại" (giao diện paper).
// Nạp SAU templates/lib.js.
//
// NGÔN NGỮ HÌNH ẢNH THỐNG NHẤT CẢ TẬP:
//   • Vector / theo nghĩa      → --acc3 (tím)   : bản đồ không gian, chấm nghĩa
//   • Từ khoá / BM25           → --acc  (cam)   : kính lúp, khớp mặt chữ
//   • Đoạn ĐÚNG / kết quả tốt  → --acc2 (ngọc)
//   • Sai / trượt / cảnh báo   → --warn (đỏ)
//   • Ẩn dụ chủ đạo: HAI LÀN tìm (trên = nghĩa/vector, dưới = từ khoá/BM25) gộp lại rồi qua hộp "Xếp lại".
//   • Linh vật "Hộp" đóng vai người dùng/agent, phản ứng theo cue.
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

  /** Dịch/quay một nhóm SVG bằng attribute transform (không đụng translate/scale của V.show). */
  function shift(g, dx, dy, rot = 0, sc = 1) {
    g.setAttribute("transform", `translate(${dx.toFixed(3)} ${dy.toFixed(3)})` +
      (rot ? ` rotate(${rot.toFixed(2)})` : "") + (sc !== 1 ? ` scale(${sc})` : ""));
  }

  /** Một tờ tài liệu: nền giấy, viền mực, vài dòng kẻ (dòng đầu màu nhấn). */
  function sheet(parent, x, y, w, h, color) {
    const g = mk("g", {}, parent);
    mk("rect", { x, y, width: w, height: h, rx: 0.8, fill: "#fffaf0", stroke: INK, "stroke-width": 0.5 }, g);
    const pad = w * 0.16;
    [[0.3, color || "var(--acc)", 0.9], [0.52, "#b9ad9a", 0.5], [0.72, "#b9ad9a", 0.5]].forEach(([fy, c, sw], i) =>
      mk("line", { x1: x + pad, y1: y + h * fy, x2: x + w - pad * (i === 2 ? 2 : 1), y2: y + h * fy,
        stroke: c, "stroke-width": sw, "stroke-linecap": "round" }, g));
    return g;
  }

  /** Kính lúp (biểu tượng tìm từ khoá). cx,cy = tâm kính; r = bán kính; color mặc định cam. */
  function lens(parent, cx, cy, r, color) {
    const g = mk("g", {}, parent);
    const c = color || "var(--acc)";
    mk("circle", { cx, cy, r, fill: "#fffaf0", "fill-opacity": 0.35, stroke: c, "stroke-width": 1.4 }, g);
    const hx = cx + r * 0.72, hy = cy + r * 0.72;
    mk("line", { x1: hx, y1: hy, x2: hx + r * 0.85, y2: hy + r * 0.85, stroke: c, "stroke-width": 2.2, "stroke-linecap": "round" }, g);
    return g;
  }

  /**
   * Bản đồ không gian vector: khung giấy mờ + lưới nhạt + các chấm "nghĩa" theo cụm.
   * box = {x,y,w,h}. Trả về { g, frame, dot(x,y,color,r,id), label(x,y,text,color) }.
   */
  function vmap(svg, box) {
    const g = mk("g", {}, svg);
    mk("rect", { x: box.x, y: box.y, width: box.w, height: box.h, rx: 2,
      fill: "color-mix(in srgb, var(--acc3) 7%, var(--surface))", stroke: INK, "stroke-width": 0.6 }, g);
    // lưới nhạt
    for (let i = 1; i < 6; i++) {
      mk("line", { x1: box.x + box.w * i / 6, y1: box.y, x2: box.x + box.w * i / 6, y2: box.y + box.h,
        stroke: "var(--acc3)", "stroke-opacity": 0.14, "stroke-width": 0.3 }, g);
      mk("line", { x1: box.x, y1: box.y + box.h * i / 6, x2: box.x + box.w, y2: box.y + box.h * i / 6,
        stroke: "var(--acc3)", "stroke-opacity": 0.14, "stroke-width": 0.3 }, g);
    }
    function dot(x, y, color, r = 1.5) {
      return mk("circle", { cx: x, cy: y, r, fill: color || "var(--acc3)",
        stroke: INK, "stroke-width": 0.25, "stroke-opacity": 0.5 }, g);
    }
    function cloud(x, y, color, rx, ry) {
      return mk("ellipse", { cx: x, cy: y, rx: rx || 10, ry: ry || 7, fill: color || "var(--acc3)",
        "fill-opacity": 0.1, stroke: color || "var(--acc3)", "stroke-opacity": 0.4, "stroke-width": 0.4,
        "stroke-dasharray": "1.4 1.1" }, g);
    }
    return { g, box, dot, cloud };
  }

  /**
   * Danh sách kết quả xếp hạng. x = mép trái, yTop = mép trên, n hàng.
   * opts: { w=40, rowH=7, gap=1.6, badge=true }
   * Trả về { g, rows:[{g, rect, badge, badgeText, cx, cy, w, h, y}] }.
   */
  function rankList(svg, x, yTop, n, opts = {}) {
    const o = Object.assign({ w: 40, rowH: 7, gap: 1.6, badge: true }, opts);
    const g = mk("g", {}, svg);
    const rows = [];
    for (let i = 0; i < n; i++) {
      const y = yTop + i * (o.rowH + o.gap);
      const rg = mk("g", {}, g);
      const rect = mk("rect", { x, y, width: o.w, height: o.rowH, rx: 1.2,
        fill: "var(--surface)", stroke: INK, "stroke-width": 0.5 }, rg);
      let badge = null, badgeText = null;
      if (o.badge) {
        const br = o.rowH * 0.4;
        badge = mk("circle", { cx: x + o.rowH * 0.6, cy: y + o.rowH / 2, r: br,
          fill: "color-mix(in srgb, var(--acc3) 22%, var(--surface))", stroke: INK, "stroke-width": 0.4 }, rg);
        badgeText = mk("text", { x: x + o.rowH * 0.6, y: y + o.rowH / 2 + br * 0.55, "text-anchor": "middle",
          "font-size": br * 1.5, "font-weight": 800, fill: "var(--ink)", "font-family": "Pangolin, sans-serif" }, rg);
        badgeText.textContent = String(i + 1);
      }
      rows.push({ g: rg, rect, badge, badgeText, x, y, w: o.w, h: o.rowH,
        cx: x + o.w / 2, cy: y + o.rowH / 2, textX: x + (o.badge ? o.rowH * 1.1 : 2) });
    }
    return { g, rows };
  }

  /** Mũi tên SVG giữa hai điểm (nét mực). */
  function arrow(parent, x1, y1, x2, y2, color, sw = 0.7) {
    const g = mk("g", {}, parent);
    const ang = Math.atan2(y2 - y1, x2 - x1);
    const c = color || "var(--dim)";
    mk("line", { x1, y1, x2, y2, stroke: c, "stroke-width": sw, "stroke-linecap": "round" }, g);
    const ah = 2.4;
    mk("path", { d: `M${x2} ${y2} L${(x2 - ah * Math.cos(ang - 0.4)).toFixed(2)} ${(y2 - ah * Math.sin(ang - 0.4)).toFixed(2)} ` +
      `M${x2} ${y2} L${(x2 - ah * Math.cos(ang + 0.4)).toFixed(2)} ${(y2 - ah * Math.sin(ang + 0.4)).toFixed(2)}`,
      stroke: c, "stroke-width": sw, "stroke-linecap": "round", fill: "none" }, g);
    return g;
  }

  return { NS, W, H, INK, mk, art, place, shift, sheet, lens, vmap, rankList, arrow };
})();
