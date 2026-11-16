# Ghi chú nghiên cứu — Tìm 1 trong 1 triệu chỉ mất 20 bước: tìm kiếm nhị phân

Viết nháp trên Claude Code cloud ngày 16/11/2026 (không có người, chủ đề #10 trong `ideas/suggestions.json`).
Khác đề xuất cũ ngày 12/11 "Tìm một đoạn trong cả triệu mà không so từng cái" (chỉ mục vector cho tìm theo nghĩa) và tập
đã chọn "Index cơ sở dữ liệu": tập này là nền móng — chia đôi danh sách đã sắp xếp và cách đếm bước (Big O).
Gợi ý tìm kiếm có "tìm kiếm nhị phân lớp 7", "cánh diều" ⇒ có cả học sinh phổ thông xem; lời đọc giữ mức dễ hiểu.

## Dữ kiện đã kiểm chứng (có nguồn)

### Wikipedia — Binary search
- "Binary search compares the target value to the middle element of the array"; không khớp thì bỏ nửa không thể chứa mục
  tiêu, lặp lại với nửa còn lại. → cảnh 05.
- "In the worst case, binary search makes ⌊log2(n)+1⌋ iterations of the comparison loop." Trường hợp xấu nhất có thể xảy
  ra cả khi mục tiêu không có trong mảng. → cảnh 07, 20.
- Yêu cầu mảng đã sắp xếp; "Binary search is faster than linear search except for small arrays." → cảnh 11, 12.
- Độ phức tạp O(log n). → cảnh 13.
- John Mauchly nhắc tới tìm kiếm nhị phân lần đầu năm **1946** trong Moore School Lectures. → cảnh 17.
- Knuth: "Although the basic idea of binary search is comparatively straightforward, the details can be surprisingly
  tricky." → cảnh 18.
- Bentley: trong khoá học, "ninety percent failed to provide a correct solution after several hours"; phần lớn sai ở
  "defining the exit conditions". → cảnh 18.

### Git Docs — git-bisect
- "This command uses a binary search algorithm to find which commit in your project's history introduced a bug"; đánh dấu
  một commit "bad" và một commit "good"; git chọn commit ở giữa và hỏi tốt hay lỗi, thu hẹp dần. → cảnh 15.
- Ví dụ trong tài liệu: "Bisecting: 675 revisions left to test after this (roughly 10 steps)". → cảnh 16.

### Joshua Bloch, Google Research blog (2/6/2006)
- Dòng `int mid = (low + high) / 2;` trong `java.util.Arrays` (và trong Programming Pearls của Bentley) bị tràn số khi
  `low + high` vượt giá trị int dương lớn nhất (2^31 − 1); ảnh hưởng mảng khoảng 2^30 phần tử trở lên (≈ 1,07 tỉ).
  → cảnh 19 ("khoảng một tỉ phần tử trở lên").
- Lỗi nằm khoảng **chín năm** ("lying in wait for nine years or so"). → cảnh 19.
- Cách sửa: `int mid = low + ((high - low) / 2);`. → cảnh 19.

### Python Docs — bisect
- Module giữ danh sách theo thứ tự, "uses a basic bisection algorithm"; với danh sách dài, có thể tốt hơn tìm tuần tự. → cảnh 20.

## Phép tính (tự kiểm tra bằng Python)
- ⌊log2(1.000)⌋ + 1 = 10; ⌊log2(1.000.000)⌋ + 1 = 20; ⌊log2(1.000.000.000)⌋ + 1 = 30. → cảnh 07, 09, 14.
- 2^20 = 1.048.576 (vừa vượt một triệu). → cảnh 08.
- 2 tỉ phần tử ⇒ ⌊log2(2.000.000.000)⌋ + 1 = 31. → cảnh 10.
- 1946 → 2026: gần 80 năm. → cảnh 17.

## Phần là ví dụ / suy luận (không phải dữ kiện)
- Trò đoán số 1–1.000.000 (cảnh 01, 06), danh sách một triệu học sinh (cảnh 04), tra từ điển vần M / chữ "Quả" (cảnh 11) —
  minh hoạ.
- Cảnh 16: "mười lần chạy thử thay vì sáu trăm lần" — so sánh minh hoạ (675 phiên bản, tìm tuần tự xấu nhất phải thử gần hết).
- Cảnh 17: "vẫn chạy bên trong rất nhiều phần mềm bạn dùng mỗi ngày" — nhận định chung, không kèm số.
- Ẩn dụ cuốn sổ một triệu trang bị xé đôi — của kênh.

## Cảnh author_insight (20)
Claude viết: dùng hàm có sẵn (bisect của Python) thay vì tự viết; nếu tự viết thì thử ngay các trường hợp biên (rỗng, một
phần tử, ở đầu, ở cuối, không có). Dựa trên Wikipedia (Knuth, Bentley, trường hợp không có mục tiêu) và bài của Bloch.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật:
1. Ngoài bài tập, bạn đã dùng tìm kiếm nhị phân ở đâu (git bisect, tra log, chỉnh tham số…)?
2. Bạn từng mắc lỗi lệch một khi tự viết tìm kiếm nhị phân chưa?
3. Có lần nào git bisect giúp bạn tìm lỗi nhanh hẳn không?

## Cần chọn cách đọc
`pronounce.py scan` trên cloud không có VieNeu — chạy lại ở nhà. Nên nghe kỹ: **log** ("lốc"), **O của n / O của log n**
(đọc "Ô của n"?), **git bisect**, **Wikipedia**, **John Mauchly**, **Donald Knuth** ("Ca-nút"), **Jon Bentley**,
**Joshua Bloch**, **Java**, **Python**, **bisect**.

## Nguồn
- https://en.wikipedia.org/wiki/Binary_search
- https://git-scm.com/docs/git-bisect
- https://research.google/blog/extra-extra-read-all-about-it-nearly-all-binary-searches-and-mergesorts-are-broken/
- https://docs.python.org/3/library/bisect.html
