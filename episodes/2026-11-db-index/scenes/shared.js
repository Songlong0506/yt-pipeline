// Dữ liệu + hàm vẽ dùng chung cho tập "Index cơ sở dữ liệu".
// Nạp SAU templates/lib.js. Giữ một ngôn ngữ hình ảnh thống nhất giữa các cảnh:
//   - đỏ (--warn)  = quét toàn bảng / chậm
//   - ngọc (--acc2) = index / kết quả nhanh
//   - cam (--acc)  = điểm nhấn chính, cấu trúc index
//   - tím (--acc3) = khái niệm phụ (nút nhánh B-tree)

// Bảng dữ liệu theo THỨ TỰ NHẬP (chưa sắp xếp) — dùng cho cảnh "chưa có index".
// 'Lan' nằm ở giữa để minh hoạ việc phải quét qua nhiều dòng mới tới.
window.ROWS_RAW = [
  { name: "Minh",  mail: "minh@mail.vn" },
  { name: "An",    mail: "an@mail.vn" },
  { name: "Hoa",   mail: "hoa@mail.vn" },
  { name: "Cường", mail: "cuong@mail.vn" },
  { name: "Lan",   mail: "lan@mail.vn" },
  { name: "Nam",   mail: "nam@mail.vn" },
  { name: "Bình",  mail: "binh@mail.vn" },
  { name: "Dũng",  mail: "dung@mail.vn" },
];

// Cùng dữ liệu nhưng ĐÃ SẮP XẾP theo tên — dùng cho ẩn dụ mục lục/danh bạ.
window.ROWS_SORTED = window.ROWS_RAW.slice().sort((a, b) =>
  a.name.localeCompare(b.name, "vi"));

const SVGNS = "http://www.w3.org/2000/svg";
/** Tạo phần tử SVG, tự đặt transform-origin về tâm để hiệu ứng pop/scale đúng. */
window.svgEl = function (tag, attrs) {
  const el = document.createElementNS(SVGNS, tag);
  for (const [k, v] of Object.entries(attrs || {})) el.setAttribute(k, v);
  el.style.transformBox = "fill-box";
  el.style.transformOrigin = "center";
  return el;
};

/**
 * Vẽ một cây B-tree vào <svg viewBox="0 0 160 104">.
 * Trả về { root, branches[], leaves[], edgesRB[], edgesBL[], leafLink, leafVals }.
 * - root: nút gốc (1)      - branches: 3 nút nhánh   - leaves: 9 nút lá (đã sắp xếp)
 * - edgesRB: cạnh gốc→nhánh - edgesBL: cạnh nhánh→lá  - leafLink: đường nối các lá
 * Mỗi nút là <g> (bọc rect + text) để V.show điều khiển được opacity/scale.
 */
window.buildBTree = function (svg, opts) {
  opts = opts || {};
  const leafVals = opts.leafVals ||
    ["An", "Bình", "Cường", "Dũng", "Hoa", "Lan", "Minh", "Nam", "Phúc"];
  const branchLabels = opts.branchLabels || ["An–Cường", "Dũng–Lan", "Minh–Phúc"];

  const node = (x, y, w, h, text, cls) => {
    const g = svgEl("g", {});
    g.style.transformBox = "fill-box";
    g.style.transformOrigin = "center";
    const rect = svgEl("rect", {
      x: x - w / 2, y: y - h / 2, width: w, height: h, rx: 2.4,
      fill: "var(--surface2)", stroke: "var(--" + cls + ")", "stroke-width": 0.6,
    });
    const t = svgEl("text", {
      x, y: y + 0.4, "text-anchor": "middle", "dominant-baseline": "middle",
      fill: "var(--ink)", "font-size": h * 0.42, "font-weight": 700,
      "font-family": "Be Vietnam Pro, sans-serif",
    });
    t.textContent = text;
    g.appendChild(rect); g.appendChild(t);
    g.__cx = x; g.__cy = y; g.__h = h;
    svg.appendChild(g);
    return g;
  };
  const edge = (a, b) => {
    const l = svgEl("line", {
      x1: a.__cx, y1: a.__cy + a.__h / 2, x2: b.__cx, y2: b.__cy - b.__h / 2,
      stroke: "var(--line)", "stroke-width": 0.5,
    });
    svg.appendChild(l);
    return l;
  };

  const rootY = 10, branchY = 42, leafY = 82;
  // vẽ cạnh TRƯỚC để nằm dưới các nút
  const branchX = [32, 80, 128];
  const leafX = [];
  for (let i = 0; i < 9; i++) leafX.push(12 + i * 17);   // 12 … 148

  // tạm tạo nút để lấy toạ độ cho cạnh — nhưng cần cạnh dưới nút, nên tạo nút sau.
  // Ta dựng toạ độ thủ công:
  const edgesRB = [], edgesBL = [];
  const mkLine = (x1, y1, x2, y2) => {
    const l = svgEl("line", { x1, y1, x2, y2, stroke: "var(--line)", "stroke-width": 0.5 });
    svg.appendChild(l); return l;
  };
  branchX.forEach((bx) => edgesRB.push(mkLine(80, rootY + 6, bx, branchY - 6)));
  branchX.forEach((bx, bi) => {
    for (let k = 0; k < 3; k++) {
      const lx = leafX[bi * 3 + k];
      edgesBL.push(mkLine(bx, branchY + 6, lx, leafY - 6));
    }
  });
  // đường nối các lá (chuỗi hạt)
  const leafLink = svgEl("line", {
    x1: leafX[0], y1: leafY, x2: leafX[8], y2: leafY,
    stroke: "var(--acc2)", "stroke-width": 0.7, "stroke-dasharray": "0",
  });
  svg.appendChild(leafLink);

  const root = node(80, rootY, 40, 12, "gốc", "acc");
  const branches = branchX.map((bx, i) => node(bx, branchY, 30, 11, branchLabels[i], "acc3"));
  const leaves = leafX.map((lx, i) => node(lx, leafY, 15, 11, leafVals[i], "acc2"));

  return { root, branches, leaves, edgesRB, edgesBL, leafLink, leafVals, leafX, leafY, branchX, branchY };
};
