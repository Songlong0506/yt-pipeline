---
name: draft-scripts
description: Nghiên cứu và viết nháp kịch bản (script.json) cho các tập YouTube mới của kênh — đề xuất chủ đề, kiểm chứng nguồn, viết lời đọc có cue, lên Shorts. Dùng khi chủ kênh muốn ý tưởng/kịch bản cho tuần tới, hoặc khi tác vụ hằng tuần chạy.
argument-hint: "[số tập, mặc định 3] [unattended] [chủ đề gợi ý…]"
---

# Viết nháp kịch bản

Tham số: `$ARGUMENTS`
- Một con số → số tập cần viết (mặc định 3).
- Có chữ `unattended` → đang chạy theo lịch, không có người: **không hỏi gì**, tự chọn và ghi rõ lựa chọn.
- Phần chữ còn lại → chủ đề hoặc hướng chủ kênh gợi ý (ưu tiên những chủ đề này).

Skill này **chỉ viết nháp**. Không render, không tạo giọng, không upload, không sửa tập có status khác `draft`.

## Bước 1 — Nắm bối cảnh
1. Đọc `CLAUDE.md` (mục 1–2) và `channel.yaml` (ngách, khán giả, giọng văn, độ dài mục tiêu).
2. Đọc `ideas/backlog.md` và các file `ideas/proposals-*.md` gần nhất.
3. Liệt kê `episodes/` và đọc `title` của từng tập để **không trùng chủ đề** đã làm.

## Bước 2 — Tìm và chọn chủ đề
1. Tìm trên web những gì người xem trong ngách đang quan tâm 2–4 tuần gần đây: công cụ/phiên bản mới, câu hỏi hay gặp,
   khái niệm nhiều người hiểu sai. Kiểm tra nhanh xem kênh tiếng Việt khác đã giải thích kỹ chưa (tìm khoảng trống).
2. Lập **6 đề xuất**, mỗi đề xuất gồm: tiêu đề làm việc · câu hỏi người xem · vì sao là bây giờ ·
   góc nhìn riêng của kênh · ý tưởng hình ảnh chủ đạo · độ khó nghiên cứu · gợi ý phần "kinh nghiệm thực tế"
   mà chủ kênh có thể kể.
3. Ghi vào `ideas/proposals-<YYYY-MM-DD>.md`.
4. Chọn tập để viết:
   - Có người: hỏi chủ kênh chọn (AskUserQuestion, cho chọn nhiều) rồi viết những tập được chọn.
   - `unattended`: chọn các đề xuất tốt nhất theo (nhu cầu người xem × khoảng trống nội dung × hợp ngách),
     ghi lý do chọn ở đầu file proposals.

## Bước 3 — Nghiên cứu từng tập
1. `python tools/new_episode.py <slug> --title "<tiêu đề>"` để tạo thư mục.
2. Tìm và đọc **ít nhất 3 nguồn đáng tin** (tài liệu chính thức, bài báo gốc, blog kỹ thuật của chính hãng).
   Ghi vào `notes.md`: từng dữ kiện sẽ dùng + nguồn của nó. Dữ kiện không có nguồn → không dùng.
3. Điền `sources` trong `script.json`.

## Bước 4 — Viết `script.json`
Theo đúng mẫu và quy tắc ở `CLAUDE.md` mục 2:
- Hook 10–15s, cấu trúc Hook → Vấn đề → Nội dung chính → Kinh nghiệm thực tế → Tóm tắt + câu hỏi bình luận.
- Độ dài theo `targets.long_minutes`; mỗi cảnh 6–25s; `chapter` ở cảnh đầu mỗi phần (≥ 3 chương).
- Mỗi cảnh có `narration` với 1–4 cue `[[ten]]` đặt trước từ cần hình xuất hiện, và `visual` mô tả hình ảnh cụ thể
  (cái gì xuất hiện ở cue nào, bố cục, ẩn dụ hình ảnh) — đủ rõ để người khác dựng được.
- Một cảnh `"author_insight": true` với lời đọc dạng:
  `"TODO: chủ kênh tự viết 2–3 câu. Gợi ý: (1) … (2) … (3) …"` — **không tự bịa trải nghiệm**.
- 2 `shorts`, mỗi cái kể trọn một ý trong 30–58 giây, có `hook` hấp dẫn (dùng `*chữ*` để tô màu từ khoá).
- `thumbnail` + 1 `thumbnail_variants`; 2 `title_alternatives`; `tags` liên quan; `status: "draft"`.

## Bước 5 — Tự kiểm tra
1. `python tools/check.py <tập> --stage draft` → sửa hết **lỗi** (cảnh báo về TODO của author_insight là bình thường).
2. Đọc lại lời đọc thành tiếng trong đầu: câu có trôi chảy không, có thuật ngữ chưa giải thích không,
   có số liệu nào thiếu nguồn không.

## Bước 6 — Báo cáo
1. `python tools/notify.py "Đã có N kịch bản nháp: <tiêu đề 1>; <tiêu đề 2>… — chờ bạn duyệt"`
2. Trả lời ngắn gọn: danh sách tập (đường dẫn), mỗi tập 1 dòng tóm tắt, và nhắc chủ kênh:
   viết phần `author_insight`, sửa nội dung nếu cần, rồi đổi `status` thành `"approved"` và chạy `/make-video <tập>`.
