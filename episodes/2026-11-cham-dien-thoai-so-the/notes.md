# Ghi chú nghiên cứu — Chạm điện thoại để trả tiền: cửa hàng có thấy số thẻ thật không?

Chủ đề do chủ kênh chọn (từ 💡 Ý tưởng, 12/11/2026). Viết ở chế độ không có người (unattended), bỏ bước lập 6 đề xuất.

**Lựa chọn của Claude khi viết:**

- Góc nhìn đúng phần chủ kênh giao: số thẻ thật được đổi thành một số đóng thế gắn với điện thoại; kho nối số đó với thẻ thật nằm ở mạng thẻ hoặc ngân hàng phát hành; mỗi lần chạm có thêm một mã dùng một lần. Khác tập Smart OTP (xác nhận một lệnh), passkey (chứng minh bạn là ai) và mã QR chuyển khoản (chỉ ghi người nhận).
- Ví dụ cụ thể lấy **Apple Pay**, vì Apple, Napas và Vietcombank đã mô tả công khai cùng một cơ chế. Lời đọc nói thẳng đây không phải lời khuyên chọn ví. Không nêu Google Pay hay ví ngân hàng khác, vì phiên này không mở được trang mô tả cơ chế của họ.
- Ẩn dụ chủ đạo (vẽ trong `shared.js`): **két** của mạng thẻ/ngân hàng giữ thẻ nhựa; **thẻ đóng thế** trên điện thoại ghi "chỉ máy này"; **máy đóng tem** dập một mã cho từng lần chạm. Linh vật Hộp là người trả tiền.
- Không mô tả công thức bên trong mã (có gồm số tiền hay số ngẫu nhiên hay không). Đặc tả EMV đầy đủ không mở trong phiên này. Lời chỉ nói mã do chip tính từ chìa khoá, gắn với đúng giao dịch và đúng máy — đúng mức Apple và chuẩn đã viết.
- Trang Mastercard Việt Nam và bản tiếng Anh "What is tokenization" trả lỗi 500, nên không trích. PDF Nexi/Technobank và bài VietnamNet trong gợi ý ban đầu cũng không mở được. Mốc ở Việt Nam lấy từ thông báo Napas và Vietcombank ngày 15/4/2025.
- Bỏ các câu quảng cáo trong thông cáo (tên quán, "hàng chục triệu thẻ"). Năm 2023 chỉ dùng theo đúng câu Vietcombank: họ đã mở Apple Pay cho thẻ Visa quốc tế từ năm 2023, không gắn tháng.
- Mọi dãy `•••• 4321`, `8890`, `2207` trên hình là minh hoạ, không phải số thẻ thật.
- Giao diện: style `so-tay` đang bật, không ghim theme riêng.

## Nguồn

1. **EMVCo — EMV Payment Tokenisation** — https://www.emvco.com/emv-technologies/payment-tokenisation/
2. **PCI SSC — How does PCI DSS apply to EMVCo Payment Tokens?** (5/2015) — https://www.pcisecuritystandards.org/faq/articles/Frequently_Asked_Question/how-does-pci-dss-apply-to-emvco-payment-tokens/
3. **Apple — Apple Pay security and privacy overview** (Published Date: April 27, 2026) — https://support.apple.com/en-us/101554
4. **Apple — Card provisioning security overview** — https://support.apple.com/guide/security/card-provisioning-security-overview-sec0f005981a/web
5. **Apple — Get a refund for purchases made with credit or debit cards using Apple Pay** (Published Date: May 29, 2025) — https://support.apple.com/en-us/118270
6. **Apple — Change Wallet & Apple Pay settings on Mac** — https://support.apple.com/guide/mac-help/change-wallet-apple-pay-settings-on-mac-mchl16329b92/mac
7. **Apple — Apple Pay Merchant Integration Guide** (March 2026) — https://developer-mdn.apple.com/apple-pay/Apple-Pay-Merchant-Integration-Guide.pdf
8. **NAPAS — Triển khai Apple Pay cho khách hàng tại Việt Nam** (15/4/2025) — https://napas.com.vn/napas-trien-khai-apple-pay-cho-khach-hang-tai-viet-nam-182250415162759238.htm
9. **Vietcombank — Giới thiệu Apple Pay đến chủ thẻ nội địa Vietcombank Connect24** (15/4/2025) — https://www.vietcombank.com.vn/vi-VN/Trang-thong-tin-dien-tu/Articles/2025/04/15/20250414_TCBC_APPLE-PAY-NAPAS

