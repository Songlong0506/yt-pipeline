---
name: make-video
description: Dựng video hoàn chỉnh từ một kịch bản ĐÃ DUYỆT trong episodes/ — tạo giọng đọc, viết các cảnh hoạt hình HTML, tự soát từng khung hình, render video dài 16:9 + Shorts 9:16, làm thumbnail. Dùng khi chủ kênh nói "làm video", "dựng tập…", "/make-video &lt;tập&gt;".
argument-hint: "<tập> [preview] [phase=scenes|review|render] [tiếp-tục] [review-model=<opus|sonnet|haiku|fable>]"
---

# Dựng video

Tập cần làm: `$0` (đường dẫn hoặc một phần tên thư mục trong `episodes/`). Có chữ `preview` trong `$ARGUMENTS`
→ chỉ render bản xem nhanh (`--preview`) và dừng trước bước thumbnail. Có `review-model=<dòng model>` (Xưởng video thêm
theo ⚙ Cài đặt → model cho "Rà soát hình ảnh") → subagent rà soát ở giai đoạn 2 chạy bằng dòng model đó.

Đọc `CLAUDE.md` mục 3–4 trước khi bắt đầu. Tạo task list cho các bước của giai đoạn đang làm và cập nhật khi xong từng bước.

## Ba giai đoạn — mỗi giai đoạn một phiên

Việc dựng chia thành ba giai đoạn. Xưởng video chạy mỗi giai đoạn trong **một phiên mới** để phiên sau không phải mang
theo code và ảnh chụp của phiên trước (một phiên ôm cả tập phình tới hơn nửa triệu token, mỗi lượt gọi đọc lại hết).

| `phase=` | Giai đoạn | Bước |
|---|---|---|
| `scenes` | 1 — Giọng đọc + viết cảnh | 0, 1, 2, 3 |
| `review` | 2 — Rà soát độc lập + sửa | 4 |
| `render` | 3 — Render + thumbnail | 5, 6 |

- Có `phase=<x>` trong `$ARGUMENTS` → **chỉ làm giai đoạn đó** rồi dừng; Xưởng video tự mở phiên mới cho giai đoạn kế.
  Không có `phase=` (gõ tay, trang 🧪 Đánh giá) → làm lần lượt cả ba trong phiên này.
- **Cuối mỗi giai đoạn**, khi mọi bước của nó đã xong: `python tools/make_progress.py <tập> done <scenes|review|render>`.
  Xưởng video chỉ chạy tiếp khi thấy dấu này. Phải dừng giữa chừng để chờ chủ kênh (vd chọn cách phát âm) → **không**
  đánh dấu, nói rõ đang chờ gì.
- **Sổ tay `episodes/<tập>/build/PROGRESS.md`** là trí nhớ chung giữa các phiên và các subagent. Phiên nào cũng đọc nó
  trước tiên (nếu có) và ghi vào ngay khi xong từng việc — đừng để dồn tới cuối:
  - `## Kế hoạch hình ảnh` — ẩn dụ chủ đạo, màu của từng khái niệm, những gì có trong `scenes/shared.js`, mỗi cảnh một
    dòng bố cục dự kiến (viết ở bước 2.1).
  - `## Cảnh` — mỗi cảnh một dòng: `- [x] 07 — đã soát 16:9 + 9:16` hoặc `- [ ] 08 — đã viết, chưa soát`, kèm tồn đọng.
  - `## Rà soát` — vòng nào đã chạy, cảnh nào đã sửa, lỗi còn lại.
- Có chữ `tiếp-tục` trong `$ARGUMENTS`, hoặc sổ tay đã có nội dung → đây là phiên **làm tiếp** một giai đoạn bị ngắt
  (thường do hết hạn mức). Đọc sổ tay, đối chiếu với file trên đĩa, **không làm lại phần đã ghi là xong**. Việc cuối
  cùng trong sổ có thể còn dở (file vừa viết nhưng chưa soát) → kiểm tra lại đúng việc đó rồi đi tiếp.
- Không có `phase=` mà `python tools/make_progress.py <tập> status` báo `render` đã ✓ → đây là lượt dựng lại: xoá sổ tay
  cũ (`build/PROGRESS.md`) rồi bắt đầu từ đầu.

---

# Giai đoạn 1 — `scenes`

