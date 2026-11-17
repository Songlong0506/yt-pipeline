// 🧪 Đánh giá model.
// ------------------------------------------------------------------ 🧪 đánh giá model
// Hai model làm cùng một việc trên hai bản sao repo riêng, máy đo tự động, một model thứ ba chấm mù 2 lượt (đảo thứ tự),
// rồi chủ kênh xem cạnh nhau và tự chọn. Máy chủ điều phối từng bước — xem tools/evals.py và eval_tick() trong studio.py.
let EVALS = null, EVAL = null, EVAL_ID = null, EVAL_REVEAL = new Set(), evalTimer = null, estTimer = null;
const EVF_KEY = "studio.evalform";
let EVF = { task: "draft-scripts", m1: "claude-opus-5-5", m2: "claude-sonnet-5-5", judge: "claude-opus-5-5", hint: "", topic: "",
  title: "", question: "", angle: "", episode: "", preview: true, confirm: false };
try { Object.assign(EVF, JSON.parse(localStorage.getItem(EVF_KEY) || "{}"), { confirm: false }); } catch (e) { /* không có localStorage */ }
const saveEvf = () => { try { localStorage.setItem(EVF_KEY, JSON.stringify({ ...EVF, confirm: false })); } catch (e) { /* bỏ qua */ } };
const EV_ACTIVE = ["preparing", "running", "metrics", "judging"];
const EV_ST = { preparing: "Đang chuẩn bị", running: "Đang làm bài", metrics: "Đang đo tự động", judging: "Đang chấm", done: "Xong", failed: "Lỗi", stopped: "Đã dừng" };
const EV_CLS = { running: "st-scheduled", metrics: "st-scheduled", judging: "st-scheduled", preparing: "st-scheduled", done: "st-published", failed: "b-bad", stopped: "st-draft" };
const SLOT_ST = { pending: "chờ", queued: "trong hàng chờ", running: "đang chạy", done: "xong", failed: "lỗi", stopped: "đã dừng", interrupted: "bị ngắt — chờ tiếp tục" };
const SLOT_CLS = { done: "st-published", failed: "b-bad", interrupted: "b-warn", running: "st-scheduled", queued: "st-draft", pending: "st-draft", stopped: "st-draft" };
const isActiveEv = (e) => EV_ACTIVE.includes(e.status);
const famOf = (m) => ["opus", "sonnet", "haiku", "fable"].find((a) => (m || "").toLowerCase().includes(a)) || (m || "").toLowerCase();
const evRevealed = (e) => !!(e.owner && e.owner.winner) || EVAL_REVEAL.has(e.id);
const evName = (e, s) => "Bài " + s + (evRevealed(e) ? " · " + e.models[s] : "");
// ô chọn model: các model đang bật trong 🤖 AI Models
function modelSelect(value, onchange) {
  const ids = (EVALS && EVALS.models) || [];
  return h("select", { onchange },
    ids.includes(value) ? null : h("option", { value: "", selected: true, disabled: true }, value ? value + " — không còn trong 🤖 AI Models" : "— chọn model —"),
    ids.map((m) => h("option", { value: m, selected: m === value }, m)));
}
const evWin = (e, w) => !w ? "—" : w === "tie" ? "Hoà" : evName(e, w);

async function showEvals() {
  if (VIEW !== "evals" && dirty && !confirm("Kịch bản đang sửa chưa lưu. Bỏ thay đổi?")) return;
  VIEW = "evals"; CUR = null; dirty = false; EVAL_ID = null;
  history.replaceState(null, "", "#evals");
  renderNav();
  await loadEvals();
}
// soft = chỉ cập nhật danh sách, không vẽ lại biểu mẫu đang nhập
async function loadEvals(soft) {
  try { EVALS = await api("/api/evals"); } catch (e) { return toast(e.message, true); }
  const n = EVALS.evals.filter(isActiveEv).length;
  $("#evalsN").replaceChildren(n ? h("span", { class: "badge st-scheduled", title: n + " lượt đang chạy" }, h("span", { class: "spin" }), n) : "");
  if (VIEW === "evals") { if (soft && $("#evList")) paintEvalList(); else renderEvals(); }
  evalPoll();
}
function evalPoll() {
  clearTimeout(evalTimer);
  const busy = (VIEW === "eval" && EVAL && isActiveEv(EVAL)) || (EVALS && EVALS.evals.some(isActiveEv));
  if (busy && (VIEW === "eval" || VIEW === "evals")) evalTimer = setTimeout(() => VIEW === "eval" ? loadEval() : loadEvals(true), 5000);
}

