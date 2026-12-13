# Ghi chú nghiên cứu — Mạng lag, bấm thanh toán hai lần: vì sao không bị trừ tiền hai lần?

Chủ đề do chủ kênh chọn (từ 💡 Ý tưởng). Viết ở chế độ không có người (unattended), bỏ bước lập 6 đề xuất.

**Lựa chọn của Claude khi viết:**
- Góc nhìn: đi từ tình huống oái oăm nhất — *tiền đã trừ, tin báo lạc trên đường về* (cảnh 03–04) — tới "số phiếu"
  (idempotency key, cảnh 09–15) rồi cái bẫy hai yêu cầu cùng phiếu đến cùng lúc (cảnh 16–19).
- **Phân biệt với tập ACID** (`2026-11-transaction-acid`): tập đó nói về *một giao dịch không bị chia đôi*; tập này nói về
  *một yêu cầu bị gửi trùng*. Chỉ nhắc lại transaction ở cảnh 19 ("thứ mình đã kể ở tập trước") làm công cụ, không giảng lại ACID.
- Ẩn dụ chủ đạo: **quầy giao dịch** — khách (linh vật Hộp), nhân viên (Hộp thứ hai đội mũ lưỡi trai), máy phát phiếu số,
  cuốn sổ phiếu (cột số phiếu | biên lai), két tiền; con đường mạng có ổ gà và đám sương mù nuốt tin báo.
