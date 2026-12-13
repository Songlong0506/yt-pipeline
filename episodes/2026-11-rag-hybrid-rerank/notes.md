# Ghi chú nghiên cứu — RAG trả lời sai? Thêm tìm kết hợp và xếp lại

Tập **nâng cao**, nối tiếp tập "RAG là gì?" (2026-10-rag-90s). Giả định người xem đã hiểu
RAG cơ bản (cắt đoạn → nhúng vector → tìm top-k → trả lời). Câu hỏi khác hẳn: RAG đã chạy
nhưng vẫn lấy nhầm đoạn — làm sao tìm đúng hơn?

## Dữ kiện đã kiểm chứng

### Vì sao chỉ tìm bằng vector (dense) hay trượt
- Embedding hiểu **nghĩa** nên khớp tốt từ đồng nghĩa ("ô tô" ≈ "xe hơi"). Đây là điểm mạnh. [S3]
- Nhưng vấp ở thứ phải khớp **đúng ký tự**: mã sản phẩm (SKU), số hiệu lỗi, tên riêng, từ viết tắt.
  Model có thể chưa từng thấy token đó lúc huấn luyện → vector rơi vào vùng chung chung,
  đoạn chứa đúng chuỗi bị các đoạn "na ná về nghĩa" vượt mặt. [S1][S2]
- Ví dụ của Anthropic: tìm "Error code TS-999" — embedding trả về nội dung mã lỗi chung chung,
  bỏ sót đúng định danh; BM25 dò đúng chuỗi "TS-999". [S3]
- Quan sát thực tế (nguồn S2): **hơn 30%** câu hỏi hỏng trong các hệ RAG tài liệu tài chính
  có chứa mã giao dịch hoặc tên sản phẩm riêng. → dùng con số này ở dạng "hơn ba mươi phần trăm".

### BM25 (tìm theo từ khoá / sparse)
- Thuật toán xếp hạng theo từ khoá, dựng **chỉ mục ngược** (inverted index): mỗi từ → danh sách
  đoạn chứa từ đó. [S1]
- Chấm điểm bằng: IDF (từ hiếm được trọng số cao hơn từ phổ thông), TF có **bão hoà**
  (từ lặp lại nhiều lần thì cộng điểm giảm dần — chống nhồi từ khoá), và **chuẩn hoá độ dài**
  (đoạn dài không được cộng điểm oan). Tham số mặc định k1=1.2, b=0.75. [S1][S2]
- Điểm yếu đối xứng: BM25 **mù nghĩa** — hỏi "trả hàng hỏng" không khớp bài tên
  "Chính sách hoàn tiền" vì không trùng từ. [S1]

### Tìm kết hợp (hybrid) + gộp danh sách
- Cho câu hỏi chạy **song song** cả hai đường (vector + BM25), mỗi đường trả về một danh sách
  xếp hạng riêng (thường top-50 đến vài trăm ứng viên). [S1]
- Gộp bằng **Reciprocal Rank Fusion (RRF)** — xếp theo **thứ hạng**, không theo điểm thô
  (vì thang điểm cosine và BM25 khác nhau, không so trực tiếp được). Công thức
  score(d) = Σ 1/(k + rank(d)), k mặc định = 60. Đoạn đứng cao ở **cả hai** danh sách nổi lên đầu. [S1][S2]
- Anthropic: kết hợp embeddings + BM25 **giảm 49%** tỉ lệ tìm trượt (top-20) so với chỉ dùng embeddings
  (5,7% → 2,9%). → dùng "cắt gần một nửa". [S3]

### Bước xếp lại (reranking)
- Lấy ~top 10–20 ứng viên sau khi gộp, đưa qua một **cross-encoder** (model nặng hơn) đọc
  câu hỏi và từng đoạn **cùng lúc** → chấm điểm liên quan kỹ hơn bi-encoder (vốn mã hoá riêng rẽ). [S1]
- Đẩy 3 đoạn đúng nhất lên đầu để đưa vào prompt. Đánh đổi: tốn thêm độ trễ **~100–300 ms** mỗi câu. [S1][S2]
- Anthropic: thêm reranking lên trên hybrid → tổng cộng **giảm 67%** tỉ lệ trượt (5,7% → 1,9%). [S3]
  → dùng "giảm tới hai phần ba".
- Benchmark tài chính (S1): Hybrid RRF Recall@5 = 0,695; **Hybrid + Cohere Rerank = 0,816**. (Không dùng số lẻ
  trong lời đọc, chỉ để tham khảo.)

## Cảnh author_insight (19)
**Do Claude viết** (nhận định có cơ sở từ nguồn, KHÔNG phải trải nghiệm thật). Nội dung: tìm kết hợp
đáng thêm khi tài liệu đầy mã/tên riêng/số hiệu (kho kỹ thuật, tài chính); reranking không phải lúc nào
cũng cần (kho nhỏ, hoặc cần trả lời nhanh — thừa vì tốn thêm độ trễ); đòn bẩy chất lượng lớn nhất
thường vẫn là cắt đoạn khéo chứ không phải chồng thêm công cụ.

Gợi ý để chủ kênh thay bằng trải nghiệm thật (nếu có):
1. Bạn có từng gặp truy vấn mà vector trượt hẳn (mã lỗi, tên riêng, số hợp đồng) rồi thêm BM25 là cứu được không? Kể ca cụ thể.
2. Có lần nào bạn bật reranking mà thấy không bõ (chậm hẳn mà kết quả gần như cũ) vì kho tài liệu nhỏ?
3. Theo bạn, giữa "cắt đoạn khéo", "thêm hybrid" và "thêm rerank", cái nào cho cải thiện rõ nhất trên dự án của bạn?

## Cần chọn cách đọc (pronounce — chờ chủ kênh nghe thử, KHÔNG tự thêm vào từ điển)
Các từ có thể bị VieNeu đọc như tiếng Việt — chạy `pronounce.py scan` rồi `try` để nghe:
- **BM25**: ví dụ "bee em twenty five" / "bê em hai mươi lăm" / "bê em hai lăm".
- **RRF** (chỉ nhắc 1 lần, tên riêng — có thể bỏ hẳn khỏi lời đọc nếu nghe dở): "a rờ a rờ ép" / "a rə ép".
- **TS-999**: "tee ess chín chín chín" / "tê ét chín chín chín".
- Các từ tiếng Anh (vector, model, embedding, hybrid, rerank, cross-encoder) để VieNeu tự đọc kiểu Anh — không phiên âm.

## Nguồn
- [S1] Denser.ai — "Hybrid Search for RAG": https://denser.ai/blog/hybrid-search-for-rag/
- [S2] Lộc Nguyễn — "Hybrid Search RAG với BM25": https://locnguyendata.com/blog/claude-ai-16/hybrid-search-rag-bm25-195
- [S3] Anthropic — "Introducing Contextual Retrieval": https://www.anthropic.com/news/contextual-retrieval
