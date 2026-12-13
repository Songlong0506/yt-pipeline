// Chạy việc, việc nền (nhiều việc song song) và tab 📊 Bảng việc.
// ------------------------------------------------------------------ chạy việc
async function run(action, opts = {}) {
  const episode = ["doctor", "claude_draft", "claude_ideas"].includes(action) ? null : CUR;
  try {
    if (NO_QUEUE.includes(action)) startedJob(await api("/api/run", { action, episode, opts }));
    else {
      const r = await api("/api/queue/run", { action, episode, opts });
      QUEUE = r.queue;
      if (r.job) {
        if (action === "doctor") await showLogs();      // kết quả của lệnh này chính là nhật ký
        startedJob(r.job);
      } else {
        toast("⏳ Đã vào hàng chờ, vị trí " + QUEUE.items.length + "/" + QUEUE.items.length + " — theo dõi ở tab 📊 Bảng việc");
        renderJobBar();
      }
    }
    refreshButtons();
    return true;
  } catch (e) { toast(e.message, true); return false; }
}
function newDialog() {
  modal("Tập mới", [
    h("label", { class: "f" }, h("span", {}, "Tên ngắn (không dấu, vd rag-90s)"), h("input", { type: "text", id: "mSlug" })),
    h("label", { class: "f" }, h("span", {}, "Tiêu đề (tuỳ chọn)"), h("input", { type: "text", id: "mTitle" })),
    h("p", { class: "sub" }, "Tạo khung tập trống để bạn tự viết. Muốn Claude viết giúp thì vào 💡 Ý tưởng chủ đề, chọn một chủ đề.")],
    "Tạo", async () => {
      try { const r = await api("/api/new", { slug: $("#mSlug").value, title: $("#mTitle").value }); await loadEpisodes(); select(r.dir); }
      catch (e) { toast(e.message, true); return false; }
    });
}

// ------------------------------------------------------------------ việc nền (nhiều việc chạy song song)
const isClaude = (a) => (a || "").startsWith("claude_");
const runningJobs = () => JOBS.filter((j) => j.running);
const shownJob = () => JOBS.find((j) => j.id === SHOWN) || null;
const freeClaude = () => PARALLEL - runningJobs().filter((j) => isClaude(j.action)).length;
// khớp conflict() trong studio.py — để làm mờ nút trước khi bấm (máy chủ vẫn kiểm tra lại)
function blocked(action, ep) {
  const run = runningJobs().filter((j) => j.action !== "tiktok_due"), PL = ["claude_draft", "claude_ideas"];
  if (ep && run.some((j) => j.episode === ep)) return "Tập này đang có việc chạy — đợi xong hoặc bấm Dừng";
  if (!isClaude(action)) return run.some((j) => !isClaude(j.action)) ? "Đang có một lệnh (render, giọng, kiểm tra…) chạy — mỗi lúc một lệnh" : "";
  const cl = run.filter((j) => isClaude(j.action)), acts = new Set(cl.filter((j) => (j.channel || "default") === (CHANNEL || "default")).map((j) => j.action));
  if (cl.some((j) => j.action === "claude_ask" && !j.episode)) return "Claude đang làm một yêu cầu chung (không gắn tập) — đợi xong";
  if (action === "claude_ask" && !ep && cl.length) return "Yêu cầu không gắn tập phải chạy một mình — đợi các việc Claude khác xong";
  if (PL.includes(action) && PL.some((a) => acts.has(a))) return "Claude đang chọn/đề xuất chủ đề — đợi xong để không trùng chủ đề";
  if (action === "claude_draft" && acts.has("claude_pick")) return "Claude đang viết nháp chủ đề bạn đã chọn — đợi xong";
  if (action === "claude_pick" && PL.some((a) => acts.has(a))) return "Claude đang tự chọn/đề xuất chủ đề — đợi xong rồi hãy chọn";
  if (cl.length >= PARALLEL) return "Đã chạy đủ " + PARALLEL + " việc Claude song song — đợi một việc xong";
  return "";
}
// nút chạy việc vẫn bấm được khi máy bận: việc vào hàng chờ. Riêng đăng bài thì không (xem NO_QUEUE trong studio.py)
const NO_QUEUE = ["publish", "tiktok_queue"];
const waitMark = (action, ep) => blocked(action, ep) ? "⏳ " : "";
const queueTip = (action, ep, tip) => { const w = blocked(action, ep); return w ? "Đang bận nên sẽ vào hàng chờ: " + w : tip || ""; };
const queuePos = (ep) => (QUEUE.items || []).findIndex((i) => i.episode === ep && i.action === "claude_make") + 1;     // 0 = không ở trong hàng chờ
const isMaking = (ep) => runningJobs().some((j) => j.episode === ep && j.action === "claude_make");
// lý do tập này chưa dựng được ngay ("" = chạy liền)
const makeWait = (ep) => QUEUE.hold_until ? "Claude đang hết hạn mức — hàng chờ chạy lại lúc " + hhmm(QUEUE.hold_until) : blocked("claude_make", ep);

