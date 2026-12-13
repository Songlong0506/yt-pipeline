# Ghi chú nghiên cứu — Bên trong mã QR chuyển khoản có gì — và vì sao mã dán đè vẫn lừa được

Chủ đề do chủ kênh chọn (từ 💡 Ý tưởng). Viết ở chế độ không có người (unattended), bỏ bước lập 6 đề xuất.

**Lựa chọn của Claude khi viết:**
- Góc nhìn: mở dòng chữ bên trong mã ra từng "hộp" (mã trường — độ dài — giá trị, lồng nhau) → chỉ ra trong mã **không có bí mật
  hay chữ ký**, và bốn ký tự cuối chỉ là mã kiểm tra chống quét nhầm → vì thế tờ mã dán đè là mã hợp lệ → lớp bảo vệ thật là **tên
  chủ tài khoản do ngân hàng nhận trả về** + thói quen đọc tên. Khác tập Smart OTP (xác thực *người chuyển*): tập này về xác định *người nhận*.
- Ẩn dụ chủ đạo (vẽ trong `shared.js`): **quầy quán bánh mì** có tờ mã dán trên kính; **hộp các-tông có nhãn treo (mã trường), thước dây
  (độ dài), ruột hộp (giá trị)** — lồng nhau ở hộp 38; **bàn tay găng đen** = kẻ gian; **màn hình xác nhận của app** với dòng tên tô bút dạ đỏ.
  Linh vật Hộp đóng vai người trả tiền — hợp với chuyện "mở hộp".
- Dùng nguyên chuỗi mẫu của Gen9X (mã nhận tiền BIN 970436, tài khoản `0011001234567` — **số tài khoản minh hoạ**), đã tự tính lại CRC.
- Tên quán "Bánh mì Cô Ba", tên "TRAN THI BA", "NGUYEN VAN X", số tiền 50.000 đ, mã đơn DH123, đuôi CRC "B7C2" (cảnh 10, giả lập đọc nhầm)
  đều là **ví dụ minh hoạ**. Không nêu tên người trong vụ Bắc Ninh.
- Lời đọc viết **"Napas"** (chữ thường) thay vì "NAPAS" vì VieNeu đánh vần chữ hoa thành "nờ a phê a ét" (xem mục Phát âm). Trên hình vẫn ghi NAPAS.
  Không đọc "EMVCo", "CRC" trong lời (VieNeu đánh vần kiểu Việt) — nói "chuẩn quốc tế", "mã kiểm tra"; tên chuẩn chỉ hiện trên hình.
- Không vẽ logo ngân hàng/Napas/app; ô QR chỉ là ô chấm bi trang trí, không phải mã quét được.
- Giao diện: mặc định của kênh (`paper`), không ghim theme.
- Độ dài ước tính ~6:15 (21 cảnh).

## Nguồn

1. **Gen9X — Giải mã VietQR: bên trong một mã QR chuyển khoản có gì?** (23/9/2026) — https://gen9x.com/blog/giai-ma-cau-truc-vietqr
2. **EMVCo — QR Code Specification for Payment Systems, Merchant-Presented Mode v1.1** (11/2020) — https://mvallim.github.io/emv-qrcode/docs/EMVCo-Merchant-Presented-QR-Specification-v1.1.pdf
3. **Ngân hàng Nhà nước — Ra mắt VietQR và Chuyển nhanh Napas247 bằng mã QR** (15/6/2021) — https://sbv.gov.vn/vi/w/sbv456212
   (trang chặn truy cập tự động — nội dung đọc qua bản trích của công cụ tìm kiếm; chủ kênh nên mở lại để chắc)
