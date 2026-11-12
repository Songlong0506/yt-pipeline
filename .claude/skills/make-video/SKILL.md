---
name: make-video
description: Dựng video hoàn chỉnh từ một kịch bản ĐÃ DUYỆT trong episodes/ — tạo giọng đọc, viết các cảnh hoạt hình HTML, tự soát từng khung hình, render video dài 16:9 + Shorts 9:16, làm thumbnail. Dùng khi chủ kênh nói "làm video", "dựng tập…", "/make-video <tập>".
argument-hint: "<tập> [preview] [review-model=<opus|sonnet|haiku|fable>]"
---

# Dựng video

Tập cần làm: `$0` (đường dẫn hoặc một phần tên thư mục trong `episodes/`). Có chữ `preview` trong `$ARGUMENTS`
→ chỉ render bản xem nhanh (`--preview`) và dừng trước bước thumbnail. Có `review-model=<dòng model>` (Xưởng video thêm
theo ⚙ Cài đặt → model cho "Rà soát hình ảnh") → subagent rà soát ở bước 3b chạy bằng dòng model đó.

Đọc `CLAUDE.md` mục 3–4 trước khi bắt đầu. Tạo task list cho các bước dưới đây và cập nhật khi xong từng bước.

## Bước 0 — Điều kiện
1. Mở `episodes/<tập>/script.json`.
   - `status` phải là `approved` (hoặc `rendered` nếu đang làm lại). Nếu là `draft` → **dừng**, nhắc chủ kênh duyệt
     (đổi status thành `approved`) — đây là bước kiểm duyệt bắt buộc của con người.
   - Lời đọc không được còn `TODO`. Nếu còn → dừng, nhờ chủ kênh viết/duyệt đoạn đó.
2. `python tools/check.py <tập>` → nếu có lỗi kịch bản thì báo chủ kênh, không tự ý đổi nội dung đã duyệt
   (được sửa lỗi chính tả hiển nhiên và cú pháp cue).

## Bước 1 — Giọng đọc
Trước tiên `python tools/pronounce.py scan <tập>`. Từ bị đánh dấu "đang đọc như tiếng Việt" → tạo file nghe thử
(`pronounce.py try "<từ>" "phương án 1" "phương án 2" …`; luôn có sẵn phương án để nguyên chữ), báo chủ kênh đường dẫn
`state/pronounce/<từ>/index.html` và **dừng chờ chủ kênh chọn** (`pronounce.py set …`) — đừng tự chọn.
Không có từ bị đánh dấu → làm tiếp. Chạy không có người → làm tiếp, ghi các từ bị đánh dấu vào `output/REVIEW.md`.
Không tự thêm phiên âm kiểu Việt cho từ VieNeu đã đọc kiểu Anh.

Trong báo cáo cuối, nhắc chủ kênh: cảnh nào nghe đọc dở (dính chữ, sai nhịp) thì báo số cảnh → đặt
`"voice_takes": {"<id>": 2}` trong script.json, chạy lại `voice.py` + `render.py` (chỉ cảnh đó làm lại).

`python tools/voice.py <tập>` (backend theo `channel.yaml`). Nếu backend là `recorded` mà thiếu file thu âm,
tool sẽ tạo `voice/KICH_BAN_THU_AM.md` → báo chủ kênh danh sách cần thu, rồi làm tiếp với
`--backend estimate` để dựng hình trước (nói rõ điều này trong báo cáo).
Đọc bảng thời lượng in ra: đó là độ dài thật của từng cảnh và mốc của từng cue.

## Bước 2 — Viết cảnh
Với mỗi cảnh chưa có file (hoặc cảnh cần làm lại):
1. Đọc `narration` + `visual` của cảnh, và thời lượng/cue trong `build/timing.json`.
2. Viết `scenes/scene_<id>.html` từ `templates/scene.html`, theo quy tắc `CLAUDE.md` mục 3
   (đặc biệt mục **"Cho video sinh động"**: một hình chính to, máy quay, linh vật, đổi nhịp, không slide chữ).
   Giữ một ngôn ngữ hình ảnh thống nhất cả tập (cùng một ẩn dụ chủ đạo, cùng màu cho cùng khái niệm).
   Dữ liệu/hàm vẽ dùng ở nhiều cảnh → `scenes/shared.js`. Mẫu tham khảo: `episodes/2026-11-agent-memory/scenes_v2/`.
