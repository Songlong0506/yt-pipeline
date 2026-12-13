// Các tab của một tập: Kịch bản, Video & ảnh, Xem thử cảnh.
// ---- tab Kịch bản
function setPath(obj, path, val) {
  let o = obj; for (let i = 0; i < path.length - 1; i++) o = o[path[i]] ??= (typeof path[i + 1] === "number" ? [] : {});
  o[path.at(-1)] = val;
}
function markDirty() {
  if (dirty) return;
  dirty = true;
  const sb = $("#saveState"); if (sb) sb.textContent = "Có thay đổi chưa lưu";
  $(".savebar") && $(".savebar").classList.add("on");
  $("#saveBtn") && ($("#saveBtn").disabled = false);
}
function field(label, path, opts = {}) {
  const ro = !["draft", "approved", "rendered"].includes(D.summary.status);
  let val = path.reduce((o, k) => (o == null ? undefined : o[k]), S);
  const toStr = opts.list === "comma" ? (v) => (v || []).join(", ") : opts.list === "lines" ? (v) => (v || []).join("\n") : (v) => v ?? "";
  const fromStr = opts.list === "comma" ? (s) => s.split(",").map((x) => x.trim()).filter(Boolean)
    : opts.list === "lines" ? (s) => s.split("\n").map((x) => x.trim()).filter(Boolean) : (s) => s;
  const cnt = opts.max ? h("span", { class: "cnt" }) : null;
  const upd = (s) => { if (cnt) { cnt.textContent = s.length + "/" + opts.max; cnt.classList.toggle("over", s.length > opts.max); } };
  const attrs = { value: toStr(val), readonly: ro, placeholder: opts.ph || "", class: opts.cls || "",
    oninput: (e) => { setPath(S, path, fromStr(e.target.value)); upd(e.target.value); markDirty(); opts.after && opts.after(e.target.value); } };
  const input = opts.area ? h("textarea", { ...attrs, rows: opts.rows || 2 }) : h("input", { ...attrs, type: "text" });
  upd(toStr(val));
  if (opts.bare) return input;
  return h("label", { class: "f" }, h("span", {}, label, cnt), input);
}

