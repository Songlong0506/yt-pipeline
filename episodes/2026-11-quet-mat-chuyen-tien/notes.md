# Ghi chú nghiên cứu — Chuyển tiền phải quét mặt: app so khuôn mặt bạn với cái gì?

Chủ đề do chủ kênh chọn (từ 💡 Ý tưởng). Viết ở chế độ không có người (unattended), bỏ bước lập 6 đề xuất.

**Lựa chọn của Claude khi viết:**
- Góc nhìn: ba câu hỏi tách bạch, vẽ thành **ba trạm gác nối tiếp trên một con đường** (ẩn dụ chủ đạo, vẽ trong `shared.js`):
  trạm 1 = con dấu (chip thật?), trạm 2 = hai khuôn mặt chồng nhau (mặt khớp?), trạm 3 = máy dò nhịp tim (người sống?).
  Hộp đóng vai người dùng ôm thẻ căn cước; bàn tay găng đen / bóng mũ lưỡi trai = kẻ gian (như các tập trước).
- Phân biệt rõ **lần cài đặt** (áp chip + quét mặt, so với ảnh trong chip) và **mỗi lần chuyển tiền** (chỉ quét mặt, so với dữ liệu
  khuôn mặt ngân hàng đã lưu sau khi kiểm tra với chip) — đúng theo Quyết định 2345 và Thông tư 50. Câu hỏi người xem ("áp căn cước rồi
  quay mặt") gộp hai bước này, nên cảnh 11 nói thẳng "bạn không phải áp thẻ mỗi lần".
- Khác tập passkey: cảnh 11 đặt cạnh nhau "mở khoá máy bằng mặt" (so với mặt lưu trong máy — Thông tư 50 gọi là *sinh trắc học thiết bị*)
  và "quét mặt chuyển tiền" (so với dữ liệu ngân hàng giữ, gốc từ ảnh do cơ quan cấp thẻ ghi vào chip).
- **Chỉ giải thích cơ chế, không hướng dẫn thao tác trên app cụ thể.** Không nêu tên/logo ngân hàng hay ứng dụng nào trên hình.
  Lời khuyên ở cảnh 20–21 là nhắc lại khuyến cáo chính thức của công an, có trích nguồn.
- Không dùng ảnh người thật: mọi khuôn mặt là mặt nét que; thẻ căn cước vẽ tay chung chung, không quốc huy, dải chữ máy đọc là chuỗi minh hoạ.
- Mọi con số điểm độ giống (0.82, 0.31, ngưỡng 0.6), dãy số embedding, câu đố '7F3A…', số tiền 15 triệu, người nhận "Mẹ" là **ví dụ minh hoạ**.
- Bỏ chữ "FIDO" khỏi lời đọc (VieNeu đánh vần từng chữ cái, và người xem không cần tên này); trên hình vẫn có thể ghi trong chip nguồn.
- Giao diện: mặc định của kênh (`paper`), không ghim theme.
- Độ dài ước tính ~6:19 (22 cảnh).

## Nguồn

1. **Thông tư 50/2024/TT-NHNN, Điều 11** (khoản 5, 6) — https://thuvienphapluat.vn/van-ban/Tien-te-Ngan-hang/Thong-tu-50-2024-TT-NHNN-an-toan-bao-mat-cung-cap-dich-vu-truc-tuyen-nganh-Ngan-hang-327954.aspx?anchor=dieu_11
2. **Thông tư 77/2025/TT-NHNN** (ban hành 31/12/2025) — https://congbao.chinhphu.vn/van-ban/thong-tu-so-77-2025-tt-nhnn-468555.htm
3. **Thông tư 77/2025, Điều 12** (hiệu lực) — https://vanban.org/van-ban/thong-tu-77-2025-tt-nhnn-sua-doi-50-2024-tt-nhnn-thong-doc-ngan-hang-nha-nuoc/dieu-12
4. **Quyết định 2345/QĐ-NHNN (2023)** — https://thuvienphapluat.vn/van-ban/Tien-te-Ngan-hang/Quyet-dinh-2345-QD-NHNN-2023-giai-phap-bao-mat-thanh-toan-truc-tuyen-va-the-ngan-hang-591895.aspx
5. **VNBA — NHNN hướng dẫn triển khai Quyết định 2345** — https://vnba.org.vn/vi/ngan-hang-nha-nuoc-huong-dan-mot-so-noi-dung-trien-khai-quyet-dinh-2345-qd-nhnn-14656.htm
6. **Công an tỉnh Lâm Đồng** (9/7/2026) — https://congan.lamdong.gov.vn/cac-quy-dinh-moi-tao-buoc-dot-pha-trong-phong-chong-lua-dao-cong-nghe-cao-N7880.aspx
7. **Luật Căn cước 2023, Điều 23** — https://vanban.org/van-ban/luat-can-cuoc-2023-26-2023-qh15/dieu-23
8. **Chinhphu.vn — mẫu thẻ căn cước, mã hoá thông tin trong chip** — https://xaydungchinhsach.chinhphu.vn/tu-1-7-mau-the-can-cuoc-mau-giay-chung-nhan-can-cuoc-co-nhung-dac-diem-gi-119240623064056645.htm
9. **Chinhphu.vn — hướng dẫn cài đặt sinh trắc học trên ứng dụng ngân hàng** — https://xaydungchinhsach.chinhphu.vn/huong-dan-cai-dat-sinh-trac-hoc-tren-ung-dung-ngan-hang-119240630230745915.htm
10. **ICAO Doc 9303 Part 11** (cơ chế bảo mật chip) — https://www.icao.int/sites/default/files/publications/DocSeries/9303_p11_cons_en.pdf
11. **Doc9303.com — Active and Chip Authentication explained** — https://www.doc9303.com/active-and-chip-authentication/
12. **AU10TIX — NFC Identity Verification** (22/8/2026) — https://www.au10tix.com/blog/nfc-identity-verification/
13. **VMG eID** (tài liệu giải pháp, PDF) — https://ekyc.vmgmedia.vn/uploads/vmg-eid-new.pdf
14. **VNPT eKYC IDCheck** — https://vnptai.io/ekyc/vi/solution-idcheck
15. **Mike Nguyen — AI in Action, ch. 240** (2026) — https://mikenguyen13.github.io/ai_in_action/601-face-verification-liveness-pad.html
16. **Thanh Niên — Cảnh giác xác thực sinh trắc giả mạo** (15/7/2024) — https://thanhnien.vn/canh-giac-xac-thuc-sinh-trac-gia-mao-185240714221706887.htm
17. **CafeF, nguồn Công an tỉnh Đồng Tháp** (27/8/2026) — https://cafef.vn/cong-an-chi-ro-chieu-lua-dao-sinh-trac-hoc-tu-camera-dien-thoai-chiem-doat-tien-trong-tai-khoan-ngan-hang-188260826064207325.chn
18. **VietnamPlus — Từ 1/7, nhiều giao dịch doanh nghiệp yêu cầu xác thực khuôn mặt** (1/7/2026) — https://www.vietnamplus.vn/tu-17-nhieu-giao-dich-doanh-nghiep-phai-xac-thuc-khuon-mat-post1121545.vnp
19. **Phụ nữ Việt Nam — cảnh báo của Cục An ninh mạng** (8/11/2026) — https://phunuvietnam.vn/quet-mat-nhan-qua-thu-doan-moi-de-chiem-tai-khoan-ngan-hang-238261108152555266.htm
20. **Công an tỉnh Cà Mau — thủ đoạn thu thập dữ liệu sinh trắc học** (9/7/2026) — https://congan.camau.gov.vn/ch26/1347.prt

## Dữ kiện đã kiểm chứng (kèm nguồn)

**Khi nào phải quét mặt**
- Giao dịch chuyển tiền trực tuyến của cá nhân **trên 10 triệu đồng/lần hoặc tổng trên 20 triệu đồng/ngày** phải xác thực sinh trắc học
  (từ 1/7/2024). [4][9] Thông tư 77/2025 (sửa Thông tư 50) giữ ngưỡng này, áp dụng từ 1/7/2026, kết hợp khuôn mặt + OTP. [3][6]
  → cảnh 01 (ví dụ "mười lăm triệu" vượt ngưỡng).
- **Lần đầu dùng Mobile Banking hoặc đổi sang thiết bị khác** cũng phải xác thực sinh trắc học. [4] → cảnh 20 ("đăng nhập trên máy mới").

**Trạm 1 — chip**
- Khi làm thẻ, **cơ quan quản lý căn cước thu nhận ảnh khuôn mặt, vân tay, mống mắt**. [7] → cảnh 03.
- Chip lưu theo **chuẩn ICAO**: họ tên, số định danh cá nhân, quốc tịch, ngày sinh, giới tính, ngày hết hạn, quê quán, **ảnh khuôn mặt**.
  **Vân tay, mống mắt** (và nhiều trường khác) được mã hoá bằng **thuật toán do cơ quan quản lý căn cước tạo lập**. [8]
  AU10TIX: dữ liệu vân tay/mống mắt (DG3, DG4) bị hạn chế, không đọc được nếu thiếu chứng thư mà nhà cung cấp thương mại không có. [12] → cảnh 03.
- Thẻ căn cước Việt Nam có chip theo **ICAO 9303**, gồm DG1 (MRZ), DG2 (ảnh mặt), SOD (đối tượng bảo mật, chứa chữ ký số), DG15 (khoá công khai
  cho Active Authentication)… [13] → cảnh 03, 05, 06.
- **Khoá mở chip được ghép từ dải MRZ** (một phần số thẻ + ngày sinh + ngày hết hạn) qua giao thức BAC/PACE; **không có thẻ thật thì không có khoá**,
  chip không bị đọc lén. [12][13] → cảnh 04. (Lời đọc nói "số thẻ" chung chung; VMG ghi cụ thể là 9 số cuối.)
- Quy trình cài đặt: **chụp hai mặt thẻ → áp mặt sau thẻ vào thân máy, giữ yên 5–10 giây** để đọc NFC → chụp ảnh khuôn mặt. [9] → cảnh 04, 11, 18.
- **Passive Authentication**: SOD được cơ quan cấp ký số, chứa giá trị băm của các nhóm dữ liệu → chứng minh dữ liệu là thật và không bị sửa;
  **không chặn được việc chép y nguyên** sang chip khác. [10][12] Làm giả cần **khoá bí mật của cơ quan cấp**. [12] → cảnh 05, 06.
- **Active Authentication**: chip giữ khoá riêng trong bộ nhớ an toàn, **ký vào câu đố ngẫu nhiên** do đầu đọc gửi; chip chép không có khoá nên không
  ký được. [10][11] Chip Authentication đạt cùng mục tiêu bằng trao đổi khoá. [10][11] VMG mô tả AA là bước "xác thực xem thẻ có bị sao chép". [13] → cảnh 06.
- Giải pháp đọc thẻ **xác minh chữ ký số của chip với hệ thống RAR-C06 / cơ sở dữ liệu của Bộ Công an**. [13][14] → cảnh 07 ("nhiều giải pháp đọc thẻ").
- **Thẻ thật trong tay người khác vẫn qua mọi kiểm tra mật mã** — phải so mặt với DG2. [12] → cảnh 07.

**Trạm 2 — so mặt**
- Bộ mã hoá biến khuôn mặt thành vector **128–512 chiều**; cùng người thì gần, khác người thì xa; so bằng độ tương đồng cosine rồi **so với ngưỡng**. [15] → cảnh 08, 09.
- **So một-một** (eKYC) khác **dò một-nhiều**; một-nhiều dễ báo nhầm hơn nhiều khi danh sách lớn. [15] → cảnh 09.
- Ngưỡng là đánh đổi giữa **nhận nhầm** (FMR) và **từ chối nhầm** (FNMR). [15] → cảnh 10.
- Thông tư 50: khớp khuôn mặt phải có **tỷ lệ từ chối sai < 5% với tỷ lệ chấp nhận sai < 0,01%** (theo FIDO Biometric Requirement, tập ≥ 10.000 mẫu). [1] → cảnh 10.
- "Khớp đúng thông tin sinh trắc học" = so với dữ liệu **đã thu thập, lưu trữ tại đơn vị** (ngân hàng) [1]; dữ liệu đó phải đã được **kiểm tra khớp
  với chip căn cước hoặc qua tài khoản định danh điện tử**. [4] "Sinh trắc học thiết bị" = so với dữ liệu **lưu trên điện thoại của khách hàng**. [1] → cảnh 11.

**Trạm 3 — người sống**
- So mặt mà **không có kiểm tra người sống thì ảnh in của chính chủ vẫn qua**; hai bài toán độc lập, phải đi cùng nhau. [15] → cảnh 12.
- Dấu hiệu thụ động: **kết cấu bề mặt, vân moiré của màn hình, độ sâu (ảnh in/màn hình phẳng), tín hiệu đổi màu da theo nhịp tim (rPPG)**. [15] → cảnh 13.
- Kiểm tra chủ động: **chớp mắt, cười, quay đầu, nháy màu màn hình**; thử thách **ngẫu nhiên, mới mỗi lần** thì video dựng sẵn không biết trước. [15] → cảnh 14.
- Thông tư 50: phải có **PAD** (phát hiện tấn công giả mạo) chống **hình ảnh, video, mặt nạ 3D**; giải pháp PAD phải được **phòng thí nghiệm sinh trắc học
  được Liên minh FIDO công nhận cấp chứng nhận**. [1] → cảnh 15.
- 7/2024: clip dùng **ảnh tĩnh** vẫn xác thực được; NHNN giải thích **một số ngân hàng quá tải nên tắt Liveness Detection**, bật lại thì ảnh tĩnh không qua. [16] → cảnh 15.
- **Tấn công chèn (injection)**: video tổng hợp được bơm thẳng vào luồng xác thực qua camera ảo, **bỏ qua cảm biến**, nên PAD cổ điển không thấy. [15]
  Công an Đồng Tháp: trên máy **đã jailbreak/root hoặc nhiễm mã độc**, phần mềm độc **chặn hình thật từ camera, chèn dữ liệu khuôn mặt/video dựng sẵn**. [17] → cảnh 16.
  Deepfake được nêu trong [6][16]. (Lời đọc nói "có thể là deepfake", không khẳng định mọi vụ.)
- Phòng thủ: **xác thực thiết bị, chụp ảnh tin cậy, thử thách dùng một lần trong khoảng thời gian ngắn**. [15] Thông tư 77: kiểm soát **tính toàn vẹn của
  ứng dụng, phát hiện thiết bị đã root/jailbreak**, chặn app giả/bị sửa. [18] → cảnh 17.
- Thông tư 50: **sai liên tiếp quá số lần đơn vị quy định (không quá 10 lần) → khoá** chức năng xác nhận bằng sinh trắc học; thời gian khớp tối đa 3 phút. [1] → cảnh 17.

**Góc nhìn thực tế**
- Vị trí chip trên giấy tờ và **ăng-ten mỗi điện thoại khác nhau** → lỗi đặt sai chỗ là chuyện hay gặp; một số máy giá rẻ không có NFC. [12] Giữ yên 5–10 giây. [9] → cảnh 18.
- **Máy không hỗ trợ NFC**: xác thực qua **tài khoản định danh điện tử**, hoặc thu thập/đối chiếu **tại quầy giao dịch**. [5] → cảnh 18.
- NIST (NISTIR 8429): bất công về **từ chối nhầm phần lớn do chất lượng ảnh (thiếu sáng)**, sửa được ở khâu chụp. [15] → cảnh 19.
- Cục An ninh mạng (8/11/2026): kẻ gian **dụ quét mặt nhận quà, giả nhân viên ngân hàng "cập nhật sinh trắc học", gọi video ghi hình**; ở Việt Nam xác thực
  khuôn mặt áp dụng **khi đăng nhập trên thiết bị mới**; ví dụ Nam Phi: dữ liệu mặt dùng để **liên kết thiết bị mới với tài khoản ngân hàng của nạn nhân**.
  Khuyến cáo: không quét mặt theo yêu cầu người lạ, nhất là trên thiết bị không thuộc quyền mình; chỉ xác thực trên **app chính thức khi chủ động giao dịch**. [19] → cảnh 20, 21.
- Dữ liệu sinh trắc học **"gần như không thể thay đổi nếu bị lộ, lọt"**. [20] (Cùng ý: "không thể cấp lại khuôn mặt" [15].) → cảnh 21.

## Suy luận (không phải số liệu — chủ kênh xem lại)

- Cảnh 05: "sửa dù chỉ một điểm ảnh, dấu sẽ không khớp" — suy ra từ cơ chế SOD chứa giá trị băm của từng nhóm dữ liệu [10]; ẩn dụ "con dấu toán học".
- Cảnh 07: "nhiều giải pháp đọc thẻ còn gửi chữ ký về Bộ Công an" — [13][14] là giải pháp của nhà cung cấp eKYC; không khẳng định mọi ngân hàng đều làm bước này.
- Cảnh 11: luồng "cài đặt so với chip → lưu → lần sau so với bản lưu" là cách đọc gộp [1][4][9]; ngân hàng cũng có thể đi đường định danh điện tử (VNeID).
- Cảnh 14: "có hệ thống nháy màn hình thành chuỗi màu ngẫu nhiên" — kỹ thuật được mô tả trong [15]; không nói ngân hàng Việt Nam nào dùng.
- Cảnh 20: "quét mặt giống như ký tên cho một giao dịch" — ẩn dụ của Claude, nối với tập Smart OTP ("mã OTP là chữ ký của bạn").

## Cảnh author_insight (18, 19, 20, 21)

**Claude viết** — nhận định có cơ sở từ nguồn, KHÔNG phải trải nghiệm thật của chủ kênh. Nội dung: (18) lỗi không đọc được chip — ăng-ten mỗi máy một chỗ,
giữ yên vài giây; máy không NFC thì có đường định danh điện tử hoặc ra quầy; (19) app không nhận mặt — thiếu sáng là lý do lớn, và đó là cái giá của ngưỡng
an toàn; (20) quét mặt như ký tên — "quét mặt giúp", "quét mặt nhận quà" là xin chữ ký đó (cảnh báo của Cục An ninh mạng); (21) mật khẩu đổi được, khuôn mặt thì không.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Bạn (hoặc người nhà) từng gặp app báo "không đọc được chip" hay "không xác thực được khuôn mặt" chưa? Cuối cùng là do đâu — vị trí áp thẻ, ốp lưng, ánh sáng, máy không có NFC?
2. Đã có ai — người lạ, "nhân viên ngân hàng", hay app khuyến mãi — nhờ bạn quét mặt hoặc gọi video quay cận mặt chưa? Bạn từ chối thế nào, họ phản ứng ra sao?
3. Lần đầu cài sinh trắc học, bạn có thấy app bắt quay đầu, chớp mắt hay nháy màu màn hình không? Cảm giác về độ phiền so với độ an tâm?

## Phát âm

- `pronounce.py scan`: `clip`, `deepfake`, `embedding`, `NFC` đều được VieNeu đọc kiểu Anh — ổn, **không cần thêm từ điển**.
- `FIDO` bị đánh vần từng chữ cái → đã bỏ khỏi lời đọc (cảnh 15 viết "phòng thí nghiệm sinh trắc học có công nhận quốc tế"). Không còn từ nào cần chọn cách đọc.
- `app` được đọc như từ mượn quen thuộc; `ăng-ten` là tiếng Việt.

## Ghi chú dựng hình (cho /make-video)

- Ẩn dụ chủ đạo trong `shared.js`: con đường + ba trạm gác (chòi, thanh chắn sọc, biển hiệu: con dấu / hai mặt chồng / nhịp tim); thẻ căn cước vẽ tay
  chung chung; con chip vàng; Hộp; bàn tay găng đen; toà nhà ngân hàng chung chung (không logo).
- Shorts: **a** = cảnh 05 + 06 (con dấu số + chống chép chip); **b** = cảnh 12 + 14 (giống ≠ sống + đề ngẫu nhiên). Các cảnh này phải đẹp ở 9:16.
- Cảnh đổi nhịp: 05 (cận cảnh tờ hồ sơ + con dấu), 12 (`data-look="spot"`, chữ "Giống ≠ Sống"), 16 (bản vẽ cắt ngang bên trong điện thoại), 20 (tờ giấy chữ ký).
- Linh vật Hộp xuất hiện ở 01, 02, 05, 06, 07, 10, 11, 14, 18, 19, 20, 21, 22.
- Không vẽ quốc huy, logo ngân hàng/ứng dụng hay khuôn mặt người thật; dải chữ máy đọc và mọi con số trên hình là minh hoạ.
