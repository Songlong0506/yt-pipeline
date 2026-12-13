// 🤖 AI Models.
// ------------------------------------------------------------------ danh sách model (state/models.json, key ở .secrets/)
// Mọi ô chọn model (⚙ Cài đặt, 🧪 Đánh giá) lấy từ đây. Mỗi việc AI là một phiên Claude Code; ô Endpoint quyết định cách chạy:
// claude-code://subscription (gói Claude Code đang đăng nhập), URL tương thích Anthropic, hoặc URL chuẩn OpenAI (proxy nội bộ dịch).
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
    h("tr", {}, ["Model ID", "Tên", "Endpoint", "Dòng", "Context", "Input $/1M", "Cached $/1M", "Output $/1M", "Ảnh", "Đang dùng cho", "Trạng thái", ""]
      .map((x, i) => h("th", { class: i >= 4 && i <= 7 ? "n" : "" }, x))),
    rows.map((m) => h("tr", {},
      h("td", { class: "nw" }, h("b", {}, m.id)),
      h("td", {}, m.label || "—"),
      h("td", { class: "nw" }, m.runner === "claude-code" ? h("code", { title: m.runner_label }, M.subscription)
        : [h("code", { title: m.endpoint }, m.host), h("span", { class: "badge st-draft modelfmt", title: m.runner_label }, m.runner === "openai" ? "OpenAI" : "Anthropic"),
          m.reasoning ? h("span", { class: "badge st-draft modelfmt", title: "Reasoning effort" }, m.reasoning) : null,
          m.has_key ? null : h("span", { class: "badge b-warn", style: "margin-left:6px" }, "chưa có key")]),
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
          "(tự chạy lệnh, sửa file, xem ảnh chụp cảnh). Endpoint: ", h("code", {}, M.subscription), " = gói Claude Code đang đăng nhập; hoặc URL ",
          h("b", {}, "tương thích Anthropic"), " (vd https://api.deepseek.com/anthropic); hoặc URL ", h("b", {}, "chuẩn OpenAI"),
          " (vd https://api.openai.com/v1 — proxy nội bộ của Xưởng video dịch qua lại). ",
          "Khai đủ 3 giá thì chi phí tính theo giá này cho từng lần gọi (🧾 Nhật ký AI); để trống thì gói Claude Code dùng số Claude Code báo. ",
          "Lưu ở " + M.file + " (máy này); API key ở " + M.keys_file + ", chỉ proxy nội bộ dùng.")),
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
    price_in: null, price_cached: null, price_out: null, vision: true, active: true, has_key: false, reasoning: "", no_cache: false };
  const inp = (v, attrs = {}) => h("input", { type: "text", value: v == null ? "" : v, ...attrs });
  const num = (v, step) => inp(v, { type: "number", min: 0, step });
  const f = {
    id: inp(cur.id, { placeholder: "vd claude-sonnet-5-5, gpt-6-luna" }), label: inp(cur.label, { placeholder: "tên hiển thị (tuỳ chọn)" }),
    endpoint: inp(cur.runner === "claude-code" ? M.subscription : cur.endpoint, { placeholder: M.subscription + " hoặc https://…", list: "mdEndpoints" }),
    format: h("select", {}, h("option", { value: "anthropic", selected: cur.runner !== "openai" }, "Anthropic — Messages API (/v1/messages)"),
      h("option", { value: "openai", selected: cur.runner === "openai" }, "OpenAI — Chat Completions (/chat/completions)")),
    family: h("select", {}, h("option", { value: "" }, "— không thuộc dòng nào"), M.families.map((x) => h("option", { value: x, selected: x === cur.family }, x))),
    key: inp("", { type: "password", autocomplete: "off", placeholder: "Để trống để giữ key hiện tại" }),
    clearKey: h("input", { type: "checkbox" }),
    context: num(cur.context, 1000), pin: num(cur.price_in, "any"), pcache: num(cur.price_cached, "any"), pout: num(cur.price_out, "any"),
    vision: h("input", { type: "checkbox", checked: cur.vision }), active: h("input", { type: "checkbox", checked: cur.active }),
    noCache: h("input", { type: "checkbox", checked: cur.no_cache }),
    reasoning: h("select", {}, h("option", { value: "" }, "Mặc định của model (không gửi)"), M.reasoning.map((x) => h("option", { value: x, selected: x === cur.reasoning }, x))),
  };
  const sub = (el) => el.value.trim().toLowerCase().startsWith("claude-code://");
  const runner = () => sub(f.endpoint) ? "claude-code" : f.format.value;
  // gõ URL → tự đoán định dạng (…/v1 hoặc máy chủ openai → OpenAI), trừ khi đã tự chọn
  let fmtTouched = !!m;
  f.format.addEventListener("change", () => { fmtTouched = true; sync(); });
  f.endpoint.addEventListener("input", () => {
    const v = f.endpoint.value.trim().toLowerCase();
    if (!fmtTouched && v.startsWith("http")) f.format.value = /\/v1\/?$|openai|\/chat\/completions/.test(v) && !/anthropic/.test(v) ? "openai" : "anthropic";
    sync();
  });
  // gõ Model ID của Claude → tự chọn dòng model nếu chưa chọn
  f.id.addEventListener("input", () => { if (!f.family.value) { const g = M.families.find((x) => f.id.value.toLowerCase().includes(x)); if (g) f.family.value = g; } });
  const note = (t) => h("p", { class: "sub", style: "margin:4px 0 0" }, t);
  const boxFormat = h("label", { class: "f" }, h("span", {}, "Định dạng API"), f.format);
  const boxFam = h("label", { class: "f" }, h("span", {}, "Dòng model (cho subagent Rà soát hình ảnh)"), f.family,
    note("Subagent của Claude Code chỉ nhận tên dòng: opus, sonnet, haiku, fable."));
  const boxKey = h("label", { class: "f" }, h("span", {}, "API key"), f.key,
    note(["Key hiện tại: ", h("code", {}, cur.has_key ? "************" : "(chưa cấu hình)"), ". Để trống để giữ key hiện tại."]),
    cur.has_key ? h("label", { class: "chk", style: "margin-top:4px" }, f.clearKey, "Xoá key đã lưu") : null);
  const boxReason = h("label", { class: "f" }, h("span", {}, "Reasoning effort"), f.reasoning,
    note("Gửi reasoning_effort cho model suy luận (o-series, GPT-5…). Model không hỗ trợ sẽ báo lỗi — để mặc định."));
  const boxNoCache = h("label", { class: "chk" }, f.noCache, "Tắt prompt caching");
  const warn = h("p", { class: "sub evwarn" }, "⚠ Model ngoài Claude thường làm kém ở việc dài nhiều công cụ như Dựng video. Thử bằng 🧪 Đánh giá trước khi dùng thật. ",
    "Subagent (Rà soát hình ảnh) cũng chạy bằng chính model này.");
  const testNote = h("p", { class: "sub" });
  const sync = () => {
    const r = runner(), ext = r !== "claude-code";
    boxFormat.style.display = ext ? "" : "none"; boxKey.style.display = ext ? "" : "none"; warn.style.display = ext ? "" : "none";
    boxFam.style.display = ext ? "none" : ""; boxReason.style.display = r === "openai" ? "" : "none";
    boxNoCache.style.display = r === "openai" ? "none" : "";
    testNote.textContent = r === "claude-code" ? "Test chạy claude -p rất ngắn bằng model này (tốn chút hạn mức). Test Prompt Caching chạy 2 lần và xem lần 2 có đọc cache không."
      : "Test gửi một lời nhắn rất ngắn tới endpoint. Test Prompt Caching gửi 2 lần một lời nhắn ~7 nghìn token (tốn vài cent hoặc ít hơn).";
  };
  sync();
  const val = (el) => el.value.trim() === "" ? null : +el.value;
  const payload = () => ({ original: m ? m.id : "", api_key: f.key.value, clear_key: f.clearKey.checked, model: {
    id: f.id.value.trim(), label: f.label.value.trim(), runner: runner(), family: f.family.value,
    endpoint: sub(f.endpoint) ? "" : f.endpoint.value.trim(),
    context: val(f.context), price_in: val(f.pin), price_cached: val(f.pcache), price_out: val(f.pout),
    vision: f.vision.checked, active: f.active.checked, reasoning: f.reasoning.value, no_cache: f.noCache.checked } });
  const testMsg = h("p", { class: "sub", style: "margin:0;flex:1" });
  const tester = (label, path) => {
    const b = h("button", { class: "btn", type: "button" }, label);
    b.onclick = async () => {
      b.disabled = true; testMsg.style.color = ""; testMsg.textContent = "⏳ Đang thử…";
      try { const r = await api(path, payload()); testMsg.style.color = "var(--ok)"; testMsg.textContent = "✓ " + r.message; }
      catch (e) { testMsg.style.color = "var(--bad)"; testMsg.textContent = "✗ " + e.message; }
      finally { b.disabled = false; }
    };
    return b;
  };
  const pair = (...kids) => h("div", { style: "display:grid;grid-template-columns:repeat(" + kids.length + ",minmax(0,1fr));gap:10px" }, kids);
  modal(m ? "Sửa model" : "Thêm model", [
    h("datalist", { id: "mdEndpoints" }, [M.subscription, "https://api.openai.com/v1", "https://api.deepseek.com/anthropic", "https://openrouter.ai/api/v1"].map((v) => h("option", { value: v }))),
    h("label", { class: "f" }, h("span", {}, "Model ID * (truyền cho claude --model / gửi cho endpoint)"), f.id),
    h("label", { class: "f" }, h("span", {}, "Tên hiển thị"), f.label),
    h("label", { class: "f" }, h("span", {}, "Endpoint *"), f.endpoint,
      note(["Gói Claude Code: ", h("code", {}, M.subscription), ". Endpoint riêng: URL gốc, vd https://api.openai.com/v1 (OpenAI) hoặc https://api.deepseek.com/anthropic (Anthropic)."])),
    boxFormat, boxFam, boxKey,
    h("label", { class: "f" }, h("span", {}, "Context window (token)"), f.context),
    pair(h("label", { class: "f" }, h("span", {}, "Input $ / 1M token"), f.pin), h("label", { class: "f" }, h("span", {}, "Cached input $ / 1M"), f.pcache)),
    h("label", { class: "f" }, h("span", {}, "Output $ / 1M token"), f.pout),
    h("div", { style: "display:flex;flex-direction:column;gap:6px;margin:4px 0 12px" },
      h("label", { class: "chk" }, f.active, "Bật (hiện trong các ô chọn model)"),
      h("label", { class: "chk" }, f.vision, "Đọc được ảnh (bắt buộc cho Dựng video, Rà soát)"),
      boxNoCache),
    boxReason, warn,
    h("div", { style: "display:flex;gap:10px;align-items:center;flex-wrap:wrap" }, tester("🔌 Test Connection", "/api/models/test"),
      tester("⚡ Test Prompt Caching", "/api/models/cache-test"), testMsg),
    testNote],
  m ? "Lưu thay đổi" : "Thêm", async () => {
    try { MODELS = await api("/api/models/save", payload()); renderModels(); toast("Đã lưu " + f.id.value.trim()); }
    catch (e) { toast(e.message, true); return false; }
  }, "wide");
}
