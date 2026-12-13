# Ghi chú nghiên cứu — Model nhỏ 'học lỏm' model lớn: chưng cất AI là gì?

Viết ở chế độ không có người, theo chủ đề chủ kênh đã chọn (bỏ qua bước lập 6 đề xuất).

## Lưu ý cho chủ kênh: xung đột lợi ích

Kịch bản này do Claude viết, mà Claude là sản phẩm của **Anthropic**, một bên trong tranh cãi ở cảnh 23–27.
Mình đã cố giữ trung lập: nêu cả hai phía, ghi rõ "cáo buộc", không kết luận ai đúng. Bạn nên tự đọc lại 5 cảnh này
xem có nghiêng về bên nào không. Phần lớn số liệu về vụ việc đến từ chính Anthropic (một bên trong tranh chấp) và chưa
có xác minh độc lập trong các nguồn đã đọc.

## Dữ kiện đã kiểm chứng

| Cảnh | Dữ kiện | Nguồn |
|---|---|---|
| 03 | Các phòng lab thường chưng cất model của chính họ thành bản nhỏ, rẻ hơn cho khách hàng (cơ sở cho câu "nhiều model giá rẻ ra đời nhờ cách này") | Anthropic 2026 |
| 01, 05, 06, 07 | Alpaca 7B: 52K ví dụ, sinh bằng text-davinci-003, từ 175 cặp hỏi đáp do người viết; dữ liệu dưới 500 USD; huấn luyện khoảng 3 giờ trên 8 GPU, dưới 100 USD | Stanford CRFM |
| 01 | So sánh mù theo cặp: Alpaca thắng 90, thua 89 trước text-davinci-003; do 5 tác giả là sinh viên chấm; nhóm thừa nhận đánh giá hạn chế về quy mô và độ đa dạng | Stanford CRFM |
| 07 | Alpaca tinh chỉnh từ LLaMA 7B (có sẵn) — 600 USD chưa gồm công làm model nền | Stanford CRFM |
| 09 | DistilBERT: nhỏ hơn 40%, nhanh hơn 60%, giữ 97% năng lực hiểu ngôn ngữ | Sanh và cộng sự 2019 |
| 10–13 | Hinton, Vinyals, Dean (2015): nhãn mềm, ví dụ BMW / xe rác / cà rốt, nhiệt độ T làm mềm phân phối | Hinton 2015 |
| 14–15 | MNIST bỏ toàn bộ số 3 khỏi tập chuyển giao: ban đầu 206 lỗi, 133 lỗi ở số 3; tăng bias lớp 3 thêm 3,5 thì còn 109 lỗi, 14 lỗi ở số 3, đạt 98,6% trên số 3 của tập kiểm tra | Hinton 2015 |
| 18 | Alpaca nói sai thủ đô Tanzania là Dar es Salaam (đã đổi sang Dodoma); ảo giác là lỗi phổ biến, kể cả so với model thầy | Stanford CRFM |
| 19 | Khoảng 70% đầu ra của model bắt chước được người chấm đánh giá ngang bằng hoặc tốt hơn ChatGPT; giỏi phong cách, yếu độ chính xác | Gudibande 2023 |
| 20 | Natural Questions: LLaMA 7B 17, ChatGPT 31, bản bắt chước rộng (ShareGPT-Mix) 10 | Gudibande 2023 |
| 21 | Bắt chước hẹp theo tác vụ (NQ-synthetic): 17 lên 22 (7B); thêm dữ liệu rộng gần như không giúp; model nền to hơn giúp nhiều hơn | Gudibande 2023 |
| 22 | Phân phối dự đoán của trò vẫn khác thầy đáng kể, kể cả khi trò đủ khả năng khớp hoàn toàn | Stanton 2021 |
| 23 | "Distillation is a widely used and legitimate training method"; các phòng lab thường chưng cất model của chính họ | Anthropic 2026 |
| 23 | Giấy phép DeepSeek-R1 cho phép "distillation for training other LLMs" | README DeepSeek-R1 |
| 24 | Tháng 2/2026: cáo buộc nhắm vào DeepSeek, Moonshot, MiniMax; hơn 16 triệu lượt trao đổi, khoảng 24.000 tài khoản gian lận | Anthropic; SecurityBrief 25/02/2026 |
| 24 | OpenAI đưa cáo buộc tương tự; OpenAI nói vấn đề là vi phạm điều khoản, không nhắm vào model mở hay chưng cất hợp pháp | Deccan Chronicle 01/10/2026; BBW 03/07/2026 |
| 25 | Dấu hiệu là "the pattern"; biến thể câu lệnh xuất hiện "tens of thousands of times across hundreds of coordinated accounts"; các yêu cầu về chuỗi suy luận | Anthropic 2026 |
| 26 | Lập luận một phía: tài khoản gian lận, vi phạm điều khoản, model chưng cất có thể bị gỡ hàng rào an toàn | Anthropic 2026; Decrypt; BBW |
| 26 | Lập luận phía kia: Anthropic cũng huấn luyện trên dữ liệu internet, các vụ kiện bản quyền và Reddit | Decrypt 23/02/2026; Fortune 24/02/2026 |
| 26 | Bằng chứng chủ yếu mang tính tình huống, rất khó chứng minh một model được làm bằng chưng cất | BBW 03/07/2026 (theo Bloomberg) |
| 27 | Chưa ghi nhận phản hồi của các công ty bị nêu tên (tính đến lúc các bài đó đăng) | BBW; Deccan Chronicle; SecurityBrief |
| 29 | Điều khoản Anthropic mục D.4 cấm "train competing AI models"; điều khoản OpenAI cũng hạn chế tương tự (nguồn thứ cấp) | Anthropic Commercial Terms |

