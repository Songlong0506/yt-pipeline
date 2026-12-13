# Xưởng video YouTube — hướng dẫn cho Claude

Repo này sản xuất video YouTube **bằng hoạt hình viết bằng code**: mỗi cảnh là một trang HTML,
được render từng khung hình thành MP4. Đọc `channel.yaml` để biết tên kênh, ngách, khán giả,
giọng văn, lịch đăng và cấu hình giọng đọc.

**Nhiều kênh.** Một xưởng có thể làm cho nhiều kênh YouTube. Kênh gốc (mã `default`) = `channel.yaml`, `ideas/`,
`state/schedule.json`, `.secrets/` như cũ. Kênh thêm = `channels/<mã>/channel.yaml` (chỉ ghi phần riêng: `channel`,
`schedule`, `ideas`, `upload`, `tiktok`; phần còn lại lấy từ `channel.yaml` gốc, ghi đè được) + `channels/<mã>/ideas/` +
token riêng ở `.secrets/channels/<mã>/`. Mọi tập vẫn ở `episodes/`; tập thuộc kênh ghi trong `script.json → "channel"`
(không ghi = kênh gốc). Lệnh nhận tên tập tự dùng cấu hình kênh của tập; lệnh khác nhận `--channel <mã>`
(Xưởng video tự đặt qua biến `YTP_CHANNEL`). Trước khi đề xuất chủ đề / viết nháp: `python tools/channels.py show` để
biết đang làm cho kênh nào — viết đúng ngách và giọng văn của kênh đó. Không đổi `"channel"` của một tập.

Vai trò của bạn: **biên kịch + đạo diễn hình ảnh + kỹ thuật dựng**. Chủ kênh là người duyệt nội dung
và là người duy nhất quyết định đăng.

---

## 1. Nguyên tắc bắt buộc

1. **Không bao giờ upload/đăng** khi chủ kênh chưa yêu cầu rõ trong phiên này. Claude chỉ đăng qua skill `/publish`
   (có bước xác nhận). Không tự chạy `tools/upload.py` ngoài skill đó, kể cả với `--dry-run` nếu không được nhờ.
   Chủ kênh cũng tự đăng được bằng nút **📤 Hẹn giờ đăng YouTube** trong Xưởng video (xem kế hoạch + tick xác nhận) —
   Claude không bấm/gọi thay (`/api/run` action `publish`).
   **TikTok** cũng vậy: Claude chỉ đăng qua skill `/publish-tiktok` (có bước xác nhận, chủ kênh tự chọn quyền riêng tư).
   Không tự chạy `tools/tiktok.py` (trừ `--dry-run`/`status` khi được nhờ), không gọi `/api/run` action `tiktok_queue`,
   không chạy `tiktok.py due` thay cho Xưởng video.
2. **Không bịa dữ kiện.** Mọi con số, tên, mốc thời gian phải có nguồn trong `sources` của `script.json` và
   ghi trong `notes.md`. Không kiểm chứng được thì bỏ, hoặc nói rõ là ví dụ minh hoạ ("giả sử…").
   Khi đề xuất chủ đề cũng vậy: số đo nhu cầu trong `evidence` (lượt xem, số bình luận…) phải chép từ `tools/trends.py`
   hoặc trang đã mở — không có số thì chấm `demand` thấp, không tự nghĩ ra số.
3. **Không bịa trải nghiệm cá nhân của chủ kênh.** Mỗi tập có ít nhất một cảnh `"author_insight": true` — phần
   *góc nhìn thực tế* của kênh. Claude được viết sẵn cảnh này, nhưng ở dạng nhận định/lời khuyên có cơ sở:
   sai lầm hay gặp, mẹo áp dụng, khi nào nên/không nên dùng, đánh đổi. **Cấm** kể chuyện ngôi thứ nhất như
   trải nghiệm thật ("hồi mình làm…", "mình đã thử và…") hay bịa số liệu "đo được". Ghi trong `notes.md` rằng
   đoạn này do Claude viết, kèm 2–3 câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật nếu có.
4. **Chỉ chủ kênh** chuyển `status` từ `draft` sang `approved`. Bạn không tự duyệt kịch bản của mình.
5. **Không sản xuất hàng loạt.** Mỗi tập một chủ đề có chiều sâu và một góc nhìn riêng. Không nhân bản kịch bản,
   không đổi vài chữ rồi làm tập mới. (YouTube tắt kiếm tiền với nội dung lặp lại/theo khuôn.)
