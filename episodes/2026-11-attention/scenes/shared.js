// Bản vẽ dùng chung — tập "Cơ chế chú ý" (attention).
// Ẩn dụ chủ đạo: CẢ CÂU LÀ MỘT LỚP HỌC.
//   - Mỗi từ = một HỌC SINH hình hộp (giống linh vật "Hộp" của kênh): M.student()
//   - query = BONG BÓNG DẤU HỎI trên đầu (màu --acc)
//   - key   = BẢNG TÊN đeo trước ngực (--acc3)
//   - value = CUỐN SỔ sau bảng tên (--acc2)
//   - trọng số chú ý = độ ĐẬM của sợi DÂY nối hai học sinh: M.wire()
// Màu nhất quán cả tập: --acc (cam) quan hệ đại từ/chú ý chính, --acc2 (ngọc) nội dung/value,
// --acc3 (tím) khái niệm phụ / đầu chú ý khác.
// SVG #art phủ kín khung: 160×90 ở 16:9, 90×160 ở 9:16 (1 đơn vị ≈ 1.1vmin).
// Chữ dùng thẻ HTML đặt theo toạ độ SVG (M.label) để nét sắc và dùng được V.show.
window.M = (function () {
  const NS = "http://www.w3.org/2000/svg";
  const INK = "var(--stroke)";
  const BOX = "#25272f", EYE = "#fff8ee";
  const W = V.portrait ? 90 : 160, H = V.portrait ? 160 : 90;
  let stage = null;

  function mk(tag, attrs, parent) {
    const el = document.createElementNS(NS, tag);
    for (const k in attrs) el.setAttribute(k, attrs[k]);
    el.style.transformBox = "fill-box";
    el.style.transformOrigin = "center";
    if (parent) parent.appendChild(el);
    return el;
  }

  /** Khởi tạo #art đúng khung + nạp CSS nhãn dùng chung, trả về svg. */
  function art() {
    const svg = document.getElementById("art");
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    stage = document.getElementById("stage");
    if (!document.getElementById("mcss")) {
      const s = document.createElement("style");
      s.id = "mcss";
      s.textContent = `
        .lbl { position: absolute; font-family: var(--head); white-space: nowrap; text-align: center;
               color: var(--ink); line-height: 1.1; font-weight: 700; }
        .wd { font-size: 3.4vmin; padding: .7vmin 1.6vmin; background: var(--surface); color: var(--ink);
              border: .3vmin solid var(--stroke); border-radius: .7vmin; box-shadow: var(--shadow, none); font-weight: 800; }
        .wd.noi { border-color: var(--acc); box-shadow: .35vmin .4vmin 0 var(--acc); }
        .wd.meo { border-color: var(--acc2); }
        .wd.cay { border-color: var(--ok); }
        .tag { font-size: 3.2vmin; padding: .6vmin 1.4vmin; background: var(--surface); color: var(--ink);
               border: .3vmin solid var(--stroke); border-radius: .7vmin; box-shadow: var(--shadow, none); }
        .key { font-size: 2.7vmin; padding: .4vmin 1.1vmin; background: var(--surface); color: var(--ink);
               border: .28vmin solid var(--acc3); border-radius: .5vmin; font-weight: 700; }
        .val { font-size: 2.7vmin; padding: .4vmin 1.1vmin; background: color-mix(in srgb, var(--acc2) 20%, var(--surface));
               color: var(--ink); border: .28vmin solid var(--acc2); border-radius: .5vmin; font-weight: 700; }
        .bub { font-size: 3vmin; padding: .9vmin 1.8vmin; background: var(--surface); color: var(--ink);
               border: .3vmin solid var(--acc); border-radius: 2.2vmin 2.2vmin 2.2vmin .5vmin; box-shadow: var(--shadow, none); font-weight: 800; }
        .caption { font-size: 3.4vmin; color: var(--dim); font-weight: 700; }
        .pct { font-size: 2.9vmin; font-weight: 800; }
        .lbl .mini { display: block; font-size: 2.4vmin; font-weight: 600; color: var(--dim); }
        @media (orientation: portrait) {
          .wd { font-size: 4.2vmin; } .tag { font-size: 4vmin; } .key, .val { font-size: 3.4vmin; }
          .bub { font-size: 3.8vmin; } .caption { font-size: 4.2vmin; } .pct { font-size: 3.6vmin; }
          .lbl .mini { font-size: 3vmin; }
        }`;
      document.head.appendChild(s);
    }
    return svg;
  }

  /** Đặt một thẻ HTML sẵn có tại toạ độ SVG (x, y) — tâm thẻ nằm đúng điểm đó. */
  function place(el, x, y) {
    el = typeof el === "string" ? document.querySelector(el) : el;
    el.style.position = "absolute";
    el.style.left = (x / W * 100) + "%";
    el.style.top = (y / H * 100) + "%";
    el.style.transform = "translate(-50%, -50%)";
    return el;
  }

  /** Tạo một thẻ chữ HTML mới trong #stage tại (x, y). cls thêm vào class. */
  function label(text, x, y, cls = "") {
    const d = document.createElement("div");
    d.className = "lbl " + cls;
    d.innerHTML = text;
    stage.appendChild(d);
    place(d, x, y);
    return d;
  }

  /** Dịch một nhóm SVG bằng attribute transform (không đụng translate/scale của V.show). */
  function shift(g, dx, dy, rot = 0, sc = 1) {
    g.setAttribute("transform",
      `translate(${dx.toFixed(3)} ${dy.toFixed(3)})` + (rot ? ` rotate(${rot.toFixed(2)})` : "") + (sc !== 1 ? ` scale(${sc})` : ""));
  }

  /**
   * HỌC SINH HỘP. Tâm (cx, cy), chiều rộng w (mặc định 15).
   * opts: { eyes:true, color:BOX (màu thân) }
   * Trả về { g, cx, cy, w, h, top:[x,y] (đỉnh đầu/nắp), chest:[x,y] (giữa ngực),
   *          side:(dir)=>[x,y] (mép trái/phải), eyesG, lid }
   */
  function student(svg, cx, cy, w = 15, opts = {}) {
    const o = Object.assign({ eyes: true, color: BOX }, opts);
    const h = w * 0.98;
    const g = mk("g", {}, svg);
    const x = cx - w / 2, y = cy - h / 2;
    // chân
    mk("line", { x1: cx - w * 0.22, y1: y + h, x2: cx - w * 0.26, y2: y + h + w * 0.2, stroke: "var(--mascot-line)", "stroke-width": w * 0.07, "stroke-linecap": "round" }, g);
    mk("line", { x1: cx + w * 0.22, y1: y + h, x2: cx + w * 0.26, y2: y + h + w * 0.2, stroke: "var(--mascot-line)", "stroke-width": w * 0.07, "stroke-linecap": "round" }, g);
    // thân hộp
    mk("rect", { x, y: y + h * 0.16, width: w, height: h * 0.84, rx: w * 0.1, fill: o.color, stroke: "var(--mascot-line)", "stroke-width": w * 0.045 }, g);
    // nắp
    const lid = mk("g", {}, g);
    mk("rect", { x: x - w * 0.03, y: y + h * 0.02, width: w * 1.06, height: h * 0.17, rx: w * 0.05, fill: o.color, stroke: "var(--mascot-line)", "stroke-width": w * 0.045 }, lid);
    mk("rect", { x: cx - w * 0.1, y: y - h * 0.02, width: w * 0.2, height: h * 0.06, rx: w * 0.03, fill: "var(--mascot-line)" }, lid);
    let eyesG = null;
    if (o.eyes) {
      eyesG = mk("g", {}, g);
      [-1, 1].forEach((s) => {
        const ex = cx + s * w * 0.21, ey = y + h * 0.46;
        mk("ellipse", { cx: ex, cy: ey, rx: w * 0.12, ry: w * 0.145, fill: EYE }, eyesG);
        mk("circle", { cx: ex, cy: ey, r: w * 0.058, fill: "#15161b" }, eyesG);
      });
    }
    return {
      g, cx, cy, w, h, lid, eyesG,
      top: [cx, y + h * 0.02],
      chest: [cx, y + h * 0.66],
      side: (dir) => [cx + dir * w / 2, y + h * 0.5],
    };
  }

  /**
   * SỢI DÂY nối (x1,y1)→(x2,y2), cong lên trên (bow). opts: { color, bow }.
   * Trả về path. Đặt độ đậm bằng pathEl.setAttribute('stroke-width', …) mỗi khung.
   */
  function wire(svg, x1, y1, x2, y2, opts = {}) {
    const o = Object.assign({ color: "var(--acc)", bow: null }, opts);
    const mx = (x1 + x2) / 2, my = (y1 + y2) / 2;
    const bow = o.bow != null ? o.bow : -Math.max(8, Math.abs(x2 - x1) * 0.32);
    const p = mk("path", {
      d: `M${x1} ${y1} Q${mx} ${my + bow} ${x2} ${y2}`,
      fill: "none", stroke: o.color, "stroke-width": 0.5, "stroke-linecap": "round",
    }, svg);
    p.style.transformBox = "view-box";
    return p;
  }

  /**
   * HÀNG HỌC SINH của cả câu. words[] → học sinh hộp + nhãn từ bên dưới.
   * opts: { w (rộng hộp), margin (lề), cls(i)=>extra class cho nhãn, deskColor }
   * Trả về mảng { stu, name, x, i, word } và .top (y nhãn).
   */
  function classRow(svg, words, cy, opts = {}) {
    const port = V.portrait;
    const o = Object.assign({ w: port ? 13 : 15, margin: port ? 13 : 20, cls: () => "" }, opts);
    const n = words.length;
    const x0 = o.margin, x1 = W - o.margin, step = n > 1 ? (x1 - x0) / (n - 1) : 0;
    const row = words.map((word, i) => {
      const x = x0 + i * step;
      const stu = student(svg, x, cy, o.w);
      const extra = o.cls(i, word);
      const name = label(word, x, cy + o.w * 0.62 + 4.5, "wd" + (extra ? " " + extra : ""));
      return { stu, name, x, i, word };
    });
    row.step = step; row.y = cy; row.w = o.w;
    return row;
  }

  return { NS, W, H, BOX, EYE, mk, art, place, label, shift, student, wire, classRow };
})();