function renderScript() {
  const ro = !["draft", "approved", "rendered"].includes(D.summary.status);
  const scenes = S.scenes || (S.scenes = []);
  const move = (i, d) => { const j = i + d; if (j < 0 || j >= scenes.length) return; [scenes[i], scenes[j]] = [scenes[j], scenes[i]]; markDirty(); renderMain(); };
  const sceneCard = (sc, i) => {
    const sec = h("span", { class: "badge" });
    const cueBox = h("div", { class: "cues" });
    const upd = (t) => {
      const s = estSec(t);
      sec.textContent = "≈ " + s.toFixed(1) + "s" + (D.durations[sc.id] ? " · thật " + D.durations[sc.id].toFixed(1) + "s" : "");
      sec.className = "badge " + (s > 30 ? "b-bad" : s > 25 || s < 6 ? "b-warn" : "st-approved");
      sec.title = s > 30 ? "Quá 30 giây — nên tách đôi cảnh" : s > 25 ? "Hơi dài (khuyên 6–25 giây)" : s < 6 ? "Hơi ngắn (khuyên ≥ 6 giây)" : "";
      cueBox.replaceChildren(...cuesOf(t).map((c) => h("span", { class: "cue" }, "[[" + c + "]]")));
    };
    upd(sc.narration);
    const ins = !!sc.author_insight;
    return h("div", { class: "card scene" + (ins ? " insight" : "") },
      h("div", { class: "hd" },
        h("span", { class: "id" }, sc.id),
        field("", ["scenes", i, "chapter"], { bare: true, cls: "chap", ph: "Tên chương (nếu cảnh mở đầu một phần)" }),
        sec,
        h("span", { class: "grow" }),
        h("label", { class: "chk", title: "Cảnh góc nhìn thực tế (sai lầm hay gặp, mẹo, hoặc trải nghiệm thật của bạn) — mỗi tập cần ít nhất một cảnh" },
          h("input", { type: "checkbox", checked: ins, disabled: ro, onchange: (e) => { sc.author_insight = e.target.checked; markDirty(); renderMain(); } }),
          h("span", { style: ins ? "color:var(--acc3);font-weight:600" : "" }, "★ Góc nhìn thực tế")),
        ro ? null : h("button", { class: "btn ghost sm", title: "Lên", onclick: () => move(i, -1) }, "↑"),
        ro ? null : h("button", { class: "btn ghost sm", title: "Xuống", onclick: () => move(i, 1) }, "↓"),
        ro ? null : h("button", { class: "btn ghost sm danger", title: "Xoá cảnh", onclick: () => { if (confirm("Xoá cảnh " + sc.id + "?")) { scenes.splice(i, 1); markDirty(); renderMain(); } } }, "✕")),
      field("Lời đọc", ["scenes", i, "narration"], { area: true, cls: "nar", rows: 3, after: upd,
        ph: "Chèn [[ten_cue]] ngay trước từ mà hình cần xuất hiện" }),
      cueBox,
      ins && /TODO/.test(sc.narration || "") ? h("div", { class: "todo-hint" }, "Phần này cần trải nghiệm thật của bạn — Claude không được bịa. Trả lời các câu hỏi gợi ý rồi xoá chữ TODO.") : null,
      field("Mô tả hình ảnh (cho Claude dựng cảnh)", ["scenes", i, "visual"], { area: true, rows: 2 }));
  };
  const addScene = () => {
    const ids = scenes.map((s) => parseInt(s.id, 10)).filter((n) => !isNaN(n));
    scenes.push({ id: String((ids.length ? Math.max(...ids) : 0) + 1).padStart(2, "0"), narration: "", visual: "" });
    markDirty(); renderMain();
  };
  const shorts = S.shorts || (S.shorts = []);
  const sources = S.sources || (S.sources = []);
  const t = S.thumbnail || (S.thumbnail = {});
  // style: chọn được khi còn nháp; duyệt là khoá (máy chủ cũng chặn đổi sau khi duyệt)
  const draft = D.summary.status === "draft", list = D.styles || STYLE.styles;
  const styleSel = h("label", { class: "f" },
    h("span", {}, "Style làm video", draft ? "" : " — đã khoá khi duyệt"),
    h("select", { disabled: !draft, title: draft ? "Claude dựng cảnh theo quy tắc của style này (styles/<tên>/guide.md)" : "Trả về nháp để đổi style",
      onchange: (e) => { if (e.target.value) S.style = e.target.value; else delete S.style; markDirty(); } },
      draft && !S.style ? h("option", { value: "", selected: true }, "Theo cài đặt — " + styleLabel(D.summary.style)) : null,
      list.map((x) => h("option", { value: x.name, selected: S.style === x.name || (!draft && !S.style && x.name === D.summary.style), disabled: !!x.problem },
        x.label + (x.problem ? "  ⚠ chưa dùng được" : "")))));
  return h("div", {},
    h("div", { class: "card" },
      field("Tiêu đề", ["title"], { max: 70 }),
      field("Tiêu đề khác (mỗi dòng một cái — để A/B test)", ["title_alternatives"], { area: true, list: "lines", rows: 2 }),
      field("Mô tả video", ["description"], { area: true, rows: 3 }),
      h("div", { class: "grid2" },
        field("Thẻ (cách nhau bằng dấu phẩy)", ["tags"], { list: "comma" }),
        field("Người xem đang thắc mắc gì?", ["audience_question"])),
      styleSel,
      h("div", { class: "grid4" },
        field("Thumbnail — chữ to", ["thumbnail", "title"], { max: 6 }),
        field("Dòng nhấn", ["thumbnail", "highlight"]),
        field("Chữ nhỏ", ["thumbnail", "kicker"]),
        h("label", { class: "f" }, h("span", {}, "Icon"),
          h("select", { disabled: ro, onchange: (e) => { t.icon = e.target.value; markDirty(); } },
            ICONS.map((ic) => h("option", { value: ic, selected: t.icon === ic }, ic)))))),
    h("div", { class: "sec-h" }, h("h3", {}, "Các cảnh (", scenes.length, ")"),
      h("span", { class: "sub" }, "Tổng ≈ " + fmt(scenes.reduce((a, s) => a + estSec(s.narration), 0)) + " · mục tiêu 6–10 phút")),
    scenes.map(sceneCard),
    ro ? null : h("button", { class: "btn", onclick: addScene }, "+ Thêm cảnh"),
    h("div", { class: "sec-h" }, h("h3", {}, "Shorts (", shorts.length, ")"), h("span", { class: "sub" }, "30–58 giây, dựng lại từ các cảnh có sẵn")),
    shorts.map((sh, i) => h("div", { class: "card scene" },
      h("div", { class: "hd" }, h("span", { class: "id" }, sh.id),
        h("span", { class: "sub" }, "≈ " + fmt(estSec(sh.hook_narration || (sh.hook || "").replace(/\*/g, "")) + (sh.scenes || []).reduce((a, id) => a + estSec((scenes.find((s) => s.id === id) || {}).narration), 0))),
        h("span", { class: "grow" }),
        ro ? null : h("button", { class: "btn ghost sm danger", onclick: () => { if (confirm("Xoá Short " + sh.id + "?")) { shorts.splice(i, 1); markDirty(); renderMain(); } } }, "✕")),
      h("div", { class: "grid2" },
        field("Tiêu đề Short", ["shorts", i, "title"]),
        field("Các cảnh dùng (vd 04, 05, 06)", ["shorts", i, "scenes"], { list: "comma" }),
        field("Chữ to trên thẻ mở đầu (*chữ* để tô màu)", ["shorts", i, "hook"]),
        field("Chữ nhỏ trên thẻ", ["shorts", i, "hook_kicker"])),
      field("Câu đọc cho thẻ mở đầu (tuỳ chọn)", ["shorts", i, "hook_narration"]),
      field("Mô tả", ["shorts", i, "description"]))),
    ro ? null : h("button", { class: "btn", onclick: () => { const used = shorts.map((s) => s.id); const id = "abcdefgh".split("").find((c) => !used.includes(c)) || "x"; shorts.push({ id, title: "", hook: "", scenes: [] }); markDirty(); renderMain(); } }, "+ Thêm Short"),
    h("div", { class: "sec-h" }, h("h3", {}, "Nguồn (", sources.length, ")"), h("span", { class: "sub" }, "Mọi con số, tên, mốc thời gian phải có nguồn")),
    h("div", { class: "card" },
      sources.length ? sources.map((s, i) => h("div", { class: "grid2" },
        field("Tên nguồn", ["sources", i, "title"]),
        h("label", { class: "f" }, h("span", {}, "Đường dẫn", s.url ? h("a", { href: s.url, target: "_blank", rel: "noopener" }, "mở ↗") : null),
          field("", ["sources", i, "url"], { bare: true })))) : h("div", { class: "sub" }, "Chưa có nguồn."),
      ro ? null : h("button", { class: "btn sm", onclick: () => { sources.push({ title: "", url: "" }); markDirty(); renderMain(); } }, "+ Thêm nguồn")),
    ro ? h("p", { class: "sub" }, "Tập đã hẹn đăng/đã đăng nên chỉ xem, không sửa ở đây.") :
      h("div", { class: "savebar" + (dirty ? " on" : "") },
        h("span", { class: "sub", id: "saveState" }, dirty ? "Có thay đổi chưa lưu" : "Đã lưu"),
        h("button", { class: "btn", onclick: () => { if (!dirty || confirm("Bỏ các thay đổi chưa lưu?")) { dirty = false; loadDetail(); } } }, "Hoàn tác"),
        h("button", { class: "btn primary", id: "saveBtn", disabled: !dirty, onclick: save }, "Lưu kịch bản (Ctrl+S)")));
}

