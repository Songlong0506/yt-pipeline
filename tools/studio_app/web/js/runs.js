// 🧾 Nhật ký AI: các việc AI đã chạy (lọc, sắp xếp) và popup từng lần gọi API của một việc (Request / Response / Error).
// Dữ liệu: /api/runs (sổ chi phí + việc đang chạy), /api/run/<lượt> (state/runs/<lượt>/calls.jsonl do proxy nội bộ ghi).
let RUNS = null;
const RUNF_KEY = "studio.runs";
let RUNF = { from: "", to: "", kind: "", st: "", model: "", q: "", sort: "time", desc: true, page: 1, per: 20 };
try { Object.assign(RUNF, JSON.parse(localStorage.getItem(RUNF_KEY) || "{}"), { page: 1, q: "" }); } catch (e) { /* không có localStorage */ }
const saveRunF = () => { try { const { page, q, ...keep } = RUNF; localStorage.setItem(RUNF_KEY, JSON.stringify(keep)); } catch (e) { /* bỏ qua */ } };

async function showRuns() {
  if (VIEW !== "runs" && dirty && !confirm("Kịch bản đang sửa chưa lưu. Bỏ thay đổi?")) return;
  VIEW = "runs"; CUR = null; dirty = false;
  history.replaceState(null, "", "#runs");
  renderNav();
  await loadRuns();
}
async function loadRuns() {
  try { RUNS = await api("/api/runs"); } catch (e) { return toast(e.message, true); }
  if (VIEW === "runs") renderRuns();
}
// trạng thái của một việc: đang chạy · xong · cảnh báo · lỗi/dừng
const runState = (r) => r.running ? "running" : r.code === 0 ? "ok" : r.code === 2 ? "warn" : "bad";
const RUN_ST = { running: ["Đang chạy", "st-scheduled"], ok: ["Thành công", "st-published"], warn: ["Có cảnh báo", "b-warn"], bad: ["Lỗi / dừng", "b-bad"] };
const runTime = (r) => r.running ? new Date(r.started * 1000) : r.at ? new Date(r.at) : null;
const runWhen = (d) => d ? d.toLocaleString("vi-VN", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit", second: "2-digit" }) : "—";

function filteredRuns() {
  const q = fold(RUNF.q.trim()), from = RUNF.from ? new Date(RUNF.from) : null, to = RUNF.to ? new Date(RUNF.to) : null;
  return RUNS.runs.filter((r) => {
    const t = runTime(r);
    if (from && t && t < from) return false;
    if (to && t && t > to) return false;
    if (RUNF.kind && r.kind !== RUNF.kind) return false;
    if (RUNF.model && r.model !== RUNF.model) return false;
    if (RUNF.st === "callerr") { if (!(r.calls && r.calls.errors)) return false; }
    else if (RUNF.st && runState(r) !== RUNF.st) return false;
    return !q || fold(r.label + " " + (r.episodes || []).join(" ") + " " + r.model).includes(q);
  });
}
function renderRuns() {
  const R = RUNS;
  const models = [...new Set(R.runs.map((r) => r.model).filter(Boolean))].sort();
  const set = (k) => (ev) => { RUNF[k] = ev.target.value; RUNF.page = 1; saveRunF(); renderRuns(); };
  const sel = (k, opts) => h("select", { onchange: set(k) }, opts.map(([v, l]) => h("option", { value: v, selected: RUNF[k] === v }, l)));
  const filters = h("div", { class: "runf" },
    h("label", {}, "Từ", h("input", { type: "datetime-local", value: RUNF.from, onchange: set("from") })),
    h("label", {}, "Đến", h("input", { type: "datetime-local", value: RUNF.to, onchange: set("to") })),
    h("label", {}, "Loại việc", sel("kind", [["", "Tất cả"], ...Object.entries(R.kinds).filter(([k]) => k !== "local")])),
    h("label", {}, "Trạng thái", sel("st", [["", "Tất cả"], ...Object.entries(RUN_ST).map(([k, [l]]) => [k, l]), ["callerr", "Có lần gọi API lỗi"]])),
    h("label", {}, "Model", sel("model", [["", "Tất cả"], ...models.map((m) => [m, m])])),
    h("label", { style: "flex:1" }, "Tìm", h("input", { type: "search", id: "runQ", placeholder: "tên việc, tập, model…", value: RUNF.q, style: "width:100%",
      oninput: (ev) => { RUNF.q = ev.target.value; RUNF.page = 1; renderRuns(); const el = $("#runQ"); el.focus(); el.setSelectionRange(el.value.length, el.value.length); } })),
    h("button", { class: "btn", onclick: () => { Object.assign(RUNF, { from: "", to: "", kind: "", st: "", model: "", q: "", page: 1 }); saveRunF(); renderRuns(); } }, "Xoá lọc"),
    h("button", { class: "btn", title: "Tải lại", onclick: loadRuns }, "↻"));
  const rows = filteredRuns();
  const KEY = { time: (r) => +(runTime(r) || 0), tokens: (r) => tokSum(r.tokens), cost: (r) => r.cost_usd || 0,
    secs: (r) => r.running ? (Date.now() / 1000 - r.started) : r.seconds || 0, calls: (r) => (r.calls && r.calls.n) || 0,
    cache: (r) => cachePct(r.tokens) };
  const key = KEY[RUNF.sort] || KEY.time;
  rows.sort((a, b) => (key(a) - key(b)) * (RUNF.desc ? -1 : 1));
  const th = (k, label, cls = "") => h("th", { class: (cls + " sort").trim(), title: "Sắp xếp",
    onclick: () => { RUNF.desc = RUNF.sort === k ? !RUNF.desc : true; RUNF.sort = k; RUNF.page = 1; saveRunF(); renderRuns(); } },
    label, RUNF.sort === k ? (RUNF.desc ? " ↓" : " ↑") : "");
  const tot = rows.reduce((a, r) => { TOK_KINDS.forEach(([k]) => { a[k] = (a[k] || 0) + (+(r.tokens || {})[k] || 0); }); return a; }, {});
  const cost = rows.reduce((a, r) => a + (r.cost_usd || 0), 0);
  const summary = h("div", { class: "kpis" },
    h("div", { class: "card kpi" }, h("div", { class: "l" }, "Số việc"), h("div", { class: "v" }, rows.length), h("div", { class: "s" }, rows.filter((r) => runState(r) === "bad").length + " lỗi / dừng")),
    h("div", { class: "card kpi" }, h("div", { class: "l" }, "Token"), h("div", { class: "v" }, num(tokSum(tot))), tokBar(tot)),
    h("div", { class: "card kpi" }, h("div", { class: "l" }, "Đọc từ cache"), h("div", { class: "v" }, cachePct(tot).toFixed(1).replace(".", ",") + "%"), h("div", { class: "s" }, "phần đầu vào không phải gửi lại giá đầy đủ")),
    h("div", { class: "card kpi" }, h("div", { class: "l" }, "Chi phí"), h("div", { class: "v" }, usd(cost)), h("div", { class: "s" }, vnd(cost) || "theo sổ chi phí")));
  const table = rows.length ? h("div", { class: "card tblwrap" }, h("table", { class: "ct" },
    h("tr", {}, th("time", "Thời gian"), h("th", {}, "Việc"), h("th", { class: "hide-m" }, "Model"), th("tokens", "Token"), th("cache", "Cache", "n hide-m"),
      th("cost", "Chi phí", "n"), th("secs", "Thời gian chạy", "n hide-m"), th("calls", "Lần gọi", "n"), h("th", {}, "Trạng thái"), h("th", {})),
    pageRows(RUNF, rows).map((r) => {
      const st = RUN_ST[runState(r)], ep = (r.episodes || [])[0];
      return h("tr", { class: r.run ? "row" : "", title: r.run ? "Xem từng lần gọi API" : "Việc chạy trước khi có nhật ký từng lần gọi",
        onclick: () => r.run && openRunCalls(r.run, r.label) },
        h("td", { class: "nw" }, runWhen(runTime(r))),
        h("td", {}, h("b", {}, r.label), ep ? h("div", { class: "sub" }, epName(ep)) : r.eval ? h("div", { class: "sub" }, "🧪 lượt đánh giá " + r.eval) : null),
        h("td", { class: "hide-m nw" }, h("code", {}, r.model || "—")),
        h("td", {}, tokCell(r.tokens)),
        h("td", { class: "n hide-m" }, tokSum(r.tokens) ? cachePct(r.tokens).toFixed(1).replace(".", ",") + "%" : "—"),
        h("td", { class: "n" }, r.running ? "…" : r.unpriced ? h("span", { class: "sub", title: "Model chưa khai giá ở 🤖 AI Models" }, "chưa có giá") : usd(r.cost_usd)),
        h("td", { class: "n hide-m" }, r.running ? dur(Date.now() / 1000 - r.started) : dur(r.seconds)),
        h("td", { class: "n" }, r.calls ? [String(r.calls.n), r.calls.errors ? h("span", { class: "badge b-bad", style: "margin-left:6px" }, r.calls.errors + " lỗi") : null] : "—"),
        h("td", {}, h("span", { class: "badge " + st[1] }, st[0])),
        h("td", { class: "nw" }, r.run ? h("button", { class: "btn sm ghost", title: "Tải nhật ký thô (stream-json)", onclick: (ev) => { ev.stopPropagation(); location.href = "/api/run/" + r.run + "/download/events"; } }, "⬇") : null));
    }))) : h("div", { class: "empty" }, RUNS.runs.length ? "Không có việc nào khớp bộ lọc." : "Chưa có việc AI nào.");
  $("#main").replaceChildren(
    h("h1", {}, "🧾 Nhật ký AI"),
    h("div", { class: "sub" }, "Mỗi việc AI (viết kịch bản, dựng video…) gồm nhiều lần gọi API. Bấm một dòng để xem từng lần gọi: token, đọc cache, thời gian, lỗi, request và câu trả lời. ",
      "Số liệu do proxy nội bộ của Xưởng video ghi, là số chốt của API, kể cả các lần gọi ngầm của Claude Code. Lưu ở state/runs/ (giữ 300 việc gần nhất)."),
    filters, summary, h("div", { style: "margin:-4px 0 10px" }, tokLegend()), table,
    rows.length ? pagerBar(RUNF, rows.length, "việc", renderRuns, saveRunF) : "");
}

// ------------------------------------------------------------------ popup: các lần gọi API của một việc
let CALLS = null;
function openRunCalls(run, title) {
  const st = { run, title, open: null, tab: "response", detail: {}, f: "", sort: "n", desc: false, page: 1, per: 50, timer: null };
  const body = h("div", {});
  const close = () => { clearTimeout(st.timer); CALLS = null; m.remove(); };
  const m = h("div", { class: "modal calls", onclick: (e) => e.target === m && close() },
    h("div", { class: "card" },
      h("div", { style: "display:flex;align-items:start;gap:10px" },
        h("div", { style: "flex:1" }, h("h3", { style: "margin:0" }, "🧾 Các lần gọi API"), h("div", { class: "sub" }, title)),
        h("button", { class: "btn ghost", onclick: close, title: "Đóng" }, "✕")),
      body));
  document.body.append(m);
  CALLS = st;
  const load = async () => {
    try { st.data = await api("/api/run/" + run); } catch (e) { body.replaceChildren(h("div", { class: "empty" }, e.message)); return; }
    paint();
    // việc còn đang chạy → tự cập nhật
    if (CALLS === st && JOBS.some((j) => j.run === run && j.running)) st.timer = setTimeout(load, 3000);
  };
  const paint = () => {
    const D = st.data, S = D.summary;
    const src = D.source === "proxy" ? "Số chốt từ API (proxy nội bộ)."
      : D.source === "stream" ? "Việc này chạy không qua proxy: dựng lại từ stream-json. Đầu vào và cache là số thật, đầu ra từng lần chỉ là số tạm, và thiếu các lần gọi ngầm."
      : "Chưa có lần gọi nào.";
    let calls = D.calls.filter((c) => !st.f || (st.f === "err" ? !c.ok : st.f === "main" ? !c.side : c.side));
    const KEY = { n: (c) => c.n, tokens: (c) => tokSum(c.tokens), ms: (c) => c.ms || 0, cache: (c) => cachePct(c.tokens) };
    calls = calls.slice().sort((a, b) => (KEY[st.sort](a) - KEY[st.sort](b)) * (st.desc ? -1 : 1));
    const th = (k, label, cls = "") => h("th", { class: (cls + " sort").trim(), onclick: () => { st.desc = st.sort === k ? !st.desc : k !== "n"; st.sort = k; paint(); } },
      label, st.sort === k ? (st.desc ? " ↓" : " ↑") : "");
    const chip = (v, l) => h("button", { class: st.f === v ? "on" : "", onclick: () => { st.f = v; st.page = 1; paint(); } }, l);
    const rows = [];
    pageRows(st, calls).forEach((c) => {
      const open = st.open === c.n;
      rows.push(h("tr", { class: "row" + (open ? " open" : ""), onclick: () => toggle(c.n) },
        h("td", { class: "nw" }, open ? "▾" : "▸", " ", c.n),
        h("td", { class: "nw" }, c.at ? new Date(c.at).toLocaleTimeString("vi-VN") : "—"),
        h("td", { class: "nw" }, h("code", {}, c.upstream_model || c.model || "—"), c.side ? h("span", { class: "badge st-draft", style: "margin-left:6px", title: "Lần gọi không kèm công cụ — thường là việc phụ của Claude Code (đặt tên phiên, tóm tắt…)" }, "phụ") : null),
        h("td", {}, tokCell(c.tokens)),
        h("td", { class: "n" }, ms(c.ms), c.ttfb_ms != null && c.ttfb_ms < c.ms - 200 ? h("div", { class: "sub", title: "Thời gian tới byte đầu tiên" }, "đầu " + ms(c.ttfb_ms)) : null),
        h("td", { class: "nw sub" }, c.stop || "—"),
        h("td", { class: "sub" }, (c.tools || []).join(", ") || "—"),
        h("td", { class: "n" }, c.cost_usd != null ? usd(c.cost_usd) : "—"),
        h("td", {}, h("span", { class: "badge " + (c.ok ? "st-published" : "b-bad") }, c.ok ? "Thành công" : "Lỗi" + (c.status && c.status !== 200 ? " " + c.status : ""))),
        h("td", {}, h("button", { class: "btn sm ghost", title: "Tải lần gọi này (JSON)", onclick: (ev) => { ev.stopPropagation(); saveCall(c.n); } }, "⬇"))));
      if (open) rows.push(h("tr", {}, h("td", { colspan: 10 }, callDetail(c))));
    });
    body.replaceChildren(
      h("div", { class: "kpis", style: "margin:12px 0" },
        h("div", { class: "card kpi" }, h("div", { class: "l" }, "Lần gọi"), h("div", { class: "v" }, S.n), h("div", { class: "s" }, S.errors ? S.errors + " lỗi" : "không lỗi")),
        h("div", { class: "card kpi" }, h("div", { class: "l" }, "Token"), h("div", { class: "v" }, num(tokSum(S.tokens))), tokBar(S.tokens)),
        h("div", { class: "card kpi" }, h("div", { class: "l" }, "Đọc từ cache"), h("div", { class: "v" }, S.cache_pct.toFixed(1).replace(".", ",") + "%"),
          h("div", { class: "s" }, "đọc " + num(S.tokens.cache_read) + " · ghi " + num(S.tokens.cache_write))),
        h("div", { class: "card kpi" }, h("div", { class: "l" }, "Thời gian gọi API"), h("div", { class: "v" }, dur(S.ms / 1000)),
          h("div", { class: "s" }, S.n ? "trung bình " + ms(S.ms / S.n) + " / lần" : "")),
        S.cost_usd != null ? h("div", { class: "card kpi" }, h("div", { class: "l" }, "Chi phí (theo giá khai báo)"), h("div", { class: "v" }, usd(S.cost_usd)), h("div", { class: "s" }, vnd(S.cost_usd))) : null),
      h("div", { style: "display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:8px" },
        h("div", { class: "st-chips" }, chip("", "Tất cả"), chip("main", "Lượt chính"), chip("side", "Lần gọi phụ"), chip("err", "Lỗi")),
        tokLegend(), h("span", { class: "grow", style: "flex:1" }),
        D.files.events ? h("a", { class: "btn sm", href: "/api/run/" + st.run + "/download/events", title: "Toàn bộ stream-json Claude Code in ra" }, "⬇ Nhật ký thô") : null,
        D.files.calls ? h("a", { class: "btn sm", href: "/api/run/" + st.run + "/download/calls" }, "⬇ calls.jsonl") : null),
      h("p", { class: "sub", style: "margin:0 0 8px" }, src),
      calls.length ? h("table", { class: "ct" },
        h("tr", {}, th("n", "#"), h("th", {}, "Thời điểm"), h("th", {}, "Model"), th("tokens", "Token"), th("ms", "Thời gian", "n"), h("th", {}, "Dừng vì"),
          h("th", {}, "Công cụ"), h("th", { class: "n" }, "Chi phí"), h("th", {}, "Trạng thái"), h("th", {})), rows)
        : h("div", { class: "empty" }, "Không có lần gọi nào."),
      calls.length > st.per ? pagerBar(st, calls.length, "lần gọi", paint, () => {}) : "");
  };
  const toggle = async (n) => {
    st.open = st.open === n ? null : n;
    if (st.open != null && !st.detail[n]) {
      try { st.detail[n] = await api("/api/run/" + run + "/call/" + n); } catch (e) { st.detail[n] = { error: e.message }; }
    }
    const d = st.open != null && st.detail[st.open];
    if (d) st.tab = !d.ok && d.error ? "error" : st.tab === "error" ? "response" : st.tab;     // lần gọi lỗi mở thẳng tab Error
    paint();
  };
  const saveCall = async (n) => {
    try {
      const d = st.detail[n] || (st.detail[n] = await api("/api/run/" + run + "/call/" + n));
      const a = h("a", { href: URL.createObjectURL(new Blob([JSON.stringify(d, null, 2)], { type: "application/json" })), download: run + "-call-" + n + ".json" });
      a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000);
    } catch (e) { toast(e.message, true); }
  };
  const callDetail = (c) => {
    const d = st.detail[c.n];
    if (!d) return h("div", { class: "sub" }, "⏳ Đang tải…");
    const pretty = (v) => typeof v === "string" ? v : JSON.stringify(v, null, 2);
    const req = d.request, tabs = [["request", "Request"], ["response", "Response"], ["error", "Error"]];
    const content = st.tab === "request" ? (req ? pretty(req) : "Không có — việc này chạy không qua proxy nên không biết request.")
      : st.tab === "response" ? pretty(d.response || [])
      : d.error ? pretty(d.error) : "Không có lỗi.";
    const t = d.tokens || {};
    return h("div", { class: "calldet" },
      h("div", { class: "meta" },
        h("span", {}, "HTTP ", h("b", {}, d.status || "—")), h("span", {}, "thời gian ", h("b", {}, ms(d.ms))),
        d.ttfb_ms != null ? h("span", {}, "tới byte đầu ", h("b", {}, ms(d.ttfb_ms))) : null,
        TOK_KINDS.map(([k, l]) => h("span", {}, l.toLowerCase() + " ", h("b", {}, num(t[k])))),
        d.cache_1h ? h("span", {}, "trong đó cache 1 giờ ", h("b", {}, num(d.cache_1h))) : null,
        req ? h("span", {}, "request: ", h("b", {}, req.messages + " tin nhắn · " + req.tools + " công cụ · lời nhắc hệ thống " + num(req.system_chars) + " ký tự"
          + (req.max_tokens ? " · max_tokens " + num(req.max_tokens) : ""))) : null,
        d.reasoning_chars ? h("span", {}, "suy luận ", h("b", {}, num(d.reasoning_chars) + " ký tự")) : null,
        d.approx ? h("span", { class: "badge b-warn" }, "đầu ra là số tạm") : null),
      h("div", { class: "tabs" }, tabs.map(([k, l]) => h("button", { class: "tab" + (st.tab === k ? " on" : ""), onclick: (ev) => { ev.stopPropagation(); st.tab = k; paint(); } },
        l, k === "error" && d.error ? " ⚠" : ""))),
      h("pre", {}, content),
      st.tab === "request" && req ? h("p", { class: "sub", style: "margin:6px 0 0" }, "Chỉ lưu phần mới của request (\"new\": các tin nhắn sau câu trả lời trước của model — kết quả công cụ, ghi chú hệ thống) cho nhật ký khỏi nặng: các lượt trước đã nằm trong các lần gọi trước. Chữ dài bị cắt ở 4.000 ký tự, ảnh không lưu.") : null);
  };
  body.append(h("div", { class: "sub", style: "padding:20px" }, "⏳ Đang tải…"));
  load();
}
