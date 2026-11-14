---
name: publish
description: Hẹn giờ đăng một tập đã render lên YouTube (video dài + Shorts, kèm thumbnail, phụ đề, chương). Chỉ chạy khi chủ kênh gọi /publish.
argument-hint: "<tập> [\"YYYY-MM-DD HH:MM\"]"
disable-model-invocation: true
---

# Đăng video (hẹn giờ)

Tập: `$0`. Giờ đăng tuỳ chọn: `$1` (nếu trống → khung giờ trống kế tiếp theo `channel.yaml → schedule`).

1. Kiểm tra: `script.json → status` phải là `rendered`; `output/manifest.json` tồn tại;
   video không dùng giọng `estimate`. Không đạt → dừng và giải thích.
2. `python tools/check.py <tập> --stage publish` → còn lỗi thì dừng.
3. Xem kế hoạch: `python tools/upload.py <tập> --dry-run` (thêm `--at "$1"` nếu có).
4. Trình bày cho chủ kênh: **kênh** (dòng `Kênh :` của dry-run — tập đăng lên kênh ghi trong `script.json → "channel"`,
   kèm kênh YouTube đã gắn nếu biết), tiêu đề, giờ đăng video dài và từng Short, mô tả sẽ dùng, các cờ
   (made_for_kids, containsSyntheticMedia). **Hỏi xác nhận** (AskUserQuestion: Đăng theo kế hoạch / Đổi giờ / Huỷ).
5. Chỉ khi chủ kênh xác nhận: `python tools/upload.py <tập>` (thêm `--at …` nếu đổi giờ).
   Lần đầu của mỗi kênh sẽ mở trình duyệt để đăng nhập Google — nhắc chủ kênh chọn **đúng kênh YouTube** của kênh này.
   Xưởng có nhiều kênh mà kênh này mới đăng nhập lần đầu: lệnh chỉ ghi nhận kênh YouTube rồi dừng (mã 4, chưa upload) —
   báo chủ kênh tên kênh YouTube vừa gắn; đúng thì chạy lại lệnh, sai thì làm theo hướng dẫn trong thông báo.
6. Báo cáo: link từng video và giờ sẽ công khai (đọc từ `published.json`), các cảnh báo (thumbnail/phụ đề) nếu có.
   Nhắc rằng video đang ở chế độ riêng tư và sẽ tự công khai đúng giờ; có thể đổi trong YouTube Studio.

Không bao giờ chạy bước 5 khi chưa có xác nhận rõ ràng trong cuộc trò chuyện này.