let pollTimer = null;
async function pollJobs() {
  clearTimeout(pollTimer);
  try { await applyJobs(await api("/api/jobs")); } catch (e) { /* máy chủ tạm không trả lời */ }
  pollTimer = setTimeout(pollJobs, runningJobs().length ? 900 : VIEW === "logs" || (QUEUE.items || []).length ? 3000 : 15000);
}
async function applyJobs(d) {
  const before = new Map(JOBS.map((j) => [j.id, j]));
  const waiting = () => JSON.stringify([RESUME, (QUEUE.items || []).map((i) => i.id + (i.error || "")), QUEUE.hold_until]);   // không tính "why": đổi liên tục
  const waitingWas = waiting();
  JOBS = d.jobs; PARALLEL = d.parallel || PARALLEL; RESUME = d.resume || RESUME; QUEUE = d.queue || QUEUE;
  RENDER = d.render || []; TT_WAIT = d.tiktok || [];
  // việc mới mà trang này không bấm (máy chủ tự tiếp tục phiên, hoặc mở trang khi đang chạy) → hiện nhật ký nếu nó thuộc trang đang xem
  const fresh = JOBS.filter((j) => j.running && !before.has(j.id));
  const cur = shownJob(), here = fresh.find(belongsHere);
  if (here && !(cur && cur.running && belongsHere(cur))) showJob(here.id);
  else if (cur) await fetchLog();
  renderJobBar();
  const finished = JOBS.filter((j) => !j.running && before.has(j.id) && before.get(j.id).running);
  finished.forEach(jobDone);
  if (!finished.length && (fresh.length || waitingWas !== waiting())) { renderNav(); refreshButtons(); }
}
// việc vừa bấm chạy: thêm vào danh sách ngay (để còn nhận ra lúc nó xong); hiện nhật ký nếu nó thuộc trang đang xem
function startedJob(j, show = true) {
  JOBS = JOBS.filter((x) => x.id !== j.id).concat([{ ...j, lines: [] }]);
  if (show && belongsHere(j)) showJob(j.id);
  else { renderJobBar(); if (show) toast("▶ " + j.label + " — theo dõi ở tab 📊 Bảng việc"); }
  clearTimeout(pollTimer); pollTimer = setTimeout(pollJobs, 700);
}
function showJob(id) {
  SHOWN = id; SHOWN_N = 0; LOG_GEN++; LOG_NOTE = null; LOG_STUCK = true;
  logBody.replaceChildren();
  openLog(true); renderJobBar(); fetchLog();
}
function clearLog() {
  SHOWN = null; SHOWN_N = 0; LOG_GEN++; LOG_NOTE = null;
  logBody.replaceChildren();
  renderJobBar();
}
// tập của một việc: việc gắn sẵn với tập, hoặc viết nháp đã xong và vừa tạo ra tập mới
const jobEp = (j) => [j.episode, ...(j.created || [])].find((d) => d && EPS.some((e) => e.dir === d)) || null;
// việc này có nên tự hiện nhật ký trên trang đang xem không
const belongsHere = (j) => VIEW === "logs" ? !jobEp(j) : VIEW === "episode" && jobEp(j) === CUR;
function logWanted() {
  const j = shownJob();
  if (VIEW === "logs") return !!j;
  if (VIEW !== "episode") return false;
  return j ? jobEp(j) === CUR : !!(LOG_NOTE && LOG_NOTE.ep === CUR);
}
// sang trang một tập đang có việc chạy → khung nhật ký tự theo việc đó. Trả true nếu đã chuyển (và đã vẽ lại)
function syncLog() {
  if (VIEW !== "episode") return false;
  const j = shownJob();
  if (j && jobEp(j) === CUR) return false;
  const r = runningJobs().find((x) => jobEp(x) === CUR);
  if (!r) return false;
  showJob(r.id);
  return true;
}
const restoreLogScroll = () => { logBody.scrollTop = LOG_STUCK ? logBody.scrollHeight : LOG_TOP; };
function placeLog() {
  const slot = $("#logSlot");
  if (!slot) return;
  if (!logWanted()) { if (slot.firstChild) slot.replaceChildren(); return; }
  if (LOG.parentNode !== slot) { slot.replaceChildren(LOG); restoreLogScroll(); }
}

