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
    /** vượt nhẹ rồi về — mặc định cho trượt vào (up/down/left/right) */
    outSoft: (x) => { x = clamp(x); const c1 = 0.9, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); },
    /** lò xo: vượt quá rồi nảy vài nhịp nhỏ */
    spring: (x) => { x = clamp(x); return x === 1 ? 1 : 1 - Math.exp(-6 * x) * Math.cos(4.5 * Math.PI * x); },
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

  /**
   * Thời điểm giọng đọc bắt đầu nói một từ (không phân biệt hoa thường, bỏ dấu câu) — khớp hình với lời
   * mà không cần thêm cue. n = lần xuất hiện thứ mấy; after = chỉ tìm sau thời điểm này.
   *   V.wordAt('danh', 9.5)  ·  V.wordAt('hạn', 15, { after: V.cue('goi') })
   */
  V.wordAt = (word, fallback = 0, opts = {}) => {
    const norm = (s) => String(s).toLowerCase().replace(/[^\p{L}\p{N}]+/gu, "");
    const want = norm(word);
    let k = 0;
    for (const w of DATA.words || []) {
      if (w.s < (opts.after ?? -1)) continue;
      if (norm(w.w) === want && ++k >= (opts.n || 1)) return w.s;
    }
    if (RENDER && DATA.words && !V.__warnedCues["w:" + word]) {
      V.__warnedCues["w:" + word] = true;
      V.warnings.push(`V.wordAt: không thấy từ "${word}" trong lời đọc — dùng giá trị dự phòng ${fallback}s`);
    }
    return fallback;
  };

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
    let rot = "";
    let filter = "";
    let op = p;
    switch (from) {
      case "up": tr = `0 ${d}vmin`; break;
      case "down": tr = `0 ${-d}vmin`; break;
      case "left": tr = `${d}vmin`; break;   // đi sang trái (xuất phát từ bên phải)
      case "right": tr = `${-d}vmin`; break; // đi sang phải (xuất phát từ bên trái)
      case "scale": sc = `${0.86 + 0.14 * p}`; break;
      case "pop": sc = `${p <= 0 ? 0.6 : 0.6 + 0.4 * p}`; break;
      case "blur": filter = `blur(${(1 - p) * 1.2}vmin)`; break;
      // rơi từ trên xuống, nảy lò xo, hơi bẹp khi chạm
      case "drop": {
        const sq = Math.max(0, p - 1) * 1.2; // p > 1 = đang nảy quá điểm chạm → bẹp xuống
        tr = `0 ${-(1 - p) * dist * 3}vmin`; sc = sq ? `${1 + sq} ${1 - sq}` : ""; op = clamp(p * 4); break;
      }
      // từ to xuống đúng cỡ (đập vào màn hình)
      case "zoom": sc = `${1 + (1 - p) * 0.7}`; op = clamp(p * 1.5); break;
      // xoay nhẹ vào chỗ như tấm thẻ được đặt xuống
      case "swing": rot = `${(1 - p) * -14}deg`; tr = `0 ${d * 0.5}vmin`; break;
      default: break; // "fade"
    }
    el.style.opacity = op;
    el.style.translate = tr;
    el.style.scale = sc;
    el.style.rotate = rot;
    el.style.filter = filter;
    el.style.visibility = p <= 0.001 ? "hidden" : "visible";
  }

  // ---------------------------------------------------------------- hiệu ứng âm thanh
  // Cảnh ghi lại các sự kiện âm thanh (tên + thời điểm); render.py tổng hợp và trộn vào tiếng.
  // Tự động: from 'pop' → pop, 'drop' → thud, 'zoom' → swish, V.type → gõ phím, V.count → tick,
  // V.mark → bút dạ, camera đổi cỡ → swish, chuyển cảnh → whoosh. Tắt cả cảnh: <body data-sfx="off">;
  // tắt một lần: opts.sfx = false; đổi âm: opts.sfx = 'ding'.
  // Tên âm: pop, click, tick, type, ding, whoosh, swish, thud, pen, boop, rise.
  const SFX = new Map();
  const sfxOn = (document.body.dataset.sfx ?? DATA.sfx ?? "on") !== "off";
  V.sfx = (name, at, gain = 1, dur = 0) => {
    if (!sfxOn || !name || !(at >= 0) || at >= V.D) return;
    const k = name + "@" + at.toFixed(2);
    const prev = SFX.get(k);
    if (!prev || prev.gain < gain) SFX.set(k, { name, at: Math.round(at * 1000) / 1000, gain, dur });
  };
  V.__sfx = () => Array.from(SFX.values()).sort((a, b) => a.at - b.at);
  const AUTO_SFX = { pop: ["pop", 0.55], drop: ["thud", 0.6], zoom: ["swish", 0.45] };
  function autoSfx(o, at) {
    if (o.sfx === false) return;
    if (typeof o.sfx === "string") return V.sfx(o.sfx, at, o.sfxGain ?? 0.6);
    const a = AUTO_SFX[o.from];
    if (a) V.sfx(a[0], at, o.sfxGain ?? a[1]);
  }

  /**
   * Hiện phần tử từ thời điểm `at`, (tuỳ chọn) ẩn đi từ `until`.
   * opts: { dur=.6, from='up'|'down'|'left'|'right'|'scale'|'pop'|'blur'|'fade'|'drop'|'zoom'|'swing',
   *         dist=4 (vmin), ease, outDur=.4, sfx }
   * 'up'/'down'/'left'/'right' là HƯỚNG CHUYỂN ĐỘNG: 'up' = trồi lên từ dưới,
   * 'right' = trượt sang phải (đi vào từ bên trái).
   * 'drop' = rơi xuống nảy lò xo · 'zoom' = từ to đập vào · 'swing' = xoay nhẹ vào chỗ.
   * Trả về tiến độ hiển thị 0→1.
   */
  const SLIDES = { up: 1, down: 1, left: 1, right: 1, swing: 1 };
  V.show = (el, at, until = null, opts = {}) => {
    if (until !== null && typeof until === "object") { opts = until; until = null; }
    const o = Object.assign({ dur: 0.6, from: "up", dist: 4, outDur: 0.4 }, opts);
    if (o.from === "drop" && !opts.dur) o.dur = 0.9;
    const ease = o.ease || (o.from === "pop" ? V.ease.outBack : o.from === "drop" ? V.ease.spring
      : SLIDES[o.from] ? V.ease.outSoft : V.ease.out);
    autoSfx(o, at);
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
    if (opts.sfx !== false) V.sfx("type", at, 0.5, text.length / cps);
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
    if (opts.sfx !== false) V.sfx("type", at, 0.5, visible / cps);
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
  V.count = (el, from, to, at, dur = 1.2, fmt = null, opts = {}) => {
    if (opts.sfx !== false) V.sfx("tick", at, 0.45, dur);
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

  /** Bút dạ quét qua chữ có class "mark" từ thời điểm `at` (kèm tiếng bút). */
  V.mark = (el, at, dur = 0.5, opts = {}) => {
    el = E(el);
    if (!el) return 0;
    if (opts.sfx !== false) V.sfx("pen", at, 0.45, dur);
    const p = V.ease.inOut((V.t - at) / dur);
    el.style.setProperty("--mk", p.toFixed(4));
    return p;
  };

  /**
   * Chữ động (kinetic typography): tách chữ trong `el` thành từng từ rồi bật lần lượt.
   * opts: { gap=.12 (giây giữa các từ), from='pop'|'up'|'drop'|'zoom'…, dur=.35,
   *         sync=false — true: mỗi từ hiện đúng lúc giọng đọc tới từ đó (chữ trên màn hình phải
   *         trùng thứ tự với lời đọc kể từ `at`), sfx=false }
   * Giữ nguyên thẻ con (<span class="acc">…) — chỉ tách phần chữ.
   */
  V.words = (el, at, opts = {}) => {
    el = E(el);
    if (!el) return;
    if (!el.__words) {
      const spans = [];
      const walk = (node) => {
        for (const c of Array.from(node.childNodes)) {
          if (c.nodeType === 3) {
            const frag = document.createDocumentFragment();
            c.textContent.split(/(\s+)/).forEach((part) => {
              if (!part) return;
              if (/^\s+$/.test(part)) { frag.appendChild(document.createTextNode(part)); return; }
              const s = document.createElement("span");
              s.className = "kw";
              s.style.display = "inline-block";
              s.textContent = part;
              frag.appendChild(s);
              spans.push(s);
            });
            c.replaceWith(frag);
          } else if (c.nodeType === 1) walk(c);
        }
      };
      walk(el);
      el.__words = spans;
    }
    const o = Object.assign({ gap: 0.12, from: "pop", dur: 0.35, dist: 2, sfx: false }, opts);
    let times = el.__words.map((_, i) => at + i * o.gap);
    if (o.sync && DATA.words) {
      const ws = DATA.words.filter((w) => w.s >= at - 0.05);
      times = times.map((tm, i) => (ws[i] ? ws[i].s : tm));
    }
    el.__words.forEach((s, i) => V.show(s, times[i], o));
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

  // ---------------------------------------------------------------- linh vật "Hộp"
  // Chiếc hộp đen biết nói của kênh "Mở Hộp Đen". Đặt <div class="mascot" id="hop"></div> rồi gọi
  // mỗi khung: V.mascot('#hop', { mood, arm, look, talk }). Mỗi thuộc tính là một giá trị, hoặc
  // một dòng thời gian [[giây, giá trị], …] để đổi theo cue — lúc đổi tâm trạng hộp nảy nhẹ.
  //   mood: neutral | happy | think | surprised | sad | confused | aha (nắp bật mở, toả sáng)
  //   arm : down | wave | point (chỉ sang phải) | pointLeft | shrug | raise | think (tay lên cằm)
  //   look: center | left | right | up | down | [x, y] (-1…1)
  //   talk: false | true (nhép miệng theo giọng đọc) | [từ, đến]
  // Muốn hộp quay sang trái: bọc thẻ cha có style="scale: -1 1" (đừng lật chính .mascot nếu đang V.show nó).
  const MOUTH = {
    neutral: "M52 95 Q60 99 68 95", happy: "M47 92 Q60 107 73 92 Z", think: "M54 97 L66 94",
    surprised: null, sad: "M50 99 Q60 91 70 99", confused: "M49 96 q5.5 -4 11 0 t11 0", aha: "M46 91 Q60 109 74 91 Z",
  };
  const BROWS = { // [trái: y-ngoài, y-trong], [phải: y-trong, y-ngoài]
    neutral: [[58, 58], [58, 58]], happy: [[55, 54], [54, 55]], think: [[53, 55], [59, 58]],
    surprised: [[51, 50], [50, 51]], sad: [[60, 55], [55, 60]], confused: [[54, 56], [60, 58]], aha: [[52, 51], [51, 52]],
  };
  const HANDS = { // [tay trái, tay phải] — toạ độ bàn tay
    down: [[7, 106], [113, 106]], wave: [[7, 106], [120, 50]], point: [[7, 106], [134, 74]],
    pointLeft: [[-14, 74], [113, 106]], shrug: [[-2, 66], [122, 66]], raise: [[2, 34], [118, 34]],
    think: [[7, 106], [80, 104]],
  };
  const LOOKS = { center: [0, 0], left: [-1, 0], right: [1, 0], up: [0, -1], down: [0, 1] };
  /** Giá trị của dòng thời gian [[giây, giá trị], …] tại t: { val, prev, since } (thuần theo t). */
  const pick = (v, t) => {
    if (Array.isArray(v) && Array.isArray(v[0])) {
      let cur = v[0][1], prev = v[0][1], since = -1e9;
      for (let i = 0; i < v.length; i++) if (t >= v[i][0]) { cur = v[i][1]; prev = i ? v[i - 1][1] : cur; since = i ? v[i][0] : -1e9; }
      return { val: cur, prev, since };
    }
    return { val: v, prev: v, since: -1e9 };
  };
  const LID = { aha: -38, surprised: -12 };
  function buildMascot(el) {
    const BOX = "#25272f", EYE = "#fff8ee";
    el.innerHTML = `<svg viewBox="-20 0 160 150" class="mascot-svg">
      <ellipse cx="60" cy="141" rx="34" ry="4.5" fill="rgba(0,0,0,.2)"/>
      <g class="legs" stroke="var(--mascot-line)" stroke-width="5" stroke-linecap="round">
        <line x1="46" y1="122" x2="44" y2="138"/><line x1="74" y1="122" x2="76" y2="138"/></g>
      <g class="bodyg">
        <g class="rays" fill="var(--acc)" opacity="0">
          <polygon points="60,46 34,2 48,0"/><polygon points="60,46 54,-6 66,-6"/><polygon points="60,46 72,0 86,2"/>
          <polygon points="60,46 18,18 26,10"/><polygon points="60,46 94,10 102,18"/></g>
        <rect x="18" y="44" width="84" height="80" rx="9" fill="${BOX}" stroke="var(--mascot-line)" stroke-width="3"/>
        <rect x="84" y="47" width="15" height="74" rx="6" fill="rgba(0,0,0,.28)"/>
        <rect x="46" y="110" width="28" height="7" rx="3.5" fill="var(--acc)"/>
        <g class="face">
          <g class="eye"><ellipse cx="45" cy="74" rx="9.5" ry="11" fill="${EYE}"/><circle class="pu" cx="45" cy="74" r="4.6" fill="#15161b"/><circle class="hl" cx="43.5" cy="72.5" r="1.5" fill="#fff"/></g>
          <g class="eye"><ellipse cx="75" cy="74" rx="9.5" ry="11" fill="${EYE}"/><circle class="pu" cx="75" cy="74" r="4.6" fill="#15161b"/><circle class="hl" cx="73.5" cy="72.5" r="1.5" fill="#fff"/></g>
          <g stroke="${EYE}" stroke-width="3" stroke-linecap="round" fill="none">
            <path class="bl"/><path class="br"/></g>
          <path class="mouth" stroke="${EYE}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="#ff8f7e"/>
        </g>
        <g class="lid"><rect x="13" y="31" width="94" height="15" rx="4.5" fill="${BOX}" stroke="var(--mascot-line)" stroke-width="3"/>
          <rect x="51" y="26" width="18" height="6" rx="2.5" fill="var(--mascot-line)"/></g>
        <g class="arms" stroke="var(--mascot-line)" stroke-width="5" stroke-linecap="round" fill="none">
          <path class="al"/><path class="ar"/></g>
        <circle class="hdl" r="5" fill="${BOX}" stroke="var(--mascot-line)" stroke-width="3"/>
        <circle class="hdr" r="5" fill="${BOX}" stroke="var(--mascot-line)" stroke-width="3"/>
      </g></svg>`;
    const q = (s) => el.querySelector(s);
    el.__m = { body: q(".bodyg"), rays: q(".rays"), lid: q(".lid"), face: q(".face"), mouth: q(".mouth"),
      eyes: Array.from(el.querySelectorAll(".eye")), bl: q(".bl"), br: q(".br"), al: q(".al"), ar: q(".ar"),
      hl: q(".hdl"), hr: q(".hdr"), seed: (el.id || "m").split("").reduce((a, c) => a + c.charCodeAt(0), 0) };
  }
  function armPath(sx, sy, hx, hy, side) {
    const mx = (sx + hx) / 2 + side * 8, my = (sy + hy) / 2 + 6;
    return `M${sx} ${sy} Q${mx} ${my} ${hx} ${hy}`;
  }
  V.mascot = (el, s = {}) => {
    el = E(el);
    if (!el) return;
    if (!el.__m) buildMascot(el);
    const m = el.__m, t = V.t;
    const mood = pick(s.mood ?? "neutral", t), arm = pick(s.arm ?? "down", t), look = pick(s.look ?? "center", t);
    const mv = MOUTH.hasOwnProperty(mood.val) ? mood.val : "neutral";
    if (mood.since > 0 && mv === "aha") V.sfx("ding", mood.since, 0.55);
    else if (mood.since > 0 && mv === "surprised") V.sfx("boop", mood.since, 0.4);
    // thân: nhún theo nhịp thở + bẹp-nảy khi đổi tâm trạng/tư thế
    const dt = t - Math.max(mood.since, arm.since);
    const dm = t - mood.since;
    const sq = dt >= 0 && dt < 0.5 ? Math.sin(Math.PI * dt / 0.5) * (1 - dt / 0.5) * 0.14 : 0;
    const bob = Math.sin(t * 2.3 + m.seed) * 1.3;
    const jump = mood.since > 0 && LID[mv] ? -Math.max(0, Math.sin(Math.PI * clamp(dm / 0.45))) * 7 : 0;
    m.body.setAttribute("transform", `translate(60 124) translate(0 ${bob + jump}) scale(${1 + sq} ${1 - sq}) translate(-60 -124)`);
    // nắp: bật mở khi "aha", hé khi ngạc nhiên, đóng lại khi về tâm trạng khác
    const a0 = LID[mood.prev] || 0, a1 = LID[mv] || 0;
    const lidA = a0 + (a1 - a0) * (a1 ? V.ease.outBack(dm / 0.4) : V.ease.out(dm / 0.3));
    m.lid.setAttribute("transform", `rotate(${lidA.toFixed(2)} 16 44)`);
    m.rays.setAttribute("opacity", mv === "aha" ? (0.55 * clamp(dm / 0.3) * (0.85 + 0.15 * Math.sin(t * 6))).toFixed(3) : "0");
    m.rays.setAttribute("transform", `translate(60 46) scale(${mv === "aha" ? 0.6 + 0.4 * V.ease.outBack(dm / 0.5) : 0.6}) translate(-60 -46)`);
    // mắt: nhìn + chớp tự động
    const lk = Array.isArray(look.val) ? look.val : LOOKS[look.val] || [0, 0];
    const lx = lk[0] + (mv === "think" ? 0.5 : 0), ly = lk[1] + (mv === "think" ? -0.7 : 0);
    const period = 3.1 + (m.seed % 7) * 0.13, ph = (t + m.seed * 0.37) % period;
    const blink = ph < 0.16 ? 1 - Math.sin(Math.PI * ph / 0.16) * 0.92 : 1;
    const eyeS = mv === "surprised" || mv === "aha" ? 1.12 : mv === "happy" ? 0.9 : 1;
    m.eyes.forEach((g, i) => {
      const cx = i ? 75 : 45;
      g.setAttribute("transform", `translate(${cx} 74) scale(${eyeS} ${eyeS * blink}) translate(${-cx} -74)`);
      const pu = g.querySelector(".pu"), hl = g.querySelector(".hl");
      pu.setAttribute("cx", cx + lx * 3.6); pu.setAttribute("cy", 74 + ly * 4);
      pu.setAttribute("r", mv === "surprised" ? 3.4 : 4.6);
      hl.setAttribute("cx", cx - 1.5 + lx * 3.6); hl.setAttribute("cy", 72.5 + ly * 4);
    });
    const b = BROWS[mv] || BROWS.neutral;
    m.bl.setAttribute("d", `M36 ${b[0][0]} L52 ${b[0][1]}`);
    m.br.setAttribute("d", `M68 ${b[1][0]} L84 ${b[1][1]}`);
    // miệng: theo tâm trạng, hoặc nhép theo giọng đọc
    let open = 0;
    const tk = s.talk;
    const talking = tk === true || (Array.isArray(tk) && t >= tk[0] && t < tk[1]);
    if (talking) {
      const w = (DATA.words || []).find((x) => t >= x.s && t < x.e);
      if (w) open = Math.sin(Math.PI * (t - w.s) / Math.max(0.08, w.e - w.s));
      else if (!DATA.words) open = Math.abs(Math.sin(t * 11)) * (0.6 + 0.4 * Math.sin(t * 3.7));
    }
    if (open > 0.05 || mv === "surprised") {
      const ry = mv === "surprised" ? 6 : 1.5 + 5.5 * open;
      m.mouth.setAttribute("d", `M54 96 a6 ${ry} 0 1 0 12 0 a6 ${ry} 0 1 0 -12 0 Z`);
      m.mouth.setAttribute("fill", "#ff8f7e");
    } else {
      m.mouth.setAttribute("d", MOUTH[mv]);
      m.mouth.setAttribute("fill", /Z$/.test(MOUTH[mv]) ? "#ff8f7e" : "none");
    }
    // tay: chuyển mượt giữa các tư thế, vẫy khi wave
    const pose = HANDS[arm.val] ? arm.val : "down";
    const from = HANDS[arm.prev] || HANDS.down, to = HANDS[pose];
    const ap = V.ease.outBack((t - arm.since) / 0.35);
    const hand = (i) => {
      let hx = lerp(from[i][0], to[i][0], ap), hy = lerp(from[i][1], to[i][1], ap);
      if (pose === "wave" && i === 1) { hx += Math.sin(t * 9) * 6; hy += Math.cos(t * 9) * 2; }
      if (pose === "point" && i === 1) hx += Math.sin(t * 4) * 1.5;
      if (pose === "pointLeft" && i === 0) hx -= Math.sin(t * 4) * 1.5;
      return [hx, hy];
    };
    const [lx2, ly2] = hand(0), [rx2, ry2] = hand(1);
    m.al.setAttribute("d", armPath(18, 82, lx2, ly2, -1));
    m.ar.setAttribute("d", armPath(102, 82, rx2, ry2, 1));
    m.hl.setAttribute("cx", lx2); m.hl.setAttribute("cy", ly2);
    m.hr.setAttribute("cx", rx2); m.hr.setAttribute("cy", ry2);
  };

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
  bg.innerHTML = '<div class="grid"></div><div class="glow a"></div><div class="glow b"></div><div class="tex"></div><div class="vignette"></div>';
  const cap = document.createElement("div");
  cap.id = "cap";
  const wm = document.createElement("div");
  wm.id = "wm";
  wm.textContent = DATA.watermark || "";
  const probe = document.createElement("div");
  probe.id = "safeprobe";
  const wipe = document.createElement("div");
  wipe.id = "wipe";
  wipe.innerHTML = '<div class="panel"></div><div class="label"></div>';
  document.body.prepend(probe);
  document.body.prepend(wm);
  document.body.prepend(cap);
  document.body.prepend(wipe);
  document.body.prepend(stage);
  document.body.prepend(bg);

  // Giao diện: script.json → theme, hoặc channel.yaml → brand.theme (render.py truyền vào DATA.theme)
  const ROOTEL = document.documentElement;
  V.applyTheme = (name) => { V.theme = name || "dark"; ROOTEL.dataset.theme = V.theme; };
  V.applyTheme(DATA.theme || document.body.dataset.theme || ROOTEL.dataset.theme);
  if (document.body.dataset.look) ROOTEL.dataset.look = document.body.dataset.look;

  // Ghi đè màu thương hiệu từ channel.yaml
  if (DATA.colors) {
    for (const [k, v] of Object.entries(DATA.colors)) document.documentElement.style.setProperty("--" + k, v);
  }
  hydrateIcons();

  // Nét "run tay" cho hình SVG ở giao diện paper/chalk: một bộ lọc dịch điểm ảnh nhẹ, đổi mẫu 6 lần/giây
  // (hiệu ứng "boil" như phim vẽ tay). Thêm data-crisp vào <svg> nào muốn giữ nét thẳng.
  const vfx = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  vfx.setAttribute("width", "0");
  vfx.setAttribute("height", "0");
  vfx.style.position = "absolute";
  vfx.innerHTML = '<filter id="v-rough" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" numOctaves="2" seed="1"/><feDisplacementMap in="SourceGraphic" xChannelSelector="R" yChannelSelector="G"/></filter>';
  document.body.appendChild(vfx);
  const roughTurb = vfx.querySelector("feTurbulence");
  const roughDisp = vfx.querySelector("feDisplacementMap");
  const ROUGH = { paper: 0.42, chalk: 0.5 };
  function setupRough() {
    const k = ROUGH[V.theme];
    const vm = Math.min(window.innerWidth, window.innerHeight) / 100;
    roughTurb.setAttribute("baseFrequency", (1 / (2.2 * vm)).toFixed(5));
    roughDisp.setAttribute("scale", ((k || 0) * vm).toFixed(2));
    stage.querySelectorAll("svg:not(.icon):not([data-crisp])").forEach((s) => {
      if (k) s.style.setProperty("filter", "url(#v-rough)"); else s.style.removeProperty("filter");
    });
  }
  setupRough();

  // ---------------------------------------------------------------- camera
  // Máy quay ảo: đẩy cận/lia tới phần tử đang được nhắc. Gọi trong V.scene mỗi khung:
  //   V.camera([
  //     { at: 0 },                                         // toàn cảnh
  //     { at: V.cue('ban', 2), on: '#desk', zoom: 1.35 },  // đẩy cận cái bàn
  //     { at: V.cue('tu', 5), on: '#cabinet' },            // lia sang tủ (zoom mặc định 1.25)
  //     { at: V.cue('ca', 8), zoom: 1 },                   // lùi về toàn cảnh
  //   ]);
  // Mỗi mốc: { at, on: phần tử | [x, y] vmin lệch khỏi tâm, zoom, dur=.9, strength=.85 (mức kéo về giữa), ease }.
  // Không gọi V.camera thì máy vẫn tự đẩy rất chậm (1 → 1.03) cho cảnh khỏi "đứng hình".
  // Tắt hẳn: <body data-camera="off">. Ở khung dọc mức zoom tự giảm còn 60%.
  // V.shake(at, amp=1) — rung máy khi va chạm (kèm tiếng thud).
  const camOff = (document.body.dataset.camera ?? DATA.camera ?? "on") === "off";
  let cam = null;
  let camKick = null;
  function neutralRect(el) {
    const st = [stage.style.transform, stage.style.translate, stage.style.scale];
    stage.style.transform = stage.style.translate = stage.style.scale = "none";
    const own = [el.style.translate, el.style.scale];
    el.style.translate = el.style.scale = "none";
    const r = el.getBoundingClientRect();
    [el.style.translate, el.style.scale] = own;
    [stage.style.transform, stage.style.translate, stage.style.scale] = st;
    return r;
  }
  function focusPx(on) {
    if (on == null) return [0, 0];
    const vm = Math.min(window.innerWidth, window.innerHeight) / 100;
    if (Array.isArray(on)) return [on[0] * vm, on[1] * vm];
    const el = E(on);
    if (!el) { V.warnings.push(`V.camera: không thấy phần tử ${on}`); return [0, 0]; }
    if (el.__camF && el.__camFonts === V.ready) return el.__camF;
    const r = neutralRect(el);
    el.__camF = [r.left + r.width / 2 - window.innerWidth / 2, r.top + r.height / 2 - window.innerHeight / 2];
    el.__camFonts = V.ready;
    return el.__camF;
  }
  V.camera = (keys, opts = {}) => {
    if (camOff || !keys || !keys.length) return;
    const ks = keys.slice().sort((a, b) => a.at - b.at);
    const target = (k) => {
      let z = k.zoom ?? (k.on != null ? 1.25 : 1);
      if (V.portrait) z = 1 + (z - 1) * 0.6;
      const f = focusPx(k.on), s = k.strength ?? 0.85;
      return [f[0] * s, f[1] * s, z];
    };
    let st = target(ks[0]);
    for (let i = 1; i < ks.length; i++) {
      const k = ks[i], tg = target(k);
      if (Math.abs(tg[2] - st[2]) > 0.12 && opts.sfx !== false) V.sfx("swish", k.at, 0.3);
      const p = (k.ease || V.ease.inOut)((V.t - k.at) / (k.dur ?? 0.9));
      if (p <= 0) break;
      st = [lerp(st[0], tg[0], p), lerp(st[1], tg[1], p), lerp(st[2], tg[2], p)];
    }
    cam = { fx: st[0], fy: st[1], z: st[2], drift: opts.drift !== false };
  };
  V.shake = (at, amp = 1, dur = 0.45, opts = {}) => {
    if (opts.sfx !== false) V.sfx("thud", at, 0.55 * Math.min(1.5, amp));
    const x = (V.t - at) / dur;
    if (x < 0 || x > 1 || camOff) return;
    const vm = Math.min(window.innerWidth, window.innerHeight) / 100;
    const d = Math.pow(1 - x, 2) * amp;
    camKick = [Math.sin(V.t * 73) * d * 0.9 * vm, Math.cos(V.t * 61) * d * 0.7 * vm, Math.sin(V.t * 47) * d * 0.5];
  };
  function applyCamera(t) {
    if (camOff) return;
    let { fx, fy, z, drift } = cam || { fx: 0, fy: 0, z: 1, drift: true };
    if (drift) z *= 1 + 0.03 * V.ease.inOut(t / V.D);
    const k = camKick || [0, 0, 0];
    stage.style.transform = `translate(${(-fx * z + k[0]).toFixed(2)}px, ${(-fy * z + k[1]).toFixed(2)}px) scale(${z.toFixed(4)})` +
      (k[2] ? ` rotate(${k[2].toFixed(3)}deg)` : "");
  }

  // ---------------------------------------------------------------- chuyển động "sống"
  // <… data-float> : phần tử bồng bềnh nhẹ (lên xuống + nghiêng chút). data-float="2" = biên độ gấp đôi.
  // Dùng thuộc tính transform nên vẫn kết hợp được với V.show (dùng translate/scale riêng).
  // Đừng đặt data-float lên phần tử mà code cảnh tự gán style.transform.
  let floats = null;
  function applyFloats(t) {
    if (!floats) floats = Array.from(stage.querySelectorAll("[data-float]")).map((el, i) => {
      const base = getComputedStyle(el).transform;
      return { el, a: parseFloat(el.dataset.float) || 1, ph: i * 1.7 + 0.6, base: base && base !== "none" ? base : "" };
    });
    for (const f of floats) {
      const y = Math.sin(t * 1.5 + f.ph) * 0.6 * f.a, r = Math.sin(t * 1.1 + f.ph * 1.3) * 0.7 * f.a;
      f.el.style.transform = `translateY(${y.toFixed(3)}vmin) rotate(${r.toFixed(3)}deg) ${f.base}`;
    }
  }

  // ---------------------------------------------------------------- chuyển cảnh
  // render.py truyền DATA.transIn / DATA.transOut = { type, dur, hold, label, dir }.
  //   zoom (mặc định trong cùng chương) · push · wipe (sang chương mới, kèm tên chương) · fade · cut
  // Cảnh cuối của cảnh trước và cảnh đầu của cảnh sau cùng diễn một nửa → nối liền qua chỗ cắt.
  // Không có DATA (mở file trực tiếp) → mờ vào/ra như cũ (data-fade-in / data-fade-out trên <body>).
  const TIN = DATA.transIn || null, TOUT = DATA.transOut || null;
  const fadeIn = parseFloat(document.body.dataset.fadeIn ?? DATA.fadeIn ?? 0.3);
  const fadeOut = parseFloat(document.body.dataset.fadeOut ?? DATA.fadeOut ?? 0.3);
  const TDUR = { zoom: [0.45, 0.35], push: [0.4, 0.3], wipe: [0.45, 0.45], fade: [0.3, 0.3] };
  if ((TIN && TIN.label) || (TOUT && TOUT.label)) wipe.querySelector(".label").textContent = (TIN && TIN.label) || TOUT.label;
  function applyTransitions(t) {
    let op = 1, sc = 1, tx = 0, blur = 0, wx = null;
    const D = V.D;
    if (!TIN && !TOUT) {
      const fi = fadeIn > 0 ? clamp(t / fadeIn) : 1;
      const fo = fadeOut > 0 ? clamp((D - t) / fadeOut) : 1;
      stage.style.opacity = Math.min(fi, fo);
      return;
    }
    if (TIN) {
      const d = TIN.dur ?? (TDUR[TIN.type] || [0.3])[0], dir = TIN.dir ?? 1;
      const p = V.ease.out(t / d);
      switch (TIN.type) {
        case "fade": op *= clamp(t / d); break;
        case "zoom": op *= clamp(t / (d * 0.7)); sc *= 0.9 + 0.1 * p; blur += (1 - p) * 0.7; break;
        case "push": op *= clamp(t / (d * 0.6)); tx += (1 - p) * 16 * dir; blur += (1 - p) * 1; break;
        case "wipe": {
          const w = V.ease.inOut((t - (TIN.hold ?? 0.2)) / d);
          if (w < 1) wx = -w;
          break;
        }
        default: break;
      }
    }
    if (TOUT) {
      const d = TOUT.dur ?? (TDUR[TOUT.type] || [0, 0.3])[1], dir = TOUT.dir ?? 1;
      const hold = TOUT.type === "wipe" ? (TOUT.hold ?? 0.25) : 0;
      const start = D - d - hold;
      const p = V.ease.in((t - start) / d);
      switch (TOUT.type) {
        case "fade": op *= clamp((D - t) / d); break;
        case "zoom": V.sfx("swish", start, 0.35); op *= 1 - p; sc *= 1 + 0.12 * p; blur += p * 0.7; break;
        case "push": V.sfx("swish", start, 0.4); op *= 1 - p; tx -= p * 16 * dir; blur += p * 1; break;
        case "wipe": {
          V.sfx("whoosh", start, 0.7);
          const w = V.ease.inOut((t - start) / d);
          if (w > 0) wx = 1 - w;
          break;
        }
        default: break;
      }
    }
    stage.style.opacity = op;
    stage.style.scale = sc === 1 ? "" : sc.toFixed(4);
    stage.style.translate = tx ? `${tx.toFixed(3)}vmin` : "";
    stage.style.filter = blur > 0.01 ? `blur(${blur.toFixed(3)}vmin)` : "";
    if (wx === null) wipe.style.visibility = "hidden";
    else {
      wipe.style.visibility = "visible";
      wipe.firstChild.style.translate = `${(wx * 135).toFixed(3)}vw`;
      const lb = wipe.lastChild;
      lb.style.translate = `${(wx * 135).toFixed(3)}vw`;
      lb.style.opacity = clamp(1 - Math.abs(wx) * 2.2);
    }
  }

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
    cam = null;
    camKick = null;
    applyTransitions(t);
    updateBg((DATA.globalOffset || 0) + t);
    if (ROUGH[V.theme]) roughTurb.setAttribute("seed", String(1 + (Math.floor(t * 6) % 4)));
    if (sceneFn) {
      try { sceneFn(t, V); }
      catch (e) { V.errors.push(`t=${t.toFixed(2)}s: ${e && e.message ? e.message : e}`); if (RENDER) throw e; else console.error(e); }
    }
    applyCamera(t);
    applyFloats(t);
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
  /** Chạy fn với máy quay + chuyển cảnh về trạng thái trung tính (đo bố cục thật, không bị zoom/lia làm lệch). */
  function neutral(fn) {
    const keys = ["transform", "translate", "scale", "filter"];
    const saved = keys.map((k) => stage.style[k]);
    keys.forEach((k) => { stage.style[k] = ""; });
    stage.style.transform = "none";
    try { return fn(); } finally { keys.forEach((k, i) => { stage.style[k] = saved[i]; }); }
  }
  const MIN_FONT = { land: 2.8, port: 3.2 }; // vmin — chừa chút dung sai so với quy định 3 / 3.4

  /** Tìm lỗi bố cục ở khung hiện tại: chữ tràn khung, ra ngoài vùng an toàn, chồng chữ, chữ quá nhỏ. */
  V.__lint = () => neutral(() => {
    const W = window.innerWidth, H = window.innerHeight;
    const vm = Math.min(W, H) / 100;
    const minFont = V.portrait ? MIN_FONT.port : MIN_FONT.land;
    const safe = probe.getBoundingClientRect();
    const items = [];
    const issues = [];
    stage.querySelectorAll("*").forEach((el) => {
      if (!hasOwnText(el)) return;
      if (el.closest("[data-lint-ignore]")) return; // chồng lấn có chủ ý (con dấu, nhãn đè…)
      const op = effOpacity(el);
      if (op < 0.35) return;
      const r = el.getBoundingClientRect();
      if (r.width < 2 || r.height < 2) return;
      const label = (el.id ? "#" + el.id : el.tagName.toLowerCase() + (el.className && typeof el.className === "string" ? "." + el.className.split(" ")[0] : "")) + ` "${el.textContent.trim().slice(0, 28)}"`;
      // cỡ chữ thật trên màn hình (chữ trong SVG nhân thêm tỉ lệ của viewBox)
      let fs = parseFloat(getComputedStyle(el).fontSize) || 0;
      if (el instanceof SVGElement && el.getScreenCTM) { const m = el.getScreenCTM(); if (m) fs *= Math.hypot(m.a, m.b); }
      if (fs && fs / vm < minFont - 0.01) issues.push(`CHỮ NHỎ ${(fs / vm).toFixed(1)}vmin (tối thiểu ${minFont}): ${label}`);
      // phần tử inline xuống dòng có nhiều hộp — dùng từng hộp để tránh báo chồng chữ giả
      const boxes = Array.from(el.getClientRects()).filter((b) => b.width > 1 && b.height > 1);
      items.push({ el, r, boxes: boxes.length ? boxes : [r], label });
    });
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
  });

  /**
   * Hình chiếm bao nhiêu vùng an toàn: khung bao của mọi thứ đang hiện (chữ, thẻ, SVG, ảnh, linh vật)
   * chia cho diện tích vùng an toàn. snap.py cảnh báo "HÌNH NHỎ" khi < 0.3 ở cuối cảnh.
   */
  V.__coverage = () => neutral(() => {
    const safe = probe.getBoundingClientRect();
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    stage.querySelectorAll("svg:not(.icon), img, .card, .pill, .mascot, *").forEach((el) => {
      const tag = el.tagName.toLowerCase();
      const visual = hasOwnText(el) || tag === "svg" || tag === "img" || el.classList.contains("card") || el.classList.contains("pill") || el.classList.contains("mascot");
      if (!visual || (el instanceof SVGElement && tag !== "svg") || el.closest(".icon")) return;
      if (effOpacity(el) < 0.35) return;
      let r = el.getBoundingClientRect();
      if (tag === "svg" && el.getBBox) { // khung của hình vẽ thật, không phải cả khung SVG (thường rộng 100%)
        try {
          const b = el.getBBox(), m = el.getScreenCTM();
          if (m && b.width) {
            const p = (x, y) => [m.a * x + m.c * y + m.e, m.b * x + m.d * y + m.f];
            const [ax, ay] = p(b.x, b.y), [bx, by] = p(b.x + b.width, b.y + b.height);
            r = { left: Math.max(r.left, Math.min(ax, bx)), top: Math.max(r.top, Math.min(ay, by)),
                  right: Math.min(r.right, Math.max(ax, bx)), bottom: Math.min(r.bottom, Math.max(ay, by)) };
            r.width = r.right - r.left; r.height = r.bottom - r.top;
          }
        } catch (e) { /* SVG chưa hiển thị */ }
      }
      if (r.width < 2 || r.height < 2) return;
      x0 = Math.min(x0, r.left); y0 = Math.min(y0, r.top); x1 = Math.max(x1, r.right); y1 = Math.max(y1, r.bottom);
    });
    if (x1 <= x0) return 0;
    const w = Math.min(x1, safe.right) - Math.max(x0, safe.left), h = Math.min(y1, safe.bottom) - Math.max(y0, safe.top);
    return Math.max(0, w) * Math.max(0, h) / (safe.width * safe.height);
  });

  // ---------------------------------------------------------------- chế độ xem thử
  V.ready = false;
  const whenFonts = document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve();
  whenFonts.then(async () => {
    setupRough(); // lúc này script cảnh đã chạy xong, đã có đủ các SVG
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
      // giao diện của tập: script.json → theme (ghim riêng), không có thì theme của style tập (styles/<tên>/style.yaml).
      // Tập chưa ghim style: nháp → style đang bật (channel.yaml → brand.style), đã duyệt trở đi → so-tay (như common.style_name)
      try {
        const sc = await (await fetch(base + "script.json", { cache: "no-store" })).json();
        let th = sc.theme;
        if (!th) {
          let st = sc.style;
          if (!st && (sc.status || "draft") === "draft") {
            const y = await (await fetch("/channel.yaml", { cache: "no-store" })).text();
            const mm = y.match(/^\s*style:\s*["']?([\w-]+)/m);
            st = mm && mm[1];
          }
          const sy = await (await fetch("/styles/" + (st || "so-tay") + "/style.yaml", { cache: "no-store" })).text();
          const mt = sy.match(/^theme:\s*["']?(\w+)/m);
          th = mt && mt[1];
        }
        if (th && !document.body.dataset.theme) { V.applyTheme(th); setupRough(); }
      } catch (e) { /* xem thử không có máy chủ */ }
      try {
        const res = await fetch(base + "build/timing.json", { cache: "no-store" });
        if (!res.ok) return "chưa có build/timing.json — chạy voice.py";
        const tm = await res.json();
        const it = tm.items && tm.items[m[1]];
        if (!it) return `timing.json chưa có cảnh ${m[1]} — chạy lại voice.py`;
        DATA.duration = it.duration;
        DATA.cues = it.cues;
        DATA.words = it.words;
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
