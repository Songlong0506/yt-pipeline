"""Xưởng video — giao diện web chạy trên máy (chạy bằng `python tools/studio.py`).

    server      máy chủ HTTP: trang giao diện, API /api/…, file tĩnh
    episodes    dữ liệu một tập: tóm tắt, lưu kịch bản, duyệt, đánh dấu đã đăng
    schedule    lịch đăng (📅)
    settings    ⚙ Cài đặt
    jobs        việc chạy nền: Job, conflict(), start_job()
    commands    dòng lệnh của các nút lệnh thường + môi trường tiến trình con
    agents      AI chạy việc (Claude Code): model, dòng lệnh, đọc stream-json
    aimodels    🤖 AI Models: danh sách model cho các ô chọn model (dữ liệu: tools/ai_models.py)
    runs        🧾 Nhật ký AI: các việc AI đã chạy và từng lần gọi API (dữ liệu: tools/runlog.py, proxy: tools/llm_proxy.py)
    resume      tiếp tục phiên AI bị ngắt
    jobqueue    hàng chờ chung
    evalrun     🧪 đánh giá model (điều phối)
    locks       các khoá và thứ tự lấy khoá
    web/        trang giao diện (HTML, CSS, JS)

Các module gọi nhau qua tên module (`jobs.start_job(…)`, không `from .jobs import start_job`): import vòng không vỡ, và
test thay được một hàm ở đúng một chỗ.
"""
import episode

# Nhiều kênh: trình duyệt gửi kênh đang chọn trong header X-Channel; mỗi yêu cầu đặt kênh làm việc cho luồng của nó
# (channel_config.use_channel), yêu cầu về một tập thì theo kênh của tập. Việc nền (Job) nhớ kênh của nó và truyền xuống tiến trình
# con qua biến YTP_CHANNEL. Trong tiến trình này không ghi kênh vào biến môi trường (nhiều luồng, nhiều kênh cùng lúc).
episode.EXPORT_CHANNEL_ENV = False
