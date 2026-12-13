// Trạng thái chung của trang và các tiện ích (gọi API, thông báo, hộp thoại, khung nhật ký).

const STATUSES = ["draft", "approved", "rendered", "scheduled", "published"];
const ST_VI = { draft: "Nháp", approved: "Đã duyệt", rendered: "Đã render", scheduled: "Đã hẹn đăng", published: "Đã đăng" };
const ICONS = "doc docs cut dots db search chat sparkle user check x arrow cpu bolt clock warning book layers target rocket".split(" ");
let VIEW = "list", IDEAS = null, COSTS = null, COST_MONTH = null, COST_YEAR = null, CAL = null, CAL_MONTH = null;
let RESUME = { auto: true, entries: {} };
// kênh đang chọn — gửi kèm mọi yêu cầu (header X-Channel); nhớ trên trình duyệt này
let CHANNEL = "", CHANNELS = [];
try { CHANNEL = localStorage.getItem("studio.channel") || ""; } catch (e) { /* không có localStorage */ }
let EPS = [], CUR = null, D = null, S = null, dirty = false, tab = "script", logOpen = false, viewerScene = null, viewerPortrait = false;
// việc nền: JOBS = đang chạy + vài việc xong gần nhất (từ /api/jobs); SHOWN = việc đang xem nhật ký
let QUEUE = { items: [], hold_until: null };      // hàng chờ chung — máy chủ giữ và tự chạy
let RENDER = [], TT_WAIT = [];                    // lệnh render đang chạy/chờ (cả của AI) · Short TikTok chờ đăng
let JOBS = [], PARALLEL = 3, SHOWN = null, SHOWN_N = 0, LOG_GEN = 0, PICKED = new Set();