async function save() {
  if (!dirty) return;
  try {
    await api("/api/episode/" + encodeURIComponent(CUR) + "/script", { script: S });
    dirty = false; toast("Đã lưu script.json");
    await loadEpisodes(); await loadDetail();
  } catch (e) { toast(e.message, true); }
}
async function setStatus(to) {
  const msg = { approved: "Duyệt kịch bản này?\n\nBạn xác nhận đã đọc lại nội dung, kiểm tra nguồn và phần ★ Kinh nghiệm là trải nghiệm thật của bạn.",
    draft: "Trả kịch bản về Nháp để sửa tiếp?", rendered: "" }[to] || "Đổi trạng thái về '" + (ST_VI[to] || to) + "'?";
  if (!confirm(msg + (to === "approved" ? styleNote() : ""))) return;
  if (to === "approved" && D.summary.status === "draft" && !(await pronounceGate())) return;
  try { await api("/api/episode/" + encodeURIComponent(CUR) + "/status", { status: to }); toast("Đã chuyển sang: " + ST_VI[to]); await loadEpisodes(); await loadDetail(); }
  catch (e) { toast(e.message, true); }
}

// Lúc duyệt: hỏi luôn cách đọc những từ tiếng Anh VieNeu đang đọc như tiếng Việt (pronounce.py scan, không tốn AI) —
// để /make-video không phải dừng giữa chừng chờ chủ kênh chọn. true = đi tiếp duyệt, false = huỷ.
async function pronounceGate() {
  const ep = CUR;
  let r;
  toast("Đang kiểm tra cách đọc từ tiếng Anh…");
  try { r = await api("/api/episode/" + encodeURIComponent(ep) + "/pronounce"); }
  catch (e) { toast("Chưa kiểm tra được phát âm (" + e.message + ") — Claude sẽ kiểm tra lại khi dựng video", true); return true; }
  const todo = (r.words || []).filter((w) => w.flagged);
  if (!todo.length || !r.checked) return true;
  return new Promise((resolve) => {
    let busy = false;
    const rows = todo.map((w) => {
      const sel = h("select", {}, h("option", { value: "keep" }, "Giữ nguyên chữ “" + w.word + "”"), h("option", { value: "other" }, "Đọc theo cách khác…"));
      const inp = h("input", { type: "text", placeholder: "cách đọc, vd: en eight en (nhiều cách để nghe thử: ngăn bằng ;)", style: "display:none;width:100%" });
      sel.onchange = () => { inp.style.display = sel.value === "other" ? "" : "none"; if (sel.value === "other") inp.focus(); };
      const tryBtn = h("button", { class: "btn sm", title: "Tạo file đọc thử: chữ gốc + các cách bạn gõ" }, "🔊 Nghe thử");
      tryBtn.onclick = async () => {
        const variants = inp.value.split(";").map((x) => x.trim()).filter(Boolean);
        tryBtn.disabled = true; tryBtn.textContent = "⏳ Đang đọc thử…";
        try {
          const q = await api("/api/queue/run", { action: "pronounce_try", episode: ep, opts: { word: w.word, variants } });
          QUEUE = q.queue;
          if (!q.job) { renderJobBar(); return toast("⏳ Máy đang bận — việc nghe thử đã vào hàng chờ (📊 Bảng việc)"); }
          startedJob(q.job, false);
          let j;
          do { await new Promise((res) => setTimeout(res, 1000)); j = await api("/api/job/" + q.job.id + "?since=999999"); } while (j.running);
          if (j.code !== 0) return toast("✗ Nghe thử “" + w.word + "” lỗi — xem nhật ký ở 📊 Bảng việc", true);
          const slug = w.word.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "") || "tu";
          window.open("/state/pronounce/" + slug + "/index.html?t=" + Date.now(), "_blank");
        } catch (e) { toast(e.message, true); }
        finally { tryBtn.disabled = false; tryBtn.textContent = "🔊 Nghe thử"; }
      };
      const row = h("div", { class: "card", style: "margin:0 0 8px;padding:10px" },
        h("div", {}, h("b", {}, w.word), " ", h("span", { class: "sub" }, "· cảnh " + w.scenes.join(", ")),
          w.phon ? h("div", { class: "sub" }, "VieNeu đang đọc: /" + w.phon + "/ — như tiếng Việt") : null),
        h("div", { style: "display:flex;gap:6px;align-items:center;margin-top:6px" }, sel, tryBtn), inp);
      return { w, sel, inp, row };
    });
    const done = (ok) => { m.remove(); resolve(ok); };
    const save = h("button", { class: "btn primary" }, "Lưu cách đọc & duyệt");
    save.onclick = async () => {
      if (busy) return;
      const bad = rows.find((x) => x.sel.value === "other" && !x.inp.value.split(";")[0].trim());
      if (bad) return toast("Gõ cách đọc cho “" + bad.w.word + "” (hoặc chọn Giữ nguyên chữ)", true);
      busy = true; save.disabled = true;
      try {
        for (const x of rows)
          await api("/api/episode/" + encodeURIComponent(ep) + "/pronounce",
            { word: x.w.word, spoken: x.sel.value === "other" ? x.inp.value.split(";")[0].trim() : "" });
        toast("Đã lưu cách đọc vào channel.yaml (dùng cho mọi tập)");
        done(true);
      } catch (e) { toast(e.message, true); busy = false; save.disabled = false; }
    };
    const m = h("div", { class: "modal wide" },
      h("div", { class: "card" }, h("h3", {}, "Chọn cách đọc trước khi duyệt"),
        h("p", { class: "sub" }, "Giọng VieNeu đang đọc những từ này như tiếng Việt. Bấm 🔊 Nghe thử để nghe, rồi chọn. "
          + "Chọn xong ở đây thì lúc dựng video Claude không phải dừng lại hỏi."),
        rows.map((x) => x.row),
        h("div", { class: "acts" },
          h("button", { class: "btn", onclick: () => done(false) }, "Huỷ"),
          h("button", { class: "btn ghost", title: "Duyệt luôn — Claude sẽ dừng hỏi lại khi dựng video", onclick: () => done(true) }, "Bỏ qua"),
          save)));
    document.body.append(m);
  });
}

