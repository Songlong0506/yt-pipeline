/* =====================================================================
   shared.js — dữ liệu & helper dùng chung cho tập context-engineering.
   Nạp SAU lib.js. Giữ ngôn ngữ hình ảnh thống nhất giữa các cảnh:
     PROMPT  → màu --acc  (cam)
     CONTEXT → màu --acc2 (ngọc)
   "Tảng ngữ cảnh" (context stack) = năm lớp, dùng ở cảnh 03, 08, 09, 10.
   ===================================================================== */

// Năm nhóm của context — xếp từ dưới (lớp 1) lên trên (lớp 5).
const CTX_LAYERS = [
  { n: '1', label: 'Chỉ dẫn hệ thống',    sub: 'vai · mục tiêu · quy định', icon: 'book' },
  { n: '2', label: 'Trạng thái & lịch sử', sub: 'lịch sử chat · tiến độ',    icon: 'chat' },
  { n: '3', label: 'Tài liệu truy xuất',   sub: 'lấy động từ kho riêng',     icon: 'db' },
  { n: '4', label: 'Kết quả công cụ',      sub: 'chạy code · gọi API',       icon: 'cpu' },
  { n: '5', label: 'Bộ nhớ lâu dài',       sub: 'nhớ qua nhiều phiên',       icon: 'layers' },
];

// CSS dùng chung cho tảng ngữ cảnh (tránh lặp lại ở mỗi cảnh).
(function injectStackCss() {
  const css = `
  .ctx-stack { display: flex; flex-direction: column-reverse; gap: 1.6vmin; width: 68vmin; }
  .ctx-layer {
    display: flex; align-items: center; gap: 2.2vmin;
    padding: 2vmin 2.8vmin; border-radius: 1.8vmin;
    background: var(--surface); border: .25vmin solid var(--line);
    border-left: .9vmin solid var(--acc2);
  }
  .ctx-layer .icon { font-size: 5vmin; color: var(--acc2); flex: none; }
  .ctx-badge {
    flex: none; width: 5.4vmin; height: 5.4vmin; border-radius: 50%;
    display: grid; place-items: center; font-size: 3vmin; font-weight: 800;
    background: color-mix(in srgb, var(--acc2) 20%, var(--surface2)); color: var(--acc2);
  }
  .ctx-txt { display: flex; flex-direction: column; gap: .3vmin; }
  .ctx-lbl { font-size: 3.6vmin; font-weight: 700; line-height: 1.15; }
  .ctx-sub { font-size: 2.7vmin; font-weight: 500; color: var(--dim); line-height: 1.2; }
  @media (orientation: portrait) {
    .ctx-stack { width: 84vw; gap: 1.4vmin; }
    .ctx-layer { padding: 1.8vmin 2.4vmin; gap: 1.8vmin; }
    .ctx-layer .icon { font-size: 5.6vmin; }
    .ctx-lbl { font-size: 4vmin; }
    .ctx-sub { font-size: 3vmin; }
  }`;
  const s = document.createElement('style');
  s.textContent = css;
  document.head.appendChild(s);
})();

// Đặt một lớp về trạng thái "khung mờ" (chưa kích hoạt).
function layerGhost(el) {
  el.style.opacity = 0.2;
  el.style.filter = 'grayscale(1)';
  el.style.transform = 'none';
}

// Kích hoạt một lớp từ thời điểm `at`: mờ → rõ, trượt nhẹ vào.
function layerOn(el, at, dur = 0.6) {
  const p = V.ease.out(V.p(at, at + dur));
  el.style.opacity = V.lerp(0.2, 1, p);
  el.style.filter = `grayscale(${1 - p})`;
  el.style.transform = `translateX(${(1 - p) * 5}vmin)`;
  return p;
}

// Dựng tảng ngữ cảnh vào `container`. Trả về mảng phần tử theo thứ tự 1→5
// (phần tử[0] = lớp 1, nằm ở ĐÁY do dùng column-reverse).
function buildStack(container) {
  const el = typeof container === 'string' ? V.$(container) : container;
  el.classList.add('ctx-stack');
  el.innerHTML = '';
  return CTX_LAYERS.map((L) => {
    const row = document.createElement('div');
    row.className = 'ctx-layer';
    row.innerHTML =
      `<span class="ctx-badge">${L.n}</span>` +
      V.icon(L.icon) +
      `<div class="ctx-txt"><div class="ctx-lbl">${L.label}</div><div class="ctx-sub">${L.sub}</div></div>`;
    el.appendChild(row);
    return row;
  });
}
