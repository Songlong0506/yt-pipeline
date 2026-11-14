"""Xưởng video — giao diện web chạy trên máy để thao tác cả quy trình bằng chuột.

    python tools/studio.py                # mở http://127.0.0.1:8770
    python tools/studio.py --port 8770 --no-open

Làm được: xem danh sách tập, sửa kịch bản, duyệt, chạy check/voice/render/thumb/snap, xem video + ảnh,
xem thử cảnh (như serve.py), nhờ Claude đề xuất chủ đề có chấm điểm rồi chọn một chủ đề để viết nháp,
nhờ Claude Code viết nháp / dựng video / sửa theo yêu cầu, xem chi phí của từng việc (sổ state/costs.jsonl).
Nhiều việc Claude chạy song song được (vd viết nháp vài chủ đề cùng lúc) — xem jobs.conflict() và
channel.yaml → studio.claude_parallel; lệnh thường (render, giọng…) vẫn chạy từng cái một.
Việc của Claude bị ngắt (hết giới hạn phiên, lỗi, bấm Dừng) được ghi vào state/claude_resume.json để bấm
"Tiếp tục phiên" (claude --resume) — hoặc tự tiếp tục vài phút sau giờ reset hạn mức.
Dựng video chạy thành ba giai đoạn (make_progress.PHASES), mỗi giai đoạn một phiên Claude mới nối nhau trong cùng một
việc; giai đoạn bị ngắt quá RESUME_WARM thì tiếp tục bằng phiên mới theo sổ tay build/PROGRESS.md thay vì --resume
(nạp lại cả phiên cũ rất tốn hạn mức) — xem make_cmd() và vòng lặp giai đoạn trong start_job().
Việc chưa chạy được ngay (hết chỗ song song, đang có lệnh khác…) vào hàng chờ chung state/job_queue.json, luồng nền
queue_loop() tự chạy khi đến lượt — xem drain_queue(). Riêng render còn có khoá toàn máy (common.take_render_slot) vì AI
tự gọi render.py trong phiên của nó, ngoài tầm của conflict(). Tab 📊 Bảng việc hiện tất cả các làn và các việc đang chờ.
Đăng YouTube: chủ kênh bấm "📤 Hẹn giờ đăng YouTube" → xem kế hoạch (cùng hàm với upload.py --dry-run) → tick xác nhận
→ chạy upload.py (riêng tư + hẹn giờ) — xem publish_plan() và action "publish". Chỉ chạy khi có cờ confirm từ hộp
thoại đó; Claude không tự gọi. Vẫn đăng được bằng /publish trong khung chat, hoặc tự upload tay trên YouTube Studio
rồi bấm "Đánh dấu đã đăng" (chọn video nào đã đăng, dán link nếu muốn) — xem mark_published().
Đăng TikTok: chủ kênh bấm "🎵 Đăng TikTok" → chọn quyền riêng tư + giờ → tick xác nhận → tiktok.py xếp lịch các Short
(action "tiktok_queue"). TikTok không có hẹn giờ nên luồng nền tiktok_loop() quét mỗi phút và chạy `tiktok.py due`
khi có Short tới giờ — nghĩa là Xưởng video phải đang mở lúc đó (hoặc chủ kênh tự đặt Task Scheduler).
Lịch đăng (📅): video đã đăng / đã hẹn giờ trên YouTube, Short TikTok, khung giờ trống và dự kiến nếu đăng lần lượt
các tập đang chờ — để biết khi nào cần làm tập mới. Chỉ đọc — xem calendar_data().
Chỉ nghe trên 127.0.0.1; mọi lệnh POST cần mã phiên nhúng trong trang.

Code nằm trong gói tools/studio_app/ (xem bản đồ module ở studio_app/__init__.py); file này chỉ để khởi động.
"""
from studio_app.server import main

if __name__ == "__main__":
    main()
