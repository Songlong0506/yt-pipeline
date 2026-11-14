# Style "Sổ tay hoạt hình" — quy tắc hình ảnh

Đọc cùng `CLAUDE.md` mục 3 (quy tắc kỹ thuật và quy tắc hình ảnh chung cho mọi style). File này chỉ ghi
những gì **riêng của style này**. Tập mẫu: `episodes/2026-10-rag-90s/scenes/`, `episodes/2026-11-agent-memory/scenes_v2/`.

## Khi viết kịch bản (trường `visual` trong script.json)
- Chọn **một ẩn dụ chủ đạo** cho cả tập (vd. bàn = trí nhớ ngắn hạn, tủ = dài hạn) và nhắc lại nó trong `visual` của
  hầu hết các cảnh.
- Mỗi `visual` nói rõ **hình chính** (vật thể/nhân vật/sơ đồ lớn), cái gì xuất hiện ở cue nào, và linh vật Hộp làm gì
  (nếu có mặt).
- Đánh dấu cảnh đổi nhịp (nền màu đặc + chữ động to) cứ 4–6 cảnh một lần.

## Cho video sinh động — khác video AI đại trà (bắt buộc)
- **Một hình chính, thật to**: mỗi cảnh có một hình minh hoạ chiếm ≥ 50% khung (vật thể, nhân vật, sơ đồ lớn), chữ chỉ là
  nhãn dán lên hình. `snap.py` báo `HÌNH NHỎ` khi nội dung < 30% vùng an toàn. Không làm cảnh "tiêu đề + 3 thẻ" liên tiếp.
- **Ẩn dụ chủ đạo xuyên suốt tập**: vẽ bằng SVG trong `shared.js`, tái dùng mọi cảnh.
- **Máy quay** (`V.camera`): đẩy cận vào thứ đang được nói, lia sang thứ tiếp theo, lùi ra toàn cảnh khi tổng kết.
  Hầu hết cảnh nên có 2–4 mốc máy quay. Đặt điểm nhắm sao cho nhãn không bị cắt mép khi zoom.
- **Linh vật "Hộp"** (`.mascot` + `V.mascot`): chiếc hộp đen của kênh "Mở Hộp Đen" — đóng vai agent/người dùng/người
  thắc mắc, phản ứng theo cue (ngạc nhiên, "aha" bật nắp, chỉ tay). Xuất hiện ở ~1/3 số cảnh, nhất là mở đầu và chốt ý.
- **Đổi nhịp**: cứ 4–6 cảnh có một cảnh khác hẳn — `<body data-look="spot">` (nền màu đặc + chữ động to với `V.words`),
  cận cảnh, hoặc chuyển động lớn (`from: 'drop'`, `V.shake`). Không để 3 cảnh liền nhau cùng bố cục.
- **Chuyển cảnh** tự động: trong chương = zoom, sang chương mới = wipe kèm tên chương. Cảnh muốn nối liền hình (match cut)
  → `"transition": "cut"` trong script.json và làm khung cuối/đầu khớp nhau. Có thêm `"push"`, `"fade"`, `"wipe"`.
- **Âm thanh**: pop/thud/swish/gõ phím… tự động theo hiệu ứng; thêm bằng `V.sfx('ding', at)` ở khoảnh khắc "aha".
  Đừng nhồi: tối đa ~1 âm mỗi giây.
- **Chuyển động có sức sống**: `from: 'drop'|'swing'|'zoom'` thay vì toàn `'up'`; `data-float` cho vật thể lơ lửng;
  `V.mark` quét bút dạ thay vì tô màu tĩnh.

## Khi rà soát (`/review-video`)
- Cảnh có một hình chính đủ to không, hay chỉ là chữ + thẻ nhỏ giữa khoảng trống? (`HÌNH NHỎ` trong hồ sơ)
- Khi máy quay đẩy cận, nhãn/chữ quan trọng có bị cắt mép khung không?
- Linh vật "Hộp" có phản ứng đúng lời (nhìn đúng hướng, chỉ đúng vật) và không che chữ/hình chính?
- Ẩn dụ chủ đạo có giữ nhất quán giữa các cảnh (cùng hình, cùng màu)? Có 3 cảnh liền nhau cùng bố cục không?