function renderEvals() {
  $("#main").replaceChildren(
    h("h1", {}, "🧪 Đánh giá model"),
    h("div", { class: "sub" }, "Hai model làm cùng một việc trên hai bản sao riêng của repo (không đụng vào tập thật), máy đo tự động, ",
      "rồi một model thứ ba chấm mù hai lượt với thứ tự đảo nhau. Bạn xem hai bài cạnh nhau và tự chọn — tên model ẩn tới lúc bạn chọn. ",
      "Bản sao nằm ở ", h("code", {}, EVALS.root), "."),
    h("div", { id: "evForm", style: "margin:16px 0" }),
    h("div", { class: "sec-h" }, h("h3", {}, "Các lượt so sánh"), h("span", { class: "sub" }, "Bấm một dòng để xem chi tiết")),
    h("div", { id: "evList" }),
    h("div", { class: "sec-h" }, h("h3", {}, "Tổng kết theo model"),
      h("span", { class: "sub" }, "Chỉ tính lượt đã xong. Một lượt là may rủi — cần 2–3 chủ đề/tập mới đủ để kết luận.")),
    h("div", { id: "evBoard" }));
  paintEvalForm();
  paintEvalList();
}

function paintEvalForm() {
  const T = EVALS.tasks, t = T[EVF.task] ? EVF.task : (EVF.task = "draft-scripts");
  const set = (k, rerender) => (e) => {
    EVF[k] = e.target.type === "checkbox" ? e.target.checked : e.target.value; saveEvf();
    if (rerender) paintEvalForm(); else if (k !== "confirm") { evalWarn(); estimateSoon(); }
  };
  const inputRow = () => {
    if (t === "suggest-topics") return h("input", { type: "text", value: EVF.hint, placeholder: "Hướng ưu tiên (tuỳ chọn), vd: AI agent…", oninput: set("hint") });
    if (t === "draft-scripts") {
      const topics = EVALS.topics || [];
      const sel = h("select", { onchange: set("topic", true) }, h("option", { value: "" }, "— tự nhập chủ đề —"),
        topics.map((x) => h("option", { value: x.id, selected: EVF.topic === x.id }, (x.total != null ? "[" + x.total + "] " : "") + x.title)));
      const manual = !topics.some((x) => x.id === EVF.topic);
      return h("div", {}, sel, manual ? h("div", { style: "margin-top:8px;display:grid;gap:8px" },
        h("input", { type: "text", value: EVF.title, placeholder: "Chủ đề (bắt buộc)", oninput: set("title") }),
        h("input", { type: "text", value: EVF.question, placeholder: "Câu hỏi người xem (tuỳ chọn)", oninput: set("question") }),
        h("input", { type: "text", value: EVF.angle, placeholder: "Góc nhìn (tuỳ chọn)", oninput: set("angle") }))
        : h("div", { class: "sub", style: "margin-top:4px" }, "Chọn chủ đề ở đây không đánh dấu nó là “đã chọn” trong 💡 Ý tưởng."));
    }
    const eps = (EVALS.eligible || {})[t] || [];
    if (!eps.some((x) => x.dir === EVF.episode && !x.why)) EVF.episode = (eps.find((x) => !x.why) || {}).dir || "";
    return h("div", {},
      h("select", { onchange: set("episode") }, eps.length ? eps.map((x) => h("option", { value: x.dir, disabled: !!x.why, selected: x.dir === EVF.episode },
        x.title + " (" + (ST_VI[x.status] || x.status) + ")" + (x.why ? " — " + x.why : ""))) : h("option", { value: "" }, "Chưa có tập nào")),
      t === "make-video" ? h("label", { class: "chk", style: "margin-top:8px" },
        h("input", { type: "checkbox", checked: EVF.preview, onchange: set("preview") }),
        "Chỉ render bản xem nhanh (khuyên dùng — đủ để so sánh hình, đỡ nhiều giờ render)") : null,
      h("div", { class: "sub", style: "margin-top:4px" }, t === "make-video"
        ? "Hai bài dùng chung kịch bản và giọng đọc đã có, cùng viết lại cảnh từ đầu trong bản sao. Tập thật không bị đụng tới."
        : "Hai bài cùng rà soát các cảnh đã dựng của tập này (chế độ chỉ-xem, không sửa)."));
  };
  // model lấy từ 🤖 AI Models (chỉ model đang bật); giá trị cũ không còn trong danh sách → phải chọn lại
  const mIn = (k, label) => h("label", {}, h("span", {}, label), modelSelect(EVF[k], set(k)));
  const est = h("div", { class: "evest", id: "evEst" }, "Đang ước tính chi phí…");
  $("#evForm").replaceChildren(h("div", { class: "card evform" },
    h("div", { class: "row" }, h("b", {}, "Việc cần đánh giá"), h("div", {},
      h("select", { onchange: set("task", true) }, Object.entries(T).map(([k, v]) => h("option", { value: k, selected: k === t }, v.label + " (/" + k + ")"))),
      h("div", { class: "sub", style: "margin-top:4px" }, T[t].help, " Giám khảo chấm theo: ",
        T[t].criteria.map((c) => c.label + " " + c.weight + "%").join(" · "), "."))),
    h("div", { class: "row" }, h("b", {}, t === "suggest-topics" ? "Hướng gợi ý" : t === "draft-scripts" ? "Chủ đề" : "Tập"), inputRow()),
    h("div", { class: "row" }, h("b", {}, "Model"), h("div", {},
      h("div", { class: "trio" }, mIn("m1", "Model thứ nhất"), mIn("m2", "Model thứ hai"), mIn("judge", "Giám khảo (chấm điểm)")),
      h("div", { id: "evWarn" }))),
    est,
    h("div", { class: "evgo" },
      h("label", { class: "chk" }, h("input", { type: "checkbox", checked: EVF.confirm, onchange: set("confirm") }),
        "Tôi đồng ý chi khoảng số tiền ước tính ở trên"),
      h("button", { class: "btn claude", onclick: startEval }, "🧪 Bắt đầu so sánh"))));
  evalWarn();
  estimateSoon(0);
}
function evalWarn() {
  const box = $("#evWarn");
  if (!box) return;
  const w = [];
  if (EVF.m1 && EVF.m1 === EVF.m2) w.push("Hai model cần so sánh đang trùng nhau.");
  const jf = famOf(EVF.judge), same = [EVF.m1, EVF.m2].filter((m) => m && famOf(m) === jf);
  if (EVF.judge && same.length) w.push("Giám khảo cùng dòng với " + same.join(", ") + " — model chấm có thể thiên vị bài cùng dòng. "
    + "Cả bốn dòng đều là Claude nên không loại hẳn được; chọn dòng khác (vd claude-fable-5-2) nếu muốn giảm thiên vị, và luôn tự xem lại.");
  box.replaceChildren(...w.map((x) => h("p", { class: "evwarn" }, "⚠ " + x)));
}
function estimateSoon(ms = 500) {
  clearTimeout(estTimer);
  estTimer = setTimeout(async () => {
    const box = $("#evEst");
    if (!box) return;
    const q = new URLSearchParams({ task: EVF.task, m1: EVF.m1, m2: EVF.m2, judge: EVF.judge });
    try {
      const r = await api("/api/evals/estimate?" + q);
      box.replaceChildren(h("div", {}, "Ước tính: ", h("b", {}, money(r.total)), " · khoảng ", dur(r.minutes * 60),
        EVF.task === "make-video" ? " (chưa tính thời gian chờ render nếu máy đang bận)" : ""),
        h("div", { class: "sub" }, [...r.sides.map((x) => x.model + ": " + usd(x.usd) + " (" + x.basis + ")"),
          r.judge ? "giám khảo " + r.judge.model + ": 2 lượt × " + usd(r.judge.usd) + " (" + r.judge.basis + ")" : ""].filter(Boolean).join(" · ")));
    } catch (e) { box.textContent = "Chưa ước tính được: " + e.message; }
  }, ms);
}
async function startEval() {
  const t = EVF.task;
  let input;
  if (t === "suggest-topics") input = { hint: EVF.hint };
  else if (t === "draft-scripts") {
    const pick = (EVALS.topics || []).find((x) => x.id === EVF.topic);
    input = { topic: pick || { title: EVF.title, question: EVF.question, angle: EVF.angle } };
  } else input = { episode: EVF.episode, preview: EVF.preview };
  try {
    if (!EVF.m1 || !EVF.m2 || !EVF.judge || ![EVF.m1, EVF.m2, EVF.judge].every((m) => (EVALS.models || []).includes(m)))
      return toast("Chọn đủ hai model và giám khảo trong danh sách (🤖 AI Models)", true);
    const r = await api("/api/evals/new", { task: t, input, model1: EVF.m1.trim(), model2: EVF.m2.trim(), judge: EVF.judge.trim(), confirm: EVF.confirm });
    EVF.confirm = false;
    toast("🧪 Đã tạo lượt so sánh — hai bài sẽ chạy song song (hoặc vào hàng chờ nếu máy bận)");
    openEval(r.id);
  } catch (e) { toast(e.message, true); }
}