## Chỗ suy luận, không phải số liệu trích trực tiếp

- **Cảnh 16** ("qua khung chat, trò chỉ thấy chữ thầy đã chọn"): suy ra từ cách khung chat hiển thị. Một số API có trả xác suất
  của vài từ hàng đầu, nên lời đọc dùng chữ "khung chat" và "phần lớn", không nói "mất sạch".
- **Cảnh 17–18** (ẩn dụ "ô trống"): là cách minh hoạ của kênh. Lỗi Tanzania là ví dụ thật của Alpaca, nhưng nguồn **không** nói
  lỗi đó xảy ra vì câu hỏi này vắng trong dữ liệu học. Lời đọc chỉ nêu đó là một lỗi trò từng mắc với giọng tự tin.
- **Cảnh 22** "năng lực rộng phải dựa vào nền đủ mạnh": tóm từ kết luận của Gudibande 2023 về dữ liệu rộng và model nền.
- **Cảnh 11**: chiều cao cột chỉ là minh hoạ (phải ghi "minh hoạ" trên hình). Bài báo chỉ nói nhầm với xe rác vẫn có xác suất cao gấp nhiều lần nhầm với cà rốt.
- **Cảnh 09**: bốn mươi và sáu mươi phần trăm là do nhóm tác giả công bố.

## Hình ảnh

- Ẩn dụ chủ đạo: lớp học. Thầy khổng lồ đọc đáp án, trò tí hon (linh vật Hộp) chép lên bảng, tấm bảng có những ô bỏ trống.
- Không dùng logo hãng hay chân dung người thật (kể cả Hinton). Tên công ty chỉ hiện dạng chữ, luôn kèm chữ "cáo buộc" ở cảnh 24.

## Cảnh author_insight (28, 29)

Claude viết, dựa trên kết luận của Gudibande 2023 (người chấm bị lừa, tác vụ hẹp khả thi hơn) và điều khoản dịch vụ. Không phải trải nghiệm thật của chủ kênh.
Gợi ý nếu bạn muốn thay bằng trải nghiệm thật:

1. Bạn có dùng model nhỏ thay model lớn cho việc nào chưa, và chỗ nào thấy hụt?
2. Theo bạn, học từ đầu ra của model khác khác gì học từ dữ liệu trên mạng?
3. Bạn từng có lần nào đọc câu trả lời thấy trôi chảy, sau mới phát hiện sai không?

## Cần chọn cách đọc

`pronounce.py scan` không còn từ nào bị đọc như tiếng Việt (đã bỏ chữ "R1" ở cảnh 23 vì không cần thiết).

Cần nghe thử khi có giọng đọc:

- **"Dar es Salaam" (cảnh 18)**: VieNeu đọc chữ "es" thành /iːz/, có thể nghe lạ. Nếu dở, phương án: (1) thử `pronounce.py try "Dar es Salaam" "Dar el Salaam" "Daressalaam"`; (2) giữ nguyên chữ và thu lại bằng `voice_takes`; (3) viết lại thành "khẳng định sai về thủ đô Tanzania", bỏ tên riêng.

## Nguồn

Xem `sources` trong `script.json`. Bài DataCamp chỉ dùng để đối chiếu khái niệm, không lấy số liệu.
