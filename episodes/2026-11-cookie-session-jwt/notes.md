# Ghi chú nghiên cứu — Đăng nhập xong sao không phải nhập lại? Cookie, session và JWT

Chủ đề do chủ kênh chọn từ mục 💡 Ý tưởng (viết nháp không có người — các lựa chọn ghi ở cuối file).
Góc nhìn: khác tập `2026-11-oauth-google` (uỷ quyền — ai cấp quyền cho ai), tập này nói về **giữ trạng thái đăng nhập**.
Session = tấm vé gửi xe vô nghĩa, server tra sổ mới biết là ai (có trạng thái). JWT = tấm thẻ tự mang thông tin,
có tem niêm phong (chữ ký) để server tin mà không cần tra sổ. Khi nào chọn cái nào.

**Ẩn dụ chủ đạo (vẽ trong `shared.js`, dùng lại cả tập):** linh vật Hộp = trình duyệt, có cái túi áo = cookie;
server = chốt bảo vệ có cổng chắn + bàn; session = tấm vé gửi xe chỉ có một con số + cuốn sổ trên bàn;
JWT = tấm thẻ ghi thông tin, có con tem sáp tròn (chữ ký). Mỗi request = chìa vé/thẻ ra cổng.

## Dữ kiện đã kiểm chứng (mỗi dòng → nguồn)

- **HTTP không có trạng thái** (stateless) — mỗi cặp request/response độc lập, nên phải có cơ chế session. [S3][S6]
- **Cookie** = mẩu dữ liệu nhỏ server gửi cho trình duyệt (header `Set-Cookie`); trình duyệt cất và gửi lại cho
  cùng server ở các request sau (header `Cookie`). Dùng chính cho quản lý phiên đăng nhập. [S3]
- **Hạn dùng cookie**: có `Expires`/`Max-Age` → sống tới hạn đó; không có → "session cookie", bị xoá khi phiên trình
  duyệt kết thúc (nhưng một số trình duyệt khôi phục phiên nên có thể sống lâu hơn → lời đọc dùng chữ "thường mất"). [S3]
- **Xem cookie trong DevTools**: Chrome → panel Application (Firefox → Storage Inspector). [S3]
  (Phím F12 mở DevTools trên Chrome/Windows — kiến thức phổ thông. Bảng cookie trong cảnh 06 là **dữ liệu minh hoạ tự đặt**;
  `sessionid` là tên cookie mặc định của Django — dùng làm ví dụ, lời đọc có chữ "ví dụ".)
- **Luồng session**: đăng nhập đúng → server tạo session (lưu ở bộ nhớ/DB) với session ID → ID gửi về trong cookie →
  mỗi request server so ID với dữ liệu đã lưu; đăng xuất → huỷ session ở cả hai phía. [S1][S2][S3]
- **Session ID phải vô nghĩa và ngẫu nhiên**: không chứa thông tin người dùng; ≥ 64 bit entropy (OWASP), khuyến nghị
  sinh bằng CSPRNG ≥ 128 bit. Với 64 bit, đoán mò ước tính ~585 năm (giả định 10.000 lần đoán/giây, 100.000 phiên đang mở). [S1][S6]
  → Lời đọc chỉ nói "dài tới mức đoán mò gần như vô vọng", không nêu con số.
- **Hết hạn phiên**: idle timeout + absolute timeout. OWASP: idle thường 2–5 phút cho ứng dụng giá trị cao,
  15–30 phút cho ứng dụng ít rủi ro; mọi phiên nên có absolute timeout. [S6]
  ("kiểu ngân hàng" là ví dụ minh hoạ cho "giá trị cao" do Claude thêm.)
- **Ưu/nhược session**: thu hồi dễ (huỷ session ở server); cần kho session dùng chung/nhân bản khi nhiều server
  (hoặc sticky session); mỗi request phải tra kho. [S1][S2]