function paintEvalList() {
  const list = EVALS.evals;
  $("#evList").replaceChildren(list.length ? h("div", { class: "card tblwrap" }, h("table", { class: "ct" },
    h("tr", {}, ["Lúc", "Việc", "Đầu vào", "Hai model", "Trạng thái", "Giám khảo chọn", "Bạn chọn", "Chi phí"].map((x, i) => h("th", { class: i === 7 ? "n" : "" }, x))),
    list.map((e) => h("tr", { class: "row", onclick: () => openEval(e.id) },
      h("td", { class: "sub", style: "white-space:nowrap" }, when(new Date(e.created * 1000).toISOString())),
      h("td", {}, e.label),
      h("td", {}, e.input),
      h("td", { class: "sub" }, evRevealed(e) ? e.models.A + " vs " + e.models.B : "ẩn tới khi bạn chọn"),
      h("td", {}, h("span", { class: "badge " + (EV_CLS[e.status] || "st-draft") }, EV_ST[e.status] || e.status)),
      h("td", {}, e.verdict ? evWin(e, e.verdict.winner) + (e.verdict.agree === false ? " (không chắc)" : "") : "—"),
      h("td", {}, e.owner && e.owner.winner ? evWin(e, e.owner.winner) : "—"),
      h("td", { class: "n" }, e.cost ? usd(e.cost) : "—")))))
    : h("div", { class: "empty" }, "Chưa có lượt so sánh nào."));
  const board = EVALS.board || [];
  $("#evBoard").replaceChildren(board.length ? h("div", { class: "card tblwrap" }, h("table", { class: "ct" },
    h("tr", {}, ["Việc", "Model", "Số lượt", "Giám khảo: thắng / hoà", "Bạn chọn: thắng", "Điểm TB /100", "Chi phí TB / bài"].map((x, i) => h("th", { class: i >= 2 ? "n" : "" }, x))),
    board.map((r) => h("tr", {},
      h("td", {}, (EVALS.tasks[r.task] || {}).label || r.task), h("td", {}, h("code", {}, r.model)),
      h("td", { class: "n" }, r.n), h("td", { class: "n" }, r.judge_win + " / " + r.judge_tie),
      h("td", { class: "n" }, r.owner_n ? r.owner_win + " / " + r.owner_n : "—"),
      h("td", { class: "n" }, r.score ?? "—"), h("td", { class: "n" }, r.cost ? usd(r.cost) : "—")))))
    : h("div", { class: "empty" }, "Chưa có lượt nào xong."));
}