4. **NAPAS — Dịch vụ chuyển tiền nhanh Napas 247 bằng mã VietQR** — https://napas.com.vn/dich-vu-chuyen-tien-nhanh-napas-247
5. **NAPAS — Dịch vụ Chuyển tiền nhanh** — https://www.napas.com.vn/dich-vu-chuyen-tien-nhanh
6. **Congcu.com — Tạo mã VietQR chuyển khoản** (tham số chuẩn + "ngân hàng đọc mã như thế nào") — https://congcu.com/ngan-hang/tao-vietqr
7. **Người Đưa Tin — Khởi tố 2 đối tượng dán đè mã QR…** (15/4/2026, theo Công an tỉnh Bắc Ninh) — link trong `sources`
8. **Báo Chính phủ — Thủ đoạn lừa đảo mới: Dán đè mã QR code khác lên để nhận tiền** (9/4/2024) — link trong `sources`
9. **div.gov.vn — Đảm bảo an toàn trong thanh toán qua mã QR** (18/12/2025) — https://div.gov.vn/dam-bao-an-toan-trong-thanh-toan-qua-ma-qr
10. **Công an tỉnh Lai Châu — Cảnh giác với chiêu trò lừa đảo quét mã QR trong thanh toán online** — link trong `sources`
11. **Standard Chartered VN — Hướng dẫn chuyển tiền nhanh NAPAS 24/7** (PDF) — link trong `sources`
12. **DENSO WAVE — QR Code Error Correction Feature** — https://www.qrcode.com/en/about/error_correction.html
13. (tham khảo thêm, không đưa vào `sources`) npm `vnbankqr` — dẫn TCCS 03:2018/NHNNVN "Đặc tả kỹ thuật QR Code hiển thị từ phía ĐVCNTT".

## Dữ kiện đã kiểm chứng (kèm nguồn)

- **Quét mã → app hiện sẵn người nhận, số tiền, nội dung; mọi thông tin nằm sẵn trong mã** dưới dạng chuỗi chữ dài chừng 100 ký tự. [1] → cảnh 01, 03.
- **Vụ Bắc Ninh**: hai người dán đè mã QR tài khoản của mình lên mã của các cửa hàng ở xã Đại Đồng (Bắc Ninh) từ 3/4 đến 6/4/2026;
  **86 người** chuyển khoản vào tài khoản của một trong hai người, tổng **hơn 6,4 triệu đồng**; bị khởi tố về tội lừa đảo chiếm đoạt tài sản.
  Người chủ mưu **in sẵn mã QR ra các tờ giấy nhỏ**. Khách chỉ phát hiện sau khi chuyển khoản thành công. [7] → cảnh 02, 13.
  (Tiêu đề bài báo nói "hàng chục cửa hàng"; lời đọc nói "nhiều cửa hàng". 3/4–6/4 = bốn ngày tính cả hai đầu.)
- **Thủ đoạn dán đè đã được cảnh báo từ 4/2024** (Hà Nội, quận Tây Hồ: chủ siêu thị mini chỉ phát hiện khi khách báo đã trả mà chưa nhận). [8] → cảnh 19.
- **VietQR không phải đường link**, chỉ là một chuỗi text; "trông như mã hoá nhưng không có gì bí mật". [1] → cảnh 03.
- NHNN viết thông tin "đã được mã hóa gồm Số tài khoản, Mã hiệu ngân hàng, Số tiền, Nội dung…" [3] — cảnh 04 giải thích "mã hoá" ở đây là
  *encode* (viết theo quy ước), không phải *encrypt*: chuỗi đọc được bằng app QR thường [1], đặc tả không có trường mật mã/chữ ký nào [2].
- **VietQR tuân thủ chuẩn EMVCo và Tiêu chuẩn cơ sở mã QR của NHNN (Quyết định 1928/QĐ-NHNN)**; ra mắt 15/6/2021. [3] Tiêu chuẩn có hiệu lực
  từ 10/2018 (TCCS 03:2018/NHNNVN). [6][13] → cảnh 04 ("đưa vào tiêu chuẩn từ năm 2018").
- **Cấu trúc TLV**: 2 ký tự mã trường, 2 ký tự độ dài, rồi giá trị; không cần dấu phân cách vì độ dài cho biết chỗ kết thúc. [1][2][6] → cảnh 05, 06.
- **Hộp 00 = 01** (phiên bản định dạng), **53 = 704** (mã ISO tiền đồng), **58 = VN**; 00 luôn đứng đầu, 63 luôn đứng cuối. [1][2] → cảnh 05, 06.
- **Hộp 38** (thông tin tài khoản nhận của NAPAS) lồng TLV: 00 = GUID **A000000727** (định danh NAPAS), 01 = (00 BIN + 01 số tài khoản),
  02 = **QRIBFTTA** (chuyển nhanh tới số tài khoản). Trong chuỗi mẫu, hộp 38 dài 57. [1][6] → cảnh 07, 08.
- **BIN 6 số; Vietcombank = 970436.** [1][6] → cảnh 08.
- **Tên người nhận (trường 59) chỉ để hiển thị**; app tra tên chủ tài khoản từ số tài khoản, ghi gì ở 59 cũng không làm tiền đi khác. [1]
  EMVCo: Merchant Name "may be displayed". [2] → cảnh 08.
