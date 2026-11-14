// ⚙ Cài đặt.
// ------------------------------------------------------------------ ⚙ cài đặt (ghi vào channel.yaml)
async function settingsDialog() {
  let st;
  try { st = await api("/api/settings"); } catch (e) { return toast(e.message, true); }
  const max = st.parallel_max || 10;
  const val = h("b", { style: "min-width:2ch;text-align:right;font-size:16px" }, String(st.claude_parallel));
  const hint = h("p", { class: "sub", style: "margin:4px 0 0" });
  const showHint = (n) => {
    val.textContent = n;
    hint.textContent = n >= 6 ? "⚠ " + n + " phiên cùng lúc tốn hạn mức nhanh gấp ~" + n + " lần và máy sẽ nặng (mỗi phiên còn chạy snap.py/Chrome)."
      : n === 1 ? "Mỗi lúc chỉ một việc Claude." : "Mỗi phiên tốn hạn mức riêng — " + n + " phiên ≈ nhanh hết hạn mức gấp " + n + " lần.";
    hint.style.color = n >= 6 ? "var(--warn)" : "";
  };
  const slider = h("input", { type: "range", id: "setPar", min: 1, max, step: 1, value: st.claude_parallel, style: "flex:1",
    oninput: (e) => showHint(+e.target.value) });
  const rate = h("input", { type: "number", id: "setRate", min: 0, step: 100, value: st.usd_to_vnd });
  // model cho từng việc AI (chỉ khi AI = Claude Code). Rà soát là subagent trong Dựng video → chỉ chọn được dòng model
  const mIn = {};
  const mRows = Object.entries(st.model_tasks).flatMap(([k, label]) => {
    mIn[k] = k === "review-video"
      ? h("select", {}, h("option", { value: "" }, "mặc định của Claude Code"),
        st.review_aliases.map((a) => h("option", { value: a, selected: st.models[k] === a }, a)))
      : h("input", { type: "text", list: "setModelList", value: st.models[k] || "", placeholder: "mặc định của Claude Code" });
    return [h("span", {}, label), mIn[k]];
  });
  const budget = h("input", { type: "number", id: "setBudget", min: 0, step: 1, value: st.budget_month_usd });
  showHint(st.claude_parallel);

  // AI chạy các việc (Claude Code / Cursor)
  const ai = st.ai, aiHas = ai.has || {};
  const aiSel = h("select", { id: "setAi" }, Object.keys(AI_LABEL).map((v) =>
    h("option", { value: v, selected: ai.engine === v }, AI_LABEL[v] + (aiHas[v] === false ? " (chưa cài)" : ""))));
  const curModel = h("input", { type: "text", list: "cursorModels", value: ai.cursor_model || "", placeholder: "trống = mặc định của Cursor — nên chọn một model Claude" });
  const curRow = h("label", { class: "f" }, h("span", {}, "Model của Cursor"), curModel,
    h("p", { class: "sub", style: "margin:4px 0 0" }, "Cursor không báo chi phí cho Xưởng video. Phiên dở dang vẫn tiếp tục bằng đúng AI đã chạy nó."));
  const syncAi = () => {
    const c = aiSel.value === "cursor";
    curRow.style.display = c ? "" : "none";
    mNote.style.display = c ? "" : "none";
    if (c && aiHas.cursor && !MODELS_LOADED) { MODELS_LOADED = true; loadModels(); }
  };
  aiSel.onchange = () => syncAi();

  // giọng đọc: chọn một hồ sơ giọng (channel.yaml → voice.profiles), nghe thử trước khi lưu
  const V = st.voice;
  const vSel = h("select", { id: "setVoice" }, V.profiles.map((p) => h("option", { value: p.name, selected: p.name === V.current },
    p.label + (p.engine_label !== p.label ? " — " + p.engine_label : "") + (p.problem ? "  ⚠ chưa dùng được" : ""))));
  const vNote = h("p", { class: "sub", style: "margin:4px 0 0" });
  const player = h("audio", { controls: true, preload: "none", style: "width:100%;height:34px;margin-top:6px" });
  const tryBtn = h("button", { class: "btn", type: "button" }, "▶ Nghe thử");
  const prof = () => V.profiles.find((p) => p.name === vSel.value);
  let trying = false;
  const syncVoice = () => {
    const p = prof(), mute = p.engine === "estimate" || p.engine === "recorded";
    vNote.textContent = p.problem ? "⚠ " + p.problem + " — sửa trong channel.yaml → voice.profiles." + p.name
      : p.engine === "estimate" ? "⚠ Không có tiếng — chỉ để xem trước hình ảnh."
      : p.engine === "recorded" ? "Bạn tự thu từng cảnh vào thư mục voice/ của tập (nút Kịch bản thu âm)."
      : (p.name === V.current ? "Đang dùng. " : "Bấm Lưu để chuyển sang giọng này. ")
        + (p.sample ? "" : "Chưa có bản nghe thử — bấm ▶ Nghe thử" + (p.engine === "vieneu" ? " (lần đầu nạp model mất khoảng một phút)." : "."));
    vNote.style.color = p.problem || p.engine === "estimate" ? "var(--warn)" : "";
    tryBtn.disabled = trying || !!p.problem || mute;
    player.style.display = p.sample ? "" : "none";
    if (p.sample) { if (player.getAttribute("src") !== p.sample) player.src = p.sample; }
    else player.removeAttribute("src");
  };
  vSel.onchange = () => { player.pause(); syncVoice(); };
  tryBtn.onclick = async () => {
    const p = prof();
    trying = true; tryBtn.textContent = "⏳ Đang đọc thử…"; syncVoice();
    try {
      const r = await api("/api/queue/run", { action: "voice_sample", episode: null, opts: { voice: p.name } });
      QUEUE = r.queue;
      if (!r.job) { renderJobBar(); return toast("⏳ Máy đang bận — việc nghe thử đã vào hàng chờ (📊 Bảng việc). Mở lại Cài đặt sau để nghe."); }
      startedJob(r.job, false);
      let j;
      do { await new Promise((res) => setTimeout(res, 1000)); j = await api("/api/job/" + r.job.id + "?since=999999"); } while (j.running);
      if (j.code !== 0) return toast("✗ Nghe thử giọng " + p.label + " lỗi — xem nhật ký ở 📊 Bảng việc", true);
      V.profiles = (await api("/api/settings")).voice.profiles;
      if (vSel.value === p.name) { syncVoice(); player.play().catch(() => {}); }
    } catch (e) { toast(e.message, true); }
    finally { trying = false; tryBtn.textContent = "▶ Nghe thử"; syncVoice(); }
  };

  // style làm video: tập được duyệt sau khi đổi sẽ dựng bằng style mới (tập đã duyệt giữ style cũ)
  const S0 = st.style;
  const sSel = h("select", { id: "setStyle" }, S0.styles.map((x) => h("option", { value: x.name, selected: x.name === S0.current, disabled: !!x.problem },
    x.label + (x.problem ? "  ⚠ chưa dùng được" : ""))));
  const sNote = h("p", { class: "sub", style: "margin:4px 0 0" });
  const syncStyle = () => {
    const x = S0.styles.find((y) => y.name === sSel.value) || {};
    sNote.textContent = (x.problem ? "⚠ " + x.problem + ". " : "") + (x.description || "") + " (styles/" + (x.name || "?") + " · giao diện " + (x.theme || "?") + ")";
    sNote.style.color = x.problem ? "var(--warn)" : "";
  };
  sSel.onchange = syncStyle;
  syncStyle();

  const mNote = h("p", { class: "sub", style: "margin:0 0 6px;color:var(--warn)" },
    "⚠ Đang chọn AI = Cursor: các model dưới đây chỉ dùng khi chuyển lại Claude Code (Cursor dùng ô Model của Cursor ở trên).");
  syncAi(); syncVoice();
  modal("⚙ Cài đặt", [
    h("label", { class: "f" }, h("span", {}, "AI chạy các việc (viết nháp, đề xuất chủ đề, dựng video, gửi yêu cầu)"), aiSel),
    curRow,
    h("label", { class: "f" }, h("span", {}, "Giọng đọc" + (st.channels.length > 1 ? " — kênh " + st.channel.name : "")), h("div", { class: "vrow" }, vSel, tryBtn), player, vNote),
    h("p", { class: "sub" }, "Đổi giọng không đụng tới video đã render. Tập nào bấm Tạo giọng đọc sau đó sẽ đọc lại toàn bộ bằng giọng mới — ",
      "muốn một tập giữ giọng cũ thì ghi \"voice\": \"<tên hồ sơ>\" trong script.json của tập. Thêm giọng mới (VieNeu bản mới, ElevenLabs…): ",
      "thêm một hồ sơ trong channel.yaml → voice.profiles."),
    h("label", { class: "f" }, h("span", {}, "Style làm video" + (st.channels.length > 1 ? " — kênh " + st.channel.name : "")), sSel, sNote),
    st.channels.length > 1 ? h("p", { class: "sub" }, "Giọng đọc và style lưu vào " + st.channel.file + " (riêng kênh này). Các mục dưới đây là cài đặt chung của cả xưởng.") : null,
    h("p", { class: "sub" }, "Tập mới và tập nháp chưa chọn style sẽ dùng style này; khi bấm Duyệt, style được ghim vào tập. ",
      "Tập đã duyệt giữ nguyên style của nó. Đổi style cho riêng một nháp: ô Style trong tab Kịch bản. ",
      "Thêm style mới: tạo thư mục styles/<tên>/ (chép styles/so-tay rồi sửa)."),
    h("hr", { style: "border:0;border-top:1px solid var(--line);margin:14px 0" }),
    h("label", { class: "f" }, h("span", {}, "Số việc Claude chạy song song (1–" + max + ")"),
      h("div", { style: "display:flex;gap:10px;align-items:center" }, slider, val), hint),
    h("p", { class: "sub" }, "Render, tạo giọng, kiểm tra… vẫn chạy từng lệnh một. Việc đang chạy không bị dừng khi giảm số này."),
    h("label", { class: "f" }, h("span", {}, "Tỉ giá USD → VND (0 = chỉ hiện USD)"), rate),
    h("label", { class: "f" }, h("span", {}, "Ngân sách mỗi tháng, USD (0 = tắt cảnh báo)"), budget),
    h("p", { class: "sub" }, "Ba mục trên lưu thẳng vào channel.yaml (giữ nguyên chú thích). Có hiệu lực ngay, không cần khởi động lại."),
    h("label", { class: "f", style: "margin:18px 0 0" }, h("span", {}, "Model cho từng việc AI")),
    h("div", { class: "mgrid" }, mRows),
    h("datalist", { id: "setModelList" }, st.model_choices.map((m) => h("option", { value: m }))),
    mNote,
    h("p", { class: "sub" }, "Trống = model mặc định của Claude Code. Phiên dở dang luôn tiếp tục bằng đúng model đã chạy nó. ",
      "Rà soát hình ảnh là subagent bên trong Dựng video nên chỉ chọn được dòng model (opus = Opus mới nhất…). ",
      "Chưa biết model nào hợp việc nào? So sánh ở 🧪 Đánh giá. Lưu ở state/studio.json (máy này).")],
    "Lưu", async () => {
      try {
        const models = Object.fromEntries(Object.entries(mIn).map(([k, el]) => [k, el.value.trim()]));
        const r = await api("/api/settings", { models, claude_parallel: +slider.value, usd_to_vnd: +rate.value || 0, budget_month_usd: +budget.value || 0,
          ai: { engine: aiSel.value, cursor_model: curModel.value.trim() }, voice: vSel.value, style: sSel.value });
        PARALLEL = r.claude_parallel;
        const aiChanged = ENGINE.engine !== r.ai.engine, vNew = r.voice.profiles.find((p) => p.name === r.voice.current);
        const voiceChanged = VOICE.name !== r.voice.current, styleChanged = STYLE.current !== r.style.current;
        STYLE = r.style;
        ENGINE = r.ai; VOICE = { name: r.voice.current, label: vNew ? vNew.label : r.voice.current };
        renderEngine();
        if (aiChanged && r.ai.engine === "cursor" && !r.ai.has.cursor) toast("Đã chọn Cursor nhưng chưa thấy Cursor CLI — bấm chạy một việc để xem cách cài", true);
        if (COSTS) COSTS.settings = { ...COSTS.settings, usd_to_vnd: r.usd_to_vnd, budget_month_usd: r.budget_month_usd };
        const set = Object.entries(r.models).filter(([, v]) => v).map(([k, v]) => r.model_tasks[k].split(" (")[0] + ": " + v);
        toast("Đã lưu" + (aiChanged ? " · AI: " + AI_LABEL[r.ai.engine] : "") + (voiceChanged ? " · Giọng: " + VOICE.label : "") + (styleChanged ? " · Style: " + STYLE.label : "")
          + " · chạy song song tối đa " + PARALLEL + " việc" + (set.length ? " · " + set.join(" · ") : ""));
        if (VIEW === "ideas") renderIdeas(); else if (VIEW === "costs") showCosts();
        if (styleChanged && CUR && D && !dirty) await loadDetail();   // nháp chưa ghim style hiện theo style mới
      } catch (e) { toast(e.message, true); return false; }
    }, "wide");
}
function modal(title, kids, okLabel, onOk, cls = "") {
  const close = () => m.remove();
  const m = h("div", { class: "modal " + cls, onclick: (e) => e.target === m && close() },
    h("div", { class: "card" }, h("h3", {}, title), kids,
      h("div", { class: "acts" }, h("button", { class: "btn", onclick: close }, "Huỷ"),
        h("button", { class: "btn primary", onclick: async () => { if ((await onOk()) !== false) close(); } }, okLabel))));
  document.body.append(m);
  const first = m.querySelector("input,select"); first && first.focus();
}
