# Ghi chú nghiên cứu — Passkey: đăng nhập không mật khẩu mà còn an toàn hơn — vì sao?

Chủ đề do chủ kênh chọn từ mục 💡 Ý tưởng (chạy không có người, bỏ qua bước lập 6 đề xuất).
Góc nhìn: cặp khoá — khoá riêng nằm yên trong điện thoại, web chỉ giữ khoá công khai; mỗi lần đăng nhập điện thoại
ký vào một "đề bài" web gửi tới; passkey gắn chặt tên miền nên trang giả không dùng được; vân tay chỉ mở khoá máy.

**Lựa chọn Claude tự quyết (chủ kênh xem lại):**
- Ẩn dụ chủ đạo: **con dấu** (khoá riêng, cất trong két của điện thoại) + **mẫu dấu** (khoá công khai, web giữ để đối chiếu).
  Ý tưởng gốc của chủ kênh là "chìa riêng / ổ khoá công khai / đóng dấu chữ ký" — mình gộp về một ẩn dụ con dấu để
  "đóng dấu lên đề bài" khớp hình với lời. Lưu ý giới hạn ẩn dụ: con dấu ngoài đời làm giả được từ mẫu; lời đọc cảnh 06
  nói rõ "bản mẫu dấu *này* có tính chất đặc biệt" và nói thẳng theo nghĩa toán học.
- Ví dụ tên miền giả dùng đúng ví dụ của MDN: `example.com` → `examp1e.com` (tên miền mẫu, không trỏ tới ai thật).
- Không nhắc chi tiết "băm mật khẩu" (chủ đề chủ kênh đã bỏ qua) — chỉ nói "web phải giữ thứ gì đó để so".
- Cảnh 16 tách riêng điểm khác với tập "Đăng nhập bằng Google" (2026-11-oauth-google).
- Độ dài ước tính 6:10 (21 cảnh).

## Dữ kiện đã kiểm chứng (mỗi dòng → nguồn)

- **Passkey = cặp khoá công khai/khoá riêng**, gắn với một tài khoản trên một website cụ thể; không dùng bí mật chung. [S1]
- **Khoá riêng nằm trong "authenticator"** — trong hoặc gắn với thiết bị: tích hợp nền tảng (vd Windows Hello, Touch ID),
  khoá cứng rời (khoá USB), hoặc ứng dụng quản lý mật khẩu. [S1] (cảnh 07: "két" có thể là điện thoại, máy tính, khoá USB, app)
- **Khoá công khai lưu trên server của website.** [S1][S2]
- **Đăng ký**: server tạo challenge ngẫu nhiên; authenticator tạo cặp khoá, giữ khoá riêng, trả về khoá công khai; server lưu
  khoá công khai vào tài khoản. Có thể hỏi xác minh người dùng (vd vân tay) trước khi tạo. [S1]
- **Cách tạo passkey thường gặp**: đăng nhập bằng cách cũ → bấm "Create a passkey" → mở khoá màn hình thiết bị. [S2]
- **Đăng nhập**: server gửi challenge; authenticator dùng khoá riêng ký challenge kèm thông tin ngữ cảnh (origin của trang yêu cầu)
  → "assertion"; server dùng khoá công khai kiểm chữ ký. [S1]
- **Không suy ra được khoá riêng từ khoá công khai** lưu trên server. [S2]
- **Server không phải giữ bí mật nào**, chỉ giữ khoá công khai; DB bị lộ không làm lộ khoá riêng. [S1][S2][S3]
  - Ngoại lệ: nếu kẻ tấn công **ghi được** credential giả vào DB thì vẫn chiếm được tài khoản. [S1] (cảnh 15)
- **Challenge**: ngẫu nhiên, riêng cho từng yêu cầu, phải tạo ở môi trường tin cậy (server, không phải front-end); server kiểm
  đúng giá trị; nên vô hiệu sau khoảng 10 phút; chống **replay attack** (tấn công phát lại). [S1] (cảnh 10, 20)
- **Vân tay/sinh trắc không rời thiết bị**, không bao giờ gửi lên server; server chỉ thấy xác nhận rằng kiểm tra đã thành công. [S3][S2]
- **Mở khoá bằng cách giống mở máy**: sinh trắc (vân tay, khuôn mặt), PIN, hoặc hình vẽ. Passkey "không dựa trên sinh trắc". [S2][S3]
- **Phạm vi passkey (RP ID)** = tên miền của trang tạo ra nó; khi dùng, trình duyệt chuyển tên miền của trang đang gọi cho
  authenticator, chỉ khớp mới dùng được → `examp1e.com` không dùng được passkey của `example.com`. [S1]
  "Trình duyệt/hệ điều hành lo việc kiểm tra, người dùng không phải tự nhận ra trang thật." [S2] (cảnh 12–13)
- **Origin nằm trong dữ liệu được ký**; server phải kiểm tra — lớp chống lừa đảo thứ hai ngoài phạm vi passkey. [S1] (cảnh 13)
- **Mỗi passkey chỉ dùng cho một trang** → không bị credential stuffing (đem mật khẩu lộ ở trang này thử ở trang khác). [S1][S2]
- **Mật khẩu bị lừa và bị dò do dùng lại + DB bị lộ**; OTP và duyệt qua app vẫn có thể bị lừa (phishable). [S3] (cảnh 02–03, 14)
- **FIDO Passkey Index 2026** (15/10/2026): hơn 1/3 lượt đăng nhập thành công dùng passkey (36%), tăng từ khoảng 1/4 năm 2025 (26%);
  số liệu từ các bên tham gia Index. Đăng nhập passkey thành công 93% so với 78% của MFA truyền thống (chưa dùng trong lời đọc). [S4]
