// Đăng: TikTok, hẹn giờ YouTube, đánh dấu đã đăng tay, tải kịch bản.
// ---- TikTok (tiktok.py: xếp lịch Shorts; Xưởng video tự đăng khi tới giờ — TikTok không có hẹn giờ)
const TT_STATE = { queued: "chờ tới giờ", posting: "đang tải lên", processing: "TikTok đang xử lý", posted: "đã đăng", failed: "lỗi", cancelled: "đã bỏ" };
function tiktokButton(dirty) {
  const why = dirty ? "Lưu thay đổi trước" : blocked("tiktok_queue", CUR);
  return h("button", { class: "btn", disabled: !!why, title: why || "Xếp lịch đăng các Short lên TikTok", onclick: tiktokDialog }, "🎵 Đăng TikTok");
}
function tiktokLine() {
  const t = D.tiktok && D.tiktok.shorts;
  if (!t || !Object.keys(t).length) return null;
  const items = Object.entries(t).filter(([, e]) => e.state !== "cancelled").map(([id, e]) => h("span", {}, "TikTok Short " + id + ": ",
    h("strong", {}, TT_STATE[e.state] || e.state),
    e.at && e.state === "queued" ? " · " + e.at.slice(0, 16).replace("T", " ") : "",
    e.url ? h("span", {}, " · ", h("a", { href: e.url, target: "_blank", rel: "noopener" }, "xem")) : "",
    e.error && e.state !== "posted" ? " · " + e.error : "",
    ["queued", "failed"].includes(e.state) ? h("button", { class: "btn ghost sm", style: "margin-left:6px", onclick: () => tiktokCancel(id) }, "Bỏ lịch") : null));
  return items.length ? h("span", { class: "sub", style: "display:flex;flex-direction:column;gap:2px;margin-top:6px" }, ...items) : null;
}
async function tiktokCancel(id) {
  if (!confirm("Bỏ lịch đăng TikTok của Short " + id + "?")) return;
  try { await api("/api/episode/" + encodeURIComponent(CUR) + "/tiktok-cancel", { id }); toast("Đã bỏ lịch"); await loadDetail(); }
  catch (e) { toast(e.message, true); }
}
async function tiktokDialog() {
  const ep = CUR;
  const getPlan = (at) => api("/api/episode/" + encodeURIComponent(ep) + "/tiktok-plan?" + new URLSearchParams({ at: at || "" }));
  let plan;
  try { plan = await getPlan(); } catch (e) { return toast(e.message, true); }
  const first = plan.items.find((it) => it.at);
  const when = h("input", { type: "datetime-local", value: ((first && first.at) || "").replace(" ", "T"), step: 60 });
  const now = h("input", { type: "checkbox" });
  const opts = (plan.creator && plan.creator.privacy_level_options) || Object.keys(plan.privacy_labels);
  // quy định của TikTok: quyền riêng tư không được chọn sẵn — chủ kênh tự chọn mỗi lần
  const privacy = h("select", {}, h("option", { value: "" }, "— chọn ai được xem —"),
    ...opts.map((o) => h("option", { value: o }, plan.privacy_labels[o] || o)));
  const c = plan.creator || {};
  const tog = (key, label, off) => { const el = h("input", { type: "checkbox", checked: !plan.defaults[key] && !off, disabled: !!off });
    return [el, h("label", { style: "display:flex;gap:6px;align-items:center;cursor:pointer" }, el, label + (off ? " (bạn đã tắt trong cài đặt TikTok)" : ""))]; };
  const [cm, cmL] = tog("disable_comment", "Cho bình luận", c.comment_disabled);
  const [du, duL] = tog("disable_duet", "Cho Duet", c.duet_disabled);
  const [stc, stL] = tog("disable_stitch", "Cho Stitch", c.stitch_disabled);
  const seen = h("input", { type: "checkbox" });
  const box = h("div", { class: "pubplan" });
  const draw = () => {
    const p = plan, warns = [...p.blockers];
    if (!p.connected.has_app) warns.push("Chưa có TIKTOK_CLIENT_KEY / TIKTOK_CLIENT_SECRET trong .env — làm theo README mục 5b (một lần).");
    else if (!p.connected.has_token) warns.push("Chưa đăng nhập TikTok cho kênh " + p.channel.name + " — chạy " + p.login_cmd + " một lần (README mục 5b).");
    else if (p.creator_error) warns.push(p.creator_error);
    if (!p.todo.length) warns.push("Các Short của tập này đã nằm trong hàng đợi hoặc đã đăng TikTok.");
    const rows = p.items.map((it) => h("tr", {}, h("td", {}, h("b", {}, "Short " + it.id)), h("td", {}, it.title + (it.duration ? " · " + fmt(it.duration) : "")),
      h("td", { class: "when" }, it.entry && p.todo.indexOf(it.id) < 0 ? h("span", { class: "badge st-scheduled" }, TT_STATE[it.entry.state] || it.entry.state)
        : it.missing ? h("span", { class: "badge b-warn" }, "thiếu file") : now.checked ? "ngay" : (it.at || "—"))));
    const cap = p.items.find((it) => p.todo.includes(it.id));
    box.replaceChildren(...[
      ...warns.map((w) => h("p", { class: "pub-warn" }, "⚠ " + w)),
      multiCh() ? h("p", {}, "Kênh: ", h("b", {}, p.channel.name)) : null,
      plan.creator ? h("p", {}, "Tài khoản: ", h("b", {}, "@" + c.creator_username), " (" + c.creator_nickname + ")",
        opts.length === 1 && opts[0] === "SELF_ONLY" ? " — app chưa kiểm duyệt nên chỉ đăng được ở chế độ riêng tư" : "") : null,
      h("table", { class: "ct" }, ...rows),
      h("p", { class: "sub" }, "Giờ theo " + p.timezone + ". TikTok không có hẹn giờ: tới giờ Xưởng video tự đăng — ",
        h("b", {}, "máy phải bật và Xưởng video phải đang mở"), ". Lỡ giờ quá " + p.max_late_hours + " giờ thì Short được dời sang khung giờ kế tiếp. ",
        "Nhãn nội dung AI (is_aigc) = " + p.defaults.is_aigc + "."),
      cap ? h("details", {}, h("summary", { class: "sub" }, "Caption sẽ dùng (Short " + cap.id + ")"), h("pre", { class: "pub-desc" }, cap.caption)) : null,
      h("p", { class: "sub" }, "Khi đăng, bạn đồng ý với Xác nhận sử dụng nhạc của TikTok (Music Usage Confirmation).")].filter(Boolean));
    okb.disabled = !!warns.length || !seen.checked || !privacy.value;
  };
  let timer = null;
  const refresh = () => { clearTimeout(timer); when.disabled = now.checked; timer = setTimeout(async () => {
    try { plan = await getPlan(now.checked ? "" : when.value); draw(); } catch (e) { toast(e.message, true); } }, 250); };
  when.addEventListener("change", refresh); now.addEventListener("change", draw);
  seen.addEventListener("change", draw); privacy.addEventListener("change", draw);
  modal("🎵 Đăng Shorts lên TikTok", [
    h("label", { class: "f" }, h("span", {}, "Giờ đăng Short đầu tiên (các Short sau tự xếp vào khung giờ TikTok kế tiếp)"), when),
    h("label", { style: "display:flex;gap:6px;align-items:center;cursor:pointer;margin-bottom:8px" }, now, "Đăng ngay bây giờ"),
    h("label", { class: "f" }, h("span", {}, "Ai được xem"), privacy),
    h("div", { style: "display:flex;gap:16px;flex-wrap:wrap;margin:6px 0 10px" }, cmL, duL, stL),
    box,
    h("label", { style: "display:flex;gap:6px;align-items:center;cursor:pointer;margin-top:10px" }, seen, h("b", {}, "Tôi đã xem lại các Short và muốn đăng lên TikTok theo kế hoạch này"))],
    "🎵 Xếp lịch đăng TikTok", async () => {
      if (okb.disabled) return false;
      return (await run("tiktok_queue", { privacy: privacy.value, now: now.checked, at: now.checked ? "" : when.value.replace("T", " "),
        disable_comment: !cm.checked, disable_duet: !du.checked, disable_stitch: !stc.checked, confirm: true })) ? undefined : false;
    }, "wide");
  const okb = $(".modal .acts .btn.primary");
  draw();
}

