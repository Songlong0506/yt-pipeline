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

**Kênh.** Xưởng có thể có nhiều kênh YouTube. Việc đầu tiên: chạy `python tools/channels.py show` — in kênh đang làm việc
(Xưởng video đặt sẵn qua biến `YTP_CHANNEL`; trong khung chat, chủ kênh nói kênh nào thì thêm `--channel <mã>` vào các lệnh
`tools/` không nhận tên tập, nhất là `new_episode.py`), ngách, khán giả, giọng văn và đường dẫn. Trong skill này `channel.yaml`
= file cấu hình của kênh đó, `ideas/` = thư mục ý tưởng của kênh đó (kênh thêm: `channels/<mã>/ideas/`). Viết theo giọng văn
và ngách của **kênh này**; tập mới tự mang kênh trong `script.json → "channel"`.

## Bước 1 — Nắm bối cảnh
1. Đọc `CLAUDE.md` (mục 1–2) và cấu hình kênh (ngách, khán giả, giọng văn, độ dài mục tiêu).
2. Đọc `ideas/backlog.md` và các file `ideas/proposals-*.md` gần nhất.
3. Chạy `python tools/ideas.py used` để biết chủ đề đã làm/đã chọn/chủ kênh đã bỏ qua — **không trùng** các chủ đề này.

## Bước 2 — Tìm và chọn chủ đề
Nếu tham số có "Chủ đề chủ kênh đã chọn: …" (chọn từ mục 💡 Ý tưởng / `/suggest-topics`), bỏ qua bước này, sang thẳng Bước 3 với đúng chủ đề đó.

1. Tìm trên web những gì người xem trong ngách đang quan tâm 2–4 tuần gần đây: công cụ/phiên bản mới, câu hỏi hay gặp,
   khái niệm nhiều người hiểu sai. Kiểm tra nhanh xem kênh tiếng Việt khác đã giải thích kỹ chưa (tìm khoảng trống).
   Đo thay vì đoán khi có thể: `python tools/trends.py suggest` (người xem gõ gì), `trends.py hn` (giới làm nghề bàn gì),
   `trends.py youtube "<câu>"` (video đã có + lượt xem so với cỡ kênh), `trends.py channel` (tập nào của kênh chạy tốt).
   Nguồn chưa kết nối thì bỏ qua. Cách đọc số liệu: skill `/suggest-topics` Bước 4.
2. Lập **6 đề xuất**, mỗi đề xuất gồm: tiêu đề làm việc · câu hỏi người xem · vì sao là bây giờ ·
   góc nhìn riêng của kênh · ý tưởng hình ảnh chủ đạo · độ khó nghiên cứu · gợi ý phần "kinh nghiệm thực tế"
   mà chủ kênh có thể kể.
3. Ghi vào `ideas/proposals-<YYYY-MM-DD>.md`.
4. Chọn tập để viết:
   - Có người: hỏi chủ kênh chọn (AskUserQuestion, cho chọn nhiều) rồi viết những tập được chọn.
   - `unattended`: chọn các đề xuất tốt nhất theo (nhu cầu người xem × khoảng trống nội dung × hợp ngách),
     ghi lý do chọn ở đầu file proposals.

## Bước 3 — Nghiên cứu từng tập
1. `python tools/new_episode.py <slug> --title "<tiêu đề>"` để tạo thư mục — tập được ghim style đang bật
   (`script.json → "style"`, theo `channel.yaml → brand.style`). Đọc mục "Khi viết kịch bản" trong `guide.md` của style đó
   (`styles/<style>/guide.md`) trước khi viết `visual`. Không tự chọn style khác — chủ kênh đổi style trong Xưởng video.
2. Tìm và đọc **ít nhất 3 nguồn đáng tin** (tài liệu chính thức, bài báo gốc, blog kỹ thuật của chính hãng).
   Ghi vào `notes.md`: từng dữ kiện sẽ dùng + nguồn của nó. Dữ kiện không có nguồn → không dùng.
3. Điền `sources` trong `script.json`.

## Bước 4 — Viết `script.json`
Theo đúng mẫu và quy tắc ở `CLAUDE.md` mục 2:
- Hook 10–15s, cấu trúc Hook → Vấn đề → Nội dung chính → Góc nhìn thực tế → Tóm tắt + câu hỏi bình luận.
- Độ dài theo `targets.long_minutes`; mỗi cảnh 6–25s; `chapter` ở cảnh đầu mỗi phần (≥ 3 chương).
- Mỗi cảnh có `narration` với 1–4 cue `[[ten]]` đặt trước từ cần hình xuất hiện, và `visual` mô tả hình ảnh cụ thể
  (cái gì xuất hiện ở cue nào, bố cục, ẩn dụ hình ảnh) theo đúng style của tập — đủ rõ để người khác dựng được.
- Một cảnh `"author_insight": true` (góc nhìn thực tế) viết **hoàn chỉnh, không để TODO**: sai lầm hay gặp, mẹo áp dụng,
  khi nào nên/không nên dùng — có cơ sở từ nguồn. **Không** kể chuyện ngôi thứ nhất như trải nghiệm thật
  ("hồi mình làm…"), không bịa số liệu. Trong `notes.md` ghi mục `## Cảnh author_insight (XX)`: "Claude viết" +
  2–3 câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn.
- 2 `shorts`, mỗi cái kể trọn một ý trong 30–58 giây, có `hook` hấp dẫn (dùng `*chữ*` để tô màu từ khoá).
- `thumbnail` + 1 `thumbnail_variants`; 2 `title_alternatives`; `tags` liên quan; `status: "draft"`.

## Bước 5 — Tự kiểm tra
1. `python tools/check.py <tập> --stage draft` → sửa hết **lỗi**.
2. Đọc lại lời đọc thành tiếng trong đầu: câu có trôi chảy không, có thuật ngữ chưa giải thích không,
   có số liệu nào thiếu nguồn không.
3. `python tools/pronounce.py scan <tập>` → từ bị đánh dấu "đang đọc như tiếng Việt": nếu không cần thiết thì viết
   lại bằng tiếng Việt; nếu là thuật ngữ phải giữ thì ghi vào `notes.md` mục "Cần chọn cách đọc" (kèm 2–3 phương án).
   **Không** tự thêm vào từ điển, và không phiên âm kiểu Việt cho từ VieNeu đã đọc kiểu Anh.

## Bước 6 — Báo cáo
1. `python tools/notify.py "Đã có N kịch bản nháp: <tiêu đề 1>; <tiêu đề 2>… — chờ bạn duyệt"`
2. Trả lời ngắn gọn: danh sách tập (đường dẫn), mỗi tập 1 dòng tóm tắt, và nhắc chủ kênh:
   xem lại cảnh `author_insight` (thay bằng trải nghiệm thật nếu có), sửa nội dung nếu cần, rồi đổi `status` thành `"approved"` và chạy `/make-video <tập>`.
