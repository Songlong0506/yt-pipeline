// Dữ liệu + hàm vẽ dùng chung cho cả tập "multi-agent". Nạp SAU templates/lib.js.
// Quy ước màu xuyên suốt tập:
//   agent          → --acc  (cam)
//   ngữ cảnh/context→ --acc3 (tím)
//   lỗi / sai       → --warn (đỏ hồng)
//   đúng / kết quả  → --ok / --acc2
window.AV = (function () {
  // Trả về HTML một "agent": thẻ bo tròn, icon cpu, nhãn tuỳ chọn.
  function agent(label, opts = {}) {
    const state = opts.state ? ` ${opts.state}` : "";   // "" | "bad" | "good"
    const nm = label ? `<div class="ag-nm">${label}</div>` : "";
    return `<div class="agent${state}"><span class="ag-ic">${V.icon("cpu")}</span>${nm}</div>`;
  }
  return { agent };
})();