// ------------------------------------------------------------------ tab Bảng việc
const laneBox = (id, title, note) => h("section", { class: "lane", id },
  h("div", { class: "lane-h" }, h("b", {}, title), h("span", { class: "slots" }), h("span", { class: "sub" }, note)),
  h("div", { class: "lane-b" }));
async function showLogs() {
  if (VIEW !== "logs" && dirty && !confirm("Kịch bản đang sửa chưa lưu. Bỏ thay đổi?")) return;
  VIEW = "logs"; CUR = null; dirty = false;
  history.replaceState(null, "", "#logs");
  renderNav();
  $("#main").replaceChildren(
    h("h1", {}, "📊 Bảng việc"),
    h("div", { class: "sub" }, "Máy đang làm gì, việc nào đang chờ và vì sao. Bấm việc của một tập để sang trang tập đó; việc không gắn tập thì xem nhật ký ngay ở đây."),
    h("div", { class: "board" },
      laneBox("laneAi", "✦ AI", "Chạy song song. Đổi số chỗ ở ⚙ Cài đặt."),
      h("div", { class: "side" },
        laneBox("laneCmd", "⚙ Lệnh máy", "Nối tiếp, mỗi lúc một lệnh: giọng đọc, render, kiểm tra…"),
        laneBox("laneRender", "🎬 Máy render", "Nối tiếp, mỗi lúc một tập, kể cả render do AI tự chạy."),
        laneBox("laneBg", "🎵 Nền", "Đăng TikTok tới giờ, không tranh chỗ với các làn khác."))),
    h("div", { class: "sec-h" }, h("h3", {}, "⏳ Đang chờ")),
    h("div", { id: "queueList" }),
    h("div", { class: "sec-h" }, h("h3", {}, "✓ Xong gần đây")),
    h("div", { id: "doneList" }),
    h("div", { id: "logSlot", class: "tall", style: "margin-top:14px" }));
  $("main").scrollTop = 0;
  renderJobBar();
  const cur = shownJob();
  if (!cur || jobEp(cur)) {
    const r = runningJobs().find((j) => !jobEp(j));
    if (r) showJob(r.id); else if (cur) clearLog();
  }
  pollJobs();
}
async function openJob(id) {
  const j = JOBS.find((x) => x.id === id);
  if (!j) return;
  const ep = jobEp(j);
  if (ep) { await select(ep); if (CUR !== ep) return; }
  showJob(id);
  LOG.scrollIntoView({ block: "nearest" });
}
const jobState = (j) => j.running ? "đang chạy " + fmt(j.elapsed) : j.code === 0 ? "xong" : j.code === 2 ? "có cảnh báo" : "lỗi (mã " + j.code + ")";
const jobCost = (j) => { const c = j.cost; return !c ? "" : c.final ? "💰 " + money(c.cost_usd) : c.total_tokens ? tok(c.total_tokens) : ""; };
// số lần gọi API và phần trăm đọc cache (proxy nội bộ báo về trong lúc chạy)
const jobCalls = (j) => { const c = j.calls; return c && c.n ? c.n + " lần gọi · " + Math.round(c.cache_pct) + "% cache" + (c.errors ? " · " + c.errors + " lỗi" : "") : ""; };
const jobWhen = (j) => [jobState(j), jobCost(j), jobCalls(j)].filter(Boolean).join(" · ");
const epName = (ep) => (EPS.find((e) => e.dir === ep) || {}).title || ep;
// việc này đang ở đâu trên máy render (AI tự gọi render.py nên máy chủ không biết, phải đối chiếu theo tập)
function renderNote(j) {
  const t = j.running && j.episode && RENDER.find((x) => x.episode === j.episode);
  if (!t) return "";
  return t.state === "running" ? "🎬 Đang render · " : "⏳ Chờ lượt render, thứ " + (RENDER.filter((x) => x.state !== "running").indexOf(t) + 1) + " · ";
}
function jobWhere(j) {
  const ep = jobEp(j), e = EPS.find((x) => x.dir === ep);
  if (j.eval) return "🧪 Lượt đánh giá " + j.eval.id + (j.eval.role === "metrics" ? "" : j.eval.role.startsWith("judge") ? " · giám khảo" : " · bài " + j.eval.role);
  return renderNote(j) + (e ? "Tập: " + (e.title || e.dir)     // ghi chú render đứng đầu: dòng dài bị cắt ở cuối
    : j.running && (j.action === "claude_pick" || j.action === "claude_draft") ? "Tập nháp sẽ có khi viết xong" : "Không gắn với tập nào");
}
function paintJobProgress(row, j) {
  if (!j.progress) return;
  row.querySelector(".prog i").style.width = j.progress.pct + "%";
  row.querySelector(".prog b").textContent = Math.floor(j.progress.pct) + "% · " + j.progress.label;
}
function jobRow(j) {
  const ep = jobEp(j);
  const row = h("button", { class: "jobrow" + (!ep && j.id === SHOWN ? " on" : ""), "data-job": j.id, title: j.label, onclick: () => openJob(j.id) },
    jobIcon(j),
    h("span", { class: "who" }, h("b", {}, j.label), h("span", { class: "sub" }, jobWhere(j)),
      j.progress ? h("span", { class: "prog" }, h("span", { class: "bar-t" }, h("i")), h("b")) : null),
    h("span", { class: "when sub" }, jobWhen(j)),
    h("span", { class: "go" }, ep ? "Mở tập →" : "Xem nhật ký ↓"));
  paintJobProgress(row, j);
  return row;
}
// danh sách chỉ dựng lại khi thực sự đổi: thay nút giữa lúc đang bấm thì trình duyệt nuốt mất cú click
function fillJobs(box, list, empty) {
  if (!box) return;
  const sig = JSON.stringify(list.map((j) => [j.id, j.label, j.running, j.code, jobEp(j), j.id === SHOWN, jobWhere(j), !!j.progress]));
  if (box.dataset.sig === sig) {
    list.forEach((j) => {
      const row = box.querySelector('[data-job="' + j.id + '"]');
      row.querySelector(".when").textContent = jobWhen(j);
      paintJobProgress(row, j);
    });
    return;
  }
  box.dataset.sig = sig;
  box.replaceChildren(...(list.length ? list.map(jobRow) : [h("div", { class: "lane-empty" }, empty)]));
}
function setSlots(id, used, total) {
  const box = document.querySelector("#" + id + " .slots"), sig = used + "/" + total;
  if (!box || box.dataset.sig === sig) return;
  box.dataset.sig = sig;
  box.replaceChildren(...Array.from({ length: Math.max(used, total) }, (_, i) => h("i", { class: i < used ? "on" : "" })), h("span", {}, sig));
}
const RENDER_MODE = { full: "bản cuối", preview: "xem nhanh" };
const renderStage = (t) => {
  const n = (x) => x.toLocaleString("vi-VN");
  if (t.stage === "frames" && t.total) return " · khung " + n(t.done) + "/" + n(t.total);
  if (t.stage === "finish") return " · ghép hình + tiếng " + Math.min(t.done + 1, t.total) + "/" + t.total;
  return "";
};
// vẽ phần đổi theo thời gian của một dòng đang render. Vạch chỉ tiến, không lùi khi ước tính bị đẩy lùi
function paintRender(row, t) {
  const now = Date.now() / 1000, spent = now - t.started_at, bar = row.querySelector(".bar-t i");
  row.querySelector(".when").textContent = fmt(spent);
  row.querySelector(".who .sub").textContent = "Đang render " + (RENDER_MODE[t.mode] || t.mode) + renderStage(t);
  if (t.eta_at == null) { row.querySelector(".prog b").textContent = "đang ước tính…"; return; }
  const left = Math.max(0, t.eta_at - now), pct = Math.max(+bar.dataset.pct || 0, Math.min(99, spent / (spent + left) * 100));
  bar.dataset.pct = pct;
  bar.style.width = pct + "%";
  row.querySelector(".prog b").textContent = Math.floor(pct) + "% · " + (left ? "còn ~" + fmt(Math.ceil(left / 10) * 10) : "sắp xong");
}
function renderMachine() {
  const box = document.querySelector("#laneRender .lane-b");
  if (!box) return;
  const on = RENDER.filter((t) => t.state === "running");
  setSlots("laneRender", on.length, 1);
  const sig = JSON.stringify(RENDER.map((t) => [t.episode, t.state, t.mode, t.started_at]));
  if (box.dataset.sig !== sig) {
    box.dataset.sig = sig;
    box.replaceChildren(...(RENDER.length ? RENDER.map((t, i) => {
      const busy = t.state === "running";
      return h("div", { class: "jobrow static", "data-ep": t.episode },
        busy ? h("span", { class: "spin" }) : h("span", { class: "ic" }, String(i - on.length + 1)),
        h("span", { class: "who" }, h("b", {}, epName(t.episode)), h("span", { class: "sub" }, "Chờ tới lượt · " + (RENDER_MODE[t.mode] || t.mode)),
          busy ? h("span", { class: "prog" }, h("span", { class: "bar-t" }, h("i")), h("b")) : null),
        h("span", { class: "when sub" }));
    }) : [h("div", { class: "lane-empty" }, "Máy render đang rảnh.")]));
  }
  on.forEach((t) => paintRender(box.querySelector('[data-ep="' + t.episode + '"]'), t));
}
function queueRow(it, i) {
  const where = it.episode ? "Tập: " + epName(it.episode) : "Không gắn với tập nào";
  return h("div", { class: "jobrow static" }, h("span", { class: "ic" }, String(i + 1)),
    h("span", { class: "who" }, h("b", {}, it.label), h("span", { class: "sub" }, (it.error ? "Lỗi: " + it.error : it.why || "Xếp hàng lúc " + hhmm(it.queued_at)) + " · " + where)),
    h("span", { class: "badge " + (isClaude(it.action) ? "st-scheduled" : "st-draft") }, isClaude(it.action) ? "AI" : "Lệnh máy"),
    h("button", { class: "btn ghost sm", onclick: () => unqueue(it.id) }, "Bỏ khỏi hàng chờ"));
}
function resumeRow([, e]) {
  const auto = e.resume_at && RESUME.auto;
  return h("div", { class: "jobrow static" }, h("span", { class: "ic" }, "↻"),
    h("span", { class: "who" }, h("b", {}, e.label), h("span", { class: "sub" }, auto ? "Tự tiếp tục lúc " + hhmm(e.resume_at) : "Cần bạn bấm Tiếp tục phiên · " + e.error)),
    h("button", { class: "btn ghost sm", onclick: () => e.episode ? select(e.episode) : showIdeas() }, "Mở →"));
}
function tiktokRow(t) {
  const at = t.at ? new Date(t.at * 1000).toLocaleString("vi-VN", { dateStyle: "short", timeStyle: "short" }) : "";
  return h("div", { class: "jobrow static" }, h("span", { class: "ic" }, "🎵"),
    h("span", { class: "who" }, h("b", {}, "Short " + t.short + " · " + epName(t.episode)), h("span", { class: "sub" }, (TT_STATE[t.state] || t.state) + (at ? " · " + at : ""))),
    h("button", { class: "btn ghost sm", onclick: () => select(t.episode) }, "Mở →"));
}
function renderQueueList() {
  const box = $("#queueList");
  if (!box) return;
  const items = QUEUE.items || [], res = Object.entries(RESUME.entries || {});
  const sig = JSON.stringify([QUEUE, res, RESUME.auto, TT_WAIT, EPS.length]);
  if (box.dataset.sig === sig) return;      // như danh sách việc: không thay nút giữa lúc đang bấm
  box.dataset.sig = sig;
  const group = (title, rows) => rows.length ? h("div", { class: "wait-group" }, h("h3", {}, title), ...rows) : null;
  const groups = [
    group("Hàng chờ chạy (" + items.length + ")" + (QUEUE.hold_until ? " · AI hết hạn mức, chạy lại lúc " + hhmm(QUEUE.hold_until) : ""), items.map(queueRow)),
    group("Phiên bị ngắt (" + res.length + ")", res.map(resumeRow)),
    group("TikTok chờ đăng (" + TT_WAIT.length + ")", TT_WAIT.map(tiktokRow))].filter(Boolean);
  box.replaceChildren(...(groups.length ? groups : [h("div", { class: "lane-empty" }, "Không có việc nào đang chờ.")]));
}
function renderLogList() {
  const q = (s) => document.querySelector(s), run = runningJobs();
  if (!q("#laneAi")) return;
  const ai = run.filter((j) => isClaude(j.action)), bg = run.filter((j) => j.action === "tiktok_due"), cmd = run.filter((j) => !isClaude(j.action) && j.action !== "tiktok_due");
  setSlots("laneAi", ai.length, PARALLEL);
  setSlots("laneCmd", cmd.length, 1);
  fillJobs(q("#laneAi .lane-b"), ai, "Chưa có việc AI nào đang chạy.");
  fillJobs(q("#laneCmd .lane-b"), cmd, "Không có lệnh nào đang chạy.");
  fillJobs(q("#laneBg .lane-b"), bg, "");
  q("#laneBg").style.display = bg.length ? "" : "none";
  renderMachine();
  renderQueueList();
  fillJobs(q("#doneList"), JOBS.filter((j) => !j.running).reverse(), "Chưa có việc nào xong trong lần mở này.");
}

