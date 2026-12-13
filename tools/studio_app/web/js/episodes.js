// Danh sách tập (thanh bên + bảng lọc/sắp xếp), màn hình chào, khung màn hình một tập.
// ------------------------------------------------------------------ danh sách tập
async function loadEpisodes() {
  const d = await api("/api/episodes");
  EPS = d.episodes;
  CHANNELS = d.channels || [];
  if (d.channel_id && d.channel_id !== CHANNEL) { CHANNEL = d.channel_id; saveChannel(); }    // kênh đã nhớ không còn → máy chủ trả kênh gốc
  renderChannels(d.channel);
  VOICE = { name: d.voice_backend, label: d.voice_label || d.voice_backend };
  if (d.style) STYLE = d.style;
  RESUME = d.resume || RESUME;
  QUEUE = d.queue || QUEUE;
  PARALLEL = d.parallel || PARALLEL;
  if (d.engine) ENGINE = d.engine;
  renderEngine();
  renderNav();
  if (VIEW === "list") renderList();
}
const chName = (id) => (CHANNELS.find((c) => c.id === id) || {}).name || id;
const multiCh = () => CHANNELS.length > 1;
function saveChannel() { try { localStorage.setItem("studio.channel", CHANNEL); } catch (e) { /* bỏ qua */ } }
function renderChannels(name) {
  const sel = $("#chSel");
  sel.replaceChildren(...CHANNELS.map((c) => h("option", { value: c.id, selected: c.id === CHANNEL }, c.name)),
    h("option", { value: "__new" }, "＋ Thêm kênh…"));
  sel.value = CHANNEL;
  sel.style.display = "";
  $("#ch").textContent = "";
  document.title = (multiCh() && name ? name + " · " : "") + "Xưởng video";
}
async function switchChannel(id) {
  if (id === "__new") { $("#chSel").value = CHANNEL; return newChannelDialog(); }
  if (id === CHANNEL) return;
  if (VIEW === "episode" && dirty && !confirm("Kịch bản đang sửa chưa lưu. Bỏ thay đổi?")) { $("#chSel").value = CHANNEL; return; }
  CHANNEL = id; saveChannel();
  dirty = false; CUR = null; D = null; IDEAS = null; CAL = null; PICKED = new Set();
  try { await loadEpisodes(); } catch (e) { return toast(e.message, true); }
  if (VIEW === "episode") showList();
  else if (VIEW === "ideas") showIdeas();
  else if (VIEW === "calendar") showCalendar();
  if (VIEW !== "ideas") loadIdeas();      // số chủ đề mới trên nút 💡 là của kênh vừa chọn
  toast("Đang làm việc với kênh: " + chName(CHANNEL));
}
function newChannelDialog() {
  modal("＋ Thêm kênh YouTube", [
    h("p", { class: "sub" }, "Mỗi kênh có cấu hình (ngách, khán giả, giọng văn, lịch đăng), ngân hàng ý tưởng, lịch hẹn và tài khoản đăng ",
      "(YouTube, TikTok) riêng. Giọng đọc, nhạc, cài đặt render lấy từ kênh gốc — muốn khác thì sửa file cấu hình của kênh."),
    h("label", { class: "f" }, h("span", {}, "Tên kênh"), h("input", { type: "text", id: "ncName", placeholder: "vd Tin công nghệ 60 giây",
      oninput: (e) => { const el = $("#ncId"); if (!el.dataset.touched) el.value = fold(e.target.value).replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 40); } })),
    h("label", { class: "f" }, h("span", {}, "Mã kênh (chữ thường không dấu, gạch ngang — dùng trong lệnh --channel)"),
      h("input", { type: "text", id: "ncId", placeholder: "vd thoi-su", oninput: (e) => { e.target.dataset.touched = 1; } })),
    h("label", { class: "f" }, h("span", {}, "Kênh nói về gì (ngách)"), h("input", { type: "text", id: "ncNiche", placeholder: "vd Tin công nghệ trong tuần, giải thích ngắn gọn" })),
    h("label", { class: "f" }, h("span", {}, "Khán giả"), h("input", { type: "text", id: "ncAud", placeholder: "vd Người đi làm muốn nắm nhanh tin công nghệ" })),
    h("p", { class: "sub" }, "Sau khi tạo: sửa channels/<mã>/channel.yaml để thêm từ khoá gốc (ideas.seeds), nguồn tin, lịch đăng, hashtag. ",
      "Lần đăng YouTube đầu tiên của kênh, trình duyệt mở để đăng nhập — chọn đúng kênh YouTube đó.")],
    "Tạo kênh", async () => {
      try {
        const r = await api("/api/channels/new", { id: $("#ncId").value.trim(), name: $("#ncName").value.trim(),
          niche: $("#ncNiche").value.trim(), audience: $("#ncAud").value.trim() });
        CHANNELS = r.channels;
        await switchChannel(r.channel.id);
        toast("Đã tạo kênh " + r.channel.name + " — cấu hình ở " + r.channel.file);
      } catch (e) { toast(e.message, true); return false; }
    });
}
function renderNav() {
  $("#main").classList.toggle("wide", VIEW === "list" || VIEW === "calendar" || VIEW === "eval" || VIEW === "models" || VIEW === "runs");
  $("#listEntry").classList.toggle("sel", VIEW === "list" || VIEW === "episode");
  $("#ideasEntry").classList.toggle("sel", VIEW === "ideas");
  $("#costsEntry").classList.toggle("sel", VIEW === "costs");
  $("#evalsEntry").classList.toggle("sel", VIEW === "evals" || VIEW === "eval");
  $("#calEntry").classList.toggle("sel", VIEW === "calendar");
  $("#logsEntry").classList.toggle("sel", VIEW === "logs");
  $("#modelsEntry").classList.toggle("sel", VIEW === "models");
  $("#runsEntry").classList.toggle("sel", VIEW === "runs");
  $("#epsN").replaceChildren(EPS.length ? h("span", { class: "badge st-draft" }, EPS.length) : "");
}

