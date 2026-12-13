# Ghi chú nghiên cứu — Vì sao chuyển tiền không bao giờ mất một nửa? Transaction và ACID

Chủ đề do chủ kênh chọn (từ 💡 Ý tưởng). Viết ở chế độ không có người (unattended), bỏ bước lập 6 đề xuất.

**Lựa chọn của Claude khi viết:**
- Góc nhìn: transaction = "một khối không chia" (chiếc thùng giao dịch — chính là linh vật Hộp), trả lời câu hỏi
  mất điện làm hai nửa: *trước khi chốt* (atomicity, cảnh 07) và *sau khi chốt* (durability + nhật ký ghi trước, cảnh 13–15).
- Ẩn dụ chủ đạo: hai két sắt An (1.000.000) và Bình (200.000), chuyển 500.000; thùng giao dịch; con dấu "CHỐT";
  mũi tên quay lui; cuốn sổ nhật ký; toa tàu còn một ghế 12A. Mọi số tiền/số ghế là **ví dụ minh hoạ**.
- Phần "vì sao còn dùng SQL" viết có chừng mực: KHÔNG nói NoSQL không có transaction (MongoDB có từ 4.0);
  chỉ nói CSDL quan hệ được thiết kế ACID từ lõi, còn nhiều hệ NoSQL ưu tiên mở rộng/sẵn sàng và coi transaction
  là tuỳ chọn tốn thêm.
- Giao diện: mặc định của kênh (`paper`), không ghim theme.
- Độ dài ước tính 6:26 (22 cảnh). Có thể dài thêm khi thu giọng thật.

## Nguồn

1. **PostgreSQL Docs — 3.4. Transactions** — https://www.postgresql.org/docs/current/tutorial-transactions.html
2. **PostgreSQL Docs — 28.3. Write-Ahead Logging (WAL)** — https://www.postgresql.org/docs/current/wal-intro.html
3. **PostgreSQL Docs — 13.2. Transaction Isolation** — https://www.postgresql.org/docs/current/transaction-iso.html
4. **Wikipedia — ACID** — https://en.wikipedia.org/wiki/ACID
5. **AlgoMaster — What are ACID Transactions in Databases?** (2/2025) — https://blog.algomaster.io/p/what-are-acid-transactions-in-databases
6. **Estuary — ACID Transactions Explained** (cập nhật 3/2026) — https://estuary.dev/blog/acid-transactions/
7. **MongoDB Manual — Transactions** — https://www.mongodb.com/docs/manual/core/transactions/

## Dữ kiện đã kiểm chứng (kèm nguồn)

- **Chuyển tiền gồm nhiều bước cập nhật riêng** (trừ bên gửi, cộng bên nhận); nếu hỏng giữa chừng có thể ra hai kịch bản
  xấu: người nhận được tiền mà người gửi không bị trừ, hoặc người gửi bị trừ mà người nhận không được cộng. [1][5]
  → cảnh 02 ("mất" / "thừa").
- **Nguyên nhân cắt ngang giao dịch** không chỉ mất điện: lỗi, sập máy; Wikipedia nêu cả "hết chỗ trên ổ đĩa", hết thời gian CPU. [4]
  → cảnh 03 (lỗi chương trình, mạng rớt, ổ đĩa đầy). "Mạng rớt" là ví dụ thường gặp ở phía ứng dụng, dùng như ví dụ minh hoạ.
- **Transaction gói nhiều bước thành một thao tác "tất cả hoặc không gì cả"**; nếu có sự cố khiến giao dịch không hoàn tất
  thì không bước nào ảnh hưởng tới CSDL. [1][4][5]