- **OCB OMNI triển khai xác thực FIDO2** (28/10/2026); sinh trắc học lưu trên thiết bị. [S5]
  Passkey là credential theo chuẩn FIDO; FIDO2 hỗ trợ đăng nhập không mật khẩu bằng discoverable credential + xác minh người dùng. [S3]
  → Lời đọc nói "chuẩn xác thực cùng họ với passkey", **không** nói OCB "dùng passkey" (bài báo không ghi vậy).
- **Đồng bộ**: passkey có thể đồng bộ giữa các thiết bị qua passkey provider (vd iCloud Keychain, Google Password Manager),
  mã hoá đầu cuối; máy mới đăng nhập cùng tài khoản provider là có passkey. [S3][S2]
  Google Password Manager mã hoá đầu cuối, Google không dùng được passkey để mạo danh người dùng. [S2] (cảnh 16)
- **Đăng nhập trên máy khác**: dùng passkey trên điện thoại khi điện thoại ở gần laptop và người dùng duyệt trên điện thoại [S2];
  dùng Bluetooth Low Energy để xác minh khoảng cách vật lý [S3]. (cảnh 17 — không nói "quét mã QR" vì nguồn không ghi.)
- **Mất thiết bị**: mất authenticator là mất các passkey trong đó; nên tạo nhiều passkey cho một tài khoản (một trên máy dùng hằng ngày,
  một trên khoá rời để dự phòng); khi mất máy thì xoá khoá công khai tương ứng trên server. [S1] (cảnh 18)
- **Còn giữ mật khẩu là còn bị lừa/dò mật khẩu**; nên cho xoá mật khẩu khi đã có passkey dự phòng/đã sao lưu. [S1] (cảnh 19)
- **Kẻ tấn công có thể nhắm vào khôi phục tài khoản** và vào thiết bị (dụ cài authenticator độc hại). [S1] (cảnh 15, 19)
- **Gợi ý cho lập trình viên**: challenge tạo ở server; kiểm origin; cho người dùng xem/đổi tên/xoá từng passkey; cảnh báo khi xoá
  passkey cuối cùng; chỉ khuyến khích bỏ mật khẩu khi đã có passkey dự phòng. [S1] (cảnh 20)

## Cảnh author_insight (19, 20)

Hai cảnh "Góc nhìn thực tế" do **Claude viết** — nhận định/lời khuyên có cơ sở từ MDN [S1], KHÔNG phải trải nghiệm thật của chủ kênh:
- Cảnh 19 (người dùng): giữ mật khẩu cũ = vẫn còn cửa sổ cho kẻ lừa đảo; có dự phòng rồi thì cân nhắc xoá mật khẩu; soi kỹ đường khôi phục tài khoản.
- Cảnh 20 (lập trình viên): đề bài tạo ở máy chủ và dùng một lần; kiểm tên trang trong chữ ký; cho quản lý từng passkey; đừng bỏ cách đăng nhập cũ khi chưa có dự phòng.

Gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Bạn đã bật passkey cho tài khoản nào (email, GitHub, ngân hàng…)? Lúc bật có chỗ nào khó hiểu không?
2. Chuyện đổi điện thoại hay mất máy thì bạn xử lý ra sao — passkey có tự sang máy mới không, hay phải đăng nhập lại bằng cách khác?
3. Nếu từng làm tính năng passkey/WebAuthn cho dự án: vấp ở đâu (kiểm origin, quản lý nhiều passkey, người dùng lẫn lộn mật khẩu/passkey)?

## Nguồn

- [S1] Passkeys — Security (MDN Web Docs): https://developer.mozilla.org/en-US/docs/Web/Security/Authentication/Passkeys
- [S2] Passkeys (Google for Developers): https://developers.google.com/identity/passkeys
- [S3] Passkeys — Passwordless Authentication (FIDO Alliance): https://fidoalliance.org/passkeys/
- [S4] Passkey Index 2026 (FIDO Alliance): https://fidoalliance.org/passkey-index-2026/
- [S5] Nâng cấp công nghệ xác thực FIDO 2 trên ứng dụng OCB OMNI (vietnam.vn):
  https://www.vietnam.vn/nang-cap-cong-nghe-xac-thuc-fido-2-tren-ung-dung-ocb-omni

## Cần chọn cách đọc (phát âm) — chờ chủ kênh nghe thử

`pronounce.py scan` (đã chạy):
- **FIDO** bị đọc như đánh vần tiếng Việt ("ép i đê o") → đã **viết lại lời đọc** cảnh 04 thành "liên minh đứng sau chuẩn passkey" /
  "chuẩn xác thực cùng họ với passkey"; chữ FIDO chỉ còn trên hình. Nếu muốn nói lại "FIDO" trong lời đọc, nghe thử:
  `python tools/pronounce.py try "FIDO" "fai đô" "phai-đô" "FIDO Alliance"`.
- **OCB** → "ô xê bê": đúng cách người Việt hay đọc, giữ nguyên.
- **OTP** → VieNeu phiên âm "ô tê phê" (chữ P thành "phê"), trong khi người Việt hay nói "ô tê pê". Cần nghe thử
  (cảnh 03): `python tools/pronounce.py try "OTP" "ô tê pê" "O T P"`. Hoặc chủ kênh có thể đổi lời đọc thành "mã một lần".
- Các từ VieNeu đọc kiểu Anh, để nguyên: passkey, Bluetooth, example, Google, hack, USB.
- "mã PIN" đã đổi thành "mã số" trong lời đọc (cảnh 11) để tránh từ bị đọc sai.
