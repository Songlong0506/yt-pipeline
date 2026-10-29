/* =====================================================================
   lib.js — thư viện hoạt hình tất định (deterministic) cho các cảnh.

   Quy tắc vàng: mọi thứ hiển thị ở thời điểm t phải là HÀM THUẦN của t.
   Không dùng setTimeout, requestAnimationFrame, Date.now(), Math.random()
   không seed, CSS animation hay transition. Renderer gọi V.__frame(t)
   cho từng khung hình rồi chụp lại.

   Cách dùng trong một cảnh:
     <script src="../../../templates/lib.js"></script>
     <script>
       V.scene((t) => {
         V.show('#title', 0.3);                 // hiện dần từ 0.3s
         V.show('#box', V.cue('split', 2.0));   // hiện đúng lúc giọng đọc tới [[split]]
       });
     </script>

   Một phần tử chỉ nên được MỘT helper điều khiển opacity/transform.
   Muốn kết hợp (vừa trượt vào vừa nhấp nháy) thì bọc thêm thẻ cha.
   ===================================================================== */
(function () {
  "use strict";

  const DATA = window.__DATA || {};
  const RENDER = !!window.__RENDER;
  const V = (window.V = {});

  V.data = DATA;
  V.render = RENDER;
  V.t = 0;
  V.warnings = [];
  V.errors = [];
  V.portrait = window.innerHeight > window.innerWidth;
  V.D = DATA.duration || parseFloat(document.body.dataset.duration || "8");

  // ---------------------------------------------------------------- toán
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const lerp = (a, b, p) => a + (b - a) * p;
  V.clamp = clamp;
  V.lerp = lerp;

  V.ease = {
    linear: (x) => clamp(x),
    in: (x) => Math.pow(clamp(x), 3),
    out: (x) => 1 - Math.pow(1 - clamp(x), 3),
    inOut: (x) => { x = clamp(x); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; },
    outBack: (x) => { x = clamp(x); const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); },
    outExpo: (x) => (clamp(x) === 1 ? 1 : 1 - Math.pow(2, -10 * clamp(x))),
  };

  /** Tiến độ 0→1 của thời điểm hiện tại trong khoảng [a, b]. */
  V.p = (a, b) => clamp((V.t - a) / (b - a || 1e-6));

  /** Số ngẫu nhiên có seed (dùng cho hạt, chấm… mà vẫn tất định). */
  V.rand = (seed) => {
    let s = Math.abs(Math.floor(seed * 9301 + 49297)) % 233280;
    return () => { s = (s * 9301 + 49297) % 233280; return s / 233280; };
  };

  // ---------------------------------------------------------------- DOM
  const E = (x) => (typeof x === "string" ? document.querySelector(x) : x);
  const EE = (x) => (typeof x === "string" ? Array.from(document.querySelectorAll(x)) : Array.from(x || []));
  V.$ = E;
  V.$$ = EE;

  /** Thời điểm của cue [[name]] trong lời đọc. fallback dùng khi xem thử. */
  V.cue = (name, fallback = 0) => {
    const cues = DATA.cues || {};
    if (Object.prototype.hasOwnProperty.call(cues, name)) return cues[name];
    if (RENDER && !V.__warnedCues[name]) {
      V.__warnedCues[name] = true;
      V.warnings.push(`cue "${name}" không có trong lời đọc của cảnh — dùng giá trị dự phòng ${fallback}s`);
    }
    return fallback;
  };
  V.__warnedCues = {};

  /** Thời điểm cuối của lời đọc (giọng nói kết thúc). */
  V.voiceEnd = () => (DATA.voiceEnd != null ? DATA.voiceEnd : V.D - 0.6);

  // ---------------------------------------------------------------- biến đổi
  // Mỗi phần tử chỉ một helper điều khiển opacity/vị trí. Hai helper khác nhau cùng ghi lên một
  // phần tử trong MỘT khung → helper gọi sau thắng, hình nhảy/lệch. Ghi cảnh báo để snap.py báo ra.
  let frameNo = 0;
  const elName = (el) => el.id ? "#" + el.id : el.tagName.toLowerCase() + (typeof el.className === "string" && el.className ? "." + el.className.split(" ")[0] : "");
  function claim(el, helper) {
    const c = el.__vClaim;
    if (c && c.frame === frameNo && c.helper !== helper && !el.__vWarned) {
      el.__vWarned = true;
      V.warnings.push(`HAI HELPER CÙNG ĐIỀU KHIỂN ${elName(el)}: V.${c.helper} và V.${helper} — bọc thêm thẻ cha, mỗi thẻ một helper (hoặc dùng tham số until của V.show để ẩn)`);
    }
    el.__vClaim = { frame: frameNo, helper };
  }

  function applyEnter(el, p, from, dist, helper = "show") {
    if (!el) return;
    claim(el, helper);
    const d = (1 - p) * dist;
    // Dùng thuộc tính `translate`/`scale` riêng thay vì `transform`: chúng CỘNG DỒN với
    // transform sẵn có của phần tử (căn giữa bằng translate(-50%,-50%), rotate(90deg),
    // thuộc tính transform="…" của SVG) nên hiệu ứng xuất hiện không làm lệch hay mất góc xoay.
    let tr = "";
    let sc = "";
    let filter = "";
    switch (from) {
      case "up": tr = `0 ${d}vmin`; break;
      case "down": tr = `0 ${-d}vmin`; break;
      case "left": tr = `${d}vmin`; break;   // đi sang trái (xuất phát từ bên phải)
      case "right": tr = `${-d}vmin`; break; // đi sang phải (xuất phát từ bên trái)
      case "scale": sc = `${0.86 + 0.14 * p}`; break;
      case "pop": sc = `${p <= 0 ? 0.6 : 0.6 + 0.4 * p}`; break;
      case "blur": filter = `blur(${(1 - p) * 1.2}vmin)`; break;
      default: break; // "fade"
    }
    el.style.opacity = p;
    el.style.translate = tr;
    el.style.scale = sc;
    el.style.filter = filter;
    el.style.visibility = p <= 0.001 ? "hidden" : "visible";
  }

  /**
   * Hiện phần tử từ thời điểm `at`, (tuỳ chọn) ẩn đi từ `until`.
   * opts: { dur=.6, from='up'|'down'|'left'|'right'|'scale'|'pop'|'blur'|'fade',
   *         dist=4 (vmin), ease, outDur=.4 }
   * 'up'/'down'/'left'/'right' là HƯỚNG CHUYỂN ĐỘNG: 'up' = trồi lên từ dưới,
   * 'right' = trượt sang phải (đi vào từ bên trái).
   * Trả về tiến độ hiển thị 0→1.
   */
  V.show = (el, at, until = null, opts = {}) => {
    if (until !== null && typeof until === "object") { opts = until; until = null; }
    const o = Object.assign({ dur: 0.6, from: "up", dist: 4, outDur: 0.4 }, opts);
    const ease = o.ease || (o.from === "pop" ? V.ease.outBack : V.ease.out);
    let p = ease((V.t - at) / o.dur);
    if (until != null) p *= 1 - V.ease.inOut((V.t - until) / o.outDur);
    EE(Array.isArray(el) || el instanceof NodeList ? el : [E(el)]).forEach((n) => applyEnter(n, clamp(p, 0, 1.2), o.from, o.dist));
    return clamp(p);
  };

  /** Ẩn phần tử bắt đầu từ `at` (đang hiện → biến mất). to = hướng chuyển động khi rời đi. */
  V.hide = (el, at, opts = {}) => {
    const o = Object.assign({ dur: 0.4, to: "fade", dist: 3 }, opts);
    const p = 1 - V.ease.inOut((V.t - at) / o.dur);
    const inv = { up: "down", down: "up", left: "right", right: "left" };
    applyEnter(E(el), p, inv[o.to] || o.to, o.dist, "hide");
    return p;
  };

  /** Hiện lần lượt một nhóm phần tử, cách nhau `gap` giây. */
  V.stagger = (els, at, gap = 0.15, opts = {}) => {
    EE(els).forEach((n, i) => V.show(n, at + i * gap, opts.until ?? null, opts));
  };

  /** Gõ chữ thuần (text) từ thời điểm `at` với tốc độ cps ký tự/giây. */
  V.type = (el, text, at, cps = 28, opts = {}) => {
    el = E(el);
    const n = Math.floor(clamp((V.t - at) * cps, 0, text.length));
    const end = at + text.length / cps;
    const showCursor = opts.cursor !== false && V.t >= at && V.t < end + (opts.cursorHold ?? 0.8) &&
      (V.t < end || Math.floor(V.t * 2.5) % 2 === 0);
    el.textContent = text.slice(0, n) + (showCursor ? "▌" : "");
    return n / Math.max(1, text.length);
  };

  /** Gõ chữ có HTML (ví dụ code tô màu bằng <span class="k">), giữ nguyên thẻ. */
  V.typeHTML = (el, html, at, cps = 40, opts = {}) => {
    el = E(el);
    const tokens = html.match(/<[^>]+>|&[a-z#0-9]+;|[\s\S]/gi) || [];
    const visible = tokens.filter((tk) => tk[0] !== "<").length;
    let n = Math.floor(clamp((V.t - at) * cps, 0, visible));
    let out = "";
    const open = [];
    for (const tk of tokens) {
      if (tk[0] === "<") {
        if (n <= 0 && tk[1] !== "/") break;
        out += tk;
        const isVoid = /^<(br|hr|img|input|wbr)\b/i.test(tk) || tk.endsWith("/>");
        if (tk[1] === "/") open.pop(); else if (!isVoid) open.push(tk);
        continue;
      }
      if (n <= 0) break;
      out += tk;
      n--;
    }
    for (let i = open.length - 1; i >= 0; i--) out += "</" + open[i].match(/^<(\w+)/)[1] + ">";
    const done = V.t >= at + visible / cps;
    if (opts.cursor !== false && V.t >= at && (!done || V.t < at + visible / cps + 0.8)) out += '<span class="k">▌</span>';
    el.innerHTML = out;
    return clamp((V.t - at) * cps / Math.max(1, visible));
  };

  /** Đếm số từ `from` tới `to`. fmt mặc định: định dạng kiểu Việt Nam. */
  V.count = (el, from, to, at, dur = 1.2, fmt = null) => {
    const p = V.ease.out((V.t - at) / dur);
    const v = lerp(from, to, p);
    E(el).textContent = fmt ? fmt(v) : Math.round(v).toLocaleString("vi-VN");
    return p;
  };

  /** Vẽ dần một đường SVG (path, line, polyline, circle…). */
  V.draw = (path, at, dur = 0.8, ease = V.ease.inOut) => {
    path = E(path);
    if (!path) return 0;
    if (!path.__len) path.__len = path.getTotalLength ? path.getTotalLength() : 1000;
    const p = ease((V.t - at) / dur);
    path.style.strokeDasharray = path.__len;
    path.style.strokeDashoffset = path.__len * (1 - p);
    path.style.opacity = p > 0 ? 1 : 0;
    return p;
  };

  /** Đặt một điểm chạy dọc đường path (ví dụ: dữ liệu chạy trên mũi tên). */
  V.along = (dot, path, p) => {
    dot = E(dot); path = E(path);
    if (!dot || !path) return;
    const len = path.getTotalLength();
    const pt = path.getPointAtLength(clamp(p) * len);
    dot.setAttribute("cx", pt.x);
    dot.setAttribute("cy", pt.y);
    dot.style.opacity = p > 0 && p < 1 ? 1 : 0;
  };

  /**
   * "Dời về chỗ": lúc đầu đặt phần tử ở GIỮA khung (khi các phần tử khác còn ẩn),
   * rồi trượt mượt về vị trí thật của nó từ thời điểm `at`. Dùng khi phần lớn bố cục
   * xuất hiện sau, để khung hình đầu không bị lệch lên trên.
   */
  V.settle = (el, at, dur = 0.7, axis = "y") => {
    el = E(el);
    if (!el) return 0;
    claim(el, "settle");
    if (el.__settleOff == null || el.__settleFonts !== V.ready) {
      const prev = el.style.translate;
      el.style.translate = "none";
      const r = el.getBoundingClientRect();
      const f = (el.closest(".frame") || stage).getBoundingClientRect();
      el.__settleOff = axis === "y" ? f.top + f.height / 2 - (r.top + r.height / 2) : f.left + f.width / 2 - (r.left + r.width / 2);
      el.__settleFonts = V.ready;
      el.style.translate = prev;
    }
    const p = V.ease.inOut((V.t - at) / dur);
    const off = el.__settleOff * (1 - p);
    el.style.translate = axis === "y" ? `0 ${off}px` : `${off}px`;
    return p;
  };

  /** Nhấp nháy/nhấn mạnh: trả về giá trị 0→1→0 quanh thời điểm `at`. */
  V.pulse = (at, dur = 0.6) => {
    const x = (V.t - at) / dur;
    return x < 0 || x > 1 ? 0 : Math.sin(Math.PI * x);
  };

  /** Bộ icon SVG đơn giản (nét), màu theo currentColor. */
  const ICONS = {
    doc: '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4"/><path d="M9 12h6M9 16h6"/>',
    docs: '<path d="M8 6h8l4 4v11H8z"/><path d="M4 3h8l2 2"/><path d="M4 3v15h2"/>',
    cut: '<circle cx="6" cy="17" r="3"/><circle cx="6" cy="7" r="3"/><path d="M8.6 8.6 20 18M8.6 15.4 20 6"/>',
    dots: '<circle cx="6" cy="7" r="1.6"/><circle cx="12" cy="5" r="1.6"/><circle cx="17" cy="9" r="1.6"/><circle cx="8" cy="14" r="1.6"/><circle cx="15" cy="16" r="1.6"/><circle cx="19" cy="19" r="1.6"/>',
    db: '<ellipse cx="12" cy="5" rx="7" ry="2.5"/><path d="M5 5v14c0 1.4 3.1 2.5 7 2.5s7-1.1 7-2.5V5"/><path d="M5 12c0 1.4 3.1 2.5 7 2.5s7-1.1 7-2.5"/>',
    search: '<circle cx="11" cy="11" r="6"/><path d="m20 20-4.5-4.5"/>',
    chat: '<path d="M4 5h16v11H9l-5 4z"/><path d="M8 9.5h8M8 12.5h5"/>',
    sparkle: '<path d="M12 3l2 6 6 2-6 2-2 6-2-6-6-2 6-2z"/>',
    user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"/>',
    check: '<path d="m5 12.5 4.5 4.5L19 7"/>',
    x: '<path d="M6 6l12 12M18 6 6 18"/>',
    arrow: '<path d="M4 12h15M13 6l6 6-6 6"/>',
    cpu: '<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',
    bolt: '<path d="M13 2 5 14h6l-1 8 8-12h-6z"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    warning: '<path d="M12 3 2 20h20z"/><path d="M12 10v4M12 17v.5"/>',
    book: '<path d="M4 5c3-1 6-1 8 1 2-2 5-2 8-1v14c-3-1-6-1-8 1-2-2-5-2-8-1z"/><path d="M12 6v14"/>',
    layers: '<path d="m12 3 9 5-9 5-9-5z"/><path d="m3 13 9 5 9-5"/>',
    target: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
    rocket: '<path d="M14 4c3 0 6 3 6 6l-7 7-6-6z"/><path d="M7 11l-3 1-1 4 4-1M13 17l-1 3-4 1 1-4"/><circle cx="15" cy="9" r="1.5"/>',
  };
  V.icon = (name, cls = "") =>
    `<svg class="icon ${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${ICONS[name] || ICONS.sparkle}</svg>`;
  V.icons = Object.keys(ICONS);

  /** Thay mọi <i data-icon="tên"></i> trong trang bằng SVG tương ứng. */
  function hydrateIcons() {
    document.querySelectorAll("i[data-icon]").forEach((i) => {
      const span = document.createElement("span");
      span.innerHTML = V.icon(i.dataset.icon, i.className);
      i.replaceWith(span.firstChild);
    });
  }

  // ---------------------------------------------------------------- khung cảnh
  let sceneFn = null;
  /** Đăng ký hàm vẽ của cảnh: fn(t, V) được gọi cho mỗi khung hình. */
  V.scene = (fn) => { sceneFn = fn; if (!RENDER) V.__frame(V.t); };

  // Cấu trúc trang: #bg (nền chạy liên tục) + #stage (nội dung cảnh) + #cap + #wm
  const stage = document.createElement("div");
  stage.id = "stage";
  while (document.body.firstChild) {
    const n = document.body.firstChild;
    if (n.tagName === "SCRIPT") break;
    stage.appendChild(n);
  }
  const bg = document.createElement("div");
  bg.id = "bg";
  bg.innerHTML = '<div class="grid"></div><div class="glow a"></div><div class="glow b"></div><div class="vignette"></div>';
  const cap = document.createElement("div");
  cap.id = "cap";
  const wm = document.createElement("div");
  wm.id = "wm";
  wm.textContent = DATA.watermark || "";
  const probe = document.createElement("div");
  probe.id = "safeprobe";
  document.body.prepend(probe);
  document.body.prepend(wm);
  document.body.prepend(cap);
  document.body.prepend(stage);
  document.body.prepend(bg);

  // Ghi đè màu thương hiệu từ channel.yaml
  if (DATA.colors) {
    for (const [k, v] of Object.entries(DATA.colors)) document.documentElement.style.setProperty("--" + k, v);
  }
  hydrateIcons();

  const fadeIn = parseFloat(document.body.dataset.fadeIn ?? DATA.fadeIn ?? 0.3);
  const fadeOut = parseFloat(document.body.dataset.fadeOut ?? DATA.fadeOut ?? 0.3);

  // Nền đứng yên mặc định (render nhanh gấp ~3 lần). Muốn nền trôi nhẹ: <body data-bg-motion="on">
  const bgMotion = (document.body.dataset.bgMotion ?? DATA.bgMotion ?? "off") === "on";
  let bgPlaced = false;
  function updateBg(gt) {
    if (!bgMotion) {
      if (bgPlaced) return;
      bgPlaced = true;
      gt = 0;
    }
    const g = bg.querySelector(".grid");
    g.style.transform = `translate(${(-gt * 0.35) % 8}vmin, ${(-gt * 0.2) % 8}vmin)`;
    const a = bg.querySelector(".glow.a");
    const b = bg.querySelector(".glow.b");
    a.style.left = `${30 + 20 * Math.sin(gt * 0.11)}%`;
    a.style.top = `${10 + 15 * Math.cos(gt * 0.09)}%`;
    a.style.transform = "translate(-50%, -50%)";
    b.style.left = `${75 + 15 * Math.cos(gt * 0.07)}%`;
    b.style.top = `${80 + 10 * Math.sin(gt * 0.1)}%`;
    b.style.transform = "translate(-50%, -50%)";
  }

  // Phụ đề: DATA.captions = [{s, e, text, words:[{w,s,e}]}]
  let lastCap = "";
  function updateCaptions(t) {
    const caps = DATA.showCaptions ? DATA.captions || [] : [];
    const c = caps.find((x) => t >= x.s && t < x.e);
    let html = "";
    if (c) {
      if (c.words && c.words.length) {
        html = c.words
          .map((w) => `<span class="w${t >= w.s && t < Math.max(w.e, w.s + 0.12) ? " on" : ""}">${escapeHtml(w.w)}</span>`)
          .join(" ");
      } else html = escapeHtml(c.text);
    }
    if (html !== lastCap) { cap.innerHTML = html; lastCap = html; }
  }
  const escapeHtml = (s) => String(s).replace(/[&<>"]/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[ch]));

  /** Renderer gọi hàm này cho mỗi khung hình. */
  V.__frame = (t) => {
    V.t = t;
    frameNo++;
    const fi = fadeIn > 0 ? clamp(t / fadeIn) : 1;
    const fo = fadeOut > 0 ? clamp((V.D - t) / fadeOut) : 1;
    stage.style.opacity = Math.min(fi, fo);
    updateBg((DATA.globalOffset || 0) + t);
    if (sceneFn) {
      try { sceneFn(t, V); }
      catch (e) { V.errors.push(`t=${t.toFixed(2)}s: ${e && e.message ? e.message : e}`); if (RENDER) throw e; else console.error(e); }
    }
    updateCaptions(t);
    return true;
  };

  // ---------------------------------------------------------------- kiểm tra bố cục
  function effOpacity(el) {
    let o = 1;
    for (let n = el; n && n !== document.documentElement; n = n.parentElement) {
      const cs = getComputedStyle(n);
      if (cs.display === "none" || cs.visibility === "hidden") return 0;
      o *= parseFloat(cs.opacity);
    }
    return o;
  }
  function hasOwnText(el) {
    for (const c of el.childNodes) if (c.nodeType === 3 && c.textContent.trim()) return true;
    return false;
  }
  /** Tìm lỗi bố cục ở khung hiện tại: chữ tràn khung, ra ngoài vùng an toàn, chồng chữ. */
  V.__lint = () => {
    const W = window.innerWidth, H = window.innerHeight;
    const safe = probe.getBoundingClientRect();
    const items = [];
    stage.querySelectorAll("*").forEach((el) => {
      if (!hasOwnText(el)) return;
      if (el.closest("[data-lint-ignore]")) return; // chồng lấn có chủ ý (con dấu, nhãn đè…)
      const op = effOpacity(el);
      if (op < 0.35) return;
      const r = el.getBoundingClientRect();
      if (r.width < 2 || r.height < 2) return;
      // phần tử inline xuống dòng có nhiều hộp — dùng từng hộp để tránh báo chồng chữ giả
      const boxes = Array.from(el.getClientRects()).filter((b) => b.width > 1 && b.height > 1);
      items.push({ el, r, boxes: boxes.length ? boxes : [r], label: (el.id ? "#" + el.id : el.tagName.toLowerCase() + (el.className && typeof el.className === "string" ? "." + el.className.split(" ")[0] : "")) + ` "${el.textContent.trim().slice(0, 28)}"` });
    });
    const issues = [];
    const tol = 2;
    for (const it of items) {
      const r = it.r;
      if (r.left < -tol || r.top < -tol || r.right > W + tol || r.bottom > H + tol) issues.push(`TRÀN KHUNG: ${it.label}`);
      else if (V.portrait && (r.top < safe.top - tol || r.bottom > safe.bottom + tol || r.left < safe.left - tol || r.right > safe.right + tol))
        issues.push(`NGOÀI VÙNG AN TOÀN SHORTS: ${it.label}`);
    }
    for (let i = 0; i < items.length; i++) {
      for (let j = i + 1; j < items.length; j++) {
        const a = items[i], b = items[j];
        if (a.el.contains(b.el) || b.el.contains(a.el)) continue;
        let hit = false;
        for (const ra of a.boxes) {
          for (const rb of b.boxes) {
            const ix = Math.max(0, Math.min(ra.right, rb.right) - Math.max(ra.left, rb.left));
            const iy = Math.max(0, Math.min(ra.bottom, rb.bottom) - Math.max(ra.top, rb.top));
            const small = Math.min(ra.width * ra.height, rb.width * rb.height);
            if (small > 0 && (ix * iy) / small > 0.18) { hit = true; break; }
          }
          if (hit) break;
        }
        if (hit) issues.push(`CHỒNG CHỮ: ${a.label} ↔ ${b.label}`);
      }
    }
    return issues;
  };

  // ---------------------------------------------------------------- chế độ xem thử
  V.ready = false;
  const whenFonts = document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve();
  whenFonts.then(async () => {
    V.ready = true;
    if (RENDER) return;
    // Mở cảnh trong trình duyệt: thêm thanh tua để xem thử.
    // Chạy qua `python tools/serve.py` thì dùng thời lượng/cue/phụ đề thật và phát cả giọng đọc.
    let audio = null;
    let voiceOffset = 0;
    const src = await loadTiming();
    const bar = document.createElement("div");
    bar.id = "devbar";
    bar.innerHTML = `<button id="dv-play">▶</button><input id="dv-range" type="range" min="0" max="${V.D}" step="any" value="0">` +
      `<span id="dv-time"></span><span style="opacity:.55">${src}</span>`;
    document.body.appendChild(bar);
    const range = bar.querySelector("#dv-range");
    const label = bar.querySelector("#dv-time");
    const btn = bar.querySelector("#dv-play");
    let playing = false, last = 0;
    const set = (t) => {
      V.__frame(clamp(t, 0, V.D));
      range.value = V.t;
      label.textContent = `${V.t.toFixed(2)} / ${V.D.toFixed(2)}s`;
    };
    const syncAudio = () => {
      if (!audio) return;
      const at = V.t - voiceOffset;
      if (playing && at >= 0 && at < (audio.duration || 0)) {
        if (audio.paused) { audio.currentTime = at; audio.play().catch(() => {}); }
      } else if (!audio.paused) audio.pause();
    };
    const stop = () => { playing = false; btn.textContent = "▶"; syncAudio(); };
    range.addEventListener("input", () => { stop(); set(parseFloat(range.value)); });
    btn.addEventListener("click", () => {
      if (playing) return stop();
      playing = true; btn.textContent = "❚❚";
      if (V.t >= V.D - 0.01) set(0);
      last = performance.now();
      requestAnimationFrame(loop);
    });
    window.addEventListener("keydown", (e) => {
      if (e.code === "Space") { e.preventDefault(); btn.click(); }
      if (e.code === "ArrowRight") { stop(); set(V.t + 1 / 30); }
      if (e.code === "ArrowLeft") { stop(); set(V.t - 1 / 30); }
    });
    function loop(now) {
      if (!playing) return;
      // khi đang phát giọng, lấy đồng hồ theo âm thanh để hình khớp tiếng
      const t = audio && !audio.paused ? voiceOffset + audio.currentTime : V.t + (now - last) / 1000;
      last = now;
      set(t);
      syncAudio();
      if (V.t >= V.D) return stop();
      requestAnimationFrame(loop);
    }
    set(0);

    async function loadTiming() {
      if (!/^https?:$/.test(location.protocol)) return "mở trực tiếp: thời lượng ước chừng — chạy tools/serve.py để có giọng và cue thật";
      const m = location.pathname.match(/\/scenes\/(?:scene_)?([^/]+?)\.html$/);
      if (!m) return "";
      const base = location.pathname.replace(/scenes\/[^/]+$/, "");
      try {
        const res = await fetch(base + "build/timing.json", { cache: "no-store" });
        if (!res.ok) return "chưa có build/timing.json — chạy voice.py";
        const tm = await res.json();
        const it = tm.items && tm.items[m[1]];
        if (!it) return `timing.json chưa có cảnh ${m[1]} — chạy lại voice.py`;
        DATA.duration = it.duration;
        DATA.cues = it.cues;
        DATA.voiceEnd = it.voice_end;
        DATA.captions = V.portrait ? it.captions_short : it.captions_long;
        DATA.showCaptions = true;
        V.D = it.duration;
        voiceOffset = it.voice_offset;
        if (tm.backend !== "estimate") {
          audio = new Audio(base + it.audio);
          audio.preload = "auto";
        }
        return `timing thật · giọng: ${tm.backend}`;
      } catch (e) {
        return "không đọc được build/timing.json";
      }
    }
  });
})();
