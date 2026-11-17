// 🤖 AI Models.
// ------------------------------------------------------------------ danh sách model (state/models.json, key ở .secrets/)
// Mọi ô chọn model (⚙ Cài đặt, 🧪 Đánh giá) lấy từ đây. Mỗi việc AI là một phiên Claude Code nên chỉ có hai cách chạy:
// gói Claude Code đang đăng nhập, hoặc endpoint tương thích Anthropic (Claude Code trỏ sang đó bằng ANTHROPIC_BASE_URL).
let MODELS = null;

async function showModels() {
  if (VIEW !== "models" && dirty && !confirm("Kịch bản đang sửa chưa lưu. Bỏ thay đổi?")) return;
  VIEW = "models"; CUR = null; dirty = false;
  history.replaceState(null, "", "#models");
  renderNav();
  await loadModels();
}
async function loadModels() {
  try { MODELS = await api("/api/models"); } catch (e) { return toast(e.message, true); }
  if (VIEW === "models") renderModels();
}
const priceCell = (v) => v == null ? "—" : "$" + v;
function renderModels() {
  const M = MODELS;
  const q = ($("#mdQ") && $("#mdQ").value || "").toLowerCase();
  const rows = M.models.filter((m) => !q || (m.id + " " + m.label + " " + m.host).toLowerCase().includes(q));
  const yes = (on, a = "Có", b = "Không") => h("span", { class: "badge " + (on ? "st-published" : "st-draft") }, on ? a : b);
  const tbl = h("div", { class: "card tblwrap" }, h("table", { class: "ct models" },
    h("tr", {}, ["Model ID", "Tên", "Cách chạy", "Dòng", "Context", "Input $/1M", "Cached $/1M", "Output $/1M", "Ảnh", "Đang dùng cho", "Trạng thái", ""]
      .map((x, i) => h("th", { class: i >= 4 && i <= 7 ? "n" : "" }, x))),
    rows.map((m) => h("tr", {},
      h("td", { class: "nw" }, h("b", {}, m.id)),
      h("td", {}, m.label || "—"),
      h("td", { class: "nw" }, m.runner === "claude-code" ? h("code", {}, "gói Claude Code") : [h("code", {}, m.host), m.has_key ? null : h("span", { class: "badge b-warn", style: "margin-left:6px" }, "chưa có key")]),
      h("td", {}, m.family || "—"),
      h("td", { class: "n" }, m.context ? m.context.toLocaleString("en-US") : "—"),
      h("td", { class: "n" }, priceCell(m.price_in)), h("td", { class: "n" }, priceCell(m.price_cached)), h("td", { class: "n" }, priceCell(m.price_out)),
      h("td", {}, yes(m.vision)),
      h("td", { class: "sub" }, m.used_by.length ? m.used_by.join(", ") : "—"),
      h("td", {}, yes(m.active, "Bật", "Tắt")),
      h("td", { style: "white-space:nowrap" },
        h("button", { class: "btn sm ghost", title: "Sửa", onclick: () => modelDialog(m) }, "✎"),
        h("button", { class: "btn sm ghost danger", title: "Xoá", onclick: () => deleteModel(m) }, "🗑"))))),
    rows.length ? null : h("div", { class: "empty" }, "Không có model nào."));
  $("#main").replaceChildren(
    h("div", { class: "list-h" },
      h("div", {}, h("h1", {}, "🤖 AI Models"),
        h("div", { class: "sub" }, "Các model mà ⚙ Cài đặt (model cho từng việc AI) và 🧪 Đánh giá được chọn. Mỗi việc AI là một phiên Claude Code ",
          "(tự chạy lệnh, sửa file, xem ảnh chụp cảnh), nên model chạy bằng gói Claude Code đang đăng nhập, hoặc qua một endpoint ",
          h("b", {}, "tương thích Anthropic"), " (vd cổng /anthropic của DeepSeek, proxy LiteLLM). Endpoint chuẩn OpenAI (…/v1/chat/completions) không chạy được. ",
          "Giá chỉ dùng để ước tính chi phí khi so sánh model. Lưu ở " + M.file + " (máy này); API key ở " + M.keys_file + ".")),
      h("div", { style: "display:flex;gap:8px;align-items:center" },
        h("input", { id: "mdQ", type: "search", placeholder: "Tìm model…", value: q, style: "width:200px", oninput: () => { renderModels(); const el = $("#mdQ"); el.focus(); el.setSelectionRange(el.value.length, el.value.length); } }),
        h("button", { class: "btn primary", onclick: () => modelDialog(null) }, "＋ Thêm model"))),
    tbl);
}
async function deleteModel(m) {
  if (!confirm("Xoá model " + m.id + "?" + (m.has_key ? " API key của nó cũng bị xoá." : ""))) return;
  try { MODELS = await api("/api/models/delete", { id: m.id }); renderModels(); toast("Đã xoá " + m.id); }
  catch (e) { toast(e.message, true); }
}
function modelDialog(m) {
  const M = MODELS, cur = m || { id: "", label: "", runner: "claude-code", family: "", endpoint: "", context: null,
    price_in: null, price_cached: null, price_out: null, vision: true, active: true, has_key: false };
  const inp = (v, attrs = {}) => h("input", { type: "text", value: v == null ? "" : v, ...attrs });
  const num = (v, step) => inp(v, { type: "number", min: 0, step });
  const f = {
    id: inp(cur.id, { placeholder: "vd claude-sonnet-5-5" }), label: inp(cur.label, { placeholder: "tên hiển thị (tuỳ chọn)" }),
    runner: h("select", {}, Object.entries(M.runners).map(([k, v]) => h("option", { value: k, selected: k === cur.runner }, v))),
    family: h("select", {}, h("option", { value: "" }, "— không thuộc dòng nào"), M.families.map((x) => h("option", { value: x, selected: x === cur.family }, x))),
    endpoint: inp(cur.endpoint, { placeholder: "vd https://api.deepseek.com/anthropic" }),
    key: inp("", { type: "password", autocomplete: "off", placeholder: "Để trống để giữ key hiện tại" }),
    clearKey: h("input", { type: "checkbox" }),
    context: num(cur.context, 1000), pin: num(cur.price_in, "any"), pcache: num(cur.price_cached, "any"), pout: num(cur.price_out, "any"),
    vision: h("input", { type: "checkbox", checked: cur.vision }), active: h("input", { type: "checkbox", checked: cur.active }),
  };
  const fam = h("label", { class: "f" }, h("span", {}, "Dòng model (cho subagent Rà soát hình ảnh)"), f.family,
    h("p", { class: "sub", style: "margin:4px 0 0" }, "Subagent của Claude Code chỉ nhận tên dòng: opus, sonnet, haiku, fable."));
  const ep = h("div", {},
    h("label", { class: "f" }, h("span", {}, "Endpoint * (URL gốc — Claude Code tự thêm /v1/messages)"), f.endpoint),
    h("label", { class: "f" }, h("span", {}, "API key"), f.key,
      h("p", { class: "sub", style: "margin:4px 0 0" }, "Key hiện tại: ", h("code", {}, cur.has_key ? "*********" : "(chưa cấu hình)"), ". Để trống để giữ key hiện tại."),
      cur.has_key ? h("label", { class: "chk", style: "margin-top:4px" }, f.clearKey, "Xoá key đã lưu") : null),
    h("p", { class: "sub evwarn" }, "⚠ Model ngoài Claude thường làm kém ở việc dài nhiều công cụ như Dựng video. Thử bằng 🧪 Đánh giá trước khi dùng thật. ",
      "Subagent (Rà soát hình ảnh) cũng chạy bằng chính model này."));
  // gõ Model ID của Claude → tự chọn dòng model nếu chưa chọn
  f.id.addEventListener("input", () => { if (!f.family.value) { const g = M.families.find((x) => f.id.value.toLowerCase().includes(x)); if (g) f.family.value = g; } });
  const testNote = h("p", { class: "sub" });
  const sync = () => {
    const e = f.runner.value === "anthropic"; ep.style.display = e ? "" : "none"; fam.style.display = e ? "none" : "";
    testNote.textContent = e ? "Test gửi một lời nhắn rất ngắn tới endpoint (vài token)." : "Test chạy một lượt claude -p rất ngắn bằng model này (tốn chút hạn mức).";
  };
  f.runner.onchange = sync; sync();
  const val = (el) => el.value.trim() === "" ? null : +el.value;
  const payload = () => ({ original: m ? m.id : "", api_key: f.key.value, clear_key: f.clearKey.checked, model: {
    id: f.id.value.trim(), label: f.label.value.trim(), runner: f.runner.value, family: f.family.value, endpoint: f.endpoint.value.trim(),
    context: val(f.context), price_in: val(f.pin), price_cached: val(f.pcache), price_out: val(f.pout),
    vision: f.vision.checked, active: f.active.checked } });
  const testMsg = h("p", { class: "sub", style: "margin:0" });
  const testBtn = h("button", { class: "btn", type: "button" }, "🔌 Test Connection");
  testBtn.onclick = async () => {
    testBtn.disabled = true; testMsg.style.color = ""; testMsg.textContent = "⏳ Đang thử…";
    try { const r = await api("/api/models/test", payload()); testMsg.style.color = "var(--ok)"; testMsg.textContent = "✓ " + r.message; }
    catch (e) { testMsg.style.color = "var(--bad)"; testMsg.textContent = "✗ " + e.message; }
    finally { testBtn.disabled = false; }
  };
  const pair = (...kids) => h("div", { style: "display:grid;grid-template-columns:repeat(" + kids.length + ",minmax(0,1fr));gap:10px" }, kids);
  modal(m ? "Sửa model" : "Thêm model", [
    h("label", { class: "f" }, h("span", {}, "Model ID * (truyền cho claude --model)"), f.id),
    h("label", { class: "f" }, h("span", {}, "Tên hiển thị"), f.label),
    h("label", { class: "f" }, h("span", {}, "Cách chạy"), f.runner),
    fam, ep,
    h("label", { class: "f" }, h("span", {}, "Context window (token)"), f.context),
    pair(h("label", { class: "f" }, h("span", {}, "Input $ / 1M token"), f.pin), h("label", { class: "f" }, h("span", {}, "Cached input $ / 1M"), f.pcache),
      h("label", { class: "f" }, h("span", {}, "Output $ / 1M"), f.pout)),
    h("div", { style: "display:flex;gap:18px;margin:4px 0 12px" },
      h("label", { class: "chk" }, f.active, "Bật (hiện trong các ô chọn model)"),
      h("label", { class: "chk" }, f.vision, "Đọc được ảnh (bắt buộc cho Dựng video, Rà soát)")),
    h("div", { style: "display:flex;gap:10px;align-items:center" }, testBtn, testMsg),
    testNote],
  m ? "Lưu thay đổi" : "Thêm", async () => {
    try { MODELS = await api("/api/models/save", payload()); renderModels(); toast("Đã lưu " + f.id.value.trim()); }
    catch (e) { toast(e.message, true); return false; }
  }, "wide");
}
