# Ghi chú nghiên cứu — AI 'học' bằng cách nào? Đi xuống dốc trong sương mù

Chủ đề do chủ kênh chọn trong 💡 Ý tưởng (bỏ qua bước lập 6 đề xuất). Viết khi chạy không có người —
các lựa chọn tự đưa ra được ghi ở mục "Lựa chọn khi viết" cuối file.

## Dữ kiện đã kiểm chứng

- **Vòng lặp huấn luyện gồm 3 bước, lặp rất nhiều lần**: (1) forward — đưa dữ liệu qua các trọng số, ra dự đoán,
  ra loss (một con số duy nhất); (2) backward — từ loss tính gradient cho tất cả trọng số; (3) update —
  `trọng số -= learning_rate * gradient`. "Ba bước, lặp hàng triệu lần." Loss "đo độ sai của mô hình, càng nhỏ
  càng tốt". (Nghĩa Phạm — Calculus cho LLM; Stanford CS 229 cheatsheet: 4 bước lấy batch → lan truyền tiến →
  lan truyền ngược → cập nhật trọng số) → cảnh 02, 08, 10.
- **Training = điều chỉnh rất nhiều con số**: "training = điều chỉnh hàng tỷ con số nhỏ dần" (Nghĩa Phạm).
  Tham số (trọng số, bias) là giá trị model tự tính trong lúc huấn luyện; siêu tham số (learning rate, batch size,
  epochs) là giá trị người làm tự đặt. (Google MLCC — Hyperparameters) → cảnh 03, 05, 10, 16.
- **Khởi đầu ngẫu nhiên gần 0**: "The model begins training with randomized weights and biases near zero".
  (Google MLCC — Gradient descent) → cảnh 04.
- **Gradient chỉ hướng loss tăng nhanh nhất; đi ngược lại thì loss giảm nhanh nhất.** Ẩn dụ "đứng trên sườn núi,
  trời sương mù… cảm nhận độ dốc bằng chân… bước đúng hướng ngược lại. Từng bước nhỏ. Đó là gradient descent."
  (Nghĩa Phạm). Google MLCC cũng ví các điểm trong lúc gradient descent "như quả bóng lăn xuống đồi, dừng ở chỗ
  không còn dốc xuống". → cảnh 06, 07.
- **Các bước của gradient descent** (Google MLCC): tính loss với trọng số hiện tại → xác định hướng làm giảm loss →
  dịch trọng số một chút theo hướng đó → lặp lại tới khi không giảm được nữa. → cảnh 08.
- **Ví dụ số của Google MLCC** (dữ liệu độ tiết kiệm nhiên liệu, 7 mẫu, loss MSE): bắt đầu weight = bias = 0,
  loss = 303,71; sau 5 lần cập nhật (vòng thứ 6) loss = 42,17. → cảnh 09 nói "chỉ sau năm bước, độ sai tụt từ
  khoảng ba trăm xuống còn khoảng bốn mươi hai".
- **Dáng đường cong loss**: "loss dramatically decreases during the first few iterations, then gradually decreases
  before flattening out" (Google MLCC — Gradient descent) → cảnh 09.
- **Bước tỉ lệ với độ dốc**: "if the slope is large, the model takes a large step. If small, it takes a small
  step." (Google MLCC — Hyperparameters) → cảnh 09.
- **Hội tụ (convergence)**: khi lặp thêm mà loss không giảm thêm đáng kể. Điểm thấp nhất thường > 0; loss = 0
  "usually a sign of overfitting". (Google MLCC — Gradient descent) → cảnh 09, 21.
- **Model ngôn ngữ cũng học bằng vòng lặp này**: forward ra logits → softmax → chọn token; "Scale lên hàng tỷ
  weights và hàng triệu bước thì đó là training GPT"; ba dòng `loss.backward()` / `optimizer.step()` là vòng lặp
  "từ MLP nhỏ đến GPT-4". (Nghĩa Phạm) → cảnh 10. Lời đọc nói "đoán chữ tiếp theo" (đơn giản hoá "token" — kênh đã
  có tập Token riêng).
- **Quy tắc chuỗi (chain rule)**: đạo hàm của hàm hợp = tích các đạo hàm cục bộ ở từng bước; loss không phụ thuộc
  trực tiếp vào trọng số tầng đầu mà qua nhiều hàm trung gian. (Nghĩa Phạm; Stanford CS 229 — công thức
  ∂L/∂w = ∂L/∂a × ∂a/∂z × ∂z/∂w) → cảnh 11, 12.
- **Model lớn có rất nhiều tầng**: "LLM có hàng trăm layers" (Nghĩa Phạm) → cảnh 11 chỉ nói "rất nhiều tầng".
- **Ví dụ nấu ăn mặn để giải thích lan truyền ngược**: nếm thấy mặn (sai số) → lần ngược xem thành phần nào góp
  nhiều nhất vào vị mặn → chỉnh lại. (ThienLv — Backpropagation là gì?) → cảnh 12 (Việt hoá thành nồi canh).
