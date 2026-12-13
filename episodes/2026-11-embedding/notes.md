# Ghi chú nghiên cứu — Embedding là gì — vì sao máy 'hiểu' nghĩa gần nhau

## Dữ kiện đã kiểm chứng

- **Embedding = một dãy số (vector)**: mỗi đoạn chữ được biến thành một danh sách số thực.
  OpenAI mô tả embedding là "a vector (list) of floating point numbers" dùng để đo mức liên quan
  giữa các đoạn chữ. (OpenAI — Vector embeddings)
- **Số chiều lớn**: model embedding thật thường từ vài chục tới vài nghìn chiều. Ví dụ GloVe dùng 50 số
  cho mỗi từ; OpenAI `text-embedding-3-small` = 1536 chiều, `text-embedding-3-large` = 3072 chiều.
  (Jay Alammar — Illustrated Word2vec; OpenAI). → Trong video sẽ "ép xuống 2D" để vẽ cho dễ hiểu,
  và nói rõ đây là hình minh hoạ, thực tế nhiều chiều hơn.
- **Nghĩa gần → nằm gần nhau**: "semantically similar texts are positioned closer together in vector space.
  Smaller distances between vectors indicate higher semantic similarity." (OpenAI). Hoạt động cả khi câu
  được diễn đạt lại / đổi từ (paraphrase) → nền tảng của tìm kiếm ngữ nghĩa. → giải thích "ô tô" ≈ "xe hơi".
- **Đo khoảng cách bằng cosine (góc giữa hai vector)**: cách phổ biến nhất để so độ giống nhau là
  cosine similarity — đo hướng của hai vector. (OpenAI; nhiều nguồn). Ngoài ra có khoảng cách Euclid.
- **Phép loại suy vua − đàn ông + đàn bà ≈ nữ hoàng**: tính chất nổi tiếng nhất của embedding. Lấy vector
  "king" − "man" + "woman", từ gần kết quả nhất là "queen". Không lập trình sẵn — nó "nổi lên" từ thống kê
  đồng xuất hiện của từ trong văn bản. "The resulting vector from 'king-man+woman' doesn't exactly equal
  'queen', but 'queen' is the closest word to it from the 400,000 word embeddings." (Jay Alammar).
  Nguồn gốc: Mikolov et al. (2013), word2vec. Lưu ý: kết quả là *gần đúng*, không bằng chính xác; và phải
  loại các từ đầu vào khi tìm từ gần nhất, nếu không từ gần nhất lại chính là "king".
- **Giới hạn "gần về số chưa chắc đúng về nghĩa"**:
  - Từ trái nghĩa hay xuất hiện trong ngữ cảnh giống nhau → embedding có thể xếp chúng gần nhau
    ("nóng" vs "lạnh", "tốt" vs "xấu"). (Jay Alammar — antonym problem).
  - Embedding bắt "độ liên quan theo ngữ cảnh/đồng xuất hiện" (associative similarity), không hẳn là
    "cùng khái niệm" → có thể gần nhau mà không thực sự cùng nghĩa. (arxiv 2502.05704; theneuralbase).
  - Cosine có thể hiểu nhầm: xếp hạng theo hướng, bỏ qua độ dài; đôi khi trả về gần-trùng-lặp thay vì
    thực sự liên quan. (theneuralbase — When cosine similarity misleads). → bài học: embedding là bộ lọc
    "ứng viên gần giống", vẫn cần bước kiểm tra/xếp hạng lại và con người đọc lại kết quả.
- **Embedding không chỉ cho chữ**: cùng ý tưởng áp dụng cho ảnh, âm thanh, code — "dense, high-dimensional
  representations across diverse domains (vision, audio, code, multimodal)". (arxiv 2504.16318).
  (Trong video chỉ nhắc một câu, tập trung vào chữ.)

## Liên hệ tập cũ
- Nối tiếp tập RAG (2026-10-rag-90s): bước "nhúng vector" trong RAG chính là embedding. Tập này đào sâu
  đúng bước đó. Có thể gợi ý người xem đã xem RAG quay lại xem chi tiết.

## Cảnh author_insight (19)
**Claude viết** (nhận định có cơ sở, KHÔNG phải trải nghiệm thật của chủ kênh). Nội dung: cạm bẫy hay gặp
khi dùng embedding để tìm kiếm/gom nhóm — kết quả "gần mà sai" (trái nghĩa, cùng chủ đề nhưng khác ý, tên
riêng/mã sản phẩm bị coi là giống nhau), và mẹo: đừng tin điểm số tuyệt đối, thêm bước lọc/xếp hạng lại,
luôn đọc lại vài kết quả đầu bằng mắt.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật:
1. Bạn từng dùng embedding để làm tìm kiếm hay gom nhóm tài liệu chưa? Dự án gì?
2. Có lần nào nó trả về kết quả "gần mà sai" khiến bạn mất thời gian không? Cụ thể là trường hợp nào
   (trái nghĩa? cùng chủ đề khác ý? tên riêng?)?
3. Bạn đã xử lý ra sao — đổi model, thêm rerank, lọc theo metadata, hay ghép với tìm kiếm từ khoá?

## Nguồn
- Jay Alammar — The Illustrated Word2vec: https://jalammar.github.io/illustrated-word2vec/
- OpenAI — Vector embeddings (API guide): https://developers.openai.com/api/docs/guides/embeddings
- Mikolov et al. (2013) — Efficient Estimation of Word Representations in Vector Space (word2vec):
  https://arxiv.org/abs/1301.3781
- theneuralbase — When cosine similarity misleads:
  https://theneuralbase.com/embeddings/learn/beginner/when-cosine-similarity-misleads/
- VNPT AI — Embedding là gì: https://vnptai.io/en/blog/detail/embedding-la-gi
- PCTech — Embedding là gì: https://pctech.com.vn/embedding-la-gi.html
