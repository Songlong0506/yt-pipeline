// AI chạy các nút Claude (Claude Code / Cursor) và tiếp tục phiên bị ngắt.
// ------------------------------------------------------------------ AI chạy các nút Claude: Claude Code hay Cursor
// chip trên thanh đầu trang chỉ để xem — đổi AI và giọng đọc trong ⚙ Cài đặt
let ENGINE = { engine: "claude", cursor_model: "", has: {} }, MODELS_LOADED = false, VOICE = { name: "", label: "" };
let STYLE = { current: "", label: "", styles: [] };   // style làm video đang bật (⚙ Cài đặt) + mọi style trong styles/
const styleLabel = (n) => ((STYLE.styles.find((x) => x.name === n) || {}).label) || n;
const AI_LABEL = { claude: "Claude Code", cursor: "Cursor" };
function renderEngine() {
  const chip = $("#stackChip"), cur = ENGINE.engine === "cursor", has = ENGINE.has || {};
  const noAi = has[ENGINE.engine] === false, mute = VOICE.name === "estimate";
  chip.replaceChildren(
    h("span", {}, "AI"), h("b", {}, AI_LABEL[ENGINE.engine] + (cur && ENGINE.cursor_model ? " · " + ENGINE.cursor_model : "") + (noAi ? " (chưa cài)" : "")),
    h("span", { class: "sep" }, "·"),
    h("span", {}, "Giọng"), h("b", { class: "v" }, VOICE.label || "…"),
    h("span", { class: "sep" }, "·"),
    h("span", {}, "Style"), h("b", { class: "v" }, STYLE.label || "…"));
  chip.classList.toggle("cursor", cur);
  chip.classList.toggle("warn", mute || noAi);
  chip.title = (cur
    ? "Các nút Claude (viết nháp, đề xuất chủ đề, dựng video, gửi yêu cầu) đang chạy bằng Cursor CLI với tài khoản Cursor của bạn."
    : "Các nút Claude chạy bằng Claude Code CLI với tài khoản Claude của bạn.")
    + (mute ? "\nGiọng ước lượng = KHÔNG có tiếng — chỉ để xem trước hình ảnh." : "")
    + "\nStyle = cách dựng video cho tập được duyệt tiếp theo (tập đã duyệt giữ style của nó)."
    + "\nBấm để đổi AI, giọng đọc, style và model cho từng việc (⚙ Cài đặt).";
}
async function loadModels() {
  try {
    const d = await api("/api/engine/models");
    $("#cursorModels").replaceChildren(...(d.models || []).map((m) => h("option", { value: m.id }, m.label)));
  } catch (err) { MODELS_LOADED = false; }
}

// ------------------------------------------------------------------ tiếp tục phiên Claude bị ngắt
const hhmm = (sec) => new Date(sec * 1000).toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" });
// phiên dở dang không gắn tập (viết nháp, đề xuất chủ đề…) chỉ hiện ở kênh đã chạy nó
const resumeOf = (ep) => Object.entries(RESUME.entries || {}).filter(([, e]) => (e.episode || null) === (ep || null)
  && (ep || (e.channel || "default") === (CHANNEL || "default")));