// ---- hẹn giờ đăng YouTube (upload.py: riêng tư + publishAt, YouTube tự công khai đúng giờ)
async function publishDialog() {
  const ep = CUR;
  const getPlan = (at, priv) => api("/api/episode/" + encodeURIComponent(ep) + "/publish-plan?" + new URLSearchParams({ at: at || "", private: priv ? "1" : "" }));
  let plan;
  try { plan = await getPlan(); } catch (e) { return toast(e.message, true); }
  const when = h("input", { type: "datetime-local", id: "pubAt", value: (plan.long.at || "").replace(" ", "T"), step: 60 });
  const priv = h("input", { type: "checkbox", id: "pubPriv" });
  const seen = h("input", { type: "checkbox", id: "pubSeen" });
  const box = h("div", { class: "pubplan" });
  const dt = (x) => { if (!x) return "riêng tư, chưa hẹn giờ"; const d = new Date(x.replace(" ", "T"));
    return ["CN", "T2", "T3", "T4", "T5", "T6", "T7"][d.getDay()] + " " + x.slice(8, 10) + "/" + x.slice(5, 7) + "/" + x.slice(0, 4) + " " + x.slice(11); };
  const row = (label, title, it) => h("tr", {}, h("td", {}, h("b", {}, label)), h("td", {}, title),
    h("td", { class: "when" }, it.done ? h("span", { class: "badge st-scheduled" }, "đã upload") : it.missing ? h("span", { class: "badge b-warn" }, "thiếu file") : dt(it.at)));
  const draw = () => {
    const p = plan, warns = [...p.blockers];
    if (!p.has_secret) warns.push("Chưa kết nối YouTube: thiếu .secrets/client_secret.json — làm theo README mục 5 (một lần).");
    if (p.nothing_left) warns.push("Video dài và các Shorts đều đã upload rồi.");
    box.replaceChildren(...[
      ...warns.map((w) => h("p", { class: "pub-warn" }, "⚠ " + w)),
      p.channel.multi || p.channel.account ? h("p", {}, "Kênh: ", h("b", {}, p.channel.name), " → YouTube: ",
        p.channel.account ? h("b", {}, p.channel.account.title) : h("span", { class: "sub" }, "chưa biết — lần đăng đầu chỉ đăng nhập và ghi nhận kênh YouTube, chưa upload; xem đúng kênh rồi bấm đăng lại")) : null,
      h("table", { class: "ct" }, row("Video dài", p.long.title + " · " + fmt(p.long.duration), p.long),
        ...p.shorts.map((sh) => row("Short " + sh.id, sh.title, sh))),
      h("p", { class: "sub" }, "Giờ theo " + p.timezone + ". Video ở chế độ riêng tư và YouTube tự công khai đúng giờ — máy không cần bật lúc đó. ",
        "Kèm " + (p.thumbnail ? "thumbnail, " : "") + "phụ đề, chương" + (p.flags.playlist_id ? ", thêm vào playlist" : "") + ". ",
        "made_for_kids = " + p.flags.made_for_kids + " · nội dung AI trông như thật = " + p.flags.contains_synthetic_media + "."),
      p.has_secret && !p.has_token ? h("p", { class: "sub" }, "Lần đầu: trình duyệt sẽ mở trang đăng nhập Google — chọn tài khoản và ĐÚNG kênh YouTube " + (p.channel.multi ? "“" + p.channel.name + "” " : "") + "rồi cho phép.") : null,
      h("details", {}, h("summary", { class: "sub" }, "Mô tả video dài sẽ dùng"), h("pre", { class: "pub-desc" }, p.description))].filter(Boolean));
    ok.disabled = !!warns.length || !seen.checked;
  };
  let timer = null;
  const refresh = () => { clearTimeout(timer); when.disabled = priv.checked; timer = setTimeout(async () => {
    try { plan = await getPlan(when.value, priv.checked); draw(); } catch (e) { toast(e.message, true); } }, 250); };
  when.addEventListener("change", refresh); priv.addEventListener("change", refresh); seen.addEventListener("change", draw);
  modal("📤 Hẹn giờ đăng YouTube", [
    h("label", { class: "f" }, h("span", {}, "Giờ đăng video dài (Shorts tự xếp vào các khung giờ Shorts kế tiếp)"), when),
    h("label", { style: "display:flex;gap:6px;align-items:center;cursor:pointer;margin-bottom:8px" }, priv, "Chỉ upload ở chế độ riêng tư, chưa hẹn giờ"),
    box,
    h("label", { style: "display:flex;gap:6px;align-items:center;cursor:pointer;margin-top:10px" }, seen, h("b", {}, "Tôi đã xem lại video và muốn đăng theo kế hoạch này"))],
    "📤 Upload & hẹn giờ", async () => {
      if (ok.disabled) return false;
      return (await run("publish", { at: priv.checked ? "" : when.value.replace("T", " "), private: priv.checked, confirm: true })) ? undefined : false;
    }, "wide");
  const ok = $(".modal .acts .btn.primary");
  draw();
}

