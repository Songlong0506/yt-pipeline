// =====================================================================
// shared.js — dữ liệu + hàm vẽ dùng chung cho tập "Chạy LLM trên máy mình".
// Nạp SAU templates/lib.js.
//
// QUY ƯỚC MÀU (giữ nhất quán cả tập):
//   --acc  (cam)   : số bit, mức Q, điểm nhấn chính, "nặng/RAM"
//   --acc2 (ngọc)  : chất lượng giữ lại, kết quả tốt, dung lượng đã nén
//   --acc3 (tím)   : khái niệm phụ (tham số, ngữ cảnh/KV cache)
//   --ok   (xanh)  : an toàn, "giữ"
//   --warn (đỏ)    : mất mát, nguy hiểm, tràn đĩa, hết RAM
// =====================================================================

// Một hàng ô vuông "bit". Trả về mảng phần tử .bit để hoạt hình từng ô.
window.buildBits = function (host, n, opts) {
  opts = opts || {};
  host = (typeof host === "string") ? document.querySelector(host) : host;
  host.innerHTML = "";
  const cells = [];
  for (let i = 0; i < n; i++) {
    const b = document.createElement("span");
    b.className = "bit";
    if (opts.cls) b.classList.add(opts.cls);
    host.appendChild(b);
    cells.push(b);
  }
  return cells;
};

// Thước đo chất lượng dùng chung cho cảnh 10 & 11 (để hai cảnh khớp nhau).
// Dải hiển thị 70%→100% (chất lượng CÒN LẠI). Trả về { xFor(pct) } theo % bề ngang track.
window.buildQualityMeter = function (host) {
  host = (typeof host === "string") ? document.querySelector(host) : host;
  const LO = 70, HI = 100;
  const xFor = (pct) => ((Math.max(LO, Math.min(HI, pct)) - LO) / (HI - LO)) * 100;
  const ticks = [70, 80, 90, 100];
  host.innerHTML =
    '<div class="qm-track">' +
    '<div class="qm-fill"></div>' +
    ticks.map((v) => `<div class="qm-tick" style="left:${xFor(v)}%"><span>${v}%</span></div>`).join("") +
    "</div>";
  return { xFor };
};