## Bước 0 — Điều kiện
1. Mở `episodes/<tập>/script.json`.
   - `status` phải là `approved` (hoặc `rendered` nếu đang làm lại). Nếu là `draft` → **dừng**, nhắc chủ kênh duyệt
     (đổi status thành `approved`) — đây là bước kiểm duyệt bắt buộc của con người.
   - Lời đọc không được còn `TODO`. Nếu còn → dừng, nhờ chủ kênh viết/duyệt đoạn đó.
2. `python tools/check.py <tập>` → nếu có lỗi kịch bản thì báo chủ kênh, không tự ý đổi nội dung đã duyệt
   (được sửa lỗi chính tả hiển nhiên và cú pháp cue).
3. **Style của tập**: dòng `Style:` mà check.py in ra cho biết tập dựng theo style nào (`script.json → "style"`, đã ghim
   khi duyệt), file quy tắc hình ảnh (`styles/<tên>/guide.md`) và mẫu cảnh. **Đọc kỹ guide.md đó** — quy tắc trong đó
   bắt buộc như CLAUDE.md mục 3. Không tự đổi `"style"` của tập đã duyệt; thấy style không hợp nội dung thì ghi vào
   sổ tay (mục `## Tồn đọng`) để giai đoạn 3 đưa vào `output/REVIEW.md` cho chủ kênh quyết định.

## Bước 1 — Giọng đọc
Trước tiên `python tools/pronounce.py scan <tập>`. (Xưởng video đã hỏi chủ kênh cách đọc lúc bấm Duyệt và lưu vào
`channel.yaml` — kể cả lựa chọn "giữ nguyên chữ" (`pronounce.py keep`) — nên thường không còn từ nào bị đánh dấu.) Từ bị đánh dấu "đang đọc như tiếng Việt" → tạo file nghe thử
(`pronounce.py try "<từ>" "phương án 1" "phương án 2" …`; luôn có sẵn phương án để nguyên chữ), báo chủ kênh đường dẫn
`state/pronounce/<từ>/index.html` và **dừng chờ chủ kênh chọn** (`pronounce.py set …`) — đừng tự chọn.
Không có từ bị đánh dấu → làm tiếp. Chạy không có người → làm tiếp, ghi các từ bị đánh dấu vào sổ tay (`## Tồn đọng`).
Không tự thêm phiên âm kiểu Việt cho từ VieNeu đã đọc kiểu Anh.

`python tools/voice.py <tập>` (backend theo `channel.yaml`). Nếu backend là `recorded` mà thiếu file thu âm,
tool sẽ tạo `voice/KICH_BAN_THU_AM.md` → báo chủ kênh danh sách cần thu, rồi làm tiếp với
`--backend estimate` để dựng hình trước (ghi điều này vào sổ tay để báo cáo cuối nói rõ).
Đọc bảng thời lượng in ra: đó là độ dài thật của từng cảnh và mốc của từng cue.

## Bước 2 — Viết cảnh theo lô

### 2.1 Kế hoạch hình ảnh (phiên chính tự làm)
Đọc toàn bộ `narration` + `visual` trong script.json và `build/timing.json`. Rồi:
1. Chọn **một ngôn ngữ hình ảnh cho cả tập**: ẩn dụ chủ đạo, màu cho từng khái niệm (cùng khái niệm cùng màu ở mọi cảnh),
   các hình/nhân vật lặp lại. Với style `so-tay`: một hình chính to, máy quay, linh vật, đổi nhịp, không slide chữ.
2. Viết `scenes/shared.js` — dữ liệu và hàm vẽ dùng ở nhiều cảnh (mẫu tham khảo:
   `episodes/2026-11-agent-memory/scenes_v2/`; đọc vừa đủ để học cách làm, không cần đọc hết).
   Muốn chạy thử `shared.js` thì viết luôn bản nháp **cảnh đầu của lô 1** (`scenes/scene_<id>.html`), chụp một lần,
   **giữ lại file** và ghi sổ tay `- [ ] <id> — bản nháp chạy thử shared.js, chưa soát` — lô 1 viết tiếp từ file đó.
   Không tạo cảnh tạm rồi xoá (lô 1 sẽ phải viết lại từ đầu).
3. Ghi `## Kế hoạch hình ảnh` vào sổ tay: các quyết định trên, tên hàm trong `shared.js` và cách gọi, rồi **mỗi cảnh một
   dòng** bố cục dự kiến (hình chính là gì, chuyển động chính, có nằm trong Short không). Đây là thứ giữ cho các lô
   nhất quán — viết đủ cụ thể để người chưa đọc kịch bản vẫn dựng đúng ý.