- **Lan truyền ngược = áp dụng chain rule có hệ thống từ output về input**; mỗi node nhận gradient từ phía sau,
  nhân với đạo hàm cục bộ, chuyển tiếp về phía trước. Một lượt backward cho gradient của tất cả trọng số.
  (Nghĩa Phạm; ThienLv: "tìm ra mỗi trọng số đóng góp bao nhiêu vào sai số tổng thể") → cảnh 13.
- **Phân biệt**: "backpropagation tính toán, gradient descent hành động" — backprop tính gradient, gradient descent
  dùng gradient để cập nhật. (ThienLv; Google MLCC: "It makes gradient descent feasible for multi-layer neural
  networks") → cảnh 14.
- **Lịch sử**: Rumelhart, Hinton & Williams, "Learning representations by back-propagating errors", Nature 323,
  công bố 09/10/1986. ThienLv: backprop "được phổ biến vào những năm 1980 (nhờ công trình của Rumelhart, Hinton và
  Williams)". → cảnh 14 nói "phổ biến rộng rãi nhờ bài báo năm 1986" (không nói "phát minh", vì ý tưởng có từ
  trước đó).
- **Thư viện tự làm backprop**: PyTorch `loss.backward()` chạy toàn bộ chain rule tự động (Nghĩa Phạm); Keras… tự
  xử lý backprop (Google MLCC) → cảnh 14.
- **Gradient biến mất**: gradient ở các tầng gần đầu vào là tích của nhiều số nhỏ, tiến gần 0 → các tầng đó học rất
  chậm hoặc không học (Google MLCC — Backpropagation; ThienLv). ReLU, batch normalization, kiến trúc như Transformer
  được thiết kế để giảm vấn đề này (ThienLv; Google MLCC: ReLU giúp tránh vanishing gradients) → cảnh 15 chỉ nói
  chung "nhiều mẹo thiết kế", không kể tên. Gradient bùng nổ → giảm learning rate giúp được (Google MLCC) → cảnh 20.
- **Learning rate quá nhỏ / quá lớn**: quá nhỏ → mất rất nhiều vòng mới hội tụ; quá lớn → "never converges, but
  instead bounces around", loss lúc lên lúc xuống, hoặc tăng vọt ở các vòng sau. (Google MLCC — Hyperparameters;
  Nghĩa Phạm: "Quá lớn thì 'nhảy' qua thung lũng, quá nhỏ thì hội tụ chậm") → cảnh 16, 17.
- **Mặt loss của model tuyến tính là hình lồi (một cái bát) → chắc chắn tìm được đáy thấp nhất** (Google MLCC).
  Mạng nơ-ron thì khác: nhiễu từ mini-batch "can help a model … find the optimal weights … in a neural network"
  (Google MLCC — Hyperparameters); "Batch nhỏ cho gradient nhiễu hơn nhưng giúp thoát local minima" (ThienLv).
  → cảnh 18.
- **Mini-batch SGD**: mỗi vòng lấy ngẫu nhiên một mẻ mẫu, lấy trung bình gradient rồi cập nhật — vì tính trên toàn
  bộ dữ liệu mỗi bước là không thực tế; SGD/mini-batch gây "noise" trong đường cong loss. (Google MLCC) → cảnh 18.
- **Epoch**: "given a training set with 1,000 examples and a mini-batch size of 100 examples, it will take the model
  10 iterations to complete one epoch. Training typically requires many epochs." (Google MLCC — Hyperparameters)
  → cảnh 19.
- **Momentum**: "nhớ hướng gradient của các bước trước… như quả cầu lăn xuống dốc, không dừng ngay khi mặt đất
  phẳng ra" (Nghĩa Phạm) → cảnh 19.
- **Adam**: tự điều chỉnh learning rate riêng cho từng trọng số + momentum; "phương thức phổ biến nhất hiện tại là
  Adam" (Stanford CS 229); "Adam: default cho hầu hết task" (Nghĩa Phạm) → cảnh 21.

## Ví dụ minh hoạ (không phải dữ kiện)
- Máy đoán **giá thuê phòng trọ từ diện tích**, hai núm "giá mỗi mét vuông" và "khoản cộng thêm" — ví dụ tự đặt,
  lời đọc có chữ "giả sử" (cảnh 03). Câu "phòng hai mươi mét vuông mà đoán chỉ vài chục nghìn đồng" (cảnh 04) chỉ để
  minh hoạ việc đoán bừa khi núm gần số 0; không phải số liệu thật.
- Câu "Hôm nay trời ___" với ba ứng viên (cảnh 10) và các thẻ "×2", "×3", "× số nhỏ" (cảnh 12, 15) — hình minh hoạ.
- Nồi canh mặn vì nêm nhiều nước mắm (cảnh 12) — Việt hoá ví dụ nấu ăn của ThienLv.

