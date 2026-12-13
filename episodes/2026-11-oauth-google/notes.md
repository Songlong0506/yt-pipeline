# Ghi chú nghiên cứu — Bấm 'Đăng nhập bằng Google' thì chuyện gì xảy ra?

Chủ đề do chủ kênh chọn từ mục 💡 Ý tưởng. Góc nhìn: OAuth như "giấy uỷ quyền có giới hạn" —
app không bao giờ thấy mật khẩu, chỉ nhận một "vé" (token) cho phép làm đúng vài việc. Vẽ rõ ba bên:
bạn — Google — ứng dụng; mật khẩu (ổ khoá) luôn ở lại phía Google.

## Dữ kiện đã kiểm chứng (mỗi dòng → nguồn)

- **Ba bên trong OAuth**: (1) bạn = chủ tài khoản / resource owner; (2) ứng dụng = client (bên xin phép);
  (3) Google = authorization server (cấp token) + resource server (giữ dữ liệu, giữ mật khẩu). [S1][S2]
- **App không bao giờ nhận mật khẩu**: Google chỉ cấp cho app một credential tạm (token), không trả mật khẩu;
  nhờ vậy nếu app bị lộ, kẻ xấu không có toàn bộ tài khoản. [S1]
- **Bạn gõ mật khẩu trên trang của chính Google** (không gõ cho app) → mật khẩu ở lại phía Google. [S1] (suy ra từ
  luồng redirect: app đẩy người dùng sang authorization server của Google để đăng nhập — [S3])
- **Consent screen (bảng Cho phép)**: Google hiện màn hình xin phép, liệt kê các quyền app muốn; bạn đồng ý/từ chối. [S1][S3]
- **Scope** = mức/phạm vi quyền, định nghĩa app được làm gì (vd `.../auth/calendar.readonly`). [S1][S2]
- **Authorization code → access token**: app nhận một mã (authorization code) ngắn hạn, rồi backend đổi mã đó
  (kèm client secret) lấy access token từ Google. [S1][S3]
- **Access token** = credential ngắn hạn, "như chìa khoá có thời hạn / valet key"; thường sống ~1 giờ; gửi kèm mỗi
  lần gọi API (Bearer token). [S1][S2]
- **Token có giới hạn + thu hồi được**: token chỉ cho làm đúng việc đã duyệt; có thể thu hồi trong phần cài đặt tài
  khoản bất cứ lúc nào. [S2]
- **Refresh token** = vé sống lâu hơn, dùng để xin access token mới mà không bắt user đăng nhập lại; "phải được cất
  giữ cẩn thận ở phía máy chủ". [S2]
- **Xác thực vs uỷ quyền**: authentication = "bạn là ai" (đến trước); authorization = "bạn được làm gì". OAuth 2.0
  gốc lo phần uỷ quyền. [S1 web summary][S4 bối cảnh]
- **OpenID Connect (OIDC)**: lớp xác thực đặt trên OAuth 2.0; trả về **ID token** (danh tính) + access token — nhờ
  đó nút "Đăng nhập bằng Google" mới thật sự là "đăng nhập". [S2]
- **Sai lầm bảo mật khi xử lý token** (dùng cho cảnh author_insight):
  - Lưu token dạng plaintext trong DB/log → dễ bị trộm. [S2][S4]
  - Nhét client secret / token vào mã chạy ở frontend/trình duyệt (ai cũng đọc được). [S2]
  - Token bị trộm sau khi cấp (post-consent) do lưu/truyền không an toàn → kẻ xấu dùng token mà không cần đăng nhập lại. [S4]
  - Nên theo nguyên tắc quyền tối thiểu (least privilege) khi xin scope. [S4]

## Cảnh author_insight (14)

Cảnh "Vài điều nên nhớ" do **Claude viết** (nhận định có cơ sở từ nguồn, KHÔNG phải trải nghiệm thật của chủ kênh):
nhầm lẫn xác thực vs uỷ quyền; token như "tiền mặt" phải giữ kỹ (đừng log, đừng để ở frontend); xin scope tối thiểu.

Gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Bạn đã từng tích hợp "Đăng nhập bằng Google"/OAuth vào dự án nào chưa — chỗ nào làm bạn vấp (redirect URI, scope,
   lưu refresh token…)?
2. Có lần nào bạn nhận ra một app đang giữ quá nhiều quyền trên tài khoản Google của mình, rồi vào gỡ không?
3. Bạn từng gặp sự cố token hết hạn / lộ token trong log khi code chưa — xử lý thế nào?

## Nguồn

- [S1] Understanding OAuth — What happens when you login with Google (Shift Asia):
  https://shiftasia.com/community/understanding-oauth-what-happens-when-you-login-with-google/
- [S2] What is OAuth (Easyspawn): https://easyspawn.com/blog/what-is-oauth
- [S3] Using OAuth 2.0 for Web Server Applications (Google for Developers):
  https://developers.google.com/identity/protocols/oauth2/web-server
- [S4] 7 common security pitfalls in OAuth 2.0 implementations (Duende Software):
  https://duendesoftware.com/learn/7-common-security-pitfalls-oauth-2-0-implementations

## Cần chọn cách đọc (phát âm) — chờ chủ kênh nghe thử
Các từ tiếng Anh giữ nguyên chữ để VieNeu tự đọc (OAuth, token, email, scope, Google, OpenID Connect, ID token,
refresh token). Nếu `pronounce.py scan` báo từ nào bị đọc "kiểu Việt" khó nghe → ghi vào đây kèm 2–3 phương án,
KHÔNG tự thêm vào từ điển.