// style sẽ được ghim khi duyệt (style chọn trong tab Kịch bản, không thì style đang bật trong ⚙ Cài đặt)
const styleNote = () => "\n\n🎨 Style: " + styleLabel(S.style || D.summary.style) + " — ghim vào tập khi duyệt, video dựng theo style này.";
// lời nhắn trong hộp xác nhận dựng video: dựng ngay, hay vào hàng chờ rồi tự dựng khi đến lượt
function makeNote() {
  const wait = makeWait(CUR), avg = avgCost("video");
  return wait ? "Chưa dựng được ngay (" + wait + ") — tập sẽ vào hàng chờ và tự dựng khi đến lượt, dùng hạn mức Claude của bạn. "
      + "Xưởng video phải còn mở; muốn huỷ thì bấm Bỏ khỏi hàng chờ."
    : "Claude sẽ tạo giọng, viết cảnh, render. Có thể mất 20–60 phút và dùng hạn mức Claude của bạn."
      + (avg ? " Lần dựng trước trung bình tốn " + money(avg) + "." : "");
}
// xếp tập đang mở vào hàng chờ (có chỗ thì máy chủ chạy luôn) rồi báo kết quả
async function enqueueMake(prefix) {
  const r = await api("/api/queue/run", { action: "claude_make", episode: CUR, opts: {} });
  QUEUE = r.queue;
  if (r.job) startedJob(r.job);
  toast(prefix + (r.job ? "Claude bắt đầu dựng video" : "Đã vào hàng chờ, vị trí " + queuePos(CUR) + "/" + QUEUE.items.length));
}
async function makeVideo() {
  if (!confirm(makeNote() + "\n\nTiếp tục?")) return;
  try { await enqueueMake(""); await loadEpisodes(); refreshButtons(); }
  catch (e) { toast(e.message, true); }
}
async function unqueue(id) {
  try { QUEUE = (await api("/api/queue/remove", { id })).queue; toast("Đã bỏ khỏi hàng chờ"); renderJobBar(); refreshButtons(); }
  catch (e) { toast(e.message, true); }
}
// duyệt rồi dựng video luôn — một lần xác nhận cho cả hai; Claude đang bận thì vào hàng chờ
async function approveAndMake() {
  if (!confirm("Duyệt kịch bản này và dựng video luôn?\n\nBạn xác nhận đã đọc lại nội dung, kiểm tra nguồn và phần ★ Góc nhìn thực tế."
    + styleNote() + "\n\n" + makeNote())) return;
  if (!(await pronounceGate())) return;
  try { await api("/api/episode/" + encodeURIComponent(CUR) + "/status", { status: "approved" }); }
  catch (e) { return toast(e.message, true); }
  try { await enqueueMake("Đã duyệt · "); }
  catch (e) { toast("Đã duyệt, nhưng chưa xếp hàng dựng được: " + e.message, true); }
  await loadEpisodes(); await loadDetail();
}

