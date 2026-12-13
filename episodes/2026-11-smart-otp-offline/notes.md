# Ghi chú nghiên cứu — Tắt mạng vẫn ra mã OTP: điện thoại và ngân hàng khớp nhau thế nào?

Chủ đề do chủ kênh chọn (từ 💡 Ý tưởng). Viết ở chế độ không có người (unattended), bỏ bước lập 6 đề xuất.

**Lựa chọn của Claude khi viết:**
- Góc nhìn: "mã không được gửi, mà được tính" — hai thứ chung từ trước (bí mật trao một lần lúc kích hoạt + đồng hồ chung),
  rồi nâng lên mã gắn với giao dịch, và kết bằng lỗ hổng con người: mã khớp hoàn toàn với giao dịch do chính kẻ gian dựng.
- Ẩn dụ chủ đạo (vẽ trong `shared.js`): điện thoại (trái) và toà nhà ngân hàng chung chung (phải, không logo); mỗi bên một
  **đồng hồ cát** (ô 30 giây) và một **máy xay** (hàm băm có khoá); **lọ bí mật**; tấm **vé mã giao dịch** (phễu thứ ba của máy xay);
  bàn tay găng đen = kẻ gian. Linh vật Hộp đóng vai người dùng.
- Kịch bản mở đầu dùng tình huống **chuyển tiền trên web, điện thoại để chế độ máy bay** — đúng luồng "xác thực không trực tuyến"
  mà Vietcombank/Techcombank mô tả (gõ mã giao dịch hiển thị trên web vào app Smart OTP). Chuyển ngay trong app thì app đang có mạng
  (cảnh 15 nói rõ hai trường hợp).
- Mọi con số mã (482 913, 930 274, 615 902, 705 168), mã giao dịch (7351, 4086), số tiền, tên "Bình" là **ví dụ minh hoạ**.
  Số 482913 lấy theo ví dụ trong bài của kzaman.
- Không nêu tên/logo ngân hàng trên hình; tên ngân hàng chỉ xuất hiện trong nguồn.
- Giao diện: mặc định của kênh (`paper`), không ghim theme.
- Độ dài ước tính ~6:20 (22 cảnh).

## Nguồn