async function fetchLog() {
  const id = SHOWN, n0 = SHOWN_N, gen = LOG_GEN;
  if (id == null) return;
  try {
    const j = await api("/api/job/" + id + "?since=" + n0);
    if (gen !== LOG_GEN || SHOWN_N !== n0) return;     // đã chuyển sang việc khác, hoặc lần hỏi khác đã ghi phần này
    appendLog(j.lines); SHOWN_N = j.n;
  } catch (e) { /* thử lại ở lần hỏi sau */ }
}
function jobDone(j) {
  if (j.eval) { if (VIEW === "eval" && EVAL_ID === j.eval.id) loadEval(); else loadEvals(true); }
  refreshButtons();
  const msg = j.code === 0 ? "✓ Xong: " + j.label : j.code === 2 ? "⚠ " + j.label + ": có cảnh báo — xem nhật ký" : "✗ " + j.label + " lỗi (mã " + j.code + ") — xem nhật ký";
  toast(msg, j.code !== 0 && j.code !== 2);
  loadCosts();
  if (VIEW === "runs") loadRuns();
  if (j.action === "claude_ideas") { loadEpisodes().then(() => VIEW === "ideas" && IDEAS && renderIdeas()); loadIdeas(); if ((j.code === 0 || j.code === 2) && VIEW !== "logs") showIdeas(); return; }
  if (j.action === "claude_pick" || j.action === "claude_draft") {
    loadIdeas();
    return loadEpisodes().then(() => {
      renderJobBar();     // tập mới đã có trong danh sách → dòng của việc này giờ mở được trang tập
      // chỉ tự mở tập mới khi bạn không đang xem/sửa tập khác và không còn chủ đề nào đang viết (khỏi giật màn hình)
      const fresh = (j.created || []).find((d) => EPS.some((e) => e.dir === d));
      if (fresh && !dirty && VIEW !== "logs" && (VIEW === "ideas" || !CUR) && !runningJobs().some((x) => x.action === "claude_pick")) select(fresh);
    });
  }
  loadEpisodes().then(renderJobBar);
  if (CUR && (!j.episode || j.episode === CUR)) {
    if (dirty) toast("Lưu ý: việc vừa chạy có thể đã sửa script.json. Lưu hoặc Hoàn tác để tải bản mới.", true);
    loadDetail(true);
  }
}
function appendLog(lines) {
  const pre = logBody;
  const atBottom = pre.clientHeight ? pre.scrollHeight - pre.scrollTop - pre.clientHeight < 40 : LOG_STUCK;   // khung chưa gắn vào trang thì không đo được
  for (const l of lines) {
    const cls = /^\s*✓/.test(l) ? "l-ok" : /^\s*⚠/.test(l) ? "l-warn" : /^\s*✗|Traceback|Error/.test(l) ? "l-bad"
      : l.startsWith("💬") ? "l-say" : l.startsWith("🔧") ? "l-tool" : l.startsWith("$ ") ? "l-cmd" : "";
    pre.append(h("span", { class: cls }, l + "\n"));
  }
  if (atBottom) pre.scrollTop = pre.scrollHeight;
}
const jobIcon = (j) => j.running ? h("span", { class: "spin" }) : h("span", { class: "ic" }, j.code === 0 ? "✓" : j.code === 2 ? "⚠" : "✗");
function renderJobBar() {
  if (syncLog()) return;
  const n = runningJobs().length, m = (QUEUE.items || []).length, nb = $("#logsN");
  if (nb.dataset.n !== n + "|" + m) {       // chỉ vẽ lại khi số đổi, kẻo vòng quay giật mỗi lần hỏi máy chủ
    nb.dataset.n = n + "|" + m;
    nb.replaceChildren(n || m ? h("span", { class: "badge st-scheduled", title: n + " việc đang chạy, " + m + " việc đang chờ" },
      n ? h("span", { class: "spin" }) : null, n ? n : "", m ? " ⏳" + m : "") : "");
  }
  const job = shownJob(), cost = job ? jobCost(job) : "";
  L("#logTitle").textContent = job ? job.label : LOG_NOTE ? LOG_NOTE.label : "";
  L("#logState").textContent = job ? " · " + jobState(job) : "";
  L("#stopBtn").style.display = job && job.running ? "" : "none";
  L("#logCost").textContent = [cost, job ? jobCalls(job) : ""].filter(Boolean).map((x) => " · " + x).join("");
  L("#callsBtn").style.display = job && job.run ? "" : "none";
  L("#resumeBtn").style.display = job && !job.running && job.code !== 0 && (RESUME.entries || {})[job.resume_key] ? "" : "none";
  placeLog();
  renderLogList();
}
function refreshButtons() { if (VIEW === "list") renderList(); else if (VIEW === "ideas") { if (IDEAS) renderIdeas(); } else if (VIEW === "costs") { if (COSTS) renderCosts(); } else if (VIEW === "calendar") { if (CAL) renderCalendar(); } else if (D && CUR) renderMain(); }
async function stopJob() {
  const job = shownJob();
  if (!job || !confirm("Dừng việc “" + job.label + "”?")) return;
  try { await api("/api/job/" + job.id + "/stop", {}); } catch (e) { toast(e.message, true); }
}
function toggleLog() { openLog(!logOpen); }
function openLog(on) { logOpen = on; LOG.classList.toggle("closed", !on); L("#logIcon").textContent = on ? "▾" : "▸"; if (on) restoreLogScroll(); }