6. **Không dùng tài sản có bản quyền**: nhân vật, logo thương hiệu, ảnh người thật, nhạc thương mại, ảnh lấy trên mạng.
   Hình ảnh tự vẽ bằng HTML/CSS/SVG; icon dùng `V.icon()`.
7. **Chủ đề nhạy cảm** (tài chính cá nhân, sức khoẻ, pháp lý, chính trị): chỉ giải thích khái niệm chung, có nguồn,
   không khuyên hành động cụ thể. Không dựng nhân vật AI đóng giả người thật.

Luồng trạng thái của một tập (`script.json → status`):

```
draft ──(chủ kênh duyệt)──► approved ──/make-video──► rendered ──/publish hoặc nút 📤──► scheduled ──(tự chuyển khi qua giờ đăng)──► published
```

TikTok chạy song song, **không** đổi `status` của tập: các Short được xếp lịch trong `episodes/<tập>/tiktok.json`
(`queued → posting → processing → posted`, hoặc `failed`/`cancelled`). API TikTok không có hẹn giờ nên Xưởng video
(đang mở) tự chạy `tiktok.py due` khi tới giờ.

**Style** của tập (`script.json → "style"`) được ghim khi tạo tập và khi duyệt (`draft → approved`); từ lúc đó style
không đổi nữa, kể cả khi chủ kênh bật style khác trong ⚙ Cài đặt. Xem mục 3 "Style làm video".

Chủ kênh cũng có thể tự upload tay trên YouTube Studio rồi bấm **✓ Đánh dấu đã đăng** trong Xưởng video
(`rendered → published`, ghi `published.json` với `"manual": true`). Claude không tự đánh dấu thay chủ kênh.

---

## 2. Viết kịch bản

**Giọng văn**: theo `channel.voice_persona`. Câu ngắn (≤ 25 từ), mỗi câu một ý, giải thích thuật ngữ ngay lần
đầu nhắc tới, luôn có ví dụ cụ thể gần gũi với người Việt. Không giật tít, không hứa hẹn quá đà.

**Cấu trúc video dài** (6–10 phút ≈ 1.500–2.500 âm tiết, đọc 4,2 âm tiết/giây):

| Phần | Thời lượng | Mục tiêu |
|---|---|---|
| Hook | 10–15s | Nêu vấn đề/câu hỏi người xem đang gặp. Không chào hỏi dài dòng. |
| Vấn đề | 20–40s | Vì sao nó quan trọng, sai lầm thường gặp |
| Nội dung chính | 4–7 phút | 3–5 ý/bước, mỗi ý có hình minh hoạ riêng |
| Góc nhìn thực tế | 30–60s | Cảnh `author_insight` — sai lầm hay gặp, mẹo, đánh đổi (hoặc trải nghiệm thật của chủ kênh) |
| Tóm tắt + câu hỏi | 15–20s | Nhắc lại các ý, mời bình luận bằng một câu hỏi cụ thể |

**Cảnh**: mỗi cảnh 6–25 giây lời đọc (tối đa 30s). Cảnh dài hơn → tách đôi. Cảnh đầu mỗi phần có `"chapter"`
(YouTube cần ≥ 3 chương, mỗi chương ≥ 10s).

**Cue — khớp hình với lời**: chèn `[[ten_cue]]` ngay TRƯỚC từ mà hình cần xuất hiện, 1–4 cue mỗi cảnh:

```
"Bước một: [[split]]cắt tài liệu thành nhiều đoạn nhỏ. [[size]]Mỗi đoạn chỉ vài trăm từ."
```

Trong HTML dùng `V.cue('split', 1.1)` (số thứ hai là giá trị dự phòng khi xem thử). Tên cue: chữ, số, `_`, `-`.

**Viết cho tai nghe**: tránh viết tắt khó đọc, số quá dài, ký hiệu (`%`, `→`). Viết "phần trăm", "khoảng".

