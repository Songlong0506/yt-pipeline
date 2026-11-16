# Ghi chú nghiên cứu — Vibe coding xong app, sao dữ liệu người dùng lộ hết ra ngoài?

Viết nháp trên Claude Code cloud ngày 16/11/2026 (không có người, tự chọn chủ đề #1 trong `ideas/suggestions.json`).

## Dữ kiện đã kiểm chứng (có nguồn)

### Nghiên cứu về các dự án Lovable — crissyfield.de/research/lovable-en
- Dữ liệu Common Crawl từ **12/2025 đến 9/2026**; Handelsblatt đưa tin ngày **2/11/2026**, trang nghiên cứu là bản cập nhật số liệu.
- Xác định và phân tích **159.041** dự án Lovable (lời đọc: "gần một trăm sáu mươi nghìn").
- **34.545** dự án dùng Supabase (lời đọc: "hơn ba mươi tư nghìn").
- **24.664** trang gửi bản ghi cơ sở dữ liệu Supabase ngay khi tải trang, không cần đăng nhập (lời đọc: "gần hai mươi lăm nghìn").
- Sau đó họ gửi thêm yêu cầu chỉ đọc "với cùng API key" để lấy thêm nội dung.
- Dữ liệu tìm thấy: hơn **80.000** hồ sơ diễn đàn (họ tên, email, ngày sinh, giới tính) và hơn **200.000** tin nhắn;
  hàng chục nghìn bản ghi bán vé/đồ ăn kèm email, số điện thoại, địa chỉ, thông tin thanh toán; hơn **1.000** bản ghi
  giấy tờ tuỳ thân có số hộ chiếu; hàng chục nghìn hợp đồng và hoá đơn; album ảnh cá nhân.
- Lưu ý của chính tác giả: con số 30% (trang có bản ghi chứa email) **không phải tỷ lệ rò rỉ đã xác nhận**, mẫu không
  đại diện cho mọi app Lovable; **chưa xác định** dữ liệu có bị lạm dụng hay không. → Đã nói trong cảnh 05.
- Không dùng trong lời đọc: quốc tịch nhóm nghiên cứu (không thấy ghi rõ), tỷ lệ 30% / 15,9% (dễ hiểu sai).

### Hacker News — news.ycombinator.com/item?id=50499017
- 981 điểm, 372 bình luận (14/11/2026).
- Trưởng bộ phận bảo mật của Lovable trả lời: nguyên nhân gốc là **Row-Level Security chưa đủ chặt**
  ("the root cause in these apps was insufficent Row-Level Security"). → cảnh 16.
- Lovable nói có quét app trước khi xuất bản và đang làm tính năng tự sửa — **không đưa vào lời đọc** (lời hãng tự nói, chưa ai kiểm).

### Supabase Docs — Row Level Security
- "Enable RLS on every table in an exposed schema."
- "A table in an exposed schema without RLS is readable and writable by any role with a grant on it." → cảnh 14, 15 (đọc **và ghi**).
- "Once RLS is enabled, no data is accessible through the API when using a publishable key, until you create policies." → cảnh 13 (mặc định cấm).
- Ví dụ luật: `using ( (select auth.uid()) = user_id )`; "`auth.uid()` returns the ID of the user making the request." → cảnh 13.

### Supabase Docs — API keys
- Publishable key: "Safe to expose online: web page, mobile or desktop app…"; "Anyone can read it, so it only reaches what
  Row Level Security allows." → cảnh 09, 10.
- Secret key: "A secret key bypasses every Row Level Security policy you have." / "Never put one in a browser…" → cảnh 20.

### OWASP Top 10:2021 — A01 Broken Access Control
- Đứng **vị trí số 1** năm 2021 (từ vị trí thứ 5 đi lên). → cảnh 19.
- "Except for public resources, deny by default." → cảnh 20 (mặc định là cấm).
- "Access control is only effective in trusted server-side code or server-less API" → cảnh 19.
- Không dùng con số 94% vì câu gốc là "94% ứng dụng **được kiểm tra**" — dễ bị hiểu thành "94% có lỗi".

## Phần là ví dụ minh hoạ (không phải dữ kiện)
- Bảng tin nhắn của "An, Bình, Chi" (cảnh 12–13) — ví dụ minh hoạ.
- App bán vé bị sửa trạng thái đơn / xoá dòng (cảnh 15) — lời đọc có chữ "giả sử", hình có chip "ví dụ giả sử".
- Ẩn dụ chung cư (thẻ sảnh = khoá công khai, ổ khoá từng căn = luật từng dòng) — ẩn dụ của kênh.
- Cảnh 18 (tự thử chỉ có một người dùng) — suy luận từ cơ chế, không phải số liệu.

## Cảnh author_insight (20)
Claude viết: ba việc nên kiểm tra (bật luật cho mọi bảng và mặc định cấm; tự đóng vai người lạ bằng cửa sổ ẩn danh /
tài khoản thứ hai; khoá bí mật không vào trình duyệt). Có cơ sở từ tài liệu Supabase và OWASP. Cảnh 21 (khi nào vibe coding
hợp / khi nào cần người đọc lại phân quyền) cũng là nhận định của Claude.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật:
1. Bạn đã từng nhờ AI dựng app có đăng nhập chưa? AI có tự bật phân quyền không, hay bạn phải nhắc?
2. Bạn kiểm tra quyền truy cập dữ liệu bằng cách nào trước khi cho người khác dùng?
3. Có lỗi phân quyền nào bạn từng gặp (của mình hay của dự án khác) mà giao diện che mất không?

## Cần chọn cách đọc
`pronounce.py scan` trên máy cloud không có VieNeu nên báo "chưa có cách đọc" cho mọi từ tiếng Anh — cần chạy lại ở nhà.
Những từ nên nghe kỹ: **Supabase** (6 cảnh), **Lovable**, **publishable key**, **Row Level Security**, **OWASP**
(phương án: "Ô-oát", "ô goát", đánh vần "O-W-A-S-P"), **Hacker News**. Nếu "publishable key" đọc dở có thể chỉ giữ "khoá công khai".

## Nguồn
- https://www.crissyfield.de/research/lovable-en/
- https://news.ycombinator.com/item?id=50499017
- https://supabase.com/docs/guides/database/postgres/row-level-security
- https://supabase.com/docs/guides/api/api-keys
- https://top10.owasp.org/2021/A01_2021-Broken_Access_Control/index.html
