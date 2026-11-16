# Ghi chú nghiên cứu — Facebook bị hack dù đã bật 2 lớp: kẻ gian trộm 'phiên đăng nhập'

Viết nháp trên Claude Code cloud ngày 16/11/2026 (không có người, chủ đề #3 trong `ideas/suggestions.json`).
Khác tập đã chọn "Đăng nhập xong sao không phải nhập lại? Cookie, session và JWT" (giải thích phiên hoạt động ra sao):
tập này nói chuyện **phiên bị đánh cắp** và vì sao xác thực 2 lớp không chặn được. Cảnh 03–05 chỉ nhắc lại cookie ở mức
tối thiểu để tập xem riêng vẫn hiểu.

## Dữ kiện đã kiểm chứng (có nguồn)

### Google/Chromium — Fighting cookie theft using device bound sessions (2/4/2024)
- Mã độc (thường phát tán qua lừa đảo) "exfiltrates all authentication cookies from browsers on the device to remote
  servers", nơi kẻ gian bán tài khoản bị chiếm. → cảnh 09, 12.
- "Cookie theft like this happens after login, so it bypasses two-factor authentication" → cảnh 08.
- "the stolen cookies continue to work even after the malware is detected and removed" → cảnh 14.
- Với DBSC: "exfiltrating these cookies will no longer have any value"; "Attackers would be forced to act locally on the
  device" (nơi phát hiện và dọn dễ hơn). → cảnh 18.

### Google — Protecting cookies with Device Bound Session Credentials (9/4/2026)
- DBSC có cho người dùng **Windows trên Chrome 146**; macOS "in an upcoming Chrome release". → cảnh 16.
- Chip bảo mật (TPM trên Windows, Secure Enclave trên macOS) tạo cặp khoá; khoá bí mật "cannot be exported from the
  machine"; máy chủ chỉ cấp cookie ngắn hạn mới khi trình duyệt chứng minh còn giữ khoá. → cảnh 17.
- Cơ chế cần trang web dùng DBSC (trình duyệt lo phần mật mã) → cảnh 19 ("cần cả trình duyệt lẫn trang web").
- Không dùng: tin "bật mặc định cho tài khoản Google Workspace từ 5/2026" — chỉ thấy qua kết quả tìm kiếm, chưa mở trang gốc.

### MITRE ATT&CK — T1539 Steal Web Session Cookie
- Cookie phiên dùng "as an authentication token after a user has authenticated"; ai có cookie vào được như nạn nhân. → cảnh 06.
- "Session cookies can be used to bypasses some multi-factor authentication protocols." → cảnh 08.
- "Cookies can be found on disk, in the process memory of the browser, and in network traffic" → cảnh 07.
- Biện pháp: xoá cookie định kỳ / thời hạn ngắn hơn; theo dõi đăng nhập bất thường; giới hạn đăng nhập ở thiết bị tin cậy;
  hạn chế tiện ích lạ; cập nhật phần mềm; cảnh giác lừa đảo. → cảnh 20, 22.

### Unit 42 (Palo Alto Networks) — NodeStealer 2.0 (1/8/2023)
- NodeStealer "allowed threat actors to steal browser cookies to hijack accounts". Meta công bố NodeStealer năm 2023
  (tháng 5/2023 theo nhiều báo; lời đọc chỉ nói "năm 2023"). → cảnh 10.
- Lây chủ yếu qua mồi trên trang/tài khoản Facebook: tài liệu kinh doanh như **mẫu bảng tính**; nạn nhân tải **file .zip**
  từ link lưu trữ đám mây, bên trong là mã độc. → cảnh 10.
- Lấy mật khẩu đã lưu từ **Chrome, Edge, Cốc Cốc, Brave, Firefox**; thu thông tin tài khoản Facebook Business (số người
  theo dõi, trạng thái xác minh, số dư, thông tin quảng cáo). → cảnh 11, 12.
- Biến thể 2 đổi email của tài khoản Facebook Business mà không cần xác minh mật khẩu. → cảnh 15.

## Phần là suy luận / ví dụ minh hoạ (không phải dữ kiện)
- Ẩn dụ hội chợ: soát vé ở cổng = đăng nhập + 2 lớp; vòng tay = cookie phiên — ẩn dụ của kênh.
- Cảnh 12: "người bán hàng online bình thường cũng có thể là mục tiêu" — suy luận từ việc mã độc thu số dư quảng cáo và
  tài khoản bị đem bán; không có số liệu.
- Cảnh 22: "trang web huỷ phiên cũ thì vòng tay bị chép mất giá trị" — suy luận từ cơ chế (cookie là bằng chứng phiên
  máy chủ kiểm tra). Mục "thiết bị đang đăng nhập" là tên gọi chung, không mô tả giao diện của app cụ thể.

## Cảnh author_insight (21)
Claude viết: sai lầm coi 2 lớp là tuyệt đối; cửa vào phổ biến là file tải từ link lạ (dựa trên cách NodeStealer lây
theo Unit 42 và "social engineering" theo Google); mẹo dừng lại khi file đòi chạy chương trình hoặc đòi tắt diệt virus.
Cảnh 22 (đăng xuất phiên lạ, đổi mật khẩu từ máy sạch) cũng là lời khuyên của Claude dựa trên cơ chế + MITRE.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật:
1. Bạn hoặc người quen từng mất tài khoản / fanpage chưa? Trước đó có tải file hay cài gì lạ không?
2. Khi nghi bị lộ, bạn đã làm những bước gì, bước nào thật sự lấy lại được quyền?
3. Thói quen nào bạn thấy người bán hàng online hay mắc nhất?

## Cần chọn cách đọc
`pronounce.py scan` trên cloud không có VieNeu — chạy lại ở nhà. Nên nghe kỹ: **OTP** (đánh vần "ô tê pê"?),
**MITRE ATT&CK** (có thể chỉ đọc "MITRE"), **NodeStealer**, **Unit 42**, **Chrome**, **Windows**, **fanpage**, **cookie**.

## Nguồn
- https://blog.google/chromium/fighting-cookie-theft-using-device/
- https://blog.google/security/protecting-cookies-with-device-bound-session-credentials/
- https://attack.mitre.org/techniques/T1539/
- https://unit42.paloaltonetworks.com/nodestealer-2-targets-facebook-business/