3. Cảnh nằm trong `shorts[].scenes` phải có bố cục dọc tốt trong `@media (orientation: portrait)` — giữ hình
   chính ở trên vùng phụ đề (phụ đề Shorts nằm ở ~1/4 dưới khung).

Làm tuần tự từng cảnh và soát ngay (bước 3) thay vì viết hết rồi mới soát.

## Bước 3 — Soát từng cảnh (bắt buộc)
Cho mỗi cảnh:
1. `python tools/snap.py <tập> --scene <id>` (+ lần nữa với `--portrait` nếu cảnh nằm trong Short).
2. **Mở ảnh lưới bằng Read và nhìn kỹ từng khung.** Đối chiếu với lời đọc: phần tử có xuất hiện đúng lúc cue không,
   bố cục có cân không, chữ có đọc được khi xem trên điện thoại không, dấu tiếng Việt có bị cắt không.
3. Xử lý mọi cảnh báo của snap (TRÀN KHUNG, CHỒNG CHỮ, NGOÀI VÙNG AN TOÀN, CHỮ NHỎ, HÌNH NHỎ, LỖI JAVASCRIPT,
   cue/từ thiếu).
4. Lặp tối đa 3 vòng; nếu vẫn chưa ổn, ghi lại vấn đề để báo cáo.

Sau khi xong tất cả: `python tools/snap.py <tập> --overview` và `--overview --portrait` → xem tổng thể có nhất quán không.
Rồi `python tools/snap.py <tập> --hook <id>` cho từng Short.

## Bước 3b — Rà soát độc lập (bắt buộc, trước khi render)
Người viết cảnh dễ "thấy cái mình định vẽ". Giao việc soát cho một **subagent mới** (Agent tool, kiểu
`general-purpose`; có `review-model=<x>` trong `$ARGUMENTS` thì truyền thêm `model: "<x>"` cho Agent tool, cả ở các vòng
rà lại) để có con mắt không bị ảnh hưởng bởi quá trình viết:

> Đọc `.claude/skills/review-video/SKILL.md` và làm theo cho tập `<tập>` ở chế độ **chỉ-xem**.
> Xem kỹ từng ảnh, giả định có lỗi cho tới khi tự mắt thấy không có. Trả về nội dung `review-findings.md`.

1. Sửa mọi lỗi **[chặn]**, và các lỗi **[nên sửa]** hợp lý. Chụp lại từng cảnh đã sửa và tự xem.
2. Nếu có cảnh đã sửa: gọi subagent rà lại **chỉ các cảnh đó** (`chỉ-xem cảnh 02,11`). Tối đa 2 vòng.
3. Lỗi còn lại sau 2 vòng → ghi vào `output/REVIEW.md` ở bước 5 để chủ kênh xem kỹ.

## Bước 4 — Render
1. `python tools/check.py <tập>` → hết lỗi.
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
4. Đọc các cảnh báo về độ dài (Shorts > mục tiêu, chương < 10s) và xử lý nếu hợp lý.

## Bước 5 — Thumbnail và hoàn tất
1. `python tools/thumb.py <tập>` → mở ảnh kiểm tra (đọc được khi thu nhỏ? tương phản đủ?).
   Cần thiết kế riêng thì tạo `episodes/<tập>/thumb.html` (dựa trên `templates/thumb.html`).
2. Viết `output/REVIEW.md`: các file đã tạo + thời lượng, chương, những điểm chủ kênh nên xem kỹ,
   vấn đề còn tồn đọng (nếu có), backend giọng đã dùng.
3. Nếu dùng giọng thật (không phải `estimate`): đổi `status` thành `"rendered"`.
   Nếu là `estimate`: giữ `approved`, nói rõ cần giọng thật rồi render lại trước khi đăng.
4. `python tools/notify.py "Video <tiêu đề> đã render xong, chờ bạn xem" --file build/snaps/video_<slug>.png`
5. Báo cáo ngắn: đường dẫn video + Shorts + thumbnail, 1–3 điểm cần chủ kênh xem kỹ.
   **Không upload.** Nhắc: xem video, nếu ổn thì chạy `/publish <tập>`.
