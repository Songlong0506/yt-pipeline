// 📅 Lịch đăng.
// ------------------------------------------------------------------ lịch đăng
// Lịch YouTube (published.json) + TikTok (tiktok.json) + khung giờ trống + DỰ KIẾN nếu đăng lần lượt các tập chưa upload
// (đã render → đã duyệt → nháp) theo đúng cách upload.py chọn giờ — xem calendar_data() trong studio.py.
// Chỉ để xem/lên kế hoạch: không hẹn giờ hay đăng gì ở đây.
const CAL_KEY = "studio.cal";
let CALOPT = { proj: true, free: true, tt: true };
try { Object.assign(CALOPT, JSON.parse(localStorage.getItem(CAL_KEY) || "{}")); } catch (e) { /* bỏ qua */ }
const WD_VI = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"];
const SPEC_VI = { Mon: "T2", Tue: "T3", Wed: "T4", Thu: "T5", Fri: "T6", Sat: "T7", Sun: "CN" };
const ymd = (d) => d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
const parseYmd = (s) => { const [y, m, d] = s.split("-").map(Number); return new Date(y, m - 1, d); };
const dayLabel = (s) => WD_VI[(parseYmd(s).getDay() + 6) % 7] + " " + s.slice(8, 10) + "/" + s.slice(5, 7);
// chuỗi ISO từ máy chủ đã theo giờ kênh (vd +07:00) → cắt chuỗi, không đổi múi giờ trình duyệt
const slotLabel = (iso) => iso ? dayLabel(iso.slice(0, 10)) + " " + iso.slice(11, 16) : "—";
const ST_EV = { published: "đã đăng", scheduled: "đã hẹn giờ", projected: "dự kiến", queued: "chờ tới giờ", posting: "đang đăng",
  processing: "đang xử lý", posted: "đã đăng", failed: "lỗi" };