- **JWT** (JSON Web Token, RFC 7519): cách biểu diễn "claims" gọn, an toàn cho URL; được ký (JWS) hoặc mã hoá (JWE). [S4][S5]
- **Cấu trúc**: 3 phần nối bằng dấu chấm `header.payload.signature`; header = loại token + thuật toán ký; payload =
  các claim (`sub`, `exp`, `iat`…); mỗi phần mã hoá Base64url. [S4][S5]
- **Chữ ký**: tính từ header + payload với khoá bí mật (HMAC) hoặc khoá riêng (RSA/ECDSA); sửa nội dung → chữ ký
  không khớp → biết bị giả mạo. [S5][S7]
- **Gửi JWT**: thường trong header `Authorization: Bearer <token>`; server kiểm chữ ký/hạn, **không tra session trong DB**
  → stateless, hợp API, SPA, app di động, nhiều dịch vụ/tên miền. [S1][S2][S5]
- **Payload ai cũng đọc được**: token đã ký chỉ chống sửa, không che nội dung — không đặt thông tin bí mật vào. [S5]
- **Khó thu hồi**: JWT khó vô hiệu hoá ở server; cách vá: hạn ngắn + refresh token xoay vòng, hoặc deny-list. [S1][S2][S7]
- **Deny-list làm mất tính stateless**; OWASP khuyên cân nhắc dùng session thường thay vì JWT cho phiên người dùng. [S7]
- **Cookie vs header chỉ là cách vận chuyển**; session vs token là chuyện trạng thái nằm ở đâu. Server có thể phát JWT qua
  cookie, hoặc nhận session ID qua header `Authorization`. [S1]
- **Khi nào chọn**: session cho web truyền thống/một tên miền, trang quản trị, công cụ nội bộ, cần đăng xuất dễ;
  JWT cho API, mobile + web, microservices. Nhiều hệ thống kết hợp cả hai. [S1][S2]
- **Nơi cất**: token trong `localStorage` bị đánh cắp qua XSS; nên dùng cookie `HttpOnly` (JS không đọc được);
  `Secure` = chỉ gửi qua HTTPS; `SameSite` hạn chế gửi cookie theo request chéo trang → giảm CSRF. [S1][S2][S3]
- **Thực hành tốt cho JWT**: luôn đặt hạn (`exp`); kiểm chữ ký, thuật toán, issuer, audience, hạn. Một số thư viện cũ từng
  chấp nhận JWT không ký (`"alg":"none"`) → phải chặn. [S1][S7]
- **Sai lầm hay gặp**: dùng JWT tràn lan khi không cần ("sessions are often simpler and safer"), bỏ qua chiến lược thu hồi,
  cất JWT trong localStorage. [S2]

## Cảnh author_insight (22, 23)

Hai cảnh "Góc nhìn thực tế" do **Claude viết** — nhận định có cơ sở từ nguồn [S2][S7][S1], KHÔNG phải trải nghiệm thật
của chủ kênh:
- Cảnh 22: sai lầm chọn JWT vì "nghe hiện đại" cho web nhỏ một server → cần "đăng xuất khỏi mọi thiết bị" → tự dựng
  danh sách đen → thành "session đội lốt JWT" (OWASP khuyên cân nhắc session thường trước).
- Cảnh 23: mặc định session cho web đơn giản; chỉ chọn JWT khi nhiều bên cần tự kiểm thẻ; dùng JWT thì nhớ hạn ngắn,
  không nhét bí mật, kiểm chữ ký + hạn, không tin thẻ không có tem.

Gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Bạn từng chọn JWT cho một dự án rồi gặp rắc rối với đăng xuất / thu hồi token chưa? Cuối cùng xử lý thế nào?
2. Ngược lại, có lần nào session làm bạn khó khi thêm server thứ hai, hay khi làm app điện thoại gọi cùng backend?
3. Bạn đã từng thấy (hoặc tự lỡ) cất token trong `localStorage`, hay nhét thông tin nhạy cảm vào payload JWT chưa?

## Shorts