- **BEGIN … COMMIT; ROLLBACK huỷ mọi thay đổi từ đầu giao dịch.** [1][5]
- **Thay đổi của giao dịch đang mở thì giao dịch khác không thấy; khi chốt, mọi thay đổi hiện ra cùng lúc.** [1] → cảnh 05, 12.
- **Atomicity = không thể chia cắt** ("indivisibility and irreducibility"); phải đúng cả khi mất điện, lỗi, sập máy. [4]
- **Mất điện trước khi chốt**: khi khởi động lại, giao dịch chưa chốt bị bỏ/quay lui như chưa từng xảy ra.
  **Sau khi chốt**: giao dịch đã chốt được làm lại từ nhật ký. [5][4][2] → cảnh 07, 14.
  (Lời đọc cố ý không đi vào chi tiết cơ chế undo/MVCC vì mỗi hệ làm khác nhau.)
- **Thuật ngữ ACID do Andreas Reuter và Theo Härder đặt năm 1983**, dựa trên công trình của Jim Gray. [4] → cảnh 08.
- **Consistency**: giao dịch chỉ đưa CSDL từ trạng thái hợp lệ này sang trạng thái hợp lệ khác, theo các luật đã khai báo
  (ràng buộc, CHECK, khoá ngoại…); phạm luật thì cả giao dịch bị huỷ. Ví dụ ràng buộc tổng A + B = 100 trong [4];
  ví dụ "số lượng không được âm" trong [5][6]. Luật do người thiết kế khai báo (schema constraints, trigger, kiểm tra ở ứng dụng). [5]
  → cảnh 09 (số dư không âm), 10 (tổng tiền không đổi).
- **Isolation**: các giao dịch chạy đồng thời nhưng kết quả như thể chạy lần lượt. [4][3]
  Ví dụ "hai người cùng mua món hàng cuối cùng — chỉ một người thành công" [6]; "hai người đặt vé xem phim cuối cùng" [5].
  → cảnh 11–12 (đổi thành ghế tàu, ví dụ minh hoạ).
- **Durability**: đã chốt thì còn đó kể cả mất điện/sập máy ngay sau; CSDL ghi các thay đổi xuống bộ nhớ bền (đĩa)
  trước khi báo hoàn tất. [1][4] → cảnh 13.
- **Write-ahead log**: thay đổi phải được ghi vào nhật ký và đẩy xuống đĩa trước khi sửa file dữ liệu; sập máy thì làm lại
  (REDO) từ nhật ký. [2][5] → cảnh 14.
- **Vì sao ghi nhật ký rẻ hơn**: chỉ cần đẩy file WAL xuống đĩa thay vì mọi trang dữ liệu bị đổi; WAL ghi tuần tự nên
  rẻ hơn nhiều; nhiều giao dịch nhỏ có thể chốt chung một lần `fsync`. [2] → cảnh 15. Hai đồng hồ trong hình gắn chip "minh hoạ".
- **CSDL quan hệ (PostgreSQL, MySQL với InnoDB, SQL Server, Oracle) được thiết kế tuân thủ ACID.** [6]
  (Lời đọc nói "MySQL" cho gọn; InnoDB là bộ máy lưu trữ mặc định.) → cảnh 17.
- **Dùng ACID khi tính đúng của dữ liệu là bắt buộc** (ngân hàng, thanh toán, hồ sơ y tế); BASE (nhất quán sau cùng)
  hợp với bảng tin mạng xã hội, thu thập sự kiện, phân tích. [6][4] → cảnh 17–18.
- **Nhiều hệ NoSQL truyền thống ưu tiên khả năng mở rộng hơn ACID chặt**; MongoDB có transaction nhiều tài liệu từ 4.0
  (replica set). [6][7] Thao tác trên một tài liệu đơn đã là nguyên tử; transaction nhiều tài liệu tốn hiệu năng hơn
  và không nên thay cho thiết kế schema tốt. [7] → cảnh 18 ("tuỳ chọn tốn thêm chi phí").
- **PostgreSQL coi mỗi câu lệnh không nằm trong BEGIN là một giao dịch riêng** (BEGIN/COMMIT ngầm); một số thư viện
  tự phát BEGIN/COMMIT — cần đọc tài liệu thư viện. [1] → cảnh 19.