// ---- tab Video & ảnh
function renderMedia() {
  const mf = D.manifest;
  const vids = D.videos.map((v) => {
    const isShort = /-short-/.test(v.name), prev = v.path.includes("/preview/");
    return h("div", { class: "card" },
      h("video", { src: "/" + v.path + "?t=" + Math.round(v.mtime), controls: true, preload: "metadata" }),
      h("div", { class: "cap" }, h("span", { title: v.name }, (isShort ? "Short " + v.name.match(/-short-(\w+)/)[1] : "Video dài") + (prev ? " · xem nhanh" : " · bản cuối")),
        h("span", {}, h("button", { class: "btn sm", title: queueTip("snap_video", CUR, "snap.py --video: chụp vài khung từ video để soát"),
          onclick: () => run("snap_video", { video: v.name, preview: prev }) }, "Ảnh soát"), " ",
          h("a", { class: "btn sm", href: "/" + v.path, target: "_blank" }, "↗"))));
  });
  const longs = vids.filter((_, i) => !/-short-/.test(D.videos[i].name)), shorts = vids.filter((_, i) => /-short-/.test(D.videos[i].name));
  const imgs = (list) => list.map((f) => h("div", { class: "card" }, h("a", { href: "/" + f.path, target: "_blank" }, h("img", { src: "/" + f.path + "?t=" + Math.round(f.mtime), loading: "lazy" })),
    h("div", { class: "cap" }, h("span", { title: f.name }, f.name))));
  return h("div", {},
    mf && mf.voice_backend === "estimate" ? h("p", { class: "todo-hint" }, "Video đang dùng giọng ước lượng (không có tiếng). Chọn giọng thật ở ⚙ Cài đặt, tạo giọng lại rồi render bản cuối.") : null,
    h("div", { class: "sec-h" }, h("h3", {}, "Video dài")),
    longs.length ? h("div", { class: "media" }, longs) : h("div", { class: "empty" }, "Chưa render. Bấm “Render xem nhanh” hoặc nhờ Claude dựng video."),
    h("div", { class: "sec-h" }, h("h3", {}, "Shorts")),
    shorts.length ? h("div", { class: "media portrait" }, shorts) : h("div", { class: "empty" }, "Chưa có Shorts."),
    h("div", { class: "sec-h" }, h("h3", {}, "Thumbnail")),
    D.thumbs.length ? h("div", { class: "media" }, imgs(D.thumbs)) : h("div", { class: "empty" }, "Chưa có. Bấm “Thumbnail”."),
    h("div", { class: "sec-h" }, h("h3", {}, "Ảnh soát khung hình"), h("span", { class: "sub" }, "build/snaps — mới nhất trước")),
    D.snaps.length ? h("div", { class: "media" }, imgs(D.snaps)) : h("div", { class: "empty" }, "Chưa có. Bấm “Ảnh tổng quan”."));
}