- **a** (cảnh 12 + 17, ~38s): JWT là thẻ có tem chống sửa — nhưng ai cũng đọc được. Cảnh 12 tự giới thiệu JWT nên xem riêng vẫn hiểu.
- **b** (cảnh 11 + 18, ~40s): session đăng xuất là gạch sổ; JWT đã phát thì sống tới lúc hết hạn. Cảnh 11 mở bằng
  "Với session, server giữ cả cuốn sổ" và cảnh 18 mở bằng "JWT còn khó ở chuyện đăng xuất" để đứng một mình được.
  Cả hai cảnh này (và các cảnh 09, 15 nếu muốn ghép thêm) cần đẹp ở 9:16.

## Cần chọn cách đọc (phát âm) — chờ chủ kênh nghe thử

`pronounce.py scan` chỉ báo **F12** (cảnh 06) đang đọc kiểu Việt: "ép mười hai". Đây vốn là cách người Việt hay nói, nên
lời đọc giữ nguyên. Nếu nghe không ổn, các phương án:
1. Giữ nguyên "F12" → "ép mười hai" (hiện tại).
2. `pronounce.py try "F12" "F twelve" "ép mười hai"` rồi chọn bằng tai.
3. Viết lại lời đọc thành "bấm phím F mười hai".

Nên nghe thử thêm (không bị báo nhưng phiên âm đang đánh vần từng chữ):
- **JWT** → đang đọc "di vê kép tê" (cách nhiều dev Việt vẫn nói). RFC 7519 gợi ý đọc "jot". Phương án: giữ nguyên · "J W T" · "jot".
- **OWASP** → đang đánh vần "ô vê kép a ét pê". Thường đọc "ô-oát-sp". Phương án: giữ nguyên · "oh wasp" · bỏ tên, nói
  "hướng dẫn bảo mật của cộng đồng OWASP".

KHÔNG tự thêm vào từ điển — chờ chủ kênh chọn.

## Nguồn

- [S1] Session vs Token Authentication: Which Should You Choose? (Authgear, cập nhật 28/02/2026):
  https://www.authgear.com/post/session-vs-token-authentication/
- [S2] Authentication Systems Explained: JWT vs Sessions (DEV Community — Sietrix Technologies):
  https://dev.to/sietrixtechnologies/authentication-systems-explained-jwt-vs-sessions-what-you-should-actually-use-in-2026-imk
- [S3] Using HTTP cookies (MDN Web Docs): https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Cookies
- [S4] RFC 7519 — JSON Web Token (JWT): https://www.rfc-editor.org/rfc/rfc7519.html
- [S5] Introduction to JSON Web Tokens (jwt.io): https://www.jwt.io/introduction
- [S6] Session Management Cheat Sheet (OWASP):
  https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html
- [S7] JSON Web Token Cheat Sheet (OWASP): https://cheatsheetseries.owasp.org/cheatsheets/JSON_Web_Token_Cheat_Sheet.html

## Lựa chọn khi chạy không có người

- Slug `2026-11-cookie-session-jwt` (`new_episode.py` tự thêm tiền tố tháng nên tạo ra `2026-11-2026-11-…`; đã đổi tên thư mục và sửa `slug`).
- Theme: không ghi đè → dùng mặc định `paper` của kênh.
- Độ dài ~6:42 lời đọc (24 cảnh). Bản đầu ~5:46 nên thêm 3 cảnh có nguồn: xem cookie trong DevTools (06), phiên tự hết hạn (10),
  khác biệt gốc stateful/stateless (16).
- Hai cảnh author_insight (22, 23) thay vì một, vì phần "khi nào chọn cái nào" là trọng tâm góc nhìn của tập.
- Cảnh 03 nhắc "Kênh mình từng làm tập 'Đăng nhập bằng Google'" — nếu tập OAuth chưa lên sóng trước tập này thì bỏ câu đó.
- Không nêu con số thời hạn cụ thể cho JWT (nguồn không thống nhất) — chỉ nói "hạn thật ngắn".