## Dữ kiện đã kiểm chứng (kèm nguồn)

- **Số thay thế (Payment Token) đứng vào chỗ số thẻ (PAN).** EMVCo: token là giá trị thay thế cho số thẻ, và bị giới hạn cách dùng — ví dụ chỉ một cửa hàng, một thiết bị, hoặc một kiểu trả. Token đi từ máy quầy, qua bên thu hộ, qua mạng thẻ, tới ngân hàng phát hành. Dùng hạ tầng máy đang có, nên quán không cần đổi hệ thống lớn. [1] → cảnh 03, 09, 14, 19.
- **Quán và bên thu hộ nhận token thay cho số thẻ**, giao dịch vẫn chạy mà quán không bị lộ số thẻ gốc. Token phải đi kèm mã động (cryptogram) và/hoặc giới hạn chỗ dùng thì mới đủ chống gian lận. **Chỉ biết token — kể cả nhiều token, hoặc một vài cặp token–số thẻ — không tính ra được số thẻ.** Máy đọc được thẻ chip hoặc thẻ chạm **chưa có nghĩa** là đang dùng token. [2] → cảnh 10, 14, 15, 17, 18.
- **Apple Pay, lúc thêm thẻ:** số thẻ gửi đi đã mã hoá. Apple giải mã đủ để biết mạng thẻ, rồi mã hoá lại bằng chìa chỉ mạng thẻ (hoặc bên ngân hàng uỷ quyền làm token) mở được. Ngân hàng, bên được ngân hàng uỷ quyền, hoặc tổ chức phát hành **tạo số tài khoản thiết bị (Device Account Number)**, gửi kèm chìa để tạo mã bảo mật động từng giao dịch. Apple không giải được số này. Số nằm trong Secure Element, tách khỏi hệ điều hành, không lưu trên máy chủ Apple, không sao lưu iCloud. Apple **không lưu số thẻ gốc**; chỉ giữ **một phần** số thẻ thật và **một phần** số thiết bị, cùng lời mô tả thẻ. [3][4] → cảnh 06, 07, 08.
- **Khác số thẻ thường:** ngân hàng có thể chặn số thiết bị dùng cho thẻ từ, gọi điện, hoặc trang web. [3][4] → cảnh 09, 18.
- **Ở quầy:** sau khi người dùng xác thực bằng khuôn mặt, vân tay hoặc mật mã máy, Secure Element đưa cho máy quầy **số thiết bị** và **mã bảo mật động của giao dịch đó**, cùng thông tin cần để xong giao dịch. Apple và điện thoại **không gửi số thẻ thật**. Ngân hàng, tổ chức phát hành hoặc mạng thẻ kiểm mã đó có duy nhất và có gắn với máy không, rồi mới duyệt. [3] → cảnh 11, 12, 13, 14.
- **Mất máy:** nếu bật Tìm, có thể tạm ngừng Apple Pay bằng chế độ mất, thay vì huỷ thẻ ngay. Tìm lại máy thì bật lại được. Ngân hàng ngừng các thẻ khỏi Apple Pay **kể cả khi máy không có mạng**. Xoá máy từ xa cũng bỏ khả năng trả; tìm lại thì thêm thẻ lại. [3] → cảnh 16.
- **Số thiết bị là riêng của từng máy và từng thẻ**, do ngân hàng hoặc bên ngân hàng uỷ quyền tạo lúc thêm thẻ, dùng thay cho số thẻ thật. [6] Số này không sao lưu iCloud, nên máy mới phải thêm thẻ lại chứ không kéo số cũ từ bản sao lưu. [3][6] → cảnh 16, 23.
- **Số trên thẻ nhựa và số Apple Pay trong ví là hai số khác nhau.** Khi hoàn tiền, quán có thể hỏi bốn số cuối của số trong ví, không phải số in trên thẻ. Trên iPhone: mở Ví, chọn thẻ, nút thêm, rồi Số thẻ — hiện bốn số cuối. [5] → cảnh 21, 23.
- **Trả trong ứng dụng và trên web (tài liệu cho bên bán hàng, 3/2026):** giao dịch một lần dùng số đã token hoá gắn với thiết bị (DPAN) thay cho số thẻ. Mỗi giao dịch có một mã duy nhất, đứng vào chỗ ba số sau thẻ. Số có thể gắn với thiết bị hoặc với từng đơn vị bán (MPAN). Sơ đồ: mạng thẻ **đổi token về số thẻ** rồi gửi ngân hàng phát hành. [7] → cảnh 19. Cảnh 14 (chạm ở quầy) không gán nguyên câu "mạng thẻ đổi số" của sơ đồ web; ở quầy chỉ nói máy nhận số đóng thế, mạng thẻ hoặc ngân hàng kiểm mã, bản quán giữ là số đóng thế — khớp [2] và [3].
- **Việt Nam, 15/4/2025:** Napas giới thiệu Apple Pay cho thẻ nội địa. Trước mắt Vietcombank và OCB. Napas viết: số thẻ thật không lưu trên thiết bị cũng không lưu trên máy chủ Apple; thay bằng số tài khoản thiết bị duy nhất, mã hoá, nằm trong Secure Element. Mỗi giao dịch: xác thực bằng khuôn mặt, vân tay hoặc mật mã máy, cộng mã bảo mật động dùng một lần. Ở quầy không nhập mã PIN của thẻ. [8]
- **Cùng ngày, Vietcombank** nhắc lại ý "số thẻ thật không lưu trên thiết bị, không nằm trên máy chủ Apple" cho thẻ nội địa Connect24, và cho biết đã mở Apple Pay cho **thẻ Visa quốc tế từ năm 2023**. [9] → cảnh 04, 05, 13.