- **Mã tĩnh (01 = 11)**: không số tiền, người trả tự nhập, dùng mãi — loại dán trên quầy. **Mã động (01 = 12)**: mã mới cho mỗi giao dịch,
  có trường 54 (số tiền) và 62-08 (nội dung). [1][2][6] → cảnh 09, 20.
- **Hộp 63 = 4 ký tự mã kiểm tra (CRC-16, đa thức 1021, khởi đầu FFFF)**, tính trên toàn bộ chuỗi kể cả "6304"; app tính lại, không khớp
  là từ chối. Mục đích: kiểm tra toàn vẹn dữ liệu quét được. [1][2] → cảnh 10, 11.
- **Bản thân mã QR có sửa lỗi Reed-Solomon** (khôi phục được khi bẩn/hỏng, mức M ≈ 15% hay dùng nhất). [12] → bối cảnh cho "mã mờ, bẩn" ở cảnh 10
  (lời đọc không nêu con số).
- **Claude tự tính lại** (Python, CRC-16/CCITT-FALSE): `"123456789"` → `29B1`; chuỗi mẫu tĩnh → `E8DB`, chuỗi mẫu động → `41DF` (khớp [1]);
  **đổi số tài khoản `…4567` thành `…4568` rồi tính lại → `9F7E`** — tức là sửa được mã mà vẫn qua kiểm tra. → cảnh 11.
- **Ai cũng tạo được mã**: NAPAS hướng dẫn tạo mã QR cá nhân ngay trong app ngân hàng hoặc trên vietqr.net. [4] Công cụ/thư viện tạo mã
  công khai. [1][6][13] → cảnh 12, 13.
- **Thông tin in trên tờ mã có thể không khớp tài khoản thật nhận tiền**; mã có thể bị dán đè/thay thế ở quầy; cần đối chiếu số tài khoản,
  tên chủ tài khoản với chủ cửa hàng. [9] → cảnh 14, 17.
- **App đọc mã: kiểm tra CRC → thấy GUID A000000727 → lấy BIN + số tài khoản → tra tên chủ tài khoản qua NAPAS; tên hiện lên là tên do
  ngân hàng nhận trả về, không phải tên in trên mã.** [6] NAPAS: dịch vụ chuyển nhanh "kiểm tra được thông tin chủ thẻ/tài khoản thụ hưởng
  trước khi thực hiện giao dịch"; bước 3 khi quét VietQR là "kiểm tra thông tin người thụ hưởng". [4][5] Standard Chartered: tên người thụ hưởng
  hiển thị là tên "nhận được từ Ngân hàng hưởng". [11] → cảnh 15, 16.
- **Kiểm tra kỹ tên, số tài khoản, ngân hàng sau khi quét, trước khi xác nhận**; nghi ngờ thì dừng giao dịch, liên hệ ngân hàng/công an. [9][10] → cảnh 17, 18.
- **Mã QR dẫn tới trang web giả đòi mật khẩu, OTP** là một thủ đoạn khác. [9][10] → cảnh 18.
- **Chuyển nhầm → yêu cầu ngân hàng tra soát; ngân hàng gửi yêu cầu tới ngân hàng hưởng nhưng không kiểm soát được cách họ xử lý.** [11] → cảnh 18.
- **Chờ thông báo tiền về, đừng tin ảnh chụp "chuyển thành công"** (có kẻ dùng app sửa ảnh). Chủ cửa hàng nên kiểm tra lại nơi dán mã. [8] → cảnh 19.
- (Bối cảnh, chưa dùng trong lời) Đến 10/2025 có gần 90 triệu tài khoản dùng Mobile Banking quét VietQR; 3,6 tỉ giao dịch qua VietQR. [9]

## Suy luận (không phải số liệu — chủ kênh xem lại)

- Cảnh 11: "mã kiểm tra chống quét nhầm, không chống làm giả" — suy ra từ [2] (CRC chỉ để kiểm tra toàn vẹn, công thức công khai) và phép thử tự tính.
  Số tài khoản sửa đổi có thể không tồn tại thật; lời đọc chỉ nói "qua bước kiểm tra", không nói chuyển được.
