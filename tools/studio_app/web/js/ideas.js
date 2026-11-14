// 💡 Ý tưởng chủ đề.
// ------------------------------------------------------------------ ý tưởng chủ đề
async function showIdeas() {
  if (VIEW !== "ideas" && dirty && !confirm("Kịch bản đang sửa chưa lưu. Bỏ thay đổi?")) return;
  VIEW = "ideas"; CUR = null; dirty = false;
  history.replaceState(null, "", "#ideas");
  renderNav();
  await loadIdeas();
}
async function loadIdeas() {
  try { IDEAS = await api("/api/ideas"); } catch (e) { return toast(e.message, true); }
  const n = (IDEAS.suggestions.topics || []).filter((t) => t.state === "new").length;
  $("#ideasN").replaceChildren(n ? h("span", { class: "badge st-scheduled" }, n + " mới") : "");
  if (VIEW === "ideas") renderIdeas();
}
const scoreColor = (v) => v >= 75 ? "var(--ok)" : v >= 60 ? "var(--acc2)" : v >= 45 ? "var(--warn)" : "var(--bad)";
const KIND_VI = { episode: "đã có tập", chosen: "đã chọn", dismissed: "đã bỏ qua", backlog_done: "đã làm (backlog)", suggestion: "đề xuất khác" };
const when = (iso) => iso ? new Date(iso).toLocaleString("vi-VN", { dateStyle: "short", timeStyle: "short" }) : "";