async function openEval(id) {
  if (VIEW !== "eval" && VIEW !== "evals" && dirty && !confirm("Kịch bản đang sửa chưa lưu. Bỏ thay đổi?")) return;
  VIEW = "eval"; CUR = null; dirty = false; EVAL_ID = id; EVAL = null;
  history.replaceState(null, "", "#eval/" + id);
  renderNav();
  $("#main").replaceChildren(h("div", { class: "sub" }, "Đang tải…"));
  await loadEval();
}
async function loadEval() {
  const id = EVAL_ID;
  try { const e = await api("/api/eval/" + encodeURIComponent(id)); if (EVAL_ID !== id || VIEW !== "eval") return; EVAL = e; }
  catch (e) { toast(e.message, true); return showEvals(); }
  renderEval();
  evalPoll();
  if (!isActiveEv(EVAL)) loadEvals(true);
}
const evFile = (p) => "/api/evalfile/" + EVAL.id + "/" + p.split("/").map(encodeURIComponent).join("/");
async function evAct(what, body = {}, ask) {
  if (ask && !confirm(ask)) return;
  try {
    if (what === "delete") { await api("/api/eval/" + EVAL.id + "/delete", body); toast("Đã xoá lượt so sánh và bản sao"); return showEvals(); }
    EVAL = await api("/api/eval/" + EVAL.id + "/" + what, body);
    renderEval(); evalPoll(); loadEvals(true);
  } catch (e) { toast(e.message, true); }
}