- **Rollback chỉ huỷ thay đổi trong CSDL** ("none of the steps affect the database") [1] — suy ra việc bên ngoài (gửi email,
  gọi cổng thanh toán) không được quay lui. Đây là suy luận trực tiếp từ định nghĩa, không phải số liệu. → cảnh 20.
- **Khoá giữ lâu thì giao dịch khác phải chờ** (khoá được giữ tới khi giao dịch xong). [4] → cảnh 20.
- **Read Committed là mức cô lập mặc định của PostgreSQL**; "đủ cho nhiều ứng dụng… nhưng không đủ cho mọi trường hợp";
  để bảo đảm nhất quán có thể cần `SELECT FOR UPDATE` hoặc mức Serializable. Lệnh UPDATE có điều kiện WHERE được đánh giá
  lại trên phiên bản dòng mới nhất, nên "chỉ đặt nếu ghế còn trống" (`… AND khach IS NULL`) sẽ không khớp với người đến sau. [3]
  → cảnh 21.

## Cảnh author_insight (19, 20, 21)

**Claude viết** — nhận định có cơ sở từ nguồn, KHÔNG phải trải nghiệm thật của chủ kênh. Nội dung: (19) quên mở giao dịch,
mỗi lệnh thành một giao dịch riêng; (20) rollback không rút lại email/lệnh gọi bên ngoài → làm sau khi chốt; giữ giao dịch
ngắn; (21) mức cô lập mặc định không chặn hết kiểu "đọc rồi mới ghi" → ghi kèm điều kiện hoặc khoá dòng khi đọc.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Bạn từng gặp bug "mất một nửa" (dữ liệu lệch, đơn hàng có mà kho không trừ…) vì quên bọc transaction chưa? Phát hiện ra bằng cách nào?
2. Bạn từng dùng NoSQL rồi phải tự lo nhất quán (tự viết bù trừ, chạy job đối soát) chưa? Đánh đổi có đáng không?
3. Bạn đã gặp tình huống bán trùng/đặt trùng do hai request đến cùng lúc chưa — và đã chữa bằng UPDATE có điều kiện, khoá dòng, hay đổi mức cô lập?

## Phát âm

- `BEGIN`, `COMMIT` viết hoa bị VieNeu đánh vần từng chữ → lời đọc cảnh 05 đã đổi sang chữ thường `begin`, `commit`
  (phiên âm kiểu Anh /bɪɡˈɪn/, /kəmˈɪt/). Trên hình vẫn hiện `BEGIN;` / `COMMIT;` trong khung code.
- `ACID` đang được đọc như tên chữ cái tiếng Việt ("a – xê – i – đê"). Không bị `check.py` cảnh báo; nghe thử khi thu giọng.
  Nếu muốn đọc kiểu Anh thì chủ kênh nghe thử rồi chọn:
  `python tools/pronounce.py try "ACID" "acid" "ây xi ai đi"` — phương án 1 là chữ thường (VieNeu tự đọc kiểu Anh).
  Chưa thêm vào từ điển.

## Ghi chú dựng hình (cho /make-video)

- Shorts: **a** = cảnh 04 + 06 (transaction và quay lui); **b** = cảnh 11 + 12 (một ghế, hai người). Các cảnh này phải đẹp ở 9:16.
- Cảnh đổi nhịp: 08 (`data-look="spot"`, bốn chữ A·C·I·D rơi xuống). Cảnh 16 (hộp bốn mặt) là bố cục khác hẳn — xoay máy quay.
- Linh vật Hộp xuất hiện ở 01, 03, 04 (thùng giao dịch), 07, 09, 13, 17, 19, 22.
- Tên PostgreSQL/MySQL/MongoDB chỉ hiện bằng chữ thường trên thẻ — không vẽ logo.