// ---- tab Xem thử cảnh
function renderViewer() {
  const ids = (S.scenes || []).map((s) => String(s.id));
  const avail = ids.filter((id) => D.scene_files[id]);
  if (!avail.length) return h("div", { class: "empty" }, "Chưa có file cảnh HTML nào. Claude viết các cảnh khi dựng video (", h("code", {}, "scenes/scene_XX.html"), ").");
  if (!viewerScene || !D.scene_files[viewerScene]) viewerScene = avail[0];
  const src = "/" + D.scene_files[viewerScene];
  const w = viewerPortrait ? "min(100%, 360px)" : "100%";
  const frame = h("div", { class: "frame", style: `width:${w};aspect-ratio:${viewerPortrait ? "9/16" : "16/9"}` }, h("iframe", { src, title: "Cảnh " + viewerScene }));
  const inShort = (S.shorts || []).filter((sh) => (sh.scenes || []).includes(viewerScene)).map((sh) => sh.id);
  return h("div", { class: "viewer" },
    h("div", { class: "list" }, ids.map((id) => h("button", { class: "btn" + (id === viewerScene ? " on" : ""), disabled: !D.scene_files[id],
      onclick: () => { viewerScene = id; renderMain(); } }, "Cảnh " + id, (S.scenes.find((s) => String(s.id) === id) || {}).author_insight ? " ★" : ""))),
    h("div", {},
      h("div", { class: "tools" },
        h("button", { class: "btn sm" + (!viewerPortrait ? " primary" : ""), onclick: () => { viewerPortrait = false; renderMain(); } }, "16:9"),
        h("button", { class: "btn sm" + (viewerPortrait ? " primary" : ""), onclick: () => { viewerPortrait = true; renderMain(); } }, "9:16 (Shorts)"),
        h("a", { class: "btn sm", href: src, target: "_blank" }, "Mở tab mới ↗"),
        h("span", { class: "sep" }),
        h("button", { class: "btn sm", title: queueTip("render_scenes", CUR), onclick: () => run("render_scenes", { scenes: viewerScene, portrait: viewerPortrait }) }, waitMark("render_scenes", CUR) + "Render riêng cảnh này"),
        h("span", { class: "sub" }, inShort.length ? "Có trong Short " + inShort.join(", ") : "")),
      frame,
      h("p", { class: "sub" }, "Bấm vào khung rồi dùng phím cách: chạy/dừng · ← →: từng khung. Sửa file HTML rồi bấm lại cảnh để tải lại."),
      h("div", { class: "card" }, h("b", {}, "Lời đọc: "), (S.scenes.find((s) => String(s.id) === viewerScene) || {}).narration || "")));
}

function renderNotes() {
  return D.notes ? h("div", { class: "card notes" }, D.notes) : h("div", { class: "empty" }, "Chưa có notes.md.");
}