1. **RFC 6238 — TOTP** (IETF, 5/2011) — https://datatracker.ietf.org/doc/html/rfc6238.html
2. **kzaman — Your authenticator works in airplane mode: how TOTP really works** (7/2026) — https://kzaman.com/articles/totp-works-in-airplane-mode
3. **CAKE Developers — Tổng quan SmartOTP** — https://developer.cake.vn/vi/authentication/smartotp/
4. **Thông tư 50/2024/TT-NHNN, Điều 11 + Phụ lục** (NHNN, 31/10/2024) — https://vanban.org/van-ban/thong-tu-50-2024-tt-nhnn-an-toan-bao-mat-viec-cung-cap-dich-vu-truc-tuyen-nganh/dieu-11
   (toàn văn: https://luatvietnam.vn/tai-chinh/thong-tu-50-2024-tt-nhnn-cua-ngan-hang-nha-nuoc-viet-nam-quy-dinh-ve-an-toan-bao-mat-cho-viec-cung-cap-dich-vu-truc-tuyen-trong-nganh-ngan-hang-374068-d1.html)
5. **Vietcombank — HDSD ứng dụng Vietcombank Smart OTP** (PDF, 12/2019) — link trong `sources`
6. **Techcombank — HDSD Smart OTP cho khách hàng doanh nghiệp** (PDF, mục "xác thực giao dịch không trực tuyến") — link trong `sources`
7. **Quy định (EU) 2018/389 — RTS về xác thực khách hàng mạnh (PSD2), Điều 4 và Điều 5 "Dynamic linking"** — https://www.legislation.gov.uk/eur/2018/389/article/5
8. **Sacombank — HDSD Smart OTP** (PDF) — link trong `sources`
9. **BIDV — Cảnh báo thủ đoạn đánh cắp thông tin thẻ, OTP** — link trong `sources`
10. **Công an tỉnh Lai Châu — Cảnh giác với thủ đoạn lừa đảo liên quan tới OTP** — link trong `sources`
11. **Vietbank — Cảnh giác với thủ đoạn giả mạo cơ quan nhà nước** (28/8/2026) — link trong `sources`
12. **BIDV — Hướng dẫn cài đặt và quên mã PIN Smart OTP** — https://bidv.com.vn/bidv/ca-nhan/thong-bao/ngan-hang-so/huong-dan-cai-dat-va-quen-ma-pin-smart-otp-tren-bidv-smartbanking

## Dữ kiện đã kiểm chứng (kèm nguồn)

- **Mã không được truyền đi mà được tính ở cả hai bên**, từ hai thứ đã chung: bí mật (trao một lần lúc thiết lập) và thời gian hiện tại;
  vì thế chế độ máy bay không ảnh hưởng. [2] → cảnh 01, 02, 09, 10.
- **Lúc kích hoạt là lần duy nhất bí mật đi qua mạng**; sau đó hai bên không cần liên lạc. [2] CAKE: bước Kích hoạt trả về
  khoá bí mật của client, SDK lưu trên thiết bị, bảo vệ bằng PIN. [3] → cảnh 03, 04.
- **Bí mật của CAKE được băm từ user_id, device_id, registration_id cùng private key của server** [3] — nên lời đọc nói
  "chuỗi bí mật rất dài, riêng cho máy của bạn" thay vì "ngẫu nhiên" (RFC khuyên khoá sinh ngẫu nhiên hoặc qua hàm dẫn xuất khoá [1]).
- **Mỗi thiết bị tạo mã phải có bí mật riêng** (R5). [1] → cảnh 04.
- **Mã kích hoạt Soft OTP chỉ dùng kích hoạt trên một thiết bị, phải có thời hạn hiệu lực.** [4] Vietcombank: mã kích hoạt hiệu lực 24h. [5]
  BIDV: đổi điện thoại/cài lại ứng dụng phải kích hoạt lại Smart OTP. [12] → cảnh 04.
- **Cả hai bên dùng Unix time — số giây kể từ nửa đêm 1/1/1970 giờ UTC** (R1). [1] → cảnh 05.
- **T = (Unix time − T0) / X, làm tròn xuống; bước mặc định X = 30 giây. Ví dụ: giây 59 → T = 1, giây 60 → T = 2.** [1] → cảnh 06.
- **Ngân hàng có thể chọn bước khác: CAKE SmartOTP dùng chu kỳ 15 giây**, thuật toán HmacSHA512, 6 chữ số. [3] → chip cảnh 06.
- **TOTP = HOTP(K, T) = Truncate(HMAC(K, T))** — HMAC là hàm băm có khoá; kết quả dài được "cắt động" (dynamic truncation) lấy 4 byte
  rồi chia lấy dư cho 10⁶ ra 6 chữ số. [1][2] → cảnh 07 ("cắt ra một đoạn, giữ lại sáu chữ số").
- **Cùng bước thời gian → cùng mã** (RFC 5.2: "An OTP generated within the same time step will be the same"). [1] → cảnh 08, 09.
- **Lộ mã không suy ra được bí mật hay mã sau**: PSD2 RTS Điều 4(2) yêu cầu không suy ra được thông tin về yếu tố xác thực từ mã,
  không tạo được mã mới từ mã cũ, mã không giả mạo được. [7] Đầu ra HMAC trên các đầu vào khác nhau phân bố đều, tấn công tốt nhất là
  vét cạn. [1] → cảnh 08.
- **Chuẩn TOTP = Time-Based One-Time Password.** [1] → cảnh 10.
- **Lệch đồng hồ và độ trễ khi gõ**: bên xác minh nên chấp nhận thêm bước liền trước để bù trễ, **khuyên tối đa một bước**; cửa sổ càng
  rộng càng mở thêm thời gian tấn công. [1 §5.2][2] → cảnh 11.
- **Mỗi mã chỉ được chấp nhận một lần** — bên xác minh KHÔNG được chấp nhận lần thứ hai sau khi đã xác minh thành công. [1 §5.2][2] → cảnh 12.
- **Đoán bừa**: 6 chữ số = 10⁶ khả năng; với cửa sổ ±1 bước là khoảng 3 phần triệu mỗi lần — lời đọc nói "cỡ một phần triệu". [2]
  **Giới hạn số lần thử sai là bắt buộc** [2]; PSD2: không quá 5 lần sai liên tiếp trước khi khoá. [7 Điều 4(3)(b)] → cảnh 12.
- **Soft OTP: mã có hiệu lực tối đa 2 phút** (Thông tư 50/2024). [4] Vietcombank Smart OTP: tối đa 60 giây. [5] → cảnh 12.
- **Thông tư 50/2024 chia Soft OTP làm hai loại**: cơ bản (sinh theo thời gian, đồng bộ với hệ thống) và nâng cao (kết hợp với mã của
  từng giao dịch; hệ thống tạo mã giao dịch thông báo cho khách hoặc truyền cho phần mềm, rồi phần mềm tạo OTP). [4] → cảnh 13, 14.
- **CAKE**: OTP cơ bản "không gắn với giao dịch nào"; OTP nâng cao dùng thêm **khoá challenge băm từ transaction_id, transaction_amount…**,
  nên "một mã bị lấy được cho một lần chuyển tiền không thể dùng để xác thực cho một giao dịch khác". [3] → cảnh 14, 16.
- **PSD2 Điều 5 (dynamic linking)**: người trả phải được thấy số tiền và người nhận; mã phải riêng cho số tiền và người nhận đó;
  **mọi thay đổi số tiền hoặc người nhận làm mã mất hiệu lực**. [7] → cảnh 14 ("gắn với số tiền và người nhận"), 16, 20.
  Lưu ý: Thông tư 50 chỉ nói "mã của từng giao dịch" — chi tiết số tiền/người nhận lấy từ CAKE + PSD2.
- **Mã giao dịch đến điện thoại offline**: Vietcombank — nhập "mã kiểm tra giao dịch" hiển thị trên VCB-iB@nking vào app Smart OTP [5];
  Techcombank — "xác thực không trực tuyến" với thiết bị không có kết nối mạng: nhập Mã giao dịch hoặc quét QR. [6]
  CAKE — challenge được push qua Firebase hoặc trả về cho app. [3] → cảnh 15.
- **Mã cơ bản bị thấy là dùng lại được trong cửa sổ thời gian** (vai người, ảnh chụp màn hình, mã độc). [2] → cảnh 13.
- **TOTP không chống được lừa đảo thời gian thực**: người dùng đưa mã sống cho kẻ gian dùng ngay. [2] Kẻ gian lừa nhập thông tin đăng nhập
  qua trang giả, hoặc gọi điện tạo cảm giác cấp bách để xin OTP. [10] → cảnh 17.
- **Ngân hàng, công an không bao giờ xin OTP qua điện thoại, tin nhắn, email, đường link**; OTP là "lớp bảo vệ cuối cùng của giao dịch";
  nghi ngờ thì gọi tổng đài chính thức. [9][10][11] → cảnh 18.
- **Đồng hồ lệch → mã sai; app có chức năng "Đồng bộ thời gian"**: Vietcombank Smart OTP có mục "Đồng bộ thời gian" [5]; CAKE: gọi Đồng bộ
  thời gian khi xác minh bắt đầu thất bại [3]; RFC §6 về lệch đồng hồ [1]. **Mã hết hạn lúc đang gõ** là nguyên nhân hay gặp của lỗi
  "mã không đúng" [2]. → cảnh 19.
- **Màn hình xác thực hiển thị chi tiết giao dịch trước khi xác nhận** (Sacombank) [8]; PSD2 Điều 5(1)(a) [7]. → cảnh 20.

## Suy luận (không phải số liệu — chủ kênh xem lại)

- Cảnh 17: mã kẻ gian xin "khớp hoàn toàn" vì nó được sinh cho chính giao dịch hắn tạo — suy ra trực tiếp từ cơ chế ở [3][7] và cảnh
  báo ở [2][10]. Kịch bản giả định kẻ gian đã có thông tin đăng nhập (qua trang giả mạo, theo [10]).
- Cảnh 20: "không bấm gì mà có yêu cầu xác thực → thông tin đăng nhập có thể đã lộ" — suy luận: yêu cầu xác thực chỉ phát sinh khi
  có người tạo giao dịch bằng tài khoản của bạn.
- Cảnh 21: "mã kích hoạt quý hơn mã OTP" — suy luận từ [3][4][5]: kích hoạt là bước một thiết bị nhận bí mật; thiết bị nào có bí mật thì
  tự sinh được mã. (Thông tư 50 bắt app Smart OTP độc lập phải kiểm tra SMS OTP + sinh trắc học khi dùng trên thiết bị mới [4], nên
  thực tế kẻ gian khó hơn; lời đọc chỉ nói "lọt vào tay kẻ gian", không nói dễ hay khó.)

## Cảnh author_insight (19, 20, 21)

**Claude viết** — nhận định có cơ sở từ nguồn, KHÔNG phải trải nghiệm thật của chủ kênh. Nội dung: (19) mã báo sai: hết hạn lúc đang gõ,
hoặc đồng hồ chỉnh tay bị lệch → bật giờ tự động / đồng bộ thời gian trong app; (20) đọc màn hình xác nhận trước khi nhập mã pin,
yêu cầu xác thực tự hiện ra là dấu hiệu báo động; (21) mã kích hoạt còn quý hơn mã OTP, tự kích hoạt khi đổi máy; Smart OTP chặn đoán mò
chứ không chặn việc tự đọc mã cho kẻ gian.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Bạn từng gặp Smart OTP báo "mã không đúng" dù gõ đúng chưa — nguyên nhân là đồng hồ lệch, mã hết hạn hay gì khác? Xử lý thế nào?
2. Bạn (hoặc người thân) từng nhận cuộc gọi tự xưng ngân hàng/công an xin mã OTP chưa? Kịch bản của họ nói gì để tạo cảm giác gấp?
3. Khi làm sản phẩm có OTP (nếu có), bạn chọn cửa sổ thời gian, số lần thử sai, chống dùng lại mã ra sao?

## Phát âm

- `PIN` viết hoa bị VieNeu đánh vần kiểu Việt ("phê i nờ") → lời đọc cảnh 04, 20 đã đổi sang chữ thường **"mã pin"**
  (phiên âm /pˈɪn/, nghe gần như "pin"). Trên hình vẫn có thể ghi "PIN".
- `OTP`, `TOTP` đang được đọc theo tên chữ cái tiếng Việt ("ô tê phê", "tê ô tê phê") — cách người Việt hay nói, `check.py` không cảnh báo.
  Nếu nghe "phê" thấy lạ, chủ kênh nghe thử rồi chọn:
  `python tools/pronounce.py try "OTP" "OTP" "ô tê pê"` · `python tools/pronounce.py try "TOTP" "TOTP" "tê ô tê pê"`.
  Chưa thêm vào từ điển.
- `QR`, `Smart`, `wifi`, `link` đều đọc kiểu Anh — ổn.

## Ghi chú dựng hình (cho /make-video)

- Shorts: **a** = cảnh 07 + 09 (máy xay + hai bên ra cùng mã); **b** = cảnh 17 + 18 (vì sao không đọc mã cho ai).
  Các cảnh này phải đẹp ở 9:16.
- Cảnh đổi nhịp: 05 (dải thời gian dài như thước dây, máy quay lia về 1970), 10 (`data-look="spot"`, chữ "Không gửi. Không nhận. Tự tính.").
  Cảnh 18 (tờ giấy chữ ký) bố cục khác hẳn.
- Linh vật Hộp xuất hiện ở 01, 02, 04, 06, 09, 11, 15, 17, 18, 19, 20, 21, 22.
- Không vẽ logo ngân hàng/ứng dụng; ô QR chỉ là ô chấm bi trang trí, không phải mã thật.