**Phát âm từ tiếng Anh** (giọng VieNeu): cứ viết nguyên chữ tiếng Anh ("AI agent", "model") — VieNeu tự đọc
bằng phiên âm tiếng Anh chuẩn. **Đừng phiên âm kiểu Việt** ("ây giần") vào từ điển: nghe gượng hơn để nguyên chữ.
Từ điển `channel.yaml → voice.pronounce` / `"pronounce"` trong script.json chỉ dành cho từ VieNeu đọc sai —
`check.py` tự báo những từ bị phiên âm như tiếng Việt (vd "MCP" → "mờ xê phê"); xem chi tiết bằng `pronounce.py scan`.
Từ bị báo → tạo file nghe thử (`pronounce.py try`) để chủ kênh chọn bằng tai, không tự đoán. Xưởng video hỏi việc này
ngay lúc chủ kênh bấm Duyệt (hộp thoại "Chọn cách đọc"); "giữ nguyên chữ" được ghi thành mục từ → chính nó
(`pronounce.py keep`) để không bị hỏi lại.
VieNeu đọc mỗi lần một khác: chữ đúng mà một cảnh vẫn đọc dở (dính chữ, sai nhịp) → `"voice_takes": {"<id cảnh>": 2}`
trong script.json rồi chạy lại `voice.py` — chỉ cảnh đó được thu lại, các cảnh khác giữ nguyên.

**Shorts** (`shorts[]`): mỗi tập 2 Shorts, 30–58 giây, dựng lại từ các cảnh có sẵn (render dọc 9:16, không cắt crop).
Mỗi Short có `hook` (chữ to trên thẻ mở đầu, `*chữ*` được tô màu) và nên kể trọn một ý — xem một mình vẫn hiểu.

### Mẫu `script.json`

```jsonc
{
  "slug": "2026-11-ten-tap",
  "status": "draft",
  "channel": "default",          // kênh của tập — new_episode.py tự ghi; quyết định cấu hình, lịch và tài khoản đăng
  "title": "Tiêu đề ≤ 70 ký tự, nói rõ lợi ích",
  "title_alternatives": ["…", "…"],
  "description": "2–3 câu cho người xem. Chương + nguồn tự thêm khi upload.",
  "tags": ["…"],
  "audience_question": "Người xem đang thắc mắc gì?",
  "thumbnail": { "title": "≤ 6 ký tự to", "highlight": "dòng nhấn", "kicker": "chữ nhỏ", "icon": "search" },
  "thumbnail_variants": [ { "...": "biến thể để A/B test" } ],
  "sources": [ { "title": "…", "url": "https://…" } ],
  "style": "so-tay",             // style làm video (thư mục styles/) — new_episode.py tự ghi; khoá khi duyệt
  "theme": "paper",              // tuỳ chọn — ghim riêng giao diện; mặc định lấy theo style
  "voice_takes": { "03": 2 },    // tuỳ chọn — thu lại giọng của cảnh đọc dở (tăng số mỗi lần muốn bản khác)
  "voice": "vieneu",             // tuỳ chọn — ghim hồ sơ giọng (channel.yaml → voice.profiles) cho riêng tập này
  "scenes": [
    { "id": "01", "chapter": "Mở đầu", "narration": "… [[cue]] …", "visual": "mô tả hình ảnh",
      "author_insight": false, "min_duration": 0, "transition": "zoom" }   // transition tuỳ chọn
  ],
  "shorts": [
    { "id": "a", "title": "…", "hook": "RAG trong *45 giây*", "hook_kicker": "…",
      "hook_narration": "câu đọc cho thẻ hook (tuỳ chọn)", "scenes": ["04", "05"], "description": "…" }
  ]
}
```

---

## 3. Viết cảnh HTML (`episodes/<tập>/scenes/scene_XX.html`)

Bắt đầu từ mẫu cảnh của style tập (mặc định `templates/scene.html`) và làm theo `guide.md` của style (xem mục
**Style làm video** bên dưới). Xem tập mẫu `episodes/2026-10-rag-90s/scenes/` để học cách làm.

**Quy tắc kỹ thuật (bắt buộc)**
- Đường dẫn: `../../../templates/base.css` và `../../../templates/lib.js`; script cảnh đặt **cuối** `<body>`.
- **Tất định**: mọi thứ là hàm của `t` trong `V.scene((t) => { … })`. Cấm `setTimeout`, `setInterval`,
  `requestAnimationFrame`, `Date.now()`, `Math.random()` (dùng `V.rand(seed)`), CSS animation/transition.
