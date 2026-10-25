// shared.js — dữ kiện + hàm vẽ dùng chung cho tập MCP (nạp SAU templates/lib.js).
// Giữ ngôn ngữ hình ảnh nhất quán: cùng màu cho cùng khái niệm trong cả tập.
window.MCP = (function () {
  const NS = "http://www.w3.org/2000/svg";

  // Tạo phần tử SVG, đặt transform-origin về tâm để from:'pop'|'scale' phóng từ giữa.
  function mk(tag, attrs) {
    const el = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs || {})) el.setAttribute(k, v);
    el.style.transformBox = "fill-box";
    el.style.transformOrigin = "center";
    return el;
  }

  // Màu khái niệm — dùng thống nhất cả tập.
  const APP = "var(--acc3)";   // ứng dụng AI  = tím
  const TOOL = "var(--acc2)";  // công cụ      = ngọc
  const HUB = "var(--acc)";    // MCP / chuẩn  = cam
  const BAD = "var(--warn)";   // mớ dây rối   = đỏ

  // Cổng USB-C vẽ bằng SVG. Trả về chuỗi <g> để chèn vào <svg>. Đơn vị theo viewBox của svg.
  function usbc(cx, cy, w, color) {
    const h = w * 0.42, r = h / 2;
    const iw = w * 0.74, ih = h * 0.46, ir = ih / 2;
    return `<g>
      <rect x="${cx - w / 2}" y="${cy - h / 2}" width="${w}" height="${h}" rx="${r}"
            fill="none" stroke="${color}" stroke-width="${h * 0.1}"/>
      <rect x="${cx - iw / 2}" y="${cy - ih / 2}" width="${iw}" height="${ih}" rx="${ir}"
            fill="${color}" fill-opacity="0.16" stroke="${color}" stroke-width="${h * 0.055}"/>
    </g>`;
  }

  // Dựng một mạng lưới hai cột: trái = ứng dụng, phải = công cụ.
  // Trả về { apps:[{x,y,el}], tools:[...], lines:[{el,ai,ti}] } đã chèn vào svg.
  // svg nên có viewBox "0 0 120 80". Các node là <g> rỗng để scene tự đổ icon/màu.
  function columns(svg, nApp, nTool, opt) {
    opt = opt || {};
    const xA = opt.xA != null ? opt.xA : 16;
    const xT = opt.xT != null ? opt.xT : 104;
    const top = opt.top != null ? opt.top : 10;
    const bot = opt.bot != null ? opt.bot : 70;
    const place = (n, i) => (n === 1 ? (top + bot) / 2 : top + (bot - top) * i / (n - 1));
    const apps = [], tools = [];
    for (let i = 0; i < nApp; i++) apps.push({ x: xA, y: place(nApp, i) });
    for (let i = 0; i < nTool; i++) tools.push({ x: xT, y: place(nTool, i) });
    const lines = [];
    // vẽ lines TRƯỚC (nằm dưới node)
    apps.forEach((a, ai) => tools.forEach((tp, ti) => {
      const ln = mk("line", { x1: a.x, y1: a.y, x2: tp.x, y2: tp.y,
        stroke: opt.lineColor || BAD, "stroke-width": opt.lw || 0.5, "stroke-opacity": opt.lo || 0.75 });
      svg.appendChild(ln);
      lines.push({ el: ln, ai, ti });
    }));
    const dot = (p, color) => {
      const g = mk("g", {});
      const c = mk("circle", { cx: p.x, cy: p.y, r: opt.r || 3.6, fill: "var(--surface2)",
        stroke: color, "stroke-width": 0.7 });
      g.appendChild(c);
      svg.appendChild(g);
      p.el = g; p.circle = c;
      return p;
    };
    apps.forEach((a) => dot(a, APP));
    tools.forEach((tp) => dot(tp, TOOL));
    return { apps, tools, lines };
  }

  // Lưới hai cột dùng cho các cảnh N×M (05, 06, 09, 10): node là HTML, dây là SVG.
  // svg dùng viewBox "0 0 100 100" + preserveAspectRatio none → toạ độ % khớp node ở MỌI tỉ lệ khung.
  // host cần position:relative. Cần CSS .lines và .gnode (xem từng cảnh).
  // apps/tools: [{icon}]. Trả về { apps, tools, lines:[{el,ai,ti}], svg }.
  function grid2(host, apps, tools, opt) {
    opt = opt || {};
    const ax = opt.ax != null ? opt.ax : 15, tx = opt.tx != null ? opt.tx : 85;
    const top = opt.top != null ? opt.top : 16, bot = opt.bot != null ? opt.bot : 84;
    const yy = (n, i) => (n === 1 ? 50 : top + (bot - top) * i / (n - 1));
    apps.forEach((a, i) => { a.x = ax; a.y = yy(apps.length, i); });
    tools.forEach((p, i) => { p.x = tx; p.y = yy(tools.length, i); });

    const svg = mk('svg', { viewBox: '0 0 100 100', preserveAspectRatio: 'none' });
    svg.setAttribute('class', 'lines');
    host.appendChild(svg);
    const lines = [];
    apps.forEach((a, ai) => tools.forEach((p, ti) => {
      const ln = mk('line', { x1: a.x, y1: a.y, x2: p.x, y2: p.y,
        stroke: opt.line || BAD, 'stroke-width': opt.lw || 0.5, 'stroke-opacity': opt.lo != null ? opt.lo : 0.8 });
      svg.appendChild(ln);
      lines.push({ el: ln, ai, ti });
    }));

    const node = (p, color) => {
      const d = document.createElement('div');
      d.className = 'gnode';
      d.style.left = p.x + '%'; d.style.top = p.y + '%';
      d.style.setProperty('--nc', color);
      if (p.icon) d.innerHTML = V.icon(p.icon);
      host.appendChild(d);
      p.el = d;
      return d;
    };
    apps.forEach((a) => node(a, APP));
    tools.forEach((p) => node(p, TOOL));
    return { apps, tools, lines, svg };
  }

  return { mk, APP, TOOL, HUB, BAD, usbc, columns, grid2 };
})();
