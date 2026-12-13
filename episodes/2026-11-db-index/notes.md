# Ghi chú tập: Index cơ sở dữ liệu

Chủ đề do chủ kênh chọn (từ 💡 Ý tưởng). Góc nhìn: ẩn dụ danh bạ/mục lục sách; giải thích
B-tree bằng trò đoán số; nhấn rằng index cũng có giá (ghi chậm, tốn chỗ).

## Nguồn

1. **use-the-index-luke.com — The B-Tree** — https://use-the-index-luke.com/sql/anatomy/the-tree
2. **Wikipedia — Database index** — https://en.wikipedia.org/wiki/Database_index
3. **DEV Community — Database Indexing, B-Trees, and Query Optimization (2026)** —
   https://dev.to/kaushikcoderpy/database-indexing-b-trees-and-query-optimization-2026-248h
4. **Hussein Nasser — Index Seek vs Index Scan** —
   https://medium.com/@hnasr/index-seek-vs-index-scan-in-database-systems-641c2ac811fc

## Dữ kiện dùng trong kịch bản (kèm nguồn)

- **Không index → quét toàn bảng (full table scan)**: máy đọc từng dòng từ đầu tới cuối để tìm
  dòng khớp; càng nhiều dòng càng chậm. Độ phức tạp O(n) — gấp đôi dữ liệu ≈ gấp đôi thời gian. [1][2][3]
- **Index là gì**: một cấu trúc dữ liệu giữ **bản sao đã sắp xếp** của giá trị cột + **con trỏ** tới
  dòng dữ liệu thật; giúp tra thẳng thay vì quét. [2] (ẩn dụ "mục lục sách / danh bạ" — [1])
- **B-tree**: loại index phổ biến/mặc định. Cấu trúc cây: **nút gốc (root) → nút nhánh (branch) → nút lá
  (leaf)**. Lá chứa giá trị theo thứ tự + con trỏ tới dòng. [1][2]
- **Tra cứu O(log n)**: mỗi tầng thu hẹp phạm vi. Vì mỗi nút chứa **hàng trăm** mục nên **thêm một tầng
  ≈ chứa gấp ~100 lần** dữ liệu; **4–5 tầng** đã phủ hàng triệu dòng. Tra một dòng chỉ mất vài bước nhảy. [1]
- **Trò đoán số = trực giác thu hẹp dần**: đoán số 1–100, mỗi lần chia đôi phạm vi → ~7 lần ra kết quả;
  1 triệu → ~20 lần (log2). Lưu ý trong lời: B-tree rẽ **nhiều** nhánh (cả trăm) mỗi nút, nên còn nhanh hơn
  chia đôi — không nói B-tree là cây nhị phân. [1]
- **Con số so sánh (illustrative)**: trên bảng ~1 triệu dòng, quét toàn bảng có thể đọc ~50.000 trang,
  còn index seek chỉ ~3–4 trang. Đây là **ví dụ minh hoạ** — trong kịch bản gắn chip "ví dụ minh hoạ",
  nói rõ "con số minh hoạ, nhưng khoảng cách là thật". [nguồn tổng hợp từ kết quả tìm kiếm + 4]
- **Cái giá của index** [2]:
  - **Tốn dung lượng**: index là bản sao đã sắp xếp → chiếm thêm chỗ trên đĩa.
  - **Ghi chậm hơn**: mỗi INSERT/UPDATE/DELETE phải cập nhật cả bảng lẫn mọi index cho khớp.
  - **Đánh đổi thiết kế**: đọc nhanh đổi lấy ghi chậm + tốn chỗ ("complex design trade-offs involving
    lookup performance, index size, and index-update performance" — [2]).
- **EXPLAIN**: hầu hết CSDL có lệnh "giải thích" (EXPLAIN) cho thấy truy vấn đang "Seq Scan" (quét tuần tự)
  hay "Index Scan" — dùng để kiểm tra trước khi thêm index. [3][4]

## Cảnh author_insight (17)

**Claude viết** (nhận định có cơ sở từ nguồn, KHÔNG phải trải nghiệm thật của chủ kênh). Nội dung: index cột
hay tìm/lọc (mã KH, email); đừng rải index lên mọi cột hay bảng ghi liên tục ít đọc; dùng EXPLAIN để xem
truy vấn chậm ở đâu trước khi thêm.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Có lần nào bạn thêm một index và một truy vấn đang ì ạch bỗng nhanh vọt không? Bảng bao nhiêu dòng,
   nhanh lên cỡ nào?
2. Có lần nào bạn (hoặc đồng đội) lạm dụng index khiến phần ghi/nhập liệu chậm hẳn đi, phải gỡ bớt không?
3. Bạn thường dùng công cụ gì để phát hiện truy vấn chậm (EXPLAIN, slow query log, APM…)?
