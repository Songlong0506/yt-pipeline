# Ghi chú nghiên cứu — Code AI viết chạy được rồi, sao vẫn cần test tự động?

Viết nháp trên Claude Code cloud ngày 16/11/2026 (không có người, chủ đề #9 trong `ideas/suggestions.json`).
Khác tập đã chọn "Làm sao biết AI của bạn chạy đúng? Chuyện 'eval'" (đo câu trả lời của model) và "CI/CD" (dây chuyền đưa code
ra sản phẩm): tập này nói chính **bài test cho code**, và vì sao nó càng cần khi AI viết code.

## Dữ kiện đã kiểm chứng (có nguồn)

### Software Engineering at Google — Chương 11 (abseil.io/resources/swe-book)
- Test đơn giản nhất gồm: "A single behavior you are testing…", "A specific input…", "An observable output or behavior",
  "A controlled environment such as a single isolated process". → cảnh 03.
- Test "makes it possible to change software with confidence." → cảnh 06.
- "The later in the development cycle a bug is caught, the more expensive it is; exponentially so in many cases." → cảnh 07.
- Google Web Server: có lúc hơn 80% lần đẩy lên production phải rollback vì lỗi người dùng thấy; trưởng nhóm yêu cầu mọi
  thay đổi kèm test và chạy test liên tục; "Within a year of instituting this policy, the number of emergency pushes dropped
  by half", dù số thay đổi đạt kỷ lục. → cảnh 08.
- "Clear, focused tests that exercise one behavior at a time function as executable documentation." → cảnh 09.
- Nguyên tắc "test everything that you don't want to break" (sách gọi là "Beyoncé Rule" — lời đọc không nhắc tên này vì là
  lời bài hát). → cảnh 10.
- Ví dụ chập chờn: 10.000 test, mỗi test 0,1% báo sai ⇒ "investigating 10 flakes per day"; "as you approach 1% flakiness,
  the tests begin to lose value." → cảnh 14.

### Ham Vocke — The Practical Test Pyramid (martinfowler.com, 26/2/2018)
- Kim tự tháp của Mike Cohn: unit tests, service tests, UI tests; "The more high-level you get the fewer tests you should
  have." → cảnh 11.
- Unit test chạy rất nhanh; hàng nghìn test chạy trong vài phút trên một máy tốt. → cảnh 12.
- End-to-end tests "require a lot of maintenance and run pretty slowly", "notoriously flaky"; chỉ giữ cho vài hành trình
  người dùng giá trị cao; tránh "test ice-cream cone". → cảnh 13.

### Claude Code Docs — Best practices
- "Claude stops when the work looks done. If it has nothing to run that tells it whether the work actually is done, 'looks
  done' is all it has to go on. In practice that makes you the test suite…" → cảnh 15.
- "If you give it something that comes back pass or fail, Claude can close that loop itself…" → cảnh 16.
- Ví dụ prompt: "write a failing test that reproduces it, then fix it"; đòi bằng chứng — lệnh đã chạy và kết quả; "'All tests
  pass' on its own tells you very little". → cảnh 17.
- "A reviewer that's asked to find problems will always find something. If you fix every finding, you end up with extra
  abstraction layers and tests for cases that can't happen." → cảnh 19.

## Phần là ví dụ / suy luận (không phải dữ kiện)
- Hàm tính giá giảm (100.000đ, mã 10% ⇒ 90.000đ; mã hết hạn giữ nguyên giá) và câu chuyện "một tuần sau hàm tính sai" —
  ví dụ minh hoạ, có chip "ví dụ giả sử".
- Ẩn dụ người đi dây và tấm lưới — của kênh.
- Cảnh 18: rủi ro AI tự viết test "chụp lại" hành vi hiện tại, test bị sửa cho qua — nhận định của Claude, không có số liệu.

## Cảnh author_insight (18)
Claude viết: sai lầm để AI tự viết test cho code của nó mà không đọc; mẹo tự liệt kê trường hợp quan trọng (số 0, số âm,
ô trống) và xem kỹ khi test bị sửa. Cảnh 19 (đừng đi quá đà, lưới dày ở chỗ dễ ngã) dựa trên tài liệu Claude Code.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật:
1. Bạn có bắt AI viết test kèm code không? Có lần nào test do AI viết bỏ sót lỗi không?
2. Lỗi nào lọt ra ngoài mà một bài test nhỏ đã chặn được?
3. Dự án của bạn đang có bao nhiêu test, chạy mất bao lâu?

## Cần chọn cách đọc
`pronounce.py scan` trên cloud không có VieNeu — chạy lại ở nhà. Nên nghe kỹ: **unit test**, **test**, **script**,
**Claude Code**, **Google**, **AI**.

## Nguồn
- https://abseil.io/resources/swe-book/html/ch11.html
- https://martinfowler.com/articles/practical-test-pyramid.html
- https://code.claude.com/docs/en/best-practices