// ------------------------------------------------------------------ trang danh sách tập (bảng: lọc, sắp xếp, phân trang)
const LIST_KEY = "studio.list";
let LIST = { q: "", st: "", need: false, sort: "dir", desc: true, page: 1, per: 20 };
try { Object.assign(LIST, JSON.parse(localStorage.getItem(LIST_KEY) || "{}"), { q: "", page: 1 }); } catch (e) { /* không có localStorage */ }
const saveList = () => { try { localStorage.setItem(LIST_KEY, JSON.stringify({ st: LIST.st, need: LIST.need, sort: LIST.sort, desc: LIST.desc, per: LIST.per })); } catch (e) { /* bỏ qua */ } };
const needsWork = (e) => !!(e.todo || e.voice === "stale" || resumeOf(e.dir).length);
const fold = (t) => (t || "").normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase();
const ago = (ts) => ts ? new Date(ts * 1000).toLocaleDateString("vi-VN", { day: "2-digit", month: "2-digit", year: "numeric" }) : "";

async function showList() {
  if (VIEW === "episode" && dirty && !confirm("Kịch bản đang sửa chưa lưu. Bỏ thay đổi?")) return;
  VIEW = "list"; CUR = null; dirty = false;
  history.replaceState(null, "", "#episodes");
  renderNav();
  renderList();
}
function filteredEps(ignoreStatus) {
  const q = fold(LIST.q.trim());
  return EPS.filter((e) => (ignoreStatus || !LIST.st || e.status === LIST.st) && (!LIST.need || needsWork(e))
    && (!q || fold(e.title + " " + e.dir).includes(q)));
}
function renderList() {
  if (!EPS.length) return renderWelcome();
  const focused = document.activeElement && document.activeElement.id === "epQ";
  const base = filteredEps(true);
  const chip = (st, label) => h("button", { class: LIST.st === st ? "on" : "", onclick: () => { LIST.st = st; LIST.page = 1; saveList(); renderList(); } },
    label, " ", h("b", {}, st ? base.filter((e) => e.status === st).length : base.length));
  const q = h("input", { type: "search", id: "epQ", value: LIST.q, placeholder: "Tìm theo tên tập hoặc thư mục…",
    oninput: (ev) => { LIST.q = ev.target.value; LIST.page = 1; renderList(); } });
  $("#main").replaceChildren(
    h("div", { class: "list-h" },
      h("div", {}, h("h1", {}, "Các tập"), h("div", { class: "sub" }, EPS.length + " tập · bấm vào một dòng để mở · chi phí từng tập xem ở trang 💰 Chi phí")),
      h("button", { class: "btn", onclick: newDialog }, "+ Tập mới")),
    h("div", { class: "filters" }, q,
      h("label", { class: "chk", title: "Còn TODO, giọng đọc cũ hoặc phiên Claude dở dang" },
        h("input", { type: "checkbox", checked: LIST.need, onchange: (ev) => { LIST.need = ev.target.checked; LIST.page = 1; saveList(); renderList(); } }), "Chỉ tập cần xử lý")),
    h("div", { class: "filters st-chips" }, chip("", "Tất cả"), STATUSES.map((st) => chip(st, ST_VI[st]))),
    epTable());
  if (focused) { q.focus(); q.setSelectionRange(q.value.length, q.value.length); }
}
function epTable() {
  // chi phí từng tập nằm ở trang Chi phí (costEpTable)
  const KEY = { dir: (e) => e.dir, title: (e) => fold(e.title || e.dir), status: (e) => STATUSES.indexOf(e.status), est: (e) => e.est, mtime: (e) => e.mtime };
  if (!KEY[LIST.sort]) { LIST.sort = "dir"; LIST.desc = true; }   // cột sắp xếp cũ (chi phí) đã chuyển trang
  const key = KEY[LIST.sort];
  const rows = filteredEps().sort((a, b) => { const x = key(a), y = key(b); return (x < y ? -1 : x > y ? 1 : 0) * (LIST.desc ? -1 : 1); });
  const shown = pageRows(LIST, rows);
  const th = (k, label, cls = "") => h("th", { class: (cls + " sort").trim(), title: "Sắp xếp",
    onclick: () => { LIST.desc = LIST.sort === k ? !LIST.desc : k !== "title"; LIST.sort = k; saveList(); renderList(); } },
    label, LIST.sort === k ? (LIST.desc ? " ↓" : " ↑") : "");
  const table = h("div", { class: "card tblwrap" }, h("table", { class: "ct eps" },
    h("tr", {}, th("title", "Tập"), th("status", "Trạng thái"), h("th", { class: "n hide-m" }, "Cảnh"), h("th", { class: "n hide-m" }, "Shorts"),
      th("est", "Lời đọc", "n"), th("mtime", "Cập nhật", "n hide-m"),
      h("th", {}, "Cần xử lý")),
    shown.map((e) => h("tr", { class: "row", onclick: () => select(e.dir) },
      h("td", { class: "t" }, h("a", { href: "#" + e.dir, onclick: (ev) => { ev.preventDefault(); ev.stopPropagation(); select(e.dir); } }, e.title || e.dir),
        h("span", { class: "d" }, e.dir)),
      h("td", {}, badge(e.status)),
      h("td", { class: "n hide-m" }, e.scenes), h("td", { class: "n hide-m" }, e.shorts),
      h("td", { class: "n" }, fmt(e.est)), h("td", { class: "n hide-m" }, ago(e.mtime)),
      h("td", {}, h("div", { class: "flags" },
        e.todo ? h("span", { class: "badge b-warn" }, e.todo + " TODO") : null,
        e.voice === "stale" ? h("span", { class: "badge b-warn" }, "giọng cũ") : null,
        resumeOf(e.dir).length ? h("span", { class: "badge b-warn", title: "Claude bị ngắt giữa chừng — mở tập để tiếp tục" }, "↻ dở dang") : null))))));
  if (!rows.length) return h("div", { class: "empty" }, "Không có tập nào khớp bộ lọc.");
  return h("div", {}, table, pagerBar(LIST, rows.length, "tập", renderList, saveList));
}
// phân trang dùng chung (bảng Các tập, bảng chi phí Theo tập): st = { page, per }
function pageRows(st, rows) {
  const pages = Math.max(1, Math.ceil(rows.length / st.per));
  st.page = Math.min(Math.max(1, st.page), pages);
  return rows.slice((st.page - 1) * st.per, st.page * st.per);
}
function pagerBar(st, total, unit, rerender, save) {
  const pages = Math.max(1, Math.ceil(total / st.per));
  // nút trang: đầu, cuối và vài trang quanh trang hiện tại
  const nums = [...new Set([1, st.page - 1, st.page, st.page + 1, pages])].filter((n) => n >= 1 && n <= pages).sort((a, b) => a - b);
  const go = (n) => { st.page = n; rerender(); };
  return h("div", { class: "pager" },
    h("span", {}, (st.page - 1) * st.per + 1, "–", Math.min(total, st.page * st.per), " / ", total, " " + unit),
    h("span", { class: "grow" }),
    h("select", { onchange: (ev) => { st.per = +ev.target.value; st.page = 1; save(); rerender(); } },
      [10, 20, 50, 100].map((n) => h("option", { value: n, selected: n === st.per }, n + " / trang"))),
    h("button", { class: "btn sm", disabled: st.page <= 1, onclick: () => go(st.page - 1) }, "‹"),
    nums.flatMap((n, i) => [i && n - nums[i - 1] > 1 ? h("span", {}, "…") : null,
      h("button", { class: "btn sm" + (n === st.page ? " on" : ""), onclick: () => go(n) }, n)]),
    h("button", { class: "btn sm", disabled: st.page >= pages, onclick: () => go(st.page + 1) }, "›"));
}
async function select(dir, keepTab) {
  if (dir !== CUR && dirty && !confirm("Kịch bản đang sửa chưa lưu. Bỏ thay đổi?")) return;
  CUR = dir; dirty = false; VIEW = "episode";
  if (!keepTab) { tab = "script"; viewerScene = null; }
  history.replaceState(null, "", "#" + dir);
  renderNav();
  $("main").scrollTop = 0;
  await loadDetail();
}
async function loadDetail(keepEdits) {
  if (!CUR) return showList();
  try { D = await api("/api/episode/" + encodeURIComponent(CUR)); }
  catch (e) { CUR = null; toast(e.message, true); return showList(); }
  if (!keepEdits || !dirty) { S = structuredClone(D.script); dirty = false; }
  renderMain();
}