function renderEval() {
  const E = EVAL, active = isActiveEv(E), crit = E.criteria, v = E.verdict;
  const stepIdx = { preparing: 0, running: 1, metrics: 2, judging: 3, done: 4 }[E.status];
  const steps = h("div", { class: "steps" }, ["Chuẩn bị", "Hai bài làm", "Đo tự động", "Chấm 2 lượt", "Bạn chọn"].map((n, i) =>
    h("div", { class: "step" + (stepIdx == null ? "" : i < stepIdx || (i === 4 && E.owner && E.owner.winner) ? " done" : i === stepIdx ? " cur" : "") },
      h("div", { class: "c" }, i < stepIdx ? "✓" : i + 1), n)));
  const slotLine = (slot) => [slot.cost ? "💰 " + usd(slot.cost) : "", slot.seconds ? dur(slot.seconds) : "", slot.turns ? slot.turns + " lượt" : "",
    slot.tokens ? tok(slot.tokens) : ""].filter(Boolean).join(" · ");
  const logBtn = (slot) => slot.job && JOBS.some((j) => j.id === slot.job)
    ? h("button", { class: "btn sm ghost", onclick: () => showLogs().then(() => showJob(slot.job)) }, "Xem nhật ký →") : null;
  const sideCard = (s) => {
    const slot = E.sides[s];
    return h("div", { class: "card evside" },
      h("h3", {}, evName(E, s), h("span", { class: "badge " + (SLOT_CLS[slot.state] || "st-draft") }, SLOT_ST[slot.state] || slot.state)),
      h("div", { class: "meta" }, slotLine(slot) || "chưa có số liệu", " ", logBtn(slot)),
      slot.state === "interrupted" ? h("div", { class: "sub", style: "margin-top:4px" },
        "Phiên bị ngắt (thường do hết hạn mức). Xưởng video tự tiếp tục khi hạn mức reset, hoặc bấm “Tiếp tục phiên” ở 📊 Bảng việc.") : null,
      slot.error && slot.state !== "done" ? h("div", { class: "err" }, slot.error) : null);
  };
  const judgeCards = (E.judging || []).map((p, i) => h("div", { class: "card evside" },
    h("h3", {}, "Lượt chấm " + (i + 1), h("span", { class: "sub" }, "Bài 1 = " + p.order[0] + ", Bài 2 = " + p.order[1]),
      h("span", { class: "badge " + (SLOT_CLS[p.state] || "st-draft") }, SLOT_ST[p.state] || p.state)),
    h("div", { class: "meta" }, slotLine(p) || "", " ", logBtn(p)),
    p.error ? h("div", { class: "err" }, p.error) : null,
    p.raw && p.state === "failed" ? h("details", {}, h("summary", { class: "sub" }, "Câu trả lời của giám khảo"), h("pre", { class: "evpre" }, p.raw)) : null));

  // kết luận của giám khảo
  let verdict = null;
  if (v) {
    const jf = famOf(E.judge), bias = Object.values(E.models).filter((m) => famOf(m) === jf);
    const bar = (s) => h("div", { class: "vsbar" }, h("span", {}, evName(E, s)),
      h("span", { class: "bar-t" }, h("i", { class: s === "B" ? "b" : "", style: `width:${v.overall[s]}%` })), h("b", {}, v.overall[s]));
    const done = (E.judging || []).filter((p) => p.state === "done" && p.result);
    verdict = h("div", { class: "card", style: "margin:12px 0" },
      h("div", { class: "sub" }, "Giám khảo " + E.judge + " chọn"),
      h("div", { class: "evbig" }, evWin(E, v.winner)),
      h("div", { class: "sub" }, v.agree ? "Hai lượt chấm (đảo thứ tự Bài 1/Bài 2) cùng chọn như vậy."
        : v.agree === false ? "Hai lượt chấm chọn khác nhau khi đổi thứ tự (" + v.picks.map((x) => evWin(E, x)).join(" / ") + ") → coi là hoà: giám khảo không chắc."
          : "Chỉ một lượt chấm thành công — kết quả kém chắc chắn hơn."),
      bias.length ? h("p", { class: "evwarn" }, "⚠ Giám khảo cùng dòng với " + (evRevealed(E) ? bias.join(", ") : "một trong hai model")
        + " — có thể thiên vị. Hãy tự xem hai bài bên dưới.") : null,
      h("div", { style: "margin:10px 0" }, bar("A"), bar("B")),
      h("div", { class: "tblwrap" }, h("table", { class: "ct" },
        h("tr", {}, h("th", {}, "Tiêu chí"), h("th", { class: "n" }, "A"), h("th", { class: "n" }, "B")),
        crit.map((c) => h("tr", { title: c.help }, h("td", {}, c.label, h("span", { class: "sub" }, " · " + c.weight + "%")),
          ...["A", "B"].map((s) => { const x = v.scores[s][c.key], o = v.scores[s === "A" ? "B" : "A"][c.key];
            return h("td", { class: "n", style: x > o ? "font-weight:700;color:var(--ok)" : "" }, x ?? "—"); }))))),
      done.map((p, i) => h("details", { style: "margin-top:10px" },
        h("summary", { class: "sub", style: "cursor:pointer" }, "Nhận xét lượt " + (E.judging.indexOf(p) + 1) + " — trong lượt này Bài 1 = " + p.order[0] + ", Bài 2 = " + p.order[1]
          + (p.result.confidence ? " · độ chắc: " + p.result.confidence : "")),
        h("p", {}, p.result.summary),
        h("dl", { style: "display:grid;grid-template-columns:max-content minmax(0,1fr);gap:4px 12px;font-size:13.5px" },
          crit.flatMap((c) => p.result.notes[c.key] ? [h("dt", { class: "sub" }, c.label), h("dd", { style: "margin:0" }, p.result.notes[c.key])] : [])))));
  }

  // chủ kênh chọn
  const own = E.owner || {};
  const note = h("textarea", { placeholder: "Ghi chú (tuỳ chọn): vì sao bạn chọn bài này", style: "min-height:50px" }, own.note || "");
  const vote = !active && (E.sides.A.state === "done" || E.sides.B.state === "done") ? h("div", { class: "card", style: "margin:12px 0" },
    h("b", {}, "Bạn thấy bài nào tốt hơn?"),
    h("div", { class: "sub" }, "Xem hai bài bên dưới rồi chọn. Tên model hiện ra sau khi bạn chọn. Lựa chọn của bạn được tính riêng trong bảng tổng kết."),
    h("div", { class: "vote" }, [["A", "Bài A tốt hơn"], ["tie", "Ngang nhau"], ["B", "Bài B tốt hơn"]].map(([k, lb]) =>
      h("button", { class: "btn" + (own.winner === k ? " on" : ""), onclick: () => evAct("vote", { winner: k, note: note.value }) }, lb)),
      own.winner ? h("button", { class: "btn ghost sm", onclick: () => evAct("vote", { winner: "" }) }, "Bỏ chọn") : null),
    note) : null;

  // số đo
  const M = E.metrics || {};
  const rows = [...(M.table || []).map((r) => [r.label, r.A, r.B]),
    ["Chi phí", E.sides.A.cost ? usd(E.sides.A.cost) : "—", E.sides.B.cost ? usd(E.sides.B.cost) : "—"],
    ["Thời gian chạy", E.sides.A.seconds ? dur(E.sides.A.seconds) : "—", E.sides.B.seconds ? dur(E.sides.B.seconds) : "—"],
    ["Số lượt AI", E.sides.A.turns || "—", E.sides.B.turns || "—"]];
  const metrics = h("div", { class: "card tblwrap", style: "margin:12px 0" }, h("table", { class: "ct" },
    h("tr", {}, h("th", {}, "Số đo tự động" + (M.state === "failed" ? " (đo lỗi: " + (M.error || "") + ")" : "")), h("th", { class: "n" }, evName(E, "A")), h("th", { class: "n" }, evName(E, "B"))),
    rows.map(([l, a, b]) => h("tr", {}, h("td", {}, l), h("td", { class: "n" }, String(a)), h("td", { class: "n" }, String(b))))));

  const reveal = !(E.owner && E.owner.winner) ? h("button", { class: "btn ghost sm", onclick: () => {
    EVAL_REVEAL.has(E.id) ? EVAL_REVEAL.delete(E.id) : EVAL_REVEAL.add(E.id); renderEval(); } }, EVAL_REVEAL.has(E.id) ? "Ẩn tên model" : "Hiện tên model") : null;
  const judgeIn = modelSelect(E.judge);
  judgeIn.style.width = "220px"; judgeIn.title = "Model giám khảo cho lần chấm lại";
  const canRejudge = !active && ["A", "B"].some((s) => E.sides[s].state === "done");
  $("#main").replaceChildren(
    h("div", { class: "crumb" }, h("a", { href: "#evals", onclick: (e) => { e.preventDefault(); showEvals(); } }, "← 🧪 Đánh giá")),
    h("div", { class: "list-h" },
      h("div", {}, h("h1", {}, "🧪 " + E.label + ": " + E.summary.input),
        h("div", { class: "sub" }, h("span", { class: "badge " + (EV_CLS[E.status] || "st-draft") }, EV_STATE_LABEL(E)), " · ",
          when(new Date(E.created * 1000).toISOString()), " · tổng chi phí ", E.summary.cost ? money(E.summary.cost) : "—", " · ", h("code", {}, E.dir)),
        E.error ? h("div", { class: "evwarn" }, "⚠ " + E.error) : null),
      h("div", { style: "display:flex;gap:6px;flex-wrap:wrap;align-items:center" }, reveal,
        active ? h("button", { class: "btn danger", onclick: () => evAct("stop", {}, "Dừng lượt so sánh này? Các phiên AI đang chạy sẽ bị dừng.") }, "■ Dừng") : null,
        canRejudge ? [judgeIn,
          h("button", { class: "btn claude", onclick: () => evAct("rejudge", { judge: judgeIn.value }, "Chấm lại hai bài bằng " + judgeIn.value + "? (2 lượt, tốn thêm chi phí)") }, "↻ Chấm lại")] : null,
        !active ? h("button", { class: "btn ghost danger", onclick: () => evAct("delete", {}, "Xoá lượt so sánh này và toàn bộ bản sao của nó?") }, "Xoá") : null)),
    h("div", { class: "card", style: "margin-top:12px" }, h("div", { class: "sub" }, "Đầu vào chung"), h("div", { class: "notes" }, E.input_text)),
    steps,
    h("div", { class: "evsides" }, sideCard("A"), sideCard("B")),
    E.status === "judging" || (E.judging || []).some((p) => p.state !== "pending") ? h("div", { class: "evsides" }, judgeCards) : null,
    verdict, vote, M.table || E.sides.A.cost ? metrics : null,
    h("div", { class: "sec-h" }, h("h3", {}, "Hai bài cạnh nhau")),
    h("div", { class: "evsides" }, evOutput("A"), evOutput("B")));
}
const EV_STATE_LABEL = (E) => EV_ST[E.status] || E.status;