async function showCalendar() {
  if (VIEW === "episode" && dirty && !confirm("Kịch bản đang sửa chưa lưu. Bỏ thay đổi?")) return;
  VIEW = "calendar"; CUR = null; dirty = false;
  history.replaceState(null, "", "#calendar");
  renderNav();
  if (CAL) renderCalendar();
  await loadCalendar();
}
async function loadCalendar() {
  try { CAL = await api("/api/calendar"); } catch (e) { return toast(e.message, true); }
  if (!CAL_MONTH) CAL_MONTH = CAL.today.slice(0, 7);
  const up = CAL.events.filter((e) => e.platform === "yt" && e.state === "scheduled").length;
  $("#calN").replaceChildren(up ? h("span", { class: "badge st-scheduled", title: up + " video YouTube đã hẹn giờ, chưa công khai" }, up) : "");
  if (VIEW === "calendar") renderCalendar();
}
function calItems() {
  const items = CAL.events.filter((e) => CALOPT.tt || e.platform !== "tt");
  if (CALOPT.proj) items.push(...CAL.projected);
  // khung trống: khi bật Dự kiến thì khung đã được dự kiến lấp không vẽ thêm
  if (CALOPT.free) items.push(...CAL.free.filter((f) => !(CALOPT.proj && f.filled)).map((f) => ({ ...f, state: "free" })));
  const by = {};
  for (const it of items) (by[it.date] = by[it.date] || []).push(it);
  for (const k in by) by[k].sort((a, b) => (a.time || "").localeCompare(b.time || "") || (a.platform === "tt") - (b.platform === "tt"));
  return by;
}
function evChip(it) {
  if (it.state === "free") {
    const long = it.kind === "long";
    return h("div", { class: "ev free " + it.kind, title: (long ? "Khung video dài" : "Khung Short") + " còn trống — " + dayLabel(it.date) + " " + it.time },
      h("span", { class: "k" }, long ? "▶" : "▮"), h("span", { class: "tm" }, it.time), h("span", { class: "tx" }, "trống"));
  }
  const tt = it.platform === "tt", long = it.kind === "long";
  const what = (long ? "Video dài" : "Short " + (it.short || "")) + (tt ? " · TikTok" : " · YouTube") + " · " + (ST_EV[it.state] || it.state) + (it.manual ? " (đánh dấu tay)" : "");
  const tip = [what, it.title, long ? "" : "Tập: " + it.ep_title,
    it.state === "projected" ? "Tập đang ở: " + ST_VI[it.ep_status] + " — chưa upload, giờ thật chọn lúc 📤 Hẹn giờ đăng" : ""].filter(Boolean).join("\n");
  const cls = "ev " + (tt ? "tt " : "") + it.state + (it.state === "projected" ? " " + it.ep_status : "");
  return h("button", { class: cls, title: tip, onclick: () => select(it.ep) },
    h("span", { class: "k" }, tt ? "♪" : long ? "▶" : "▮"), it.time ? h("span", { class: "tm" }, it.time) : null,
    h("span", { class: "tx" }, long ? it.ep_title : it.title));
}
function calHint() {
  const C = CAL, n = C.counts, g = C.gap;
  const days = g.rendered ? Math.round((parseYmd(g.rendered.slice(0, 10)) - parseYmd(C.today)) / 86400000) : null;
  const tone = days == null ? "" : days <= 3 ? "" : days <= 10 ? "warn" : "ok";
  const need = C.schedule.long.length * C.shorts_per_long;
  const extra = [];
  if (n.approved) extra.push(h("li", {}, "Dựng thêm ", h("b", {}, n.approved + " tập đã duyệt"), " → kín tới ", h("b", {}, slotLabel(g.approved)), "."));
  if (n.draft) extra.push(h("li", {}, "Duyệt và dựng cả ", h("b", {}, n.draft + " nháp"), " → kín tới ", h("b", {}, slotLabel(g.draft)), "."));
  if (C.schedule.shorts.length < need) extra.push(h("li", {}, "Mỗi tuần " + C.schedule.long.length + " video dài × " + C.shorts_per_long + " Short = cần " + need +
    " khung Short, nhưng schedule.shorts chỉ có " + C.schedule.shorts.length + " — Short sẽ lùi ngày càng xa video dài của nó."));
  return h("div", { class: "card cal-hint " + tone },
    h("div", {}, "Video dài kín lịch tới ", h("b", {}, slotLabel(g.rendered)), days != null ? " (còn " + days + " ngày)" : "",
      " nếu đăng hết ", h("b", {}, n.rendered + " tập đã render"), " đang chờ. Tập kế tiếp cần ",
      h("b", {}, "render xong và upload trước " + slotLabel(g.rendered)), " (đệm tối thiểu " + C.min_lead_hours + " giờ)."),
    extra.length ? h("ul", {}, extra) : null);
}
function calSide() {
  const C = CAL, firstLong = {};
  for (const p of C.projected) if (p.kind === "long") firstLong[p.ep] = p.date;
  const specs = (arr) => arr.map((s) => { const [d, t] = s.split(" "); return (SPEC_VI[d] || d) + " " + t; }).join(", ");
  return h("div", { class: "cal-side" },
    h("div", { class: "card" }, h("h3", {}, "Kho chờ đăng (theo thứ tự dự kiến)"),
      C.pipeline.length ? C.pipeline.map((p) => h("div", { class: "pl", onclick: () => select(p.ep), title: p.ep_title + "\n" + p.ep },
        badge(p.ep_status), h("span", { class: "t" }, p.ep_title),
        h("span", { class: "w" }, firstLong[p.ep] ? dayLabel(firstLong[p.ep]) : "> " + C.weeks + " tuần")))
        : h("div", { class: "sub" }, "Không còn tập nào chờ — nên viết nháp tập mới.")),
    h("div", { class: "card" }, h("h3", {}, "Khung giờ (channel.yaml)"),
      h("div", { class: "rule" }, "▶ Video dài: " + specs(C.schedule.long), h("br"), "▮ Short: " + specs(C.schedule.shorts), h("br"),
        "♪ TikTok: " + specs(C.schedule.tiktok), h("br"),
        "Giờ " + C.timezone + ". Dự kiến chỉ để lên kế hoạch — giờ thật do bước 📤 Hẹn giờ đăng chọn lúc upload.")));
}
function renderCalendar() {
  const C = CAL;
  const [y, m] = CAL_MONTH.split("-").map(Number);
  const first = new Date(y, m - 1, 1), lead = (first.getDay() + 6) % 7;
  const cells = Math.ceil((lead + new Date(y, m, 0).getDate()) / 7) * 7;
  const by = calItems();
  const go = (delta) => { CAL_MONTH = ymd(new Date(y, m - 1 + delta, 1)).slice(0, 7); renderCalendar(); };
  const opt = (k, label) => h("label", { class: "chk" }, h("input", { type: "checkbox", checked: CALOPT[k],
    onchange: (e) => { CALOPT[k] = e.target.checked; try { localStorage.setItem(CAL_KEY, JSON.stringify(CALOPT)); } catch (er) { /* bỏ qua */ } renderCalendar(); } }), label);
  const grid = h("div", { class: "cal" }, WD_VI.map((w) => h("div", { class: "wd" }, w)),
    Array.from({ length: cells }, (_, i) => {
      const d = new Date(y, m - 1, 1 - lead + i), key = ymd(d);
      const cls = "day" + (d.getMonth() !== m - 1 ? " out" : "") + (key === C.today ? " today" : "") + (key < C.today ? " past" : "");
      return h("div", { class: cls }, h("div", { class: "dn" }, d.getDate()), (by[key] || []).map(evChip));
    }));
  const keys = Object.keys(by).filter((k) => k.startsWith(CAL_MONTH)).sort();
  const agenda = h("div", { class: "agenda" }, keys.length ? keys.flatMap((k) => [
    h("div", { class: "ad" + (k === C.today ? " today" : "") }, dayLabel(k) + (k === C.today ? " · hôm nay" : "")), ...by[k].map(evChip)])
    : h("div", { class: "empty" }, "Tháng này chưa có gì."));
  $("#main").replaceChildren(
    h("div", { class: "list-h" }, h("div", {}, h("h1", {}, "📅 Lịch đăng"),
      h("div", { class: "sub" }, "Video đã đăng, đã hẹn giờ trên YouTube và Short TikTok — kèm dự kiến nếu đăng lần lượt các tập đang chờ, để biết khi nào cần làm tập mới. Bấm một mục để mở tập."))),
    calHint(),
    h("div", { class: "cal-bar" },
      h("button", { class: "btn sm", onclick: () => go(-1), title: "Tháng trước" }, "‹"), h("span", { class: "m" }, "Tháng " + m + "/" + y),
      h("button", { class: "btn sm", onclick: () => go(1), title: "Tháng sau" }, "›"),
      h("button", { class: "btn sm", onclick: () => { CAL_MONTH = C.today.slice(0, 7); renderCalendar(); } }, "Hôm nay"),
      h("button", { class: "btn sm ghost", title: "Tải lại", onclick: loadCalendar }, "↻"),
      h("span", { class: "grow" }), opt("proj", "Dự kiến"), opt("free", "Khung trống"), opt("tt", "TikTok")),
    h("div", { class: "cal-legend" },
      h("span", {}, h("i", { style: "background:var(--ok)" }), "Đã đăng"),
      h("span", {}, h("i", { style: "background:var(--acc3)" }), "Đã hẹn giờ"),
      h("span", {}, h("i", { style: "border:1px dashed var(--acc)" }), "Dự kiến (đã render/duyệt)"),
      h("span", {}, h("i", { style: "border:1px dashed var(--dim)" }), "Dự kiến (nháp)"),
      h("span", {}, h("i", { style: "background:var(--acc2)" }), "TikTok"),
      h("span", {}, h("i", { style: "border:1px dashed var(--warn)" }), "Khung dài trống"),
      h("span", {}, "▶ dài · ▮ Short · ♪ TikTok")),
    h("div", { class: "cal-wrap" }, h("div", {}, grid, agenda), calSide()));
}