// ------------------------------------------------------------------ màn hình chào
function renderWelcome() {
  $("#main").replaceChildren(h("div", { class: "card welcome" },
    h("h1", {}, "Chào bạn 👋"),
    h("p", { class: "sub" }, "Chưa có tập nào — bắt đầu từ đây. Quy trình mỗi tập:"),
    h("ol", {},
      h("li", {}, h("b", {}, "Chọn chủ đề"), " — vào ", h("b", {}, "💡 Ý tưởng chủ đề"), ", bấm đề xuất: Claude đưa ra 10 chủ đề có chấm điểm, bạn chọn 1 để viết nháp."),
      h("li", {}, h("b", {}, "Viết nháp"), " — chọn chủ đề ở bước trên (tick nhiều chủ đề để viết song song); Claude nghiên cứu nguồn rồi viết kịch bản nháp."),
      h("li", {}, h("b", {}, "Bạn duyệt"), " — đọc, sửa lời đọc, xem phần ", h("b", {}, "★ Góc nhìn thực tế"), " (Claude viết sẵn, bạn thay bằng trải nghiệm thật nếu có), rồi bấm ", h("b", {}, "Duyệt"), "."),
      h("li", {}, h("b", {}, "Dựng video"), " — bấm ", h("b", {}, "✦ Claude dựng video"), " (giọng đọc → cảnh hoạt hình → tự soát → render + Shorts + thumbnail)."),
      h("li", {}, h("b", {}, "Bạn xem"), " — tab ", h("b", {}, "Video & ảnh"), ". Cần sửa gì thì gõ vào ô ", h("b", {}, "Nhờ Claude"), "."),
      h("li", {}, h("b", {}, "Đăng"), " — bấm ", h("b", {}, "📤 Hẹn giờ đăng YouTube"), ": chọn giờ, xem kế hoạch, xác nhận (cần kết nối YouTube một lần — README mục 5). Hoặc tự upload trên YouTube Studio rồi bấm ", h("b", {}, "✓ Đánh dấu đã đăng"), ". Shorts lên TikTok: bấm ", h("b", {}, "🎵 Đăng TikTok"), " (README mục 5b; Xưởng video phải đang mở lúc tới giờ).")),
    h("p", { class: "sub" }, "Mọi việc đang chạy và đang chờ nằm ở tab 📊 Bảng việc. Claude làm được vài việc song song (vd viết nháp nhiều chủ đề cùng lúc — tick chọn trong 💡 Ý tưởng); render, tạo giọng… chạy từng lệnh một.")));
}