function renderIdeas() {
  const whyIdeas = blocked("claude_ideas", null), whyPick = blocked("claude_pick", null);
  const sug = IDEAS.suggestions || {}, topics = sug.topics || [], crit = IDEAS.criteria, hist = IDEAS.history;
  for (const id of [...PICKED]) if (!topics.some((t) => t.id === id && (t.state || "new") === "new")) PICKED.delete(id);
  const hint = h("input", { type: "text", id: "ideaHint", placeholder: "Hướng ưu tiên (tuỳ chọn), vd: AI agent, công cụ cho lập trình viên…" });
  const gen = h("div", { class: "card gen" },
    h("div", { class: "txt" }, h("b", {}, topics.length ? "Đề xuất lại 10 chủ đề mới" : "Đề xuất 10 chủ đề"),
      h("div", { class: "sub" }, "Claude đo nhu cầu (gợi ý tìm kiếm, lượt xem video YouTube, số liệu và bình luận của kênh nếu đã kết nối), tìm thêm trên web rồi chấm điểm, mất khoảng 5–10 phút. ",
        "Sẽ không đề xuất lại ", h("b", {}, IDEAS.used), " chủ đề đã làm, đã chọn hoặc đã bỏ qua.",
        avgCost("ideas") ? " Mỗi lần trung bình tốn " + money(avgCost("ideas")) + "." : "")),
    hint,
    h("button", { class: "btn claude", title: whyIdeas ? "Đang bận nên sẽ vào hàng chờ: " + whyIdeas : "", onclick: () => run("claude_ideas", { hint: hint.value }) }, (whyIdeas ? "⏳ " : "") + "✦ Đề xuất 10 chủ đề"));

  // tiêu chí có "only" chỉ áp dụng cho một nhóm: chủ đề thời sự chấm Thời sự, chủ đề nền chấm Sống lâu
  const weights = Object.values(crit).filter((c) => !c.only).map((c) => c.label + " " + c.weight + "%").join(" · ")
    + " · " + Object.values(crit).filter((c) => c.only).map((c) => c.label).join(" hoặc ") + " "
    + (Object.values(crit).find((c) => c.only) || {}).weight + "% (tuỳ nhóm)";
  const SIGNAL_VI = { youtube: "YouTube", autocomplete: "Gợi ý tìm kiếm", hn: "Hacker News", comments: "Bình luận kênh", analytics: "Số liệu kênh", web: "Web" };
  const card = (t, i) => {
    const kind = t.kind === "hot" ? "hot" : "evergreen", ev = t.evidence || [];
    const bars = h("div", { class: "bars" }, Object.entries(crit).filter(([, c]) => !c.only || c.only === kind).map(([k, c]) => {
      const v = (t.scores || {})[k] ?? 0;
      return h("div", { title: c.help + " (trọng số " + c.weight + "%)" },
        h("div", { class: "bar-l" }, h("span", {}, c.label), h("b", {}, v)),
        h("div", { class: "bar-t" }, h("i", { style: `width:${v * 10}%` })));
    }));
    const row = (k, v) => v ? [h("dt", {}, k), h("dd", {}, v)] : [];
    const acts = [
      h("label", { class: "chk", title: "Tick nhiều chủ đề rồi bấm “Viết nháp song song” ở đầu danh sách" },
        h("input", { type: "checkbox", checked: PICKED.has(t.id), onchange: (e) => { e.target.checked ? PICKED.add(t.id) : PICKED.delete(t.id); renderIdeas(); } }),
        "Chọn nhiều"),
      h("button", { class: "btn claude", title: whyPick ? "Đang bận nên sẽ vào hàng chờ: " + whyPick : "", onclick: () => pickTopics([t]) }, (whyPick ? "⏳ " : "") + "✦ Chọn chủ đề này — viết nháp"),
      h("button", { class: "btn ghost sm", onclick: () => dismissTopic(t) }, "Bỏ qua, đừng đề xuất lại")];
    return h("div", { class: "card topic" + (PICKED.has(t.id) ? " picked" : "") },
      h("div", {}, h("div", { class: "ring", style: `--v:${t.total};--c:${scoreColor(t.total)}`, title: "Điểm tổng /100" }, h("b", {}, t.total)),
        h("div", { class: "rank" }, "#" + (i + 1))),
      h("div", {},
        h("h3", {}, t.title),
        h("div", { class: "q" }, "❓ ", t.question),
        h("div", { class: "chips" },
          kind === "hot" ? h("span", { class: "badge b-warn", title: "Đang nóng — nên làm sớm, lượt xem giảm nhanh khi hết thời sự" }, "🔥 Thời sự")
            : h("span", { class: "badge st-draft", title: "Kiến thức nền — vẫn có người tìm sau 1–2 năm" }, "Kiến thức nền"),
          ev.length ? null : h("span", { class: "badge st-draft", title: "Điểm Nhu cầu của chủ đề này là ước lượng, không kèm số đo" }, "Chưa có số đo"),
          t.difficulty ? h("span", { class: "badge st-draft" }, "Nghiên cứu: " + t.difficulty) : null,
          t.from_backlog ? h("span", { class: "badge st-scheduled" }, "Từ backlog") : null,
          t.similar_to ? h("span", { class: "badge b-warn", title: "Kiểm tra tự động theo từ khoá — có thể chỉ trùng chữ" },
            "⚠ Gần giống: " + t.similar_to.title + " (" + (KIND_VI[t.similar_to.kind] || t.similar_to.kind) + ")") : null),
        bars,
        h("dl", {}, row("Vì sao bây giờ", t.why_now), row("Góc nhìn", t.angle), row("Hình ảnh", t.visual),
          row("Kinh nghiệm", t.insight_hint), row("Căn cứ điểm", t.score_why),
          ev.length ? [h("dt", {}, "Số đo được"), h("dd", {}, ev.map((e) => h("div", {},
            e.signal ? h("b", {}, (SIGNAL_VI[e.signal] || e.signal) + ": ") : null, e.text,
            /^https?:\/\//.test(e.url || "") ? [" ", h("a", { href: e.url, target: "_blank", rel: "noopener" }, "↗")] : null)))] : []),
        (t.sources || []).length ? h("div", { class: "srcs" }, "Nguồn: ", (t.sources || []).flatMap((s, j) =>
          [j ? " · " : "", h("a", { href: s.url, target: "_blank", rel: "noopener" }, s.title || s.url)])) : null,
        h("div", { class: "acts", style: "margin-top:10px" }, acts)));
  };

  // chủ đề đã chọn/bỏ qua chỉ hiện ở mục lịch sử bên dưới; giữ số hạng gốc để biết nó từng đứng thứ mấy
  const open = topics.map((t, i) => ({ t, i })).filter(({ t }) => (t.state || "new") === "new");
  const done = topics.length - open.length;

  const histList = (list, kind) => list.length ? h("div", { class: "card hist" }, [...list].reverse().map((t) =>
    h("div", {}, h("span", { class: "t" }, t.title), h("span", { class: "sub" }, when(t.at)),
      h("button", { class: "btn ghost sm", title: "Gỡ khỏi lịch sử để chủ đề này có thể được đề xuất lại",
        onclick: () => restoreTopic(kind, t) }, "Khôi phục"))))
    : h("div", { class: "empty" }, "Chưa có.");

  $("#main").replaceChildren(
    h("h1", {}, "💡 Ý tưởng chủ đề"),
    h("div", { class: "sub" }, sug.generated ? "Đề xuất lúc " + when(sug.generated) + (sug.note ? " · " + sug.note : "") : "Chưa có đề xuất nào."),
    ...resumeCards(null),
    h("div", { style: "margin:16px 0" }, gen),
    ...(topics.length ? [h("div", { class: "sec-h" }, h("h3", {}, "Xếp hạng (", open.length, " chưa chọn)"),
      h("span", { class: "sub" }, "Điểm /100 = " + weights)), pickBar(topics, whyPick),
      ...open.map(({ t, i }) => card(t, i)),
      open.length ? null : h("div", { class: "empty" }, "Đã xử lý hết " + topics.length + " chủ đề — bấm “✦ Đề xuất lại” để có danh sách mới."),
      done ? h("div", { class: "sub", style: "margin-top:6px" }, done + " chủ đề đã chọn hoặc bỏ qua được chuyển xuống mục bên dưới.") : null].filter(Boolean)
      : [h("div", { class: "empty" }, "Bấm “✦ Đề xuất 10 chủ đề” để bắt đầu.")]),
    h("div", { class: "sec-h" }, h("h3", {}, "Đã chọn (", hist.chosen.length, ")"), h("span", { class: "sub" }, "Không đề xuất lại. Viết nháp lỗi thì bấm Khôi phục.")),
    histList(hist.chosen, "chosen"),
    h("div", { class: "sec-h" }, h("h3", {}, "Đã bỏ qua (", hist.dismissed.length, ")")),
    histList(hist.dismissed, "dismissed"));
}
// thanh "viết nháp song song" khi đã tick vài chủ đề
function pickBar(topics, whyPick) {
  const sel = topics.filter((t) => PICKED.has(t.id));
  if (!sel.length) return null;
  const free = Math.max(0, freeClaude()), extra = sel.length - free;
  const why = whyPick ? "Đang bận nên sẽ vào hàng chờ: " + whyPick : extra > 0 ? free + " chủ đề chạy ngay, " + extra + " chủ đề vào hàng chờ." : "";
  return h("div", { class: "card pickbar" },
    h("div", { class: "txt" }, h("b", {}, "Đã chọn " + sel.length + " chủ đề"),
      h("div", { class: "sub" }, "Mỗi chủ đề một phiên Claude, chạy cùng lúc (tối đa " + PARALLEL + ", đổi ở ⚙ Cài đặt).",
        why ? h("span", { style: "color:var(--warn)" }, " " + why) : "")),
    h("button", { class: "btn claude", title: why, onclick: () => pickTopics(sel) }, "✦ Viết nháp " + sel.length + " chủ đề song song"),
    h("button", { class: "btn ghost sm", onclick: () => { PICKED.clear(); renderIdeas(); } }, "Bỏ chọn"));
}
async function pickTopics(list) {
  const avg = avgCost("script"), many = list.length > 1;
  if (!confirm((many ? "Viết nháp song song " + list.length + " chủ đề?\n\n" + list.map((t) => "• " + t.title).join("\n")
      : "Chọn chủ đề này?\n\n“" + list[0].title + "”")
    + "\n\nClaude sẽ nghiên cứu nguồn và viết nháp kịch bản (status = Nháp), mất khoảng 10–20 phút"
    + (many ? " — các chủ đề chạy cùng lúc, mỗi chủ đề tốn hạn mức riêng" : "") + ". Chủ đề sẽ không được đề xuất lại."
    + (avg ? "\n\nLần viết nháp trước trung bình tốn " + money(avg) + (many ? " mỗi chủ đề" : "") + "." : ""))) return;
  try {
    const r = await api("/api/ideas/pick", { ids: list.map((t) => t.id) });
    r.jobs.forEach((j) => startedJob(j, false));
    r.errors.forEach((m) => toast("✗ " + m, true));
    list.forEach((t) => PICKED.delete(t.id));
    QUEUE = r.queue || QUEUE;
    if (r.queued) toast(r.jobs.length + " chủ đề bắt đầu viết, " + r.queued + " chủ đề vào hàng chờ — theo dõi ở tab 📊 Bảng việc");
    else if (r.jobs.length) toast("Đang viết nháp — theo dõi ở tab 📊 Bảng việc, tập nháp sẽ hiện trong 🎬 Các tập");
    await loadIdeas();
  } catch (e) { toast(e.message, true); }
}
async function dismissTopic(t) {
  try { await api("/api/ideas/dismiss", { id: t.id }); toast("Đã bỏ qua — sẽ không đề xuất lại"); await loadIdeas(); }
  catch (e) { toast(e.message, true); }
}
async function restoreTopic(kind, t) {
  if (!confirm("Gỡ “" + t.title + "” khỏi lịch sử? Chủ đề này có thể được đề xuất lại.")) return;
  try { await api("/api/ideas/restore", { kind, at: t.at, title: t.title }); await loadIdeas(); }
  catch (e) { toast(e.message, true); }
}