// ---- đánh dấu đã đăng (chủ kênh tự upload tay trên YouTube Studio)
function pubLinks(pub) {
  const item = (label, x) => x && h("span", {}, label, ": ",
    x.url ? h("a", { href: x.url, target: "_blank", rel: "noopener" }, x.url) : "đã đăng (chưa có link)",
    x.publishAt ? " · " + String(x.publishAt).slice(0, 16).replace("T", " ") : "");
  const parts = [item("Video dài", pub.long), ...Object.entries(pub.shorts || {}).map(([id, x]) => item("Short " + id, x))].filter(Boolean);
  return h("span", { style: "display:flex;flex-direction:column;gap:2px" }, ...parts);
}
function publishedDialog() {
  const pub = D.published || { long: null, shorts: {} };
  const fresh = D.summary.status !== "published";
  const row = (key, label, cur) => {
    const on = h("input", { type: "checkbox", checked: fresh ? key === "long" || !!cur : !!cur, "data-k": key, class: "pubOn" });
    const link = h("input", { type: "text", "data-k": key, class: "pubLink", placeholder: "Link YouTube (tuỳ chọn)", value: (cur && cur.url) || "" });
    return h("div", { style: "display:flex;flex-direction:column;gap:4px;margin-bottom:10px" },
      h("label", { style: "display:flex;gap:6px;align-items:center;cursor:pointer" }, on, h("b", {}, label)), link);
  };
  const today = new Date().toLocaleDateString("sv-SE");
  modal("✓ Đánh dấu đã đăng YouTube", [
    h("p", { class: "sub" }, "Tick những video bạn đã tự upload. Dán link để lưu vào published.json (không bắt buộc). Trang này không upload gì."),
    row("long", "Video dài — " + (S.title || D.summary.dir), pub.long),
    ...(S.shorts || []).map((sh) => row(String(sh.id), "Short " + sh.id + (sh.title ? " — " + sh.title : ""), (pub.shorts || {})[sh.id])),
    h("label", { class: "f" }, h("span", {}, "Ngày đăng"), h("input", { type: "date", id: "pubDate", value: ((pub.long || {}).publishAt || today).slice(0, 10) }))],
    "Lưu — Đã đăng", async () => {
      const m = $(".modal"), get = (k) => ({ on: m.querySelector(`.pubOn[data-k="${k}"]`).checked, link: m.querySelector(`.pubLink[data-k="${k}"]`).value });
      const shorts = Object.fromEntries((S.shorts || []).map((sh) => [String(sh.id), get(String(sh.id))]));
      try {
        await api("/api/episode/" + encodeURIComponent(CUR) + "/published", { long: get("long"), shorts, date: $("#pubDate").value });
        toast("Đã chuyển sang: " + ST_VI.published); await loadEpisodes(); await loadDetail();
      } catch (e) { toast(e.message, true); return false; }
    });
}
async function unpublish() {
  if (!confirm("Bỏ đánh dấu đã đăng? Tập về lại 'Đã render' và xoá published.json (video trên YouTube không bị ảnh hưởng).")) return;
  try { await api("/api/episode/" + encodeURIComponent(CUR) + "/unpublish", {}); toast("Đã về: " + ST_VI.rendered); await loadEpisodes(); await loadDetail(); }
  catch (e) { toast(e.message, true); }
}