function evOutput(s) {
  const E = EVAL, files = E.files[s] || [], out = E.outputs[s] || {};
  const kids = [];
  for (const f of files.filter((x) => x.kind === "img")) kids.push(h("div", { style: "margin-bottom:10px" },
    h("div", { class: "sub" }, f.label), h("a", { href: evFile(f.path), target: "_blank" }, h("img", { src: evFile(f.path) + "?v=" + Math.round(f.mtime), loading: "lazy" }))));
  for (const f of files.filter((x) => x.kind === "video")) kids.push(h("div", { style: "margin-bottom:10px" },
    h("div", { class: "sub" }, f.label), h("video", { src: evFile(f.path), controls: true, preload: "metadata" })));
  if (out.topics) kids.push(h("details", { open: true }, h("summary", {}, out.topics.length + " chủ đề"),
    out.topics.map((t) => h("div", { class: "tp" }, h("b", {}, t.title), t.total != null ? h("span", { class: "badge st-draft", style: "margin-left:6px" }, t.total) : null,
      t.similar_to ? h("span", { class: "badge b-warn", style: "margin-left:6px" }, "gần trùng") : null,
      h("div", { class: "sub" }, t.question || ""), t.angle ? h("div", { style: "font-size:13px" }, "Góc nhìn: " + t.angle) : null))));
  if (out.script) {
    const sc = out.script;
    kids.push(h("div", {}, h("b", { style: "font-size:15px" }, sc.title || "(không tiêu đề)"), h("div", { class: "sub" }, sc.description || ""),
      h("details", {}, h("summary", {}, (sc.scenes || []).length + " cảnh · " + (sc.sources || []).length + " nguồn · " + (sc.shorts || []).length + " Short"),
        (sc.scenes || []).map((x) => h("div", { class: "sc" }, h("span", { class: "id" }, x.id), x.chapter ? h("span", { class: "badge st-approved" }, x.chapter) : null,
          x.author_insight ? h("span", { class: "badge st-scheduled", style: "margin-left:4px" }, "★ góc nhìn thực tế") : null,
          h("div", {}, x.narration), x.visual ? h("div", { class: "sub" }, "Hình: " + x.visual) : null)),
        (sc.sources || []).length ? h("div", { class: "sub", style: "margin-top:8px" }, "Nguồn: ", sc.sources.flatMap((x, j) =>
          [j ? " · " : "", h("a", { href: x.url, target: "_blank", rel: "noopener" }, x.title || x.url)])) : null),
      out.notes ? h("details", {}, h("summary", {}, "notes.md"), h("pre", {}, out.notes)) : null));
  }
  for (const f of files.filter((x) => x.kind === "md")) {
    const pre = h("pre", {}, "Đang tải…");
    kids.push(h("details", { ontoggle: async (e) => {
      if (!e.target.open || pre.dataset.ok) return;
      try { const r = await fetch(evFile(f.path)); pre.textContent = await r.text(); pre.dataset.ok = 1; } catch (err) { pre.textContent = "Không tải được"; }
    } }, h("summary", {}, f.label), pre));
  }
  const slot = E.sides[s];
  return h("div", { class: "card evout" }, h("h3", { style: "margin:0 0 10px;font-size:15px" }, evName(E, s)),
    kids.length ? kids : h("div", { class: "empty" }, ["pending", "queued", "running"].includes(slot.state) ? "Đang làm…" : "Bài này chưa có kết quả để xem."));
}