## Liên hệ tập cũ
- **AI hay nịnh** (2026-11-ai-ninh-sycophancy): về khâu chấm điểm ở cuối quá trình huấn luyện — tập này về chính
  cơ chế sửa sai bên dưới mọi khâu.
- **Cơ chế chú ý** (2026-11-attention): về cấu trúc model; các núm trong attention cũng được chỉnh bằng đúng vòng
  lặp này. Có thể đặt thẻ "Xem tập" ở cảnh 03 hoặc 11 nếu muốn.
- **Token** (2026-11-token-context): cảnh 10 nói "chữ tiếp theo" — thực ra là token.

## Cảnh author_insight (20, 21)
**Claude viết** (nhận định có cơ sở từ Google MLCC và các nguồn trên, KHÔNG phải trải nghiệm thật của chủ kênh).
Nội dung: khi model "học mãi không xuống", đọc hình dạng đường cong độ sai để đoán bệnh (phẳng từ đầu → bước quá
ngắn hoặc gradient biến mất; răng cưa/vọt lên → bước quá dài, giảm learning rate trước); mỗi lần chỉ đổi một thứ;
Adam là điểm khởi đầu an toàn; độ sai về 0 trên dữ liệu học thường là học thuộc lòng (overfitting).

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật:
1. Lần đầu bạn thật sự hiểu gradient descent là nhờ ví dụ nào (hình vẽ, bài giảng, tự code)?
2. Bạn từng gặp model "học mãi không xuống" chưa? Đường cong độ sai trông thế nào, và cuối cùng sửa bằng gì?
3. Bạn có thói quen nào khi chọn tốc độ học (thử vài giá trị, dùng mặc định của thư viện…)?

## Cần chọn cách đọc
`pronounce.py scan` không báo từ nào bị đọc như tiếng Việt. Một từ nên nghe thử:
- **PyTorch** (cảnh 14): VieNeu đang đọc /pˈi tˈɔːɹtʃ/ ("pi-torch"), cách đọc chuẩn là "pai-torch". Phương án:
  (1) giữ nguyên nếu nghe vẫn ổn; (2) `pronounce.py try "PyTorch" "Pie Torch" "Pai torch"` rồi chọn bằng tai;
  (3) viết lại câu thành "thư viện học máy phổ biến" để bỏ hẳn tên riêng.
- "1986" đọc đúng ("một nghìn chín trăm tám mươi sáu"); Rumelhart, Hinton, Williams đọc kiểu Anh.

## Lựa chọn khi viết (chạy không có người)
- Slug `2026-11-gradient-descent`; giao diện mặc định của kênh (`paper`) — hợp với núi vẽ nét tay trong sương.
- Không dùng công thức toán trên màn hình ngoài một dòng "núm mới = núm cũ − bước × độ dốc" (cảnh 08), để giữ
  khán giả không chuyên toán.
- Không đưa ReLU, batch normalization vào lời đọc (khó nghe, lệch trọng tâm); momentum và Adam mỗi thứ một câu.
- Bản đầu ước tính 5:08, dưới mức 6 phút → thêm cảnh 10 (model ngôn ngữ), 15 (gradient biến mất), 19 (mẻ, epoch,
  giữ đà); bản hiện tại ước tính 6:04 lời đọc (≈ 6:30 khi tính khoảng nghỉ giữa cảnh).
- Shorts: (a) cảnh 06–08 — núi trong sương, cảm độ dốc rồi bước xuống; (b) cảnh 16–18 — bước quá ngắn / quá dài /
  mặt đất gồ ghề. Mỗi Short 3 cảnh để chắc chắn ≥ 30 giây (2 cảnh chỉ ≈ 28–31 giây).

## Nguồn
- Nghĩa Phạm — Calculus cho LLM: gradient, chain rule, backprop intuition (22/04/2026):
  https://blog.nghia-pham.com/blog/calculus-cho-llm-gradient-chain-rule-backprop/
- Afshine & Shervine Amidi — CS 229 Học sâu cheatsheet (bản tiếng Việt):
  https://stanford.edu/~shervine/l/vi/teaching/cs-229/cheatsheet-deep-learning
- ThienLv — Backpropagation là gì? (16/08/2026): https://thienlv.com/backpropagation-la-gi/
- Google ML Crash Course — Linear regression: Gradient descent:
  https://developers.google.com/machine-learning/crash-course/linear-regression/gradient-descent
- Google ML Crash Course — Linear regression: Hyperparameters:
  https://developers.google.com/machine-learning/crash-course/linear-regression/hyperparameters
- Google ML Crash Course — Neural networks: Training using backpropagation:
  https://developers.google.com/machine-learning/crash-course/neural-networks/backpropagation
- Rumelhart, Hinton & Williams (1986) — Learning representations by back-propagating errors, Nature 323:
  https://www.nature.com/articles/323533a0