function askBox() {
  const ta = h("textarea", { placeholder: "Nhờ Claude… vd: “Cảnh 03 chữ hơi nhỏ, làm to hơn rồi render lại cảnh đó” hoặc “Viết lại hook cho cuốn hơn”", id: "askTa",
    onkeydown: (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) send(); } });
  const send = () => {
    if (!ta.value.trim()) return;
    if (dirty) return toast("Lưu kịch bản trước khi nhờ Claude (để không ghi đè lẫn nhau)", true);
    run("claude_ask", { message: ta.value }).then((ok) => ok && (ta.value = ""));
  };
  return h("div", { class: "ask" }, ta, h("button", { class: "btn claude", onclick: send, title: "Ctrl+Enter" }, "✦ Gửi"));
}

function toolBar() {
  const b = (label, action, opts, title) => h("button", { class: "btn sm", title: queueTip(action, CUR, title), onclick: () => run(action, opts) }, waitMark(action, CUR) + label);
  return h("div", { class: "tools" },
    h("span", { class: "sub" }, "Tự chạy:"),
    b("Kiểm tra kịch bản", "check"),
    h("span", { class: "sep" }),
    b("Tạo giọng đọc", "voice", {}, "voice.py — chạy lại mỗi khi sửa lời đọc"),
    b("Kịch bản thu âm", "record_sheet", {}, "Tạo voice/KICH_BAN_THU_AM.md để bạn tự thu giọng"),
    h("span", { class: "sep" }),
    b("Render xem nhanh", "render_preview", {}, "Nửa độ phân giải, 15 fps → output/preview/"),
    b("Render bản cuối", "render_full", {}, "Chất lượng đầy đủ → output/"),
    b("Thumbnail", "thumb"),
    h("span", { class: "sep" }),
    b("Ảnh tổng quan", "overview"),
    b("Ảnh tổng quan (dọc)", "overview", { portrait: true }),
    h("span", { class: "sep" }),
    h("button", { class: "btn sm", title: "Tải kịch bản về máy để dùng với công cụ khác (tạo video AI, CapCut, thu âm…)", onclick: exportDialog }, "⬇ Tải kịch bản"));
}