### 2.2 Chia lô và giao việc
Chia các cảnh cần viết (chưa có file, hoặc cần làm lại, hoặc sổ tay ghi chưa soát) thành các **lô 3 cảnh liền nhau**
(chia sao cho lô cuối có 2–4 cảnh). Lô nhỏ giữ ngữ cảnh của subagent gọn: mỗi lượt gọi đọc lại cả ngữ cảnh, mà ảnh chụp
và code tích lại theo từng cảnh — lô 5 cảnh phình tới 250 nghìn token vào cuối lô.
Mỗi lô giao cho một **subagent mới** (Agent tool, kiểu `general-purpose`), **lần lượt từng lô** — không chạy song song
(các lô cùng sửa `shared.js` và sổ tay), không chạy nền. Lời giao việc:

> Bạn viết và soát các cảnh `<danh sách id>` của tập `<tập>`. Đọc theo thứ tự rồi làm đúng theo:
> 1. `.claude/skills/make-video/SKILL.md` — mục "Viết và soát một lô cảnh" (chỉ mục đó; các bước khác không phải việc của bạn).
> 2. `CLAUDE.md` mục 3–4 và `<đường dẫn guide.md của style>`.
> 3. `episodes/<tập>/build/PROGRESS.md` — kế hoạch hình ảnh của cả tập, **bắt buộc theo**.
> 4. `episodes/<tập>/scenes/shared.js`, mẫu cảnh `<đường dẫn mẫu cảnh>`, và cảnh đã xong `<một cảnh làm mẫu, nếu có>`.
> Lời đọc, giây của từng cue/từ và dòng kế hoạch của mỗi cảnh: `python tools/brief.py <tập> <danh sách id>` — đừng đọc
> hay grep `build/timing.json`.
> Trả về ngắn gọn: mỗi cảnh một dòng (xong / còn tồn đọng gì), và những gì bạn thêm vào `shared.js`.

Sau mỗi lô: đọc câu trả lời, xem sổ tay đã được cập nhật chưa, rồi giao lô kế. **Phiên chính không mở ảnh và không đọc
lại HTML của từng cảnh** — đó là việc của lô; phiên chính chỉ giữ kế hoạch và điều phối.

Ngoại lệ — tự làm theo mục "Viết và soát một lô cảnh", không cần subagent: khi cả giai đoạn chỉ còn **1–2 cảnh** cần
viết/soát (thường là phiên làm tiếp), hoặc không có Agent tool. Khi đó cũng làm theo lô và ghi sổ tay sau từng cảnh.

### Viết và soát một lô cảnh
(Phần này dành cho người viết lô — subagent, hoặc phiên chính ở trường hợp ngoại lệ.)

Làm tuần tự từng cảnh: viết xong cảnh nào soát ngay cảnh đó, không viết hết rồi mới soát.

**Viết.** Với mỗi cảnh:
1. `python tools/brief.py <tập> <id>` (nhiều cảnh một lần: `brief.py <tập> 07-09`) — lời đọc có giây của từng cue,
   thời điểm từng từ, thời lượng, mô tả hình, cảnh có trong Short không, dòng kế hoạch + trạng thái trong sổ tay.
   **Không** đọc/grep `build/timing.json` (file rất to) hay tự viết script để móc dữ liệu từ nó.
2. Viết `scenes/scene_<id>.html` từ mẫu cảnh của style tập (mặc định `templates/scene.html`), theo quy tắc
   `CLAUDE.md` mục 3 và `guide.md` của style. Giữ đúng ngôn ngữ hình ảnh trong sổ tay (cùng ẩn dụ, cùng màu cho cùng
   khái niệm). Dùng lại hàm trong `scenes/shared.js`; cần thêm thì **thêm hàm mới**, không đổi cách chạy của hàm đã có
   (cảnh của lô khác đang dùng).
3. Cảnh nằm trong `shorts[].scenes` phải có bố cục dọc tốt trong `@media (orientation: portrait)` — giữ hình
   chính ở trên vùng phụ đề (phụ đề Shorts nằm ở ~1/4 dưới khung).