function resumeCards(ep) {
  return resumeOf(ep).map(([key, e]) => {
    const why = blocked(e.action, e.episode);
    let when;
    if (e.resume_at && RESUME.auto) when = "Sẽ tự tiếp tục lúc " + hhmm(e.resume_at) + " (hạn mức reset lúc " + hhmm(e.reset_at) + ").";
    else if (e.reset_at && e.reset_at * 1000 > Date.now()) when = "Hạn mức Claude reset lúc " + hhmm(e.reset_at) + " — bấm Tiếp tục sau giờ đó.";
    else if (e.limit && !e.reset_at) when = "Hết hạn mức Claude — bấm Tiếp tục khi đã reset.";
    else when = "Bấm Tiếp tục để Claude làm tiếp từ chỗ dừng (nhớ đủ những gì đã làm).";
    if (e.limit && e.tries >= 3 && !e.resume_at) when += " Đã tự tiếp tục " + e.tries + " lần vẫn hết hạn mức nên tạm dừng tự động.";
    const auto = h("input", { type: "checkbox", checked: !!RESUME.auto, onchange: (ev) => setAutoResume(ev.target.checked) });
    return h("div", { class: "card next resume" },
      h("div", { class: "txt" }, h("b", {}, "↻ " + (e.engine === "cursor" ? "Cursor" : "Claude") + " dừng giữa chừng: " + e.label),
        h("span", { class: "sub" }, when), h("span", { class: "err" }, "Lý do: " + e.error + " · lúc " + hhmm(e.ended))),
      h("div", { class: "acts" },
        h("label", { title: "Áp dụng cho mọi việc của Claude bị ngắt vì hết hạn mức (biết giờ reset)" }, auto, "Tự tiếp tục sau khi reset"),
        h("button", { class: "btn claude", disabled: !!why || dirty, title: dirty ? "Lưu thay đổi trước" : why, onclick: () => resumeJob(key) }, "↻ Tiếp tục phiên"),
        h("button", { class: "btn ghost sm", onclick: () => discardResume(key) }, "Bỏ qua")));
  });
}
async function resumeJob(key) {
  if (!key) return;
  const e = (RESUME.entries || {})[key];
  if (e && e.reset_at && e.reset_at * 1000 > Date.now()
      && !confirm("Hạn mức Claude chưa reset (reset lúc " + hhmm(e.reset_at) + "). Vẫn thử tiếp tục ngay?")) return;
  try {
    startedJob(await api("/api/resume/start", { key }));
    await loadEpisodes(); refreshButtons();
  } catch (err) { toast(err.message, true); }
}
async function discardResume(key) {
  if (!confirm("Bỏ điểm tiếp tục này? Các file Claude đã làm vẫn giữ nguyên, chỉ là không nối lại được phiên cũ.")) return;
  try { await api("/api/resume/discard", { key }); await loadEpisodes(); refreshButtons(); } catch (err) { toast(err.message, true); }
}
async function setAutoResume(on) {
  try { await api("/api/resume/auto", { on }); toast(on ? "Sẽ tự tiếp tục vài phút sau khi hạn mức reset" : "Đã tắt tự tiếp tục"); await loadEpisodes(); refreshButtons(); }
  catch (err) { toast(err.message, true); }
}
function nextCard(sm) {
  const why = blocked("claude_make", CUR);
  let title, text, acts = [];
  const voiceWarn = sm.voice === "stale" ? " Lời đọc đã đổi sau lần tạo giọng — cần tạo giọng lại trước khi render." : "";
  if (sm.status === "draft") {
    title = sm.todo ? `Còn ${sm.todo} chỗ TODO cần bạn viết` : "Kịch bản sẵn sàng để bạn duyệt";
    text = "Đọc lại lời đọc và phần ★ Góc nhìn thực tế (thêm trải nghiệm thật của bạn nếu có), lưu lại rồi bấm Duyệt.";
    const off = !!sm.todo || dirty, tip = dirty ? "Lưu thay đổi trước" : "";
    acts = [h("button", { class: "btn primary", disabled: off, title: tip || why, onclick: approveAndMake }, "✓ Duyệt & dựng video"),
            h("button", { class: "btn ghost sm", disabled: off, title: tip || "Chỉ duyệt, dựng video sau", onclick: () => setStatus("approved") }, "Chỉ duyệt")];
  } else if (sm.status === "approved") {
    const pos = queuePos(CUR), wait = makeWait(CUR);
    if (pos) {
      const it = QUEUE.items[pos - 1];
      title = "⏳ Đang trong hàng chờ dựng video — vị trí " + pos + "/" + QUEUE.items.length;
      text = "Đến lượt thì tự dựng, không cần bấm gì, miễn là Xưởng video còn mở." + (wait ? " Đang chờ vì: " + wait + "." : "")
        + (it.error ? " Lỗi lần thử gần nhất: " + it.error : "") + voiceWarn;
      acts = [h("button", { class: "btn", onclick: () => unqueue(it.id) }, "Bỏ khỏi hàng chờ"),
              h("button", { class: "btn ghost sm", onclick: () => setStatus("draft") }, "Trả về nháp")];
    } else {
      const off = isMaking(CUR) ? "Tập này đang được dựng" : dirty ? "Lưu thay đổi trước" : "";
      title = "Đã duyệt — sẵn sàng dựng video";
      text = "Claude sẽ tạo giọng đọc, viết các cảnh hoạt hình, tự soát từng khung, render video dài + 2 Shorts + thumbnail. Có thể mất 20–60 phút." + voiceWarn;
      acts = [h("button", { class: "btn claude", disabled: !!off, title: off || wait, onclick: makeVideo }, wait && !isMaking(CUR) ? "⏳ Xếp hàng dựng video" : "✦ Claude dựng video"),
              h("button", { class: "btn ghost sm", onclick: () => setStatus("draft") }, "Trả về nháp")];
    }
  } else if (sm.status === "rendered") {
    title = "Video đã xong — hãy xem trước khi đăng";
    text = "Xem ở tab Video & ảnh. Cần sửa thì nhờ Claude ở ô bên dưới. Muốn đăng: bấm Hẹn giờ đăng YouTube (chọn giờ, xem kế hoạch rồi xác nhận), "
      + "hoặc tự upload trên YouTube Studio rồi bấm Đánh dấu đã đăng." + voiceWarn;
    const whyPub = dirty ? "Lưu thay đổi trước" : blocked("publish", CUR);
    acts = [h("button", { class: "btn primary", disabled: !!whyPub, title: whyPub, onclick: publishDialog }, "📤 Hẹn giờ đăng YouTube"),
            h("button", { class: "btn", disabled: dirty, title: dirty ? "Lưu thay đổi trước" : "Bạn đã tự upload trên YouTube Studio", onclick: publishedDialog }, "✓ Đánh dấu đã đăng"),
            tiktokButton(dirty),
            h("button", { class: "btn ghost sm", onclick: () => setStatus("approved") }, "Làm lại (về Đã duyệt)")];
  } else {
    const pub = D.published;
    title = sm.status === "published" ? "Đã đăng trên YouTube"
      : sm.public_at ? "✓ Xong phần của bạn — YouTube sẽ tự công khai" : "Đã hẹn giờ đăng trên YouTube";
    text = pub ? pubLinks(pub) : "Xem chi tiết trong published.json.";
    if (sm.status === "scheduled")
      text = h("span", { style: "display:flex;flex-direction:column;gap:4px" }, text, h("span", {}, sm.public_at
        ? "Sẽ tự chuyển sang Đã đăng sau " + sm.public_at.slice(0, 16).replace("T", " ") + " (lúc video cuối cùng công khai) — không cần bấm."
        : "Có video riêng tư chưa hẹn giờ: công khai trong YouTube Studio rồi bấm Đánh dấu đã đăng."));
    // Mọi video đã có giờ hẹn → app tự chuyển Đã đăng; nút đánh dấu tay lúc này chỉ ghi đè giờ hẹn thật trong published.json.
    acts = sm.public_at ? [] : [h("button", { class: sm.status === "scheduled" ? "btn primary" : "btn", onclick: publishedDialog },
      sm.status === "scheduled" ? "✓ Đánh dấu đã đăng" : "Sửa video đã đăng")];
    if (sm.status === "published" && pub && pub.manual)
      acts.push(h("button", { class: "btn ghost sm", onclick: unpublish }, "Bỏ đánh dấu (về Đã render)"));
    const left = pub && !pub.manual && (!pub.long || (S.shorts || []).some((sh) => !(pub.shorts || {})[sh.id]));
    acts.push(tiktokButton(dirty));
    if (sm.status === "scheduled" && left)
      acts.unshift(h("button", { class: "btn", disabled: !!blocked("publish", CUR), title: blocked("publish", CUR) || "Upload nốt video chưa lên YouTube (lần trước bị ngắt giữa chừng)", onclick: publishDialog }, "📤 Đăng nốt phần còn thiếu"));
  }
  const tt = ["rendered", "scheduled", "published"].includes(sm.status) ? tiktokLine() : null;
  return h("div", { class: "card next" }, h("div", { class: "txt" }, h("b", {}, title), h("span", { class: "sub" }, text), tt), h("div", { class: "acts" }, acts));
}
