// 💰 Chi phí.
// ------------------------------------------------------------------ chi phí
async function showCosts() {
  if (VIEW !== "costs" && dirty && !confirm("Kịch bản đang sửa chưa lưu. Bỏ thay đổi?")) return;
  VIEW = "costs"; CUR = null; dirty = false;
  history.replaceState(null, "", "#costs");
  renderNav();
  await loadCosts();
}
async function loadCosts() {
  const q = [COST_MONTH && "month=" + COST_MONTH, COST_YEAR && "year=" + COST_YEAR].filter(Boolean).join("&");
  try { COSTS = await api("/api/costs" + (q ? "?" + q : "")); } catch (e) { return toast(e.message, true); }
  COST_MONTH = COSTS.month.month; COST_YEAR = COSTS.year.year;
  const m = COSTS.month.total.cost_usd;
  $("#costsN").replaceChildren(m ? h("span", { class: "badge st-draft cost-chip", title: "Tháng " + COST_MONTH }, usd(m)) : "");
  if (VIEW === "costs") renderCosts();
  else if (VIEW === "list" && EPS.length) renderList();
}
function renderCosts() {
  const C = COSTS, M = C.month, A = C.all, budget = C.settings.budget_month_usd;
  const monthLabel = (ym) => { const [y, mo] = ym.split("-"); return "Tháng " + +mo + "/" + y; };
  const nowYM = new Date().getFullYear() + "-" + String(new Date().getMonth() + 1).padStart(2, "0");
  // đổi năm → chọn tháng này (năm nay) hoặc tháng cuối có dữ liệu của năm đó
  const pickYear = (y) => {
    const has = C.months.filter((ym) => ym.startsWith(y + "-")).sort();
    COST_YEAR = y; COST_MONTH = y === nowYM.slice(0, 4) ? nowYM : (has[has.length - 1] || y + "-12");
    loadCosts();
  };
  const sel = h("select", { style: "width:auto", title: "Chọn năm", onchange: (e) => pickYear(e.target.value) },
    C.years.map((y) => h("option", { value: y, selected: y === COST_YEAR }, "Năm " + y)));

  const kpi = (label, value, sub, extra) => h("div", { class: "card kpi" }, h("div", { class: "l" }, label), h("div", { class: "v" }, value), h("div", { class: "s" }, sub), extra);
  const pct = budget ? M.total.cost_usd / budget * 100 : 0;
  const kpis = h("div", { class: "kpis" },
    kpi(monthLabel(COST_MONTH), usd(M.total.cost_usd), [vnd(M.total.cost_usd), M.total.runs + " việc"].filter(Boolean).join(" · ")),
    budget ? kpi("Ngân sách tháng", Math.round(pct) + "%", "đã dùng " + usd(M.total.cost_usd) + " / " + usd(budget),
      h("div", { class: "meter" + (pct >= 100 ? " over" : "") }, h("i", { style: `width:${Math.min(100, pct)}%` }))) : null,
    kpi("Năm " + COST_YEAR, usd(C.year.total), [vnd(C.year.total), C.year.runs + " việc Claude"].filter(Boolean).join(" · ")),
    kpi("Từ trước tới nay", usd(A.total.cost_usd), A.total.runs + " việc · " + tok(A.total.tokens)),
    kpi("Thời gian máy chạy (tháng)", dur(M.total.seconds), "gồm cả lệnh trên máy (giọng, render…)"));

  const yearChart = renderYearChart(C, budget, nowYM, monthLabel);
  const maxKind = Math.max(0.0001, ...Object.values(M.kinds).map((k) => k.cost_usd));
  const kindRows = Object.entries(M.kinds).filter(([, k]) => k.runs).map(([key, k]) => h("tr", {},
    h("td", {}, key === "local" ? null : h("span", { class: "sw", style: `background:var(--k-${key});margin-right:8px;width:10px;height:10px;border-radius:3px;display:inline-block` }), k.label),
    h("td", { class: "n" }, k.runs),
    h("td", { class: "n" }, key === "local" ? "—" : usd(k.cost_usd)),
    h("td", { class: "n" }, key === "local" || !k.runs ? "—" : usd(k.cost_usd / k.runs)),
    h("td", { class: "n" }, dur(k.seconds)),
    h("td", { style: "width:28%" }, key === "local" ? "" : h("div", { class: "bar-t" }, h("i", { style: `width:${k.cost_usd / maxKind * 100}%` })))));
  const kindTbl = kindRows.length ? h("div", { class: "card tblwrap" }, h("table", { class: "ct" },
    h("tr", {}, h("th", {}, "Loại việc"), h("th", { class: "n" }, "Số lần"), h("th", { class: "n" }, "Tổng"), h("th", { class: "n" }, "Trung bình / lần"), h("th", { class: "n" }, "Thời gian"), h("th", {})),
    kindRows)) : h("div", { class: "empty" }, "Tháng này chưa chạy việc nào.");

  const recent = C.recent.filter((r) => r.kind !== "local").slice(0, 25);
  const recTbl = recent.length ? h("div", { class: "card tblwrap" }, h("table", { class: "ct" },
    h("tr", {}, h("th", {}, "Lúc"), h("th", {}, "Việc"), h("th", { class: "n" }, "Chi phí"), h("th", { class: "n" }, "Token"), h("th", { class: "n" }, "Thời gian")),
    recent.map((r) => h("tr", {},
      h("td", { class: "sub", style: "white-space:nowrap" }, when(r.at)),
      h("td", {}, r.label, r.code ? h("span", { class: "badge b-bad", style: "margin-left:6px" }, "lỗi/dừng") : null,
        r.source === "schedule" ? h("span", { class: "badge st-scheduled", style: "margin-left:6px" }, "theo lịch") : null),
      h("td", { class: "n", title: Object.entries(r.models || {}).map(([m, c]) => m + ": " + usd(c)).join("\n") }, usd(r.cost_usd)),
      h("td", { class: "n" }, tok(Object.values(r.tokens || {}).reduce((a, b) => a + b, 0))),
      h("td", { class: "n" }, dur(r.seconds)))))) : h("div", { class: "empty" }, "Chưa có lần chạy Claude nào được ghi lại.");

  $("#main").replaceChildren(
    h("h1", {}, "💰 Chi phí"),
    h("div", { class: "sub" }, "Tiền Claude do Claude Code báo sau mỗi việc (theo giá API). Đăng nhập bằng gói Pro/Max thì đây là chi phí quy đổi — không bị tính thêm, nhưng cho biết việc nào ngốn hạn mức. Lệnh trên máy (giọng đọc, render…) chỉ tốn thời gian."),
    h("div", { class: "tools", style: "margin-top:14px" }, sel, C.month.unknown ? h("span", { class: "badge b-warn" }, "⚠ " + C.month.unknown + " việc dừng giữa chừng — chưa rõ chi phí") : null),
    kpis,
    h("div", { class: "sec-h" }, h("h3", {}, "Chi phí 12 tháng — năm " + COST_YEAR), h("span", { class: "sub" }, "bấm vào một cột để xem chi tiết tháng đó")), yearChart,
    h("div", { class: "sec-h" }, h("h3", {}, "Theo loại việc"), h("span", { class: "sub" }, monthLabel(COST_MONTH))), kindTbl,
    costEpTable(C, monthLabel),
    h("div", { class: "sec-h" }, h("h3", {}, "Các lần chạy Claude gần đây")), recTbl,
    h("p", { class: "sub" }, "Sổ: state/costs.jsonl · tác vụ theo lịch (scripts/weekly-draft) tự nhập vào sổ · xem trong terminal: python tools/costs.py"));
}