// ---- tải kịch bản (tools/export_script.py)
const EXPORT_FMTS = [
  ["md", "Markdown đầy đủ (.md)", "Thông tin tập, từng cảnh có thời điểm + lời đọc + mô tả hình, Shorts, nguồn. Hợp để dán vào công cụ AI tạo video."],
  ["txt", "Chỉ lời đọc (.txt)", "Mỗi cảnh một đoạn, không dấu [[cue]] — để thu âm, đọc bằng công cụ giọng nói khác, làm phụ đề."],
  ["csv", "Bảng theo cảnh (.csv)", "Cảnh · chương · bắt đầu · thời lượng · lời đọc · hình ảnh. Mở được bằng Excel / Google Sheets."],
  ["json", "script.json gốc (.json)", "Nguyên bản, giữ cả cue và mọi trường — cho công cụ đọc được JSON."],
];
function exportDialog() {
  const opts = EXPORT_FMTS.map(([k, label, desc], i) => h("label", { style: "display:flex;gap:10px;align-items:flex-start;padding:8px 0;cursor:pointer" },
    h("input", { type: "radio", name: "expFmt", value: k, checked: i === 0, style: "margin-top:3px" }),
    h("span", {}, h("b", {}, label), h("br"), h("span", { class: "sub" }, desc))));
  modal("⬇ Tải kịch bản", [
    h("p", { class: "sub" }, "Tải kịch bản đã lưu của tập này về máy. Thời lượng lấy từ giọng đọc đã tạo, chưa tạo thì là ước lượng."),
    dirty ? h("p", { style: "color:var(--warn)" }, "Có thay đổi chưa lưu — file tải về chỉ chứa bản đã lưu. Bấm Lưu trước nếu muốn có thay đổi mới.") : null,
    ...opts],
    "Tải về", () => {
      const fmt = ($(".modal input[name=expFmt]:checked") || {}).value || "md";
      const a = h("a", { href: "/api/episode/" + encodeURIComponent(CUR) + "/export?fmt=" + fmt, download: "" });
      document.body.append(a); a.click(); a.remove();
      toast("Đang tải kịch bản (" + fmt + ")");
    });
}
