---
name: publish-tiktok
description: Xếp lịch đăng các Short (9:16) của một tập đã render lên TikTok; tới giờ Xưởng video tự đăng. Chỉ chạy khi chủ kênh gọi /publish-tiktok.
argument-hint: "<tập> [\"YYYY-MM-DD HH:MM\" | now]"
disable-model-invocation: true
---

# Đăng Shorts lên TikTok

Tập: `$0`. Giờ đăng Short đầu tiên (tuỳ chọn): `$1` — trống → khung giờ trống kế tiếp theo `channel.yaml → tiktok.schedule`;
`now` → đăng ngay.

1. Kiểm tra: `output/manifest.json` có Shorts; tập đã render (`status` là `rendered`, `scheduled` hoặc `published`);
   video không dùng giọng `estimate`. Không đạt → dừng và giải thích.
2. Xem kế hoạch: `python tools/tiktok.py <tập> --dry-run` (thêm `--at "$1"` nếu có giờ). Báo lỗi kết nối
   (thiếu `TIKTOK_CLIENT_KEY`/`TIKTOK_CLIENT_SECRET`, chưa `login`) → hướng dẫn README mục 5b rồi dừng.
   **Không tự chạy `tiktok.py login`**: lệnh này cần chủ kênh đăng nhập trên trình duyệt. Mỗi kênh một tài khoản TikTok:
   tập thuộc kênh thêm thì lệnh là `python tools/tiktok.py login --channel <mã kênh>` (dry-run in đúng lệnh).
3. Trình bày cho chủ kênh: Short nào, giờ nào, caption, cờ `is_aigc`, bình luận/Duet/Stitch. Nhắc rằng TikTok không có
   hẹn giờ: tới giờ, máy phải bật và Xưởng video phải đang mở (hoặc có Task Scheduler chạy `tiktok.py due`).
4. **Hỏi chủ kênh** (AskUserQuestion), không chọn sẵn:
   - Ai được xem: Công khai (`PUBLIC_TO_EVERYONE`) / Bạn bè (`MUTUAL_FOLLOW_FRIENDS`) / Người theo dõi
     (`FOLLOWER_OF_CREATOR`) / Chỉ mình tôi (`SELF_ONLY`). App chưa kiểm duyệt chỉ dùng được `SELF_ONLY`.
   - Xác nhận: Xếp lịch theo kế hoạch / Đổi giờ / Huỷ.
5. Chỉ khi chủ kênh xác nhận: `python tools/tiktok.py <tập> --privacy <lựa chọn>` (thêm `--at …`, `--now`,
   `--no-comment`/`--no-duet`/`--no-stitch` theo lựa chọn của chủ kênh).
6. Báo cáo: `python tools/tiktok.py status <tập>` — giờ đăng từng Short (hoặc link nếu đã đăng ngay).

Không bao giờ chạy bước 5 khi chưa có xác nhận rõ ràng trong cuộc trò chuyện này.
