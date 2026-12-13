# Ghi chú nghiên cứu — Vector database: cần thật không, hay Postgres là đủ?

Chủ đề do chủ kênh chọn (từ 💡 Ý tưởng), viết nháp ở chế độ không có người (unattended).
Góc nhìn: khác tập `2026-11-embedding` (vector là gì) và `2026-11-rag-hybrid-rerank` (tìm kết hợp) — tập này là
**quyết định hạ tầng**: pgvector cho embedding nằm ngay trong Postgres, đủ cho đa số dự án; chỉ ra các dấu hiệu
cần tách kho vector riêng. Tìm kết hợp chỉ được nhắc lướt như một tính năng (cảnh 19), không giảng lại.

Ẩn dụ chủ đạo: **tủ hồ sơ Postgres** gắn thêm **ngăn vector**; bên kia là **nhà kho vector riêng** khổng lồ;
**cái cân + mũi tên quy mô** đẩy cán cân khi dữ liệu phình to (cảnh 02, 13, 14, 21, 22).

## Nguồn

1. **pgvector — README chính thức** — https://github.com/pgvector/pgvector
   (đọc bản raw: https://raw.githubusercontent.com/pgvector/pgvector/master/README.md)
2. **ML Journey — pgvector vs Dedicated Vector Databases: When to Use Each** (10/2026) —
   https://mljourney.com/pgvector-vs-dedicated-vector-databases-when-to-use-each/
3. **OSSeva — pgvector in Production: HNSW vs IVFFlat, the Limits…** (07/10/2026) —
   https://www.osseva.io/blog/pgvector-in-production
4. **Qdrant — Start with pgvector: Why You'll Outgrow It Faster Than You Think** (17/03/2026) —
   https://qdrant.tech/blog/pgvector-tradeoffs/
   ⚠ Bài của hãng làm kho vector riêng (có lợi ích khi khuyên tách ra). Trong kịch bản chỉ dùng phần họ
   *thừa nhận* (đồng bộ là cái giá thật) và mô tả tính năng của chính họ; ngưỡng quy mô đối chiếu với [2].

## Dữ kiện dùng trong kịch bản (kèm nguồn)

- **Embedding / tìm gần nhất** (cảnh 03): nhắc lại tập embedding — đoạn văn → dãy số, cùng nghĩa thì gần nhau,
  câu hỏi cũng thành dãy số, tìm láng giềng gần nhất. [1][2]
- **Chỉ mục gần đúng** (cảnh 04): mặc định pgvector tìm chính xác (exact, "perfect recall"); thêm chỉ mục
  (HNSW/IVFFlat) là tìm gần đúng — "trades some recall for speed", kết quả có thể khác sau khi thêm chỉ mục. [1][3]
  HNSW là chỉ mục dạng đồ thị nhiều tầng → hình "bản đồ đường tắt". [3]
- **Các kiểu kho vector riêng** (cảnh 05): Pinecone là dịch vụ managed thương mại, "no servers to run";
  Qdrant (Apache 2.0, tự chạy hoặc Qdrant Cloud) và Milvus (Apache 2.0, có bản managed Zilliz Cloud) là mã nguồn mở. [3]
  Chạy cạnh CSDL chính = thêm một hệ thống / một dịch vụ phải vận hành. [2][3]
- **pgvector là tiện ích mở rộng mã nguồn mở**, giấy phép PostgreSQL License, hỗ trợ Postgres 13 trở lên;
  thêm kiểu cột `vector` vào bảng thường (cảnh 06). [1][3] ("miễn phí" = giấy phép mở, không tính phí.)
- **Cùng bảng, một câu SQL vừa lọc vừa xếp theo khoảng cách** (cảnh 07): ví dụ `WHERE … ORDER BY embedding <=> … LIMIT 5`,
  join tự nhiên với bảng khác. [2] Dữ liệu sản phẩm trên màn hình là ví dụ minh hoạ.
- **Transaction** (cảnh 08): embedding tham gia transaction của Postgres — lưu tài liệu và embedding cùng lúc thì
  cùng commit hoặc cùng rollback; kho riêng phải tự phối hợp, lỗi ở một bên có thể làm lệch dữ liệu. [2] Có ACID. [1]
- **Sao lưu / bản sao / khôi phục** (cảnh 09): pgvector ghi vào WAL nên streaming replica, WAL archive,
  point-in-time recovery đều mang theo vector và chỉ mục. [1][3] "A second database is a second on-call rotation." [3]
- **Postgres trên mây có sẵn pgvector** (cảnh 10): Supabase và Neon cung cấp Postgres managed cài sẵn pgvector,
  "making managed pgvector as operationally easy as Pinecone" [2]; nhiều dịch vụ Postgres hosted có pgvector, mỗi nơi
  tự chọn phiên bản [3]. Pinecone "removes the servers but adds a vendor and a second copy of the data" [3].
- **Đồng bộ hai kho** (cảnh 11–12): than phiền số một khi chạy Postgres song song với kho vector riêng là giữ đồng bộ;
  cách giải: dual-write (ghi kép), transactional outbox, CDC. [4] Lỗi ghi một bên làm hai hệ lệch nhau. [2]
  Tình huống "vẫn tìm ra tài liệu đã xoá" là **ví dụ minh hoạ** (có chip "ví dụ minh hoạ" trên hình, lời đọc nói "Ví dụ").
- **Ngưỡng quy mô** (cảnh 13, 22): dưới khoảng 1 triệu vector, các lựa chọn đều đủ nhanh cho đa số ứng dụng RAG [2];
  vùng "thoải mái" của pgvector dưới ~1 triệu, trần thực nghiệm cộng đồng ~10 triệu [4]; ở hàng chục triệu trở lên kho
  chuyên dụng (đặc biệt Qdrant) vượt pgvector về thông lượng và độ trễ [2].
- **Ước lượng cửa hàng 50.000 sản phẩm × 3 đoạn = 150.000 vector** (cảnh 14): **phép tính giả định** (lời đọc nói "Giả sử").
- **Một vector mỗi token** (cảnh 14): kỹ thuật kiểu ColBERT (late interaction) tạo một embedding cho mỗi token, nên
  100 nghìn tài liệu có thể thành hàng chục triệu vector. [4]
- **Dung lượng** (cảnh 15): mỗi `vector` chiếm `4 × số chiều + 8` byte [1]. Embedding 1536 chiều (vd
  text-embedding-3-small [2]) → 6.152 byte ≈ 6 KB; 1 triệu vector ≈ 6,15 GB chưa tính chỉ mục (tự tính từ công thức [1]).
- **Bộ nhớ** (cảnh 15): dựng chỉ mục HNSW nhanh hơn nhiều khi đồ thị vừa `maintenance_work_mem` [1][3]; Postgres là
  CSDL đa năng, vector search phải chia tài nguyên tính toán và bộ nhớ với mọi truy vấn khác [2].
- **Lượng truy vấn** (cảnh 16): kho chuyên dụng xử lý hàng nghìn truy vấn vector đồng thời mỗi giây hiệu quả hơn;
  nếu vector search là đường nóng, hạ tầng riêng giúp cô lập tải. [2]
- **Cái bẫy lọc** (cảnh 17): với chỉ mục gần đúng, điều kiện lọc áp dụng *sau* khi quét chỉ mục; điều kiện khớp 10%
  số dòng, HNSW với `hnsw.ef_search` mặc định 40 → trung bình chỉ khoảng 4 dòng khớp. [1][3]
  ("dù bạn xin mười" = `LIMIT 10`, minh hoạ cho việc kết quả hụt.)
- **Cách gỡ** (cảnh 18): từ pgvector 0.8.0 có iterative index scan — tự quét thêm chỉ mục tới khi đủ kết quả [1][3];
  lọc theo ít giá trị → partial index, nhiều giá trị → partition bảng [3]; ứng dụng nhiều khách hàng (multi-tenant)
  dùng chung một chỉ mục gần đúng thì dữ liệu khách này ảnh hưởng recall/tốc độ của khách kia [3]. Qdrant dùng
  "filterable HNSW" — lọc ngay khi đi trên đồ thị [4].
- **Tính năng kho riêng** (cảnh 19): nén (quantization) giảm bộ nhớ 4–16 lần [2]; tìm kết hợp từ khoá (BM25) + vector
  sẵn trong engine [3][4]; chia dữ liệu nhiều máy (sharding) có sẵn [3][4]. Postgres: tìm kết hợp ghép bằng full-text
  search [1][2]; sharding không có sẵn, phải dùng Citus/PgDog [1][3]; có `halfvec`/`bit` để giảm kích thước [1].
- **Lời khuyên** (cảnh 20–21): đã có Postgres → bắt đầu với pgvector, theo dõi độ trễ/thông lượng khi dữ liệu tăng
  (ngưỡng tham khảo 50–100 ms cho ứng dụng tương tác, hoặc hàng nghìn truy vấn/giây) [2]; chưa có Postgres thì ít lý do
  dựng Postgres chỉ để dùng pgvector [2]; benchmark vector phụ thuộc dữ liệu, số chiều, recall mục tiêu, phần cứng —
  "the only ones worth trusting are your own" [3]; chuyển từ pgvector sang Qdrant khá thẳng: xuất embedding, nhập,
  sửa code truy vấn — "starting with pgvector does not lock you in" [2]; câu "avoid premature optimization" trong
  cộng đồng [4].

## Cảnh author_insight (20, 21)

**Claude viết** — nhận định/lời khuyên tổng hợp từ nguồn [2][3][4], KHÔNG phải trải nghiệm thật của chủ kênh,
không có số liệu "đo được". Nội dung: bắt đầu với pgvector nếu đã có Postgres; không dựng Postgres chỉ để chứa vector;
tự đo bằng dữ liệu của mình thay vì tin benchmark của hãng; ba tín hiệu cần theo dõi (độ trễ, lượt tìm, lọc trả thiếu);
sai lầm hay gặp là tách kho vector quá sớm; bắt đầu nhỏ không bị khoá chân.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Dự án thật của bạn chọn pgvector hay kho vector riêng? Lúc đó có bao nhiêu vector, vì sao chọn vậy?
2. Ở quy mô nào (số vector, lượt tìm mỗi giây, độ trễ) bạn thấy nên tách ra — hay đã từng phải tách/gộp lại chưa?
3. Bạn có từng gặp chuyện kho vector và cơ sở dữ liệu chính lệch nhau, hoặc bộ lọc trả thiếu kết quả không? Xử lý thế nào?

## Cần chọn cách đọc

Không có. `pronounce.py scan` (và `show` cho "Neon", "online"): mọi từ tiếng Anh (pgvector, Postgres, Qdrant,
Pinecone, Milvus, Supabase, Neon, SQL, transaction, kilobyte, gigabyte, token…) đều được VieNeu phiên âm kiểu Anh —
không thêm gì vào từ điển. Khi có giọng thật, nghe kỹ "pgvector" (đọc "pi-ji vector") và "Qdrant" (đọc "kiu-đi rant");
nếu thấy lạ tai thì tạo file nghe thử bằng `pronounce.py try` để chọn.