// bảng chi phí theo tập: tháng đang chọn hoặc từ trước tới nay; viết nháp nhiều tập một lúc thì chia đều
const COST_EP_KEY = "studio.costEps";
let COST_EP = { scope: "month", sort: "cost", desc: true };
try { Object.assign(COST_EP, JSON.parse(localStorage.getItem(COST_EP_KEY) || "{}")); } catch (e) { /* không có localStorage */ }
const saveCostEp = () => { try { localStorage.setItem(COST_EP_KEY, JSON.stringify(COST_EP)); } catch (e) { /* bỏ qua */ } };
function costEpTable(C, monthLabel) {
  const src = (COST_EP.scope === "all" ? C.all : C.month).episodes || {};
  // chỉ hiện loại việc có phát sinh tiền trong phạm vi đang xem (bỏ cột toàn "—")
  const kindKeys = Object.keys(C.kinds).filter((k) => k !== "local" && Object.values(src).some((b) => (b.by_kind || {})[k]));
  const epOf = Object.fromEntries(EPS.map((e) => [e.dir, e]));
  // $/phút: chi phí chia thời lượng lời đọc ước tính — so sánh công bằng giữa tập dài và tập ngắn
  const perMin = (r) => r.ep && r.ep.est > 0 && r.cost_usd ? r.cost_usd / (r.ep.est / 60) : 0;
  const rows = Object.entries(src).filter(([, b]) => b.runs).map(([dir, b]) => ({ dir, ep: epOf[dir], ...b }));
  const KEY = { title: (r) => fold((r.ep && r.ep.title) || r.dir), status: (r) => r.ep ? STATUSES.indexOf(r.ep.status) : -1,
    cost: (r) => r.cost_usd || 0, permin: perMin, secs: (r) => r.seconds || 0, runs: (r) => r.runs };
  kindKeys.forEach((k) => { KEY["k:" + k] = (r) => (r.by_kind || {})[k] || 0; });
  if (!KEY[COST_EP.sort]) COST_EP.sort = "cost";
  const key = KEY[COST_EP.sort];
  rows.sort((a, b) => { const x = key(a), y = key(b); return (x < y ? -1 : x > y ? 1 : 0) * (COST_EP.desc ? -1 : 1); });
  const th = (k, label, cls = "") => h("th", { class: (cls + " sort").trim(), title: "Sắp xếp",
    onclick: () => { COST_EP.desc = COST_EP.sort === k ? !COST_EP.desc : k !== "title"; COST_EP.sort = k; saveCostEp(); renderCosts(); } },
    label, COST_EP.sort === k ? (COST_EP.desc ? " ↓" : " ↑") : "");
  const scopeBtn = (s, label) => h("button", { class: COST_EP.scope === s ? "on" : "", onclick: () => { COST_EP.scope = s; saveCostEp(); renderCosts(); } }, label);
  const head = h("div", { class: "sec-h" },
    h("h3", {}, "Theo tập"),
    h("div", { class: "st-chips" }, scopeBtn("month", monthLabel(COST_MONTH)), scopeBtn("all", "Từ trước tới nay")));
  if (!rows.length) return h("div", {}, head, h("div", { class: "empty" },
    COST_EP.scope === "all" ? "Chưa có việc Claude nào gắn với một tập." : monthLabel(COST_MONTH) + " chưa có việc Claude nào gắn với một tập."));
  const table = h("div", { class: "card tblwrap" }, h("table", { class: "ct eps" },
    h("tr", {}, th("title", "Tập"), th("status", "Trạng thái", "hide-m"),
      kindKeys.map((k) => th("k:" + k, C.kinds[k], "n hide-m")), th("cost", "Tổng", "n"),
      th("permin", "$/phút video", "n hide-m"), th("runs", "Số việc", "n hide-m"), th("secs", "Thời gian", "n hide-m")),
    rows.map((r) => h("tr", r.ep ? { class: "row", onclick: () => select(r.dir) } : { title: "Thư mục tập không còn trong episodes/" },
      h("td", { class: "t" }, r.ep
        ? h("a", { href: "#" + r.dir, onclick: (ev) => { ev.preventDefault(); ev.stopPropagation(); select(r.dir); } }, r.ep.title || r.dir)
        : h("span", { class: "sub" }, r.dir + " (đã xoá)"),
        r.ep ? h("span", { class: "d" }, r.dir) : null),
      h("td", { class: "hide-m", style: "white-space:nowrap" }, r.ep ? badge(r.ep.status) : "—"),
      kindKeys.map((k) => { const v = (r.by_kind || {})[k]; return h("td", { class: "n hide-m" }, v ? usd(v) : "—"); }),
      h("td", { class: "n" }, h("b", {}, usd(r.cost_usd))),
      h("td", { class: "n hide-m", title: r.ep && r.ep.est ? "lời đọc ước tính " + fmt(r.ep.est) : "" }, perMin(r) ? usd(perMin(r)) : "—"),
      h("td", { class: "n hide-m" }, r.runs),
      h("td", { class: "n hide-m" }, r.seconds ? dur(r.seconds) : "—")))));
  return h("div", {}, head, table,
    h("div", { class: "sub", style: "margin-top:6px" }, "Bấm vào một dòng để mở tập · việc viết nháp nhiều tập một lúc thì chia đều cho các tập · $/phút tính theo thời lượng lời đọc ước tính"));
}