// ------------------------------------------------------------------ màn hình tập
function renderMain() {
  const sm = D.summary, st = sm.status, si = STATUSES.indexOf(st);
  const steps = h("div", { class: "steps" }, STATUSES.map((s, i) =>
    h("div", { class: "step" + (i < si ? " done" : i === si ? " cur" : "") }, h("div", { class: "c" }, i < si ? "✓" : i + 1), ST_VI[s])));
  const tabs = h("div", { class: "tabs" }, [["script", "Kịch bản"], ["media", "Video & ảnh"], ["viewer", "Xem thử cảnh"], ["notes", "Ghi chú nghiên cứu"]]
    .map(([k, l]) => h("button", { class: "tab" + (tab === k ? " on" : ""), onclick: () => { tab = k; renderMain(); } }, l)));
  const body = { script: renderScript, media: renderMedia, viewer: renderViewer, notes: renderNotes }[tab]();
  $("#main").replaceChildren(
    h("div", { class: "crumb" }, h("a", { href: "#episodes", onclick: (ev) => { ev.preventDefault(); showList(); } }, "← Các tập")),
    h("h1", {}, S.title || sm.dir),
    h("div", { class: "sub" }, sm.dir, " · ", sm.scenes, " cảnh · ", sm.shorts, " Shorts · lời đọc ≈ ", fmt(sm.est),
      " · ", h("span", { title: sm.style_pinned ? "Style đã ghim cho tập này"
          : st === "draft" ? "Chưa ghim — theo style đang bật (⚙ Cài đặt), ghim khi duyệt"
          : "Tập làm trước khi có tính năng style — luôn dựng bằng style gốc, không đổi theo cài đặt" },
        "🎨 ", styleLabel(sm.style), sm.style_pinned ? "" : st === "draft" ? " (theo cài đặt)" : " (style gốc)"),
      D.cost && D.cost.runs ? h("span", { title: costTitle(D.cost) }, " · 💰 ", usd(D.cost.cost_usd), " cho tập này") : null,
      D.script.note ? h("span", {}, " · ", h("i", {}, D.script.note)) : null),
    steps, ...resumeCards(CUR), h("div", { id: "logSlot" }), nextCard(sm), askBox(), tabs, toolBar(), body);
  renderJobBar();
}

function costTitle(c) {
  const lines = Object.entries(c.by_kind || {}).filter(([, v]) => v).map(([k, v]) => ((COSTS && COSTS.kinds[k]) || k) + ": " + money(v));
  return [...lines, "Thời gian chạy: " + dur(c.seconds), c.tokens ? tok(c.tokens) : ""].filter(Boolean).join("\n");
}