**Soát (bắt buộc).** Với mỗi cảnh:
1. `python tools/snap.py <tập> --scene <id>` (+ lần nữa với `--portrait` nếu cảnh nằm trong Short).
2. **Mở ảnh lưới bằng Read và nhìn kỹ từng khung.** Đối chiếu với lời đọc: phần tử có xuất hiện đúng lúc cue không,
   bố cục có cân không, chữ có đọc được khi xem trên điện thoại không, dấu tiếng Việt có bị cắt không.
3. Xử lý mọi cảnh báo của snap (TRÀN KHUNG, CHỒNG CHỮ, NGOÀI VÙNG AN TOÀN, CHỮ NHỎ, HÌNH NHỎ, LỖI JAVASCRIPT,
   cue/từ thiếu).
4. **Gom sửa**: sau mỗi lần chụp, liệt kê mọi chỗ cần sửa của cảnh rồi sửa trong **một lượt** (một Edit lớn, hoặc
   Write lại cả file khi sửa nhiều chỗ), xong mới chụp lại. Mỗi lượt gọi đọc lại toàn bộ ngữ cảnh — mười Edit nhỏ đắt
   gần gấp mười một Edit gom. Cần soi một khung cụ thể: `snap.py <tập> --scene <id> --at <giây>` (ảnh ra
   `<id>_16x9_at.png`, không đè ảnh lưới).
5. Lặp tối đa 3 vòng; nếu vẫn chưa ổn, ghi lại vấn đề.
6. **Ghi ngay vào sổ tay** (`## Cảnh`): `- [x] <id> — đã soát 16:9 (+ 9:16)` kèm tồn đọng nếu có. Bị ngắt giữa lô thì
   phiên sau biết cảnh nào đã xong.

## Bước 3 — Khép giai đoạn (phiên chính)
Khi mọi cảnh đã có dấu `[x]` trong sổ tay:
1. `python tools/check.py <tập>` → hết lỗi.
2. `python tools/make_progress.py <tập> done scenes`. Có `phase=scenes` → báo ngắn (số cảnh đã viết, tồn đọng) và dừng.

Không chụp `--overview` / `--hook` ở đây: rà soát độc lập (bước 4) xem cả hai bằng con mắt mới — làm ở đây là xem hai lần.

---

# Giai đoạn 2 — `review`

## Bước 4 — Rà soát độc lập (bắt buộc, trước khi render)
Người viết cảnh dễ "thấy cái mình định vẽ". Đọc sổ tay trước; mục `## Rà soát` đã ghi vòng nào xong thì không chạy lại
vòng đó (kết quả vòng gần nhất ở `build/snaps/review-findings.md`). Subagent ghi file đó **sau từng cảnh** và kết thúc
bằng dòng `## XONG`: file của vòng đang làm chưa có `## XONG` (phiên trước bị ngắt) → giao lại đúng vòng đó cho một
subagent mới — nó tự làm tiếp từ cảnh chưa có trong file, không soát lại cảnh đã soát.

Giao việc soát cho một **subagent mới** (Agent tool, kiểu `general-purpose`; có `review-model=<x>` trong `$ARGUMENTS`
thì truyền thêm `model: "<x>"` cho Agent tool, cả ở các vòng rà lại) để có con mắt không bị ảnh hưởng bởi quá trình viết:

> Đọc `.claude/skills/review-video/SKILL.md` và làm theo cho tập `<tập>` ở chế độ **chỉ-xem**, **vòng 1**.
> Xem kỹ từng ảnh, giả định có lỗi cho tới khi tự mắt thấy không có. Trả về nội dung `review-findings.md`.

1. Ghi vào sổ tay: vòng 1 đã chạy, số lỗi theo cảnh.
2. Sửa mọi lỗi **[chặn]**, và các lỗi **[nên sửa]** hợp lý — theo kế hoạch hình ảnh trong sổ tay, chỉ đọc HTML của các
   cảnh có lỗi. Lỗi lặp lại ở nhiều cảnh → tìm nguyên nhân chung (`shared.js`) trước. Chụp lại từng cảnh đã sửa và tự
   xem. Ghi cảnh đã sửa vào sổ tay ngay sau mỗi cảnh.
3. Nếu có cảnh đã sửa: gọi subagent rà lại **chỉ các cảnh đó** (`chỉ-xem vòng 2 cảnh 02,11`). Tối đa 2 vòng.
4. Lỗi còn lại sau 2 vòng → ghi vào sổ tay (`## Tồn đọng`) để giai đoạn 3 đưa vào `output/REVIEW.md`.
5. `python tools/check.py <tập>` → hết lỗi, rồi `python tools/make_progress.py <tập> done review`.
   Có `phase=review` → báo ngắn (đã sửa gì, còn tồn đọng gì) và dừng.