- Mọi số tiền (200.000đ, số dư 1.000.000), số phiếu (`a7f3-9c2e-…`), mã đơn (#1024) là **ví dụ minh hoạ**.
- Không dùng câu chuyện "nhóm fintech thuê 5 người hoàn tiền" và "đơn 10 triệu bị trừ 40 triệu" trong bài Viblo — đó là
  kịch bản minh hoạ của tác giả, không kiểm chứng được là chuyện thật.
- Giao diện: mặc định của kênh (`paper`), không ghim theme.
- Độ dài ước tính 6:02 (23 cảnh) — sát mức tối thiểu 6 phút; giọng thật thường dài hơn một chút.

## Nguồn

1. **Stripe Blog — Designing robust and predictable APIs with idempotency** (Brandur Leach, 22/2/2017) — https://stripe.com/blog/idempotency
2. **Stripe API Reference — Idempotent requests** — https://docs.stripe.com/api/idempotent_requests
3. **Amazon Builders' Library — Making retries safe with idempotent APIs** (Malcolm Featonby, AWS) — https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/
4. **IETF — The Idempotency-Key HTTP Header Field**, draft-ietf-httpapi-idempotency-key-header-08 (cập nhật 22/10/2026) — https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/
5. **Brandur — Implementing Stripe-like Idempotency Keys in Postgres** (27/10/2017) — https://brandur.org/idempotency-keys
6. **RFC 9110 — HTTP Semantics, mục 9.2.2 Idempotent Methods** — https://www.rfc-editor.org/rfc/rfc9110.html#name-idempotent-methods
7. **PostgreSQL Docs — INSERT … ON CONFLICT** — https://www.postgresql.org/docs/current/sql-insert.html
8. **Viblo (TechCraft) — Idempotency: Vì sao thanh toán không bị trừ tiền hai lần? (System Design P22)** — https://viblo.asia/p/idempotency-vi-sao-thanh-toan-khong-bi-tru-tien-hai-lan-system-design-p22-8X4Ej2GDJN2
9. **MoMo Developers — Idempotency** — https://developers.momo.vn/v3/docs/payment/api/result-handling/idempotency/
   ⚠ Trang trả về 403 khi Claude truy cập; thông tin lấy từ đoạn trích của kết quả tìm kiếm (xem cảnh 13 bên dưới).

## Dữ kiện đã kiểm chứng (kèm nguồn)

- **Ba kiểu hỏng của một yêu cầu mạng**: đứt khi đang kết nối; đứt giữa lúc máy chủ đang làm ("leaving the work in limbo");
  máy chủ làm xong nhưng kết nối đứt trước khi kịp báo lại. [1] → cảnh 03.
- **Hết thời gian chờ thì bên gọi không biết việc đã thành hay chưa**; lỗi tạm thời rất hay gặp và "a surprisingly large number
  of transient or random faults can be overcome by simply retrying the call". [3] → cảnh 02 ("kỹ sư của Amazon viết rằng…"), 04.
  Trường hợp "đã xử lý xong nhưng phản hồi bị mất, client tưởng hỏng nên gửi lại" là trường hợp nguy hiểm nhất. [8]
- **Máy chủ không phân biệt được bấm lại với mua thêm** nếu chỉ nhìn nội dung: đây là suy luận minh hoạ; [8] nêu hệ quả
  của khoá quá rộng ("False Positive Idempotency" — chặn cả yêu cầu hợp lệ). → cảnh 05, 21.
- **"Đúng một lần" gần như không đạt được trong thực tế** (bài toán Hai vị tướng); hệ thống dùng "ít nhất một lần" và bên nhận
  phải xử lý được trùng (idempotent receiver). [8] → cảnh 06.
- **Định nghĩa idempotent**: thực hiện nhiều lần cho trạng thái cuối giống hệt thực hiện một lần; ví dụ chuyển trạng thái
  đơn PENDING → PAID. [8] RFC: "the intended effect on the server of multiple identical requests … is the same as the effect
  for a single such request." [6] → cảnh 07.
- **GET, PUT, DELETE là idempotent; POST thì không** — POST là chỗ hay gây trừ tiền hai lần. [6][8] Stripe: mọi POST nhận
  idempotency key; GET và DELETE vốn idempotent nên gửi key không có tác dụng. [2] → cảnh 08.
- **Client tạo khoá duy nhất, gửi lại với cùng khoá**; nên dùng UUID v4 hoặc chuỗi ngẫu nhiên đủ entropy; tối đa 255 ký tự;
  đừng dùng dữ liệu nhạy cảm làm khoá. [2] Lần gửi lại với cùng khoá → "the server simply replies with a cached result of the
  successful operation"; "the customer is charged only once". [1] → cảnh 09, 10, 12.
- **Luồng phía máy chủ**: đọc khoá → tra kho chống trùng → đã xong thì trả kết quả đã lưu, không chạy lại nghiệp vụ;
  đang xử lý thì trả 409; chưa có thì đánh dấu đang xử lý, chạy, lưu kết quả rồi trả lời. [8] → cảnh 10, 17.
- **Stripe lưu mã trạng thái và nội dung trả về của lần đầu**, gửi lại cùng khoá nhận lại đúng phản hồi đó, **kể cả lỗi 500**
  (API v1). [2] AWS ưu tiên trả "semantically equivalent response" cho cùng một mã yêu cầu. [3] → cảnh 11.
  (Lời đọc nói "Ở Stripe" để không khái quát hoá; API v2 của Stripe làm khác — thử làm nốt phần dở — nên không nói thêm.)
- **Stripe nhận khoá qua tiêu đề `Idempotency-Key`**. [1][2] **IETF đang soạn bản nháp chuẩn hoá tiêu đề này**
  (bản 08, cập nhật 22/10/2026, nhóm HTTPAPI, hướng tới Standards Track). [4] → cảnh 13.
- **MoMo dùng `requestId` làm idempotency key** cho các yêu cầu POST, duy nhất theo tài khoản doanh nghiệp; khuyến nghị UUID v4;
  ví dụ: yêu cầu tạo thanh toán bị timeout sau khi đã thu tiền, gửi lại cùng `requestId` không thu lần hai. [9]
  ⚠ **Chủ kênh kiểm tra lại trang [9] trước khi duyệt** (Claude không mở được trang, chỉ đọc được trích đoạn tìm kiếm).
  Nếu không khớp: xoá câu "Ở Việt Nam, MoMo…" trong cảnh 13 và thẻ MoMo trong phần hình.
- **Khoá theo nghiệp vụ** (vd `user_id + order_id`) chặn trả hai lần cho cùng một đơn, bất kể thiết bị; UUID của client chỉ chặn
  việc gửi lại cùng một yêu cầu kỹ thuật. [8] → cảnh 14.
- **Cùng khoá mà tham số khác → báo lỗi**: Stripe so tham số với yêu cầu gốc và báo lỗi nếu khác [2]; AWS: an toàn nhất là coi như
  khách muốn kết quả khác, trả lỗi "parameter mismatch" [3]; IETF: 422 Unprocessable Content [4]. → cảnh 15.
- **Khoá không giữ mãi**: Stripe (API v1) có thể xoá khoá đã cũ ít nhất 24 giờ; khoá dùng lại sau khi bị xoá → tạo yêu cầu mới. [2]
  IETF: máy chủ nên công bố chính sách hết hạn. [4] → cảnh 15.
- **Hai yêu cầu trùng tới hai máy chủ cùng lúc có thể cùng qua bước kiểm tra và cùng trừ tiền.** [8] → cảnh 16.
- **Vá bằng cách ghi khoá trước với trạng thái đang xử lý + ràng buộc duy nhất**: Brandur dùng `CREATE UNIQUE INDEX` trên
  `(user_id, idempotency_key)` và cột `locked_at`; khoá đang bị giữ thì trả `409 Conflict` [5]. IETF: yêu cầu gửi lại khi bản gốc
  chưa xong → 409 Conflict [4]. PostgreSQL: chỉ một bản ghi qua được ràng buộc/chỉ mục duy nhất, `ON CONFLICT` xử lý phần còn lại [7].
  Stripe: yêu cầu xung đột với một yêu cầu đang chạy thì không lưu kết quả, có thể thử lại [2]. → cảnh 17.
- **Khoá "đang xử lý" phải có hạn**: Brandur chỉ cấp khoá mới khi khoá cũ quá thời hạn, để yêu cầu đã chết không chặn mãi [5].
  Viblo cảnh báo khoá hết hạn trong lúc tiến trình còn sống (vd dừng vì GC lâu) thì hai bên cùng làm → cần fencing token [8].
  → cảnh 18 (lời đọc chỉ nói "đặt hạn quá ngắn thì hai bên lại cùng làm", không đi vào fencing token).
- **Ghi khoá và dữ liệu nghiệp vụ trong cùng một transaction**: lưu khoá ở Redis còn tiền ở SQL là "dual write", sập giữa hai lần
  ghi có thể dẫn tới trừ lần hai [8]; AWS: ghi token và thay đổi phải nguyên tử, đạt tính chất ACID [3]. → cảnh 19.

## Cảnh author_insight (20, 21, 22)

**Claude viết** — nhận định có cơ sở từ nguồn, KHÔNG phải trải nghiệm thật của chủ kênh. Nội dung:
- (20) Khoá nút thanh toán chỉ chặn ngón tay; thư viện mạng tự thử lại và hàng đợi giao lại tin [8][3] → chốt chặn phải ở máy chủ.
- (21) Gặp phiếu trùng đã thành công thì đừng trả lỗi 4xx — "Đừng bao giờ trả về lỗi 4xx cho một request trùng lặp đã thành công" [8];
  trả đúng kết quả cũ [1][3]. Đừng gắn phiếu quá rộng (mỗi khách một phiếu) → chặn nhầm đơn hợp lệ [8].
- (22) Khi gọi tiếp sang cổng thanh toán, chuyển số phiếu đi theo — Brandur truyền idempotency key của mình sang Stripe vì lệnh gọi
  ra ngoài không rút lại được [5]. Thử lại với khoảng chờ tăng theo cấp số hai (2^n) cộng thêm "jitter" ngẫu nhiên để tránh
  "thundering herd" [1]. Hình 1-2-4-8 là minh hoạ.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Bạn từng gặp lỗi xử lý trùng trong hệ thống chưa (đơn tạo hai lần, email gửi hai lần, cộng điểm hai lần…)? Phát hiện ra bằng cách nào?
2. API của bạn chỗ nào hiện chưa an toàn khi bị gọi lại? Bạn đã vá bằng khoá chống trùng, ràng buộc duy nhất trong cơ sở dữ liệu, hay cách khác?
3. Khi tích hợp cổng thanh toán (MoMo, VNPay, Stripe…), bạn có từng phải đối soát vì tin báo kết quả đến muộn, đến hai lần, hoặc không đến không?

## Phát âm

`pronounce.py scan` không báo từ nào bị đọc như tiếng Việt. Ghi chú:
- `get`, `put`, `delete`, `post` cố ý viết **chữ thường** trong lời đọc (cảnh 08) để VieNeu đọc kiểu Anh; trên hình vẫn hiện GET/PUT/DELETE/POST.
- `MoMo` hiện đọc /mˈɔ mˈɔ/ — gần đúng cách người Việt gọi tên ví. Nghe lại khi thu giọng.
- `request ID` (cảnh 13) viết tách để đọc "ri-quét ai-đi"; trên hình vẫn hiện `requestId`.

### Cần chọn cách đọc
- `idempotent` / `idempotency` (cảnh 07, 09, 13): VieNeu phiên âm /ˈaɪdmpoʊtənt/ — thiếu nguyên âm giữa "id" và "em"
  (chuẩn là /ˌaɪdɛmˈpoʊtənt/), có thể nghe dính chữ. Nghe thử rồi chọn, ví dụ:
  `python tools/pronounce.py try "idempotent" "idempotent" "i-dem-potent" "eye dem potent"`
  và tương tự cho "idempotency". Chưa thêm gì vào từ điển.

## Ghi chú dựng hình (cho /make-video)

- Shorts: **a** = cảnh 04 + 10 + 12 (app không biết → tra sổ trả biên lai cũ → giải tình huống oái oăm);
  **b** = cảnh 16 + 17 (hai yêu cầu cùng lúc → ghi phiếu trước + ràng buộc duy nhất). Các cảnh này phải đẹp ở 9:16.
  Cảnh 10 đã viết để xem một mình vẫn hiểu ("mỗi yêu cầu kèm một số phiếu").
- Cảnh đổi nhịp: 06 (`data-look="spot"`, "đúng MỘT lần" bị gạch → "ÍT NHẤT một lần"). Cảnh 12 lặp khung con đường của cảnh 03
  (match hình — cân nhắc `"transition": "cut"` từ 11 sang 12 nếu dựng khớp). Cảnh 16–18 đổi sang bố cục hai quầy song song.
- Linh vật Hộp (khách) xuất hiện ở 01, 02, 04, 06, 09, 12, 16, 20, 23; nhân viên là Hộp thứ hai đội mũ lưỡi trai.
- Stripe, MoMo, IETF chỉ hiện bằng chữ trên thẻ — không vẽ logo.
- Cảnh 19 tái dùng hình "thùng giao dịch" của tập ACID (vẽ lại trong shared.js của tập này, không import chéo).
