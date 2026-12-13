# Ghi chú nghiên cứu — Cơ chế 'chú ý' (attention): AI hiểu cả câu bằng cách nào?

## Dữ kiện đã kiểm chứng

- **Vấn đề nhập nhằng đại từ (pronoun resolution)**: câu kinh điển trong The Illustrated Transformer:
  "The animal didn't cross the street because it was too tired" — model phải hiểu "it" chỉ "the animal",
  không phải "the street". Đổi tính từ cuối ("too wide") thì "it" lại chỉ "the street". → attention giúp
  máy chọn đúng từ mà "it" trỏ về, dựa vào ngữ cảnh. (Jay Alammar — Illustrated Transformer; DataCamp)
  → Trong video Việt hoá thành: "Con mèo không trèo lên cái cây vì nó quá mệt" (nó = con mèo) so với
  "… vì nó quá cao" (nó = cái cây). Cùng một câu, đổi một từ cuối, "nó" trỏ sang chỗ khác.

- **Query / Key / Value**: với mỗi từ, model tạo ba vector — Query, Key, Value — bằng cách nhân embedding
  của từ với ba ma trận trọng số đã học. "we create a Query vector, a Key vector, and a Value vector. These
  vectors are created by multiplying the embedding by three matrices." (Illustrated Transformer)
  - Query = "câu hỏi" của từ đang xét: nó đang tìm thông tin gì.
  - Key = "nhãn/bảng tên" của mỗi từ: nó chào mời loại thông tin gì.
  - Value = "nội dung" thật sự của từ, phần được lấy ra để dùng.

- **Tính điểm chú ý (attention score)**: khi mã hoá một từ (vd "it"), model lấy **tích vô hướng
  (dot product)** giữa Query của từ đó với Key của mọi từ khác. Điểm cao = liên quan nhiều. (Illustrated
  Transformer; DataCamp). Sau đó chia cho căn bậc hai của số chiều Key để ổn định (scaling). (DataCamp)

- **Softmax → trọng số cộng lại bằng 1**: các điểm được đưa qua softmax, "normalizes the scores so they're
  all positive and add up to 1". Trọng số lớn = nối dây đậm. (Illustrated Transformer)

- **Lấy ra kết quả**: nhân mỗi trọng số với Value tương ứng rồi cộng lại → vector đại diện mới cho từ đang
  xét, đã "pha" thông tin từ những từ liên quan nhất. (DataCamp: "Weights derived from the softmax function
  are multiplied by the value vector, resulting in an output vector.")

- **Nhiều đầu chú ý (multi-head attention)**: thay vì một phép chú ý, model chạy song song nhiều "đầu".
  Mỗi đầu học một kiểu quan hệ khác nhau: "one attention head is focusing most on 'the animal', while another
  is focusing on 'tired'." Bài báo gốc Transformer dùng 8 đầu. Kết quả các đầu được ghép lại. (Illustrated
  Transformer; DataCamp) → trong video: mỗi đầu là một lớp màu dây nối khác nhau, chồng lên nhau.

- **Đọc cả câu cùng lúc (song song), không tuần tự**: điểm khác biệt của self-attention so với các mô hình
  cũ đọc từ trái sang phải (RNN) là mọi từ "nhìn" mọi từ trong một bước, nên quan hệ xa trong câu không bị
  "quên". (DataCamp — các head học "which noun a pronoun refers to or which words sit next to each other")

- **Nguồn gốc**: cơ chế self-attention là trái tim của kiến trúc Transformer, giới thiệu trong bài
  "Attention Is All You Need" (Vaswani et al., 2017) — nền tảng của GPT, Gemini, Claude… (nền chung, nhiều nguồn)

## Liên hệ tập cũ
- Nối tiếp tập **Embedding** (2026-11-embedding): Query/Key/Value đều sinh ra từ embedding của từ — có thể
  nhắc người xem đã xem embedding thì đây là bước ngay sau.
- Nối tập **Token** (2026-11-token-context): attention chạy trên các token.

## Cảnh author_insight (16)
**Claude viết** (nhận định có cơ sở, KHÔNG phải trải nghiệm thật của chủ kênh). Nội dung: trong prompt dài,
model dễ "đọc nhầm" quan hệ giữa các từ — đại từ ("nó", "cái đó", "việc này") trỏ mơ hồ, hoặc một chỉ dẫn ở
đầu bị một câu ở cuối kéo chú ý sai. Mẹo: viết câu ngắn, mỗi câu một ý; thay đại từ mơ hồ bằng danh từ cụ thể;
đặt chỉ dẫn quan trọng gần phần nội dung nó áp dụng, đừng để cách xa nhau.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật:
1. Bạn có từng viết một prompt dài mà model hiểu nhầm "nó/cái đó" trỏ về đâu không? Cụ thể câu nào?
2. Khi tách câu dài ra hoặc thay đại từ bằng danh từ, kết quả có khá lên rõ không?
3. Bạn có mẹo riêng nào để model bớt "đọc nhầm" quan hệ trong prompt dài (đánh số bước, xuống dòng, lặp lại
   từ khoá…)?

## Nguồn
- Jay Alammar — The Illustrated Transformer: https://jalammar.github.io/illustrated-transformer/
- DataCamp — How Transformers Work: https://www.datacamp.com/tutorial/how-transformers-work
- Forbes — A Visual Model Of Self-Attention (Werner, 2026):
  https://www.forbes.com/sites/johnwerner/2026/01/09/a-visual-model-of-self-attention-transformers-work-differently-now/
- Vaswani et al. (2017) — Attention Is All You Need: https://arxiv.org/abs/1706.03762