- Cảnh 15: chuyển **cùng ngân hàng** thì ngân hàng tự tra nội bộ, không cần qua Napas — lời đọc nói "qua Napas nếu khác ngân hàng".
- Cảnh 16: "kẻ gian không đổi được tên này" — tên do ngân hàng nhận trả về theo số tài khoản [6][11]. Kẻ gian vẫn có thể dùng tài khoản
  đứng tên người khác (tài khoản thuê/mua); nhưng tên đó vẫn không thể là tên chủ quán. Không nói thêm trong lời.
- Cảnh 20: "tờ giấy dán sẵn không biết trước số tiền của đơn" và "đánh đổi: cần màn hình, kết nối ngân hàng để biết tiền về" — nhận định
  của Claude từ cách mã động hoạt động [1][2]; không có số liệu đo.

## Cảnh author_insight (17, 18, 19, 20)

**Claude viết** — nhận định/lời khuyên có cơ sở từ nguồn, KHÔNG phải trải nghiệm thật của chủ kênh. Nội dung: (17) người trả tiền dừng ở màn hình
xác nhận đọc tên người nhận, tên lạ thì hỏi lại (tên khác chưa chắc là lừa); (18) mã mở ra trang web đòi mật khẩu/OTP không phải mã chuyển khoản;
lỡ chuyển nhầm thì gọi ngân hàng tra soát + báo công an, không chắc lấy lại; (19) chủ quán kiểm tra tờ mã mỗi sáng, chờ thông báo tiền về thay vì
tin ảnh chụp; (20) phần mềm bán hàng: mã động cho từng đơn, nội dung là mã đơn, đối soát tự động — đánh đổi chi phí; quán nhỏ dùng mã tĩnh vẫn ổn nếu kiểm tra đều.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Bạn có thói quen đọc tên người nhận trước khi bấm chuyển không? Đã bao giờ thấy tên lạ ở một quán quen chưa — hoá ra là gì?
2. Nếu bạn làm (hoặc dùng) phần mềm bán hàng: bạn dùng mã tĩnh hay mã động cho từng đơn? Đối soát tiền về bằng cách nào, có gặp lỗi gì (nội dung có dấu, quá 25 ký tự…)?
3. Bạn hay người quen từng chuyển nhầm qua QR chưa — tra soát mất bao lâu, có lấy lại được không?

## Cần chọn cách đọc

- **NAPAS**: viết hoa thì VieNeu đánh vần kiểu Việt "nờ a phê a ét". Lời đọc đang dùng **"Napas"** (phiên âm /nˈɑːpəz/, gần "na-pợz").
  Người Việt hay nói "na-pát". Chủ kênh nghe thử rồi chọn:
  `python tools/pronounce.py try "Napas" "Napas" "na pát" "Na-pas"`. Chưa thêm vào từ điển.
- `OTP` (cảnh 18) đang đọc "ô tê phê" — như tập Smart OTP, `check.py` không cảnh báo. Nếu muốn khác: `pronounce.py try "OTP" "OTP" "ô tê pê"`.
- `QR`, `VietQR`, `Vietcombank`, `link`, `app` đọc kiểu Anh — ổn.
- Số trong lời đã viết thành chữ ("không không", "năm mươi ba", "bảy trăm linh tư", "chín bảy không bốn ba sáu"). Các chuỗi khó đọc
  (A000000727, QRIBFTTA, E8DB, 9F7E) **chỉ hiện trên hình**, không đọc.

## Ghi chú dựng hình (cho /make-video)

- Shorts: **a** = cảnh 10 + 11 (bốn ký tự cuối có phải ổ khoá?); **b** = cảnh 13 + 16 (mã dán đè vẫn hợp lệ → đọc tên do ngân hàng trả về).
  Các cảnh này phải đẹp ở 9:16 (đã ghi gợi ý bố cục dọc trong `visual`).
- Cảnh 07 → 08 dùng `"transition": "cut"`: khung cuối cảnh 07 (hộp nhỏ ở giữa phóng to) khớp khung đầu cảnh 08.
- Cảnh đổi nhịp: 04 (sơ đồ hai nhánh "mã hoá"), 07 (một hộp to giữa khung), 12 (`data-look="spot"`), 14 (trò "tìm điểm khác"), 16 (màn hình app phóng to).
- Linh vật Hộp xuất hiện ở 01, 03, 05, 07, 10, 11, 12, 15, 16, 17, 18, 21.
- Chuỗi chữ trên hình lấy đúng từ [1]: tĩnh `00020101021138570010A00000072701270006970436011300110012345670208QRIBFTTA53037045802VN6304E8DB`.