// ------------------------------------------------------------------ tiện ích
const $ = (s) => document.querySelector(s);
// khung nhật ký sống ngoài #main để không mất nội dung mỗi khi trang vẽ lại — nên tìm phần tử con qua L(), không qua $()
const LOG = $("#log"), L = (s) => LOG.querySelector(s), logBody = L("#logBody");
LOG.remove();
let LOG_NOTE = null, LOG_TOP = 0, LOG_STUCK = true;     // LOG_NOTE = nội dung không thuộc việc nào (kết quả nhập kịch bản); còn lại = vị trí cuộn
logBody.addEventListener("scroll", () => {
  if (!logBody.clientHeight) return;      // đang thu gọn
  LOG_TOP = logBody.scrollTop; LOG_STUCK = logBody.scrollHeight - LOG_TOP - logBody.clientHeight < 40;
});
function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "class") el.className = v;
    else if (k === "html") el.innerHTML = v;
    else if (k === "value") el.value = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const c of kids.flat()) if (c != null && c !== false) el.append(c.nodeType ? c : document.createTextNode(c));
  return el;
}
async function api(path, body) {
  const ch = CHANNEL ? { "X-Channel": CHANNEL } : {};
  const r = await fetch(path, body === undefined ? { headers: ch } : {
    method: "POST", headers: { "Content-Type": "application/json", "X-Token": TOKEN, ...ch }, body: JSON.stringify(body) });
  const data = await r.json().catch(() => ({ error: "Máy chủ không trả lời — terminal chạy studio.py còn mở không?" }));
  if (!r.ok || data.error) throw new Error(data.error || r.statusText);
  return data;
}
function toast(msg, err) {
  const el = h("div", { class: err ? "err" : "" }, msg);
  $("#toast").append(el);
  setTimeout(() => el.remove(), err ? 7000 : 3500);
}
const badge = (st) => h("span", { class: "badge st-" + st }, ST_VI[st] || st);
const fmt = (s) => { s = Math.round(s || 0); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); };
// tiền: USD (+ ≈ VND nếu channel.yaml → costs.usd_to_vnd)
const usd = (v) => v == null ? "chưa rõ" : "$" + (v >= 0.995 || v === 0 ? v.toFixed(2) : v.toFixed(3));
const vnd = (v) => { const r = COSTS && COSTS.settings.usd_to_vnd; return r && v ? "≈ " + (Math.round(v * r / 100) * 100).toLocaleString("vi-VN") + " ₫" : ""; };
const money = (v) => usd(v) + (vnd(v) ? " (" + vnd(v) + ")" : "");
const tok = (n) => !n ? "0 token" : n >= 1e6 ? (n / 1e6).toFixed(1).replace(".", ",") + " triệu token" : n >= 1e3 ? Math.round(n / 1e3) + " nghìn token" : n + " token";
const dur = (s) => { s = Math.round(s || 0); return s >= 3600 ? Math.floor(s / 3600) + " giờ " + Math.floor(s % 3600 / 60) + " phút" : s >= 60 ? Math.floor(s / 60) + " phút" : s + "s"; };
// token: 4 loại như sổ chi phí (input = đầu vào không cache). Thanh 4 màu + "x% cached" như nhật ký gọi API
const TOK_KINDS = [["output", "Đầu ra", "--t-out"], ["input", "Đầu vào (không cache)", "--t-in"], ["cache_write", "Ghi cache", "--t-cw"], ["cache_read", "Đọc cache", "--t-cr"]];
const tokSum = (t) => TOK_KINDS.reduce((a, [k]) => a + (+((t || {})[k]) || 0), 0);
const num = (n) => (Math.round(n || 0)).toLocaleString("vi-VN");
// phần trăm đầu vào đọc từ cache = đọc cache / (đầu vào + đọc cache + ghi cache)
const cachePct = (t) => { t = t || {}; const inp = (+t.input || 0) + (+t.cache_read || 0) + (+t.cache_write || 0); return inp ? (+t.cache_read || 0) / inp * 100 : 0; };
function tokBar(t) {
  const all = tokSum(t) || 1;
  return h("span", { class: "tokbar", title: TOK_KINDS.map(([k, l]) => l + ": " + num((t || {})[k])).join("\n") },
    TOK_KINDS.map(([k, , c]) => (t || {})[k] ? h("i", { style: `width:${(t[k] / all * 100).toFixed(2)}%;background:var(${c})` }) : null));
}
// ô token: tổng + thanh 4 màu + dòng cache ("x% cached", hoặc "chỉ ghi cache" khi chưa đọc được gì)
function tokCell(t) {
  if (!tokSum(t)) return h("span", { class: "sub" }, "—");
  const p = cachePct(t), w = !(t.cache_read) && t.cache_write;
  return h("span", { class: "tokcell" }, h("span", { class: "n" }, num(tokSum(t))), tokBar(t),
    p ? h("span", { class: "c" }, p.toFixed(1).replace(".", ",") + "% đọc cache") : w ? h("span", { class: "c w" }, "chỉ ghi cache") : null);
}
const tokLegend = () => h("div", { class: "toklg" }, TOK_KINDS.map(([, l, c]) => h("span", {}, h("i", { style: `background:var(${c})` }), l)));
const ms = (v) => v == null ? "—" : v >= 1000 ? (v / 1000).toFixed(1).replace(".", ",") + "s" : Math.round(v) + "ms";

// chi phí trung bình một lần của một loại việc — để báo trước khi bấm
function avgCost(kind) {
  const k = COSTS && COSTS.all.kinds[kind];
  return k && k.runs && k.cost_usd ? k.cost_usd / k.runs : null;
}
const cuesOf = (t) => [...(t || "").matchAll(/\[\[([A-Za-z0-9_\-]+)\]\]/g)].map((m) => m[1]);

// ước lượng thời lượng lời đọc — bản rút gọn của word_units() trong tools/common.py
function estSec(text, rate = 4.2) {
  const words = (text || "").replace(/\[\[[A-Za-z0-9_\-]+\]\]/g, " ").replace(/\*/g, "").split(/\s+/).filter(Boolean);
  let u = 0;
  for (const w of words) {
    const core = w.replace(/^["'“”‘’()\[\]]+|["'“”‘’()\[\]]+$/g, "");
    const last = core.slice(-1);
    u += core.endsWith("...") || last === "…" ? 2.2 : ".!?".includes(last) && last ? 2 : ",;:—–".includes(last) && last ? 1 : 0;
    const c = core.replace(/[.,;:!?…—–]+$/, "");
    const digits = c.replace(/\D/g, "");
    if (!c) u += 0.3;
    else if (digits && digits.length >= c.length - 1) u += 1 + 1.6 * Math.max(0, digits.length - 1);
    else if (/^[A-Z]{2,5}$/.test(c)) u += c.length;
    else if (/[A-Za-z]{7,}/.test(c) && !/[À-ỹ]/.test(c)) u += 2.2;
    else u += 1;
  }
  return u / rate;
}