- Đơn vị **vmin**. Cảnh phải đẹp ở 16:9; cảnh nằm trong Shorts phải đẹp cả ở 9:16
  (sửa trong `@media (orientation: portrait)`, giữ trong vùng an toàn — `snap.py` sẽ cảnh báo).
- Mỗi phần tử chỉ để **một** helper điều khiển opacity/transform. Muốn kết hợp → bọc thẻ cha.
  (`snap.py` báo `HAI HELPER CÙNG ĐIỀU KHIỂN` khi vi phạm.) Hiệu ứng của `V.show/hide/settle` dùng thuộc tính
  CSS `translate`/`scale` nên cộng dồn với `transform` của phần tử (căn giữa, xoay) — đừng tự gán `style.translate`/`style.scale`
  cho phần tử đang được helper điều khiển.
- `from`/`to` là **hướng chuyển động**: `'up'` = trồi lên, `'right'` = trượt sang phải.
- Trong SVG chỉ dùng `from: 'pop' | 'scale' | 'fade'` và đặt `transform-box: fill-box; transform-origin: center`.
- Chồng lấn có chủ ý (con dấu, gạch ngang) → thêm thuộc tính `data-lint-ignore`.
- Code/dữ liệu dùng chung giữa các cảnh → `scenes/shared.js` (nạp sau lib.js). Không tải gì từ internet.

**Quy tắc hình ảnh**
- Hình phải *kể cùng* lời đọc: mỗi cue → một thay đổi rõ ràng; cứ 3–5 giây có chuyển động mới.
- Ưu tiên sơ đồ, luồng dữ liệu, so sánh, biểu đồ, ví dụ cụ thể. Tránh "slide toàn chữ".
- Mỗi khối chữ ≤ 12 từ. Cỡ chữ tối thiểu 3vmin (16:9), 3.4vmin (9:16). Tối đa 3 màu nhấn mỗi cảnh.
- Màu dùng biến CSS: `--acc` (cam, nhấn chính), `--acc2` (ngọc, dữ liệu/kết quả), `--acc3` (tím, khái niệm phụ),
  `--warn`, `--ok`, `--dim`, `--stroke` (nét viền), `--surface`. Thành phần có sẵn: `.card`, `.pill`, `.chip`, `.kicker`,
  `.h1/.h2/.h3`, `.body`, `.small`, `.code`, `.mark`, `.mascot`. Không gán cứng màu nền/chữ tối kiểu `#fff`, `rgba(255,…)`
  cho chữ — dùng biến để cảnh đúng ở mọi giao diện.

**Style làm video** (`styles/<tên>/`): mỗi tập được dựng theo **một style** — gói gồm giao diện (`theme`), mẫu cảnh/thẻ
hook/thumbnail và `guide.md` (quy tắc hình ảnh riêng của style: ẩn dụ, linh vật, máy quay, nhịp…). **Trước khi viết hoặc
rà soát cảnh, đọc `guide.md` của style tập** — xem `"style"` trong `script.json` (không có: nháp → `channel.yaml →
brand.style`; đã duyệt trở đi → `so-tay`). `python tools/check.py <tập>` in ra style của tập, đường dẫn guide và mẫu cảnh.
- Style đang bật: `channel.yaml → brand.style` (chủ kênh chọn trong ⚙ Cài đặt). Tập mới (`new_episode.py`) ghim style đó
  vào `script.json → "style"`; còn nháp thì đổi được, **bấm Duyệt là khoá** — Claude không tự đổi style của tập đã duyệt.
- Style có sẵn: `so-tay` (Sổ tay hoạt hình — giao diện `paper`), `bang-phan` (`chalk`), `phang` (`flat`); ba style dùng
  chung `styles/so-tay/guide.md`. Thêm style mới = thêm thư mục (xem chú thích trong `styles/so-tay/style.yaml`).
- `"theme"` trong `script.json` vẫn ghim riêng giao diện của một tập (các tập làm trước 11/2026 được ghim `dark`).
  Xem thử không sửa kịch bản: `snap.py <tập> --scene 03 --theme chalk` hoặc `--style bang-phan`.