Không có Agent tool → tự làm theo `.claude/skills/review-video/SKILL.md` (không có `chỉ-xem`), bỏ bước render lại trong đó.

---

# Giai đoạn 3 — `render`

## Bước 5 — Render
1. Đọc sổ tay (tồn đọng, backend giọng). `python tools/check.py <tập>` → hết lỗi.
2. `python tools/render.py <tập>` (thêm `--preview` nếu được yêu cầu). Cảnh không đổi sẽ dùng lại cache.
   Lỗi JavaScript/thiếu file sẽ dừng render kèm tên cảnh và thời điểm → sửa rồi chạy lại.
   **Chạy render ở tiền cảnh**, **không** `run_in_background`, không hẹn giờ thức dậy:
   Xưởng video chạy Claude ở chế độ `-p`, kết thúc lượt là tiến trình thoát và giết luôn render đang chạy nền.
   Timeout: trước lần render đầu chạy `python -c "import os;print(os.environ.get('BASH_MAX_TIMEOUT_MS',''))"`; có số thì
   dùng đúng số đó, trống thì dùng 600000.
   Máy chỉ render một tập một lúc: thấy `⏳ Đang chờ tới lượt render` là đang xếp sau tập khác — cứ để lệnh chờ, đừng huỷ.
   Hết timeout mà chưa xong → chạy lại đúng lệnh đó; lệnh vẫn giữ lượt cũ, các đoạn đã render được dùng lại từ cache.
   **Không kết thúc lượt khi render chưa xong.** Chỉ coi là xong khi lệnh in `✓ Video dài` và `output/` có đủ
   `<slug>.mp4` + mỗi `<slug>-short-<id>.mp4`. Còn file `build/seg/**/*.part.mp4` hoặc thiếu file → chạy lại lệnh,
   đừng báo "đang render" rồi dừng (tập 2026-11-agent-vs-chatbot từng bị dừng giữa Shorts vì vậy).
3. `python tools/snap.py <tập> --video output/<slug>.mp4 --n 24` và với từng `output/<slug>-short-<id>.mp4`
   → mở ảnh kiểm tra bản cuối (có hình ở mọi đoạn, không khung đen, phụ đề Shorts đúng chỗ, không cảnh nào lệch).
   Thấy cảnh hỏng → sửa cảnh đó, chụp lại, `render.py` lại (chỉ cảnh đã sửa render mới).
4. Đọc các cảnh báo về độ dài (Shorts > mục tiêu, chương < 10s) và xử lý nếu hợp lý.

## Bước 6 — Thumbnail và hoàn tất
1. `python tools/thumb.py <tập>` → mở ảnh kiểm tra (đọc được khi thu nhỏ? tương phản đủ?).
   Cần thiết kế riêng thì tạo `episodes/<tập>/thumb.html` (dựa trên mẫu thumbnail của style tập).
2. Viết `output/REVIEW.md`: các file đã tạo + thời lượng, chương, những điểm chủ kênh nên xem kỹ,
   vấn đề còn tồn đọng (lấy từ sổ tay: lỗi rà soát chưa sửa hết, từ phát âm bị đánh dấu, style không hợp…),
   backend giọng và style đã dùng.
3. Nếu dùng giọng thật (không phải `estimate`): đổi `status` thành `"rendered"`.
   Nếu là `estimate`: giữ `approved`, nói rõ cần giọng thật rồi render lại trước khi đăng.
4. `python tools/make_progress.py <tập> done render`
5. `python tools/notify.py "Video <tiêu đề> đã render xong, chờ bạn xem" --file build/snaps/video_<slug>.png`
6. Báo cáo ngắn: đường dẫn video + Shorts + thumbnail, 1–3 điểm cần chủ kênh xem kỹ.
   Nhắc: cảnh nào nghe đọc dở (dính chữ, sai nhịp) thì báo số cảnh → đặt `"voice_takes": {"<id>": 2}` trong script.json,
   chạy lại `voice.py` + `render.py` (chỉ cảnh đó làm lại).
   **Không upload.** Nhắc: xem video, nếu ổn thì chạy `/publish <tập>`.