// biểu đồ cột xếp chồng: 12 tháng của COST_YEAR, mỗi đoạn một loại việc (bỏ "Lệnh trên máy" — không tốn tiền)
function renderYearChart(C, budget, nowYM, monthLabel) {
  const kinds = Object.keys(C.kinds).filter((k) => k !== "local");
  const ms = C.year.months;
  const peak = Math.max(budget || 0, ...ms.map((m) => m.cost_usd));
  // trục y: bước tròn (1-2-5) sao cho có ~4 vạch
  const raw = (peak || 1) / 4, mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const step = [1, 2, 5, 10].map((f) => f * mag).find((v) => v >= raw);
  const top = Math.max(step, Math.ceil(peak / step) * step);
  const yPct = (v) => v / top * 100;
  const tick = (v) => v === 0 ? "$0" : "$" + (step < 1 ? v.toFixed(step < 0.1 ? 2 : 1) : Math.round(v));
  const tip = h("div", { class: "tip" });
  const showTip = (col, m) => {
    const parts = kinds.filter((k) => m.by_kind[k]).reverse();
    tip.replaceChildren(...[
      h("div", { style: "font-weight:700;margin-bottom:4px" }, monthLabel(m.month)),
      h("div", { class: "r", style: "margin-bottom:4px" }, h("b", {}, usd(m.cost_usd)), h("span", {}, ""), h("span", {}, m.runs + " việc")),
      vnd(m.cost_usd) ? h("div", { class: "sub", style: "margin:-2px 0 4px" }, vnd(m.cost_usd)) : null,
      parts.map((k) => h("div", { class: "r" }, h("i", { class: "sw", style: `background:var(--k-${k})` }), h("span", {}, C.kinds[k]), h("span", {}, usd(m.by_kind[k])))),
      !m.runs ? h("div", { class: "sub" }, "Không chạy việc Claude nào") : null].flat().filter(Boolean));
    tip.style.display = "block";
    const box = col.closest(".yc").getBoundingClientRect(), r = col.getBoundingClientRect();
    const w = tip.offsetWidth;
    tip.style.left = Math.max(8, Math.min(box.width - w - 8, r.left - box.left + r.width / 2 - w / 2)) + "px";
    tip.style.top = col.closest(".plot").offsetTop + 4 + "px";
  };
  const cols = ms.map((m) => {
    const future = m.month > nowYM, zero = !future && !m.cost_usd;
    const segs = kinds.filter((k) => m.by_kind[k] > 0).map((k) => h("i", { style: `flex:${m.by_kind[k]} 0 0;background:var(--k-${k})` }));
    const stack = h("div", { class: "stack", style: future || zero ? "" : `height:${yPct(m.cost_usd)}%` }, future ? null : segs);
    const col = h("div", { class: "col" + (future ? " future" : "") + (zero ? " zero" : "") + (m.month === COST_MONTH ? " sel" : ""),
      role: future ? null : "button", tabindex: future ? null : "0",
      "aria-label": monthLabel(m.month) + (future ? ": chưa tới" : ": " + usd(m.cost_usd)),
      onclick: future ? null : () => { COST_MONTH = m.month; loadCosts(); },
      onkeydown: future ? null : (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); COST_MONTH = m.month; loadCosts(); } },
      onmouseenter: (e) => future ? null : showTip(e.currentTarget, m), onmouseleave: () => { tip.style.display = "none"; },
      onfocus: (e) => future ? null : showTip(e.currentTarget, m), onblur: () => { tip.style.display = "none"; } }, stack);
    return col;
  });
  const grid = []; for (let v = 0; v <= top + 1e-9; v += step) grid.push(h("div", { class: "grid", style: `bottom:${yPct(v)}%` }, h("b", {}, tick(v))));
  const used = kinds.filter((k) => ms.some((m) => m.by_kind[k]));
  return h("div", { class: "card yc" },
    used.length > 1 || budget ? h("div", { class: "lg" }, used.map((k) => h("span", {}, h("i", { class: "sw", style: `background:var(--k-${k})` }), C.kinds[k])),
      budget ? h("span", {}, h("i", { style: "width:14px;border-top:1.5px dashed var(--bad);display:inline-block" }), "Ngân sách tháng " + usd(budget)) : null) : null,
    h("div", { class: "plot" }, grid,
      budget ? h("div", { class: "budget", style: `bottom:${yPct(budget)}%` }) : null,
      h("div", { class: "cols" }, cols)),
    h("div", { class: "axis" }, ms.map((m) => h("div", { class: m.month === COST_MONTH ? "sel" : "" }, "T" + +m.month.slice(5)))),
    !C.year.runs ? h("div", { class: "sub", style: "text-align:center;margin-top:8px" }, "Năm " + COST_YEAR + " chưa có việc Claude nào được ghi lại.") : null,
    tip);
}