## Không đưa vào lời (để khỏi nói quá)

- Chế độ đi tàu/xe không cần mở khoá (Express Mode) có trong bài bảo mật của Apple [3]. Không dùng, vì dễ thành ngoại lệ lạc đề với người xem ở Việt Nam.
- Thông cáo Napas liệt kê vài chuỗi quán nhận thanh toán không tiếp xúc. Không nêu tên quán.
- Không có số liệu "giảm gian lận bao nhiêu phần trăm". Trang Mastercard không mở được nên không lấy thống kê của họ.
- Không nói chip thẻ nhựa cũng tạo mã từng lần: phiên này không mở đặc tả EMV của thẻ chip. Cảnh 17 chỉ nói điều PCI đã viết: thẻ chạm chưa chắc là token, và khi không dùng token thì máy nhận số in trên thẻ. [2]

## Cảnh author_insight (21, 22, 23)

Claude viết, dạng sai lầm hay gặp và đánh đổi, bám nguồn ở trên. Không phải trải nghiệm của chủ kênh.

Câu hỏi nếu muốn thay bằng chuyện thật:

- Bạn có dùng ví điện thoại khi đi mua hàng không? Điều gì làm bạn yên tâm, và điều gì vẫn chưa yên?
- Khi đổi máy, bạn có để ý số trong ví khác số in trên thẻ nhựa không?
- Lần hoàn tiền nào quán hỏi bốn số cuối, bốn số đó có khớp thẻ nhựa không?

## Phát âm

Đã chạy `python tools/pronounce.py scan`. Không có từ nào bị đánh dấu "đang đọc như tiếng Việt" (phiên âm không có số thanh 1–6). Không thêm vào từ điển.

VieNeu đang đọc kiểu Anh: Apple /ˈæpəl/, Napas /nˈɑːpəz/, OCB /ˈo sˈe bˈe/ (đánh vần), QR /kjˈuː ˈɑːɹ/, Vietcombank /vˌiːətkˈɑːmbæŋk/, Visa /vˈiːzə/. Napas viết thường trong lời, không viết hoa toàn bộ. Nếu bản thu nghe dở, nghe thử rồi chọn — không tự phiên âm kiểu Việt.