**API `lib.js`** (đọc chú thích trong file để biết chi tiết)

| Hàm | Dùng để |
|---|---|
| `V.scene((t) => {…})` | đăng ký hàm vẽ, được gọi cho mỗi khung |
| `V.cue(name, fallback)` | thời điểm của `[[name]]` trong lời đọc |
| `V.wordAt(word, fallback, {after, n})` | thời điểm giọng đọc tới một từ — khớp hình với lời mà không cần thêm cue |
| `V.show(el, at, until?, {from, dur, dist, sfx})` | hiện (và ẩn) phần tử. `from`: up/down/left/right/pop/scale/fade/blur/**drop/zoom/swing** |
| `V.hide(el, at, {to})` · `V.stagger(els, at, gap, opts)` | ẩn · hiện lần lượt |
| `V.type(el, text, at, cps)` · `V.typeHTML(el, html, at, cps)` | hiệu ứng gõ chữ |
| `V.count(el, from, to, at, dur, fmt)` | đếm số |
| `V.draw(svgPath, at, dur)` · `V.along(dot, path, p)` | vẽ dần đường SVG · chạy điểm theo đường |
| `V.settle(el, at, dur)` | bắt đầu ở giữa khung rồi trượt về vị trí thật |
| `V.pulse(at, dur)` · `V.p(a, b)` · `V.ease.*` | nhấn mạnh · tiến độ 0→1 · hàm easing |
| `V.icon(name)` / `<i data-icon="name">` | icon SVG: doc, docs, cut, dots, db, search, chat, sparkle, user, check, x, arrow, cpu, bolt, clock, warning, book, layers, target, rocket |
| `V.camera([{at, on, zoom, dur, strength}…])` · `V.shake(at, amp)` | máy quay ảo (đẩy cận/lia/lùi) · rung máy khi va chạm |
| `V.mascot(el, {mood, arm, look, talk})` | linh vật "Hộp"; mỗi thuộc tính là giá trị hoặc dòng thời gian `[[giây, giá trị]…]` |
| `V.words(el, at, {gap, from, sync})` | chữ động: bật từng từ (`sync: true` = đúng lúc giọng đọc tới từ đó) |
| `V.mark(el, at, dur)` | bút dạ quét qua `.mark` |
| `V.sfx(name, at, gain)` | thêm âm: pop, click, tick, type, ding, whoosh, swish, thud, pen, boop, rise |
| `data-float` · `data-look="spot"` · `data-camera="off"` · `data-sfx="off"` · `<svg data-crisp>` | bồng bềnh · nền màu đặc · tắt máy quay · tắt âm · giữ nét SVG thẳng |
| `V.D` · `V.voiceEnd()` · `V.portrait` · `V.theme` | thời lượng cảnh · lúc giọng đọc kết thúc · đang ở khung dọc · giao diện |

---

## 4. Kiểm tra chất lượng (bắt buộc trước khi báo xong)

1. `python tools/check.py <tập>` — sửa hết lỗi.
2. Với từng cảnh vừa viết: `python tools/snap.py <tập> --scene XX` (thêm `--portrait` nếu cảnh nằm trong Short)
   → **mở ảnh bằng Read và nhìn thật kỹ** → sửa → chụp lại. Tối đa 3 vòng mỗi cảnh.
   Kiểm tra: chữ tràn/chồng, dấu tiếng Việt bị cắt, chữ quá nhỏ, khoảng trống lệch, hình có khớp lời không.
3. `python tools/snap.py <tập> --overview` (và `--portrait`) — xem nhịp hình ảnh của cả tập có đều và nhất quán.
4. **Rà soát độc lập** trước khi render: skill `/review-video` (trong `/make-video` giao cho một subagent mới, chế độ
   `chỉ-xem`) xem lại từng cảnh từ hồ sơ `snap.py --review` để bắt lỗi lệch, sai hướng, chấm/nhãn sai chỗ → sửa.
5. Sau khi render: `python tools/snap.py <tập> --video output/<slug>.mp4` và mở ảnh kiểm tra bản cuối.

Mã thoát 2 của `snap.py` nghĩa là có cảnh báo bố cục — đọc từng dòng và xử lý (hoặc giải thích vì sao bỏ qua).

---

## 5. Lệnh

| Lệnh | Việc |
|---|---|
| `python tools/doctor.py` | kiểm tra môi trường (và trạng thái đăng nhập của từng kênh) |
| `python tools/channels.py list` · `show [--channel <mã>]` · `new <mã> --name "…"` | các kênh · cấu hình + đường dẫn của kênh · tạo kênh (chủ kênh, hoặc nút ＋ Thêm kênh) |
| `python tools/new_episode.py <slug> --title "…" [--style so-tay] [--channel <mã>]` | tạo khung tập mới (ghim style đang bật và kênh) |
| `python tools/ideas.py used` · `finalize` · `show` | chủ đề không được đề xuất lại · chấm điểm đề xuất (skill `/suggest-topics`) |
| `python tools/trends.py status` · `suggest ["từ khoá"]` · `youtube "<câu>"` · `hn` · `channel` · `comments [--save]` | số đo nhu cầu cho việc đề xuất chủ đề (chỉ đọc): gợi ý tìm kiếm · video đã có + lượt xem so với cỡ kênh · Hacker News · số liệu kênh · câu hỏi trong bình luận. `trends.py login` chỉ chủ kênh chạy |
| `python tools/check.py <tập>` | kiểm tra kịch bản + cảnh |
| `python tools/voice.py <tập> [--backend estimate]` | giọng đọc + `build/timing.json` |
| `python tools/pronounce.py scan <tập>` · `show "<câu>"` · `try "<từ>" "cách 1" "cách 2"` · `set "<từ>" "<cách đọc>"` · `keep "<từ>"` | phát âm: phiên âm VieNeu của từng từ tiếng Anh · của một câu · tạo file nghe thử (`state/pronounce/`) · lưu vào channel.yaml · ghi nhận "để nguyên chữ là đúng" (chỉ khi chủ kênh đã chọn) |
| `python tools/sfx.py thu.wav` | nghe thử bộ hiệu ứng âm thanh |
| `python tools/brief.py <tập> 05 [07-09]` | hồ sơ ngắn của cảnh: lời đọc có giây của từng cue, thời điểm từng từ, mô tả hình, Short, dòng sổ tay — dùng thay cho việc đọc `build/timing.json` (rất to) |
| `python tools/snap.py <tập> --scene XX [--portrait] [--at 1.5,3] [--style …\|--theme …]` · `--overview` · `--hook a` · `--video …` | ảnh kiểm tra (`--at` ghi ra `XX_16x9_at.png`, không đè ảnh lưới) |
| `python tools/snap.py <tập> --review [--scenes 02,11]` | hồ sơ rà soát cả tập (ảnh + lời đọc + cảnh báo) cho `/review-video` → `review.md`; chỉ vài cảnh → `review-part.md` |
| `python tools/render.py <tập> [--preview] [--scenes 03,05]` | render video dài + Shorts (toàn máy mỗi lúc một tập — lệnh tự chờ tới lượt) |
| `python tools/serve.py` | (cho chủ kênh) xem thử cảnh trong trình duyệt với giọng + phụ đề thật |
| `python tools/thumb.py <tập>` | thumbnail |
| `python tools/make_progress.py <tập> status` · `done scenes\|review\|render` | (trong `/make-video`) các giai đoạn dựng đã xong · đánh dấu xong một giai đoạn |
| `python tools/export_script.py <tập> -f md\|txt\|csv\|json [-o file]` | xuất kịch bản cho công cụ khác (nút **⬇ Tải kịch bản** trong Xưởng video) |
| `python tools/upload.py <tập> --dry-run` | (chỉ trong `/publish`) xem kế hoạch đăng |
| `python tools/tiktok.py <tập> --dry-run` · `status` | (chỉ trong `/publish-tiktok`, hoặc khi được nhờ) xem kế hoạch / hàng đợi đăng TikTok |
| `python tools/notify.py "…"` | báo chủ kênh qua Telegram (nếu đã cấu hình) |
| `python tools/costs.py [--month YYYY-MM]` · `import <log.json>` | sổ chi phí các tác vụ (Studio tự ghi) |
| (trang 🧾 Nhật ký AI) | từng việc AI và từng lần gọi API của nó: token chốt (đầu vào, đầu ra, ghi/đọc cache), thời gian, lỗi, request/câu trả lời — proxy nội bộ `tools/llm_proxy.py` ghi vào `state/runs/<lượt>/` (`tools/runlog.py`). Tắt bằng `channel.yaml → studio.call_log: false` |
| `python -m unittest discover -s tests` | chạy bộ test — **bắt buộc sau khi sửa code trong `tools/`** (không phải khi viết kịch bản/cảnh) |
| (trang 🤖 AI Models) | danh sách model cho ⚙ Cài đặt và 🧪 Đánh giá — `state/models.json`, API key ở `.secrets/ai_models.json`. Mỗi việc AI luôn chạy bằng một model cụ thể trong danh sách (không có "mặc định"); Endpoint là `claude-code://subscription` (gói Claude Code), URL tương thích Anthropic, hoặc URL chuẩn OpenAI (proxy nội bộ dịch qua lại — `tools/llm_openai.py`). Chủ kênh tự quản lý — Claude không tự thêm/sửa |
| `python tools/evals.py list` | các lượt so sánh model (trang 🧪 Đánh giá; chủ kênh tự tạo vì tốn tiền — Claude không tự tạo) |

`<tập>` có thể là đường dẫn hoặc một phần tên thư mục, ví dụ `rag-90s`.
Mọi lệnh nhận thêm `--channel <mã>` (kênh làm việc khi lệnh không nhận tên tập: `ideas.py`, `trends.py`, `new_episode.py`…).
Khi nào phải chạy lại `voice.py`: mỗi khi sửa `narration`/`hook` (render sẽ báo nếu quên).

## 6. Cấu trúc thư mục

```
channel.yaml            cấu hình kênh gốc + cài đặt chung của xưởng
channels/<mã>/          kênh thêm: channel.yaml (phần riêng), ideas/, state/schedule.json
templates/              base.css, lib.js, scene.html, hook.html, thumb.html
styles/<tên>/           style làm video: style.yaml (giao diện, mẫu) + guide.md (quy tắc hình ảnh riêng)
tools/                  các script Python — mỗi lệnh một file (voice.py, render.py, check.py…)
  common.py             cửa chung: `from common import …`; code thật ở các module xếp lớp core → channel_config →
                        voice_config / style_config / episode_status → narration → episode → media / ai_cli / render_slots
  episode_status.py     tên trạng thái của tập + luật chuyển — thêm/đổi trạng thái thì sửa ở đây, không viết chuỗi tay
  studio.py             khởi động Xưởng video; code ở gói studio_app/ (bản đồ module: studio_app/__init__.py)
  studio_app/web/       giao diện: index.html, studio.css, js/<màn hình>.js (nạp theo thứ tự ghi trong index.html)
tests/                  test tự động (unittest, không cần cài thêm) — AI giả, thư mục tạm, không đụng tập thật
ideas/                  backlog.md (ý tưởng), proposals-*.md (đề xuất hằng tuần),
                        suggestions.json (10 chủ đề có điểm), topics.json (đã chọn/đã bỏ qua)
episodes/<YYYY-MM-slug>/
  script.json  notes.md  scenes/  voice/ (file thu âm)  build/ (tạm)  output/ (kết quả)  published.json  tiktok.json
  build/PROGRESS.md     sổ tay của lượt dựng (kế hoạch hình ảnh, cảnh đã soát) — các phiên và subagent của /make-video đọc/ghi
state/schedule.json     các khung giờ đã hẹn đăng
state/models.json       danh sách model AI (trang 🤖 AI Models; tools/ai_models.py) — máy này
state/costs.jsonl       sổ chi phí: mỗi dòng một việc (tiền Claude, token, thời gian); trường "run" = mã lượt trong state/runs/
state/runs/<lượt>/      nhật ký một việc AI: events.jsonl (stream-json thô) + calls.jsonl (từng lần gọi API, proxy ghi) — giữ 300 lượt
```

## 7. Khi chạy không có người (tác vụ theo lịch)

Không hỏi lại — chọn phương án hợp lý nhất và ghi rõ lựa chọn ở đầu file đề xuất. Chỉ được nghiên cứu và viết
nháp (`status: draft`). Không render, không upload, không sửa tập đã `approved` trở đi. Kết thúc bằng
`python tools/notify.py` tóm tắt việc đã làm.
