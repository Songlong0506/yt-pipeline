// Dữ liệu + hàm vẽ dùng chung cho tập "AI tự tin mà vẫn bịa".
// Nạp SAU templates/lib.js. Hai ẩn dụ chủ đạo dùng lại nhiều cảnh:
//   1) Bảng điểm (scorecard)  — cảnh 07, 08, 12
//   2) Hai thanh Tự tin / Đúng — cảnh 09, 18
// Quy ước màu: --acc (cam) = đoán / tự tin ; --acc2 (ngọc) = đúng / kết quả ;
//              --warn (đỏ) = sai ; --dim (xám) = bỏ trống / im lặng.

// Chèn một lần CSS dùng chung để các cảnh trông thống nhất.
(function injectShared() {
  if (document.getElementById('shared-css')) return;
  const css = `
  .scorecard { width: 86vmin; background: var(--surface); border: .25vmin solid var(--line);
    border-radius: 2.6vmin; padding: 3.2vmin 3.6vmin; display: flex; flex-direction: column; gap: 1.8vmin; }
  .sc-title { font-size: 3.1vmin; font-weight: 700; letter-spacing: .12em; text-transform: uppercase;
    color: var(--dim); text-align: center; margin-bottom: .6vmin; }
  .sc-row { display: flex; align-items: center; justify-content: space-between;
    padding: 2.2vmin 3vmin; border-radius: 1.8vmin; background: var(--surface2);
    border: .25vmin solid var(--line); }
  .sc-label { font-size: 4.4vmin; font-weight: 700; }
  .sc-pts { font-size: 5.2vmin; font-weight: 900; font-family: var(--mono); }
  .sc-row.right { border-color: color-mix(in srgb, var(--acc2) 60%, transparent); }
  .sc-row.right .sc-pts { color: var(--acc2); }
  .sc-row.blank .sc-label, .sc-row.blank .sc-pts { color: var(--dim); }
  .sc-row.wrong { border-color: color-mix(in srgb, var(--acc) 55%, transparent); }
  .sc-row.wrong .sc-pts { color: var(--acc); }
  .sc-note { font-size: 2.7vmin; font-weight: 600; color: var(--dim); }
  @media (orientation: portrait) {
    .scorecard { width: 84vw; padding: 4vw 4.5vw; gap: 2.4vw; }
    .sc-label { font-size: 5vw; }
    .sc-pts { font-size: 6vw; }
    .sc-title { font-size: 3.6vw; }
  }`;
  const s = document.createElement('style');
  s.id = 'shared-css';
  s.textContent = css;
  document.head.appendChild(s);
})();

/** Dựng bảng điểm 3 dòng. Trả về { root, rows:{right,blank,wrong}, pts:{...} }. */
window.buildScorecard = function (container, opts = {}) {
  const o = Object.assign({
    title: 'Cách chấm điểm',
    right: ['Đoán đúng', '+1'],
    blank: ['Bỏ trống · "không biết"', '0'],
    wrong: ['Đoán sai', '0'],
  }, opts);
  const root = typeof container === 'string' ? V.$(container) : container;
  root.classList.add('scorecard');
  root.innerHTML =
    `<div class="sc-title">${o.title}</div>` +
    ['right', 'blank', 'wrong'].map((k) =>
      `<div class="sc-row ${k}"><span class="sc-label">${o[k][0]}</span>` +
      `<span class="sc-pts">${o[k][1]}</span></div>`).join('');
  const rows = {};
  const pts = {};
  ['right', 'blank', 'wrong'].forEach((k) => {
    rows[k] = root.querySelector('.sc-row.' + k);
    pts[k] = rows[k].querySelector('.sc-pts');
  });
  return { root, rows, pts };
};

/** Giá trị thanh "độ đúng" (ngọc) nhấp nhô theo thời gian — lúc cao lúc thấp. */
window.CORRECT_SEQ = [0.9, 0.35, 0.7, 0.2, 0.55, 0.85, 0.3];
