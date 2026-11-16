# Ghi chú nghiên cứu — API là gì? Ví dụ dễ hiểu — và vì sao API key phải giữ kín

Viết nháp trên Claude Code cloud ngày 16/11/2026 (không có người, chủ đề #5 trong `ideas/suggestions.json`).
Gộp hai câu người xem gõ ("api là gì ví dụ", "api key là gì"). Chủ đề nền — tiếng Việt đã có nhiều video; điểm khác của
kênh là ẩn dụ ổ cắm + công tơ và phần giữ key an toàn.

## Dữ kiện đã kiểm chứng (có nguồn)

### MDN — Introduction to web APIs
- API là "constructs made available in programming languages to allow developers to create complex functionality more
  easily. They abstract more complex code away from you, providing some easier syntax to use in its place." → cảnh 03.
- Ẩn dụ của MDN: cắm thiết bị vào ổ điện là chạy; "You don't try to wire it directly into the power supply — to do so would
  be really inefficient and, if you are not an electrician, difficult and dangerous". → cảnh 04, 05.

### MDN — An overview of HTTP
- Yêu cầu do client gửi; gồm phương thức ("usually a verb like GET, POST"), đường dẫn tài nguyên. → cảnh 06.
- Câu trả lời gồm "A status code, indicating if the request was successful or not, and why" và status message; ví dụ
  "HTTP/1.1 200 OK". → cảnh 07, 08.

### Google Cloud — Use API keys
- "Publicly exposing your API keys can lead to unexpected charges on your account." → cảnh 14.
- Gửi key bằng tham số `key` trên URL "exposing your key to theft through URL scans." → cảnh 16.

### Google Cloud — Best practices for managing API keys
- "Don't include API keys in client code or commit them to code repositories" → cảnh 16.
- "Add API key restrictions to your key." / "Delete unneeded API keys…" / "Rotate your API keys periodically" → cảnh 19.

### GitHub Docs — About secret scanning
- Quét "your entire Git history on all branches of your repository for hardcoded credentials." → cảnh 17, 18.
- Kho công khai: "Secret scanning runs automatically for free." → cảnh 17.
- Gặp secret của đối tác: GitHub "notify the provider so they can take action, such as revoking the credential." → cảnh 17.

### Supabase Docs — API keys
- Publishable key "Safe to expose online…"; "it only reaches what Row Level Security allows." → cảnh 20.

## Phần là ví dụ / suy luận (không phải dữ kiện)
- App thời tiết Hà Nội, đường dẫn `/thoi-tiet?thanh-pho=hanoi`, dữ liệu `{"nhiet_do": …}` — ví dụ minh hoạ (cảnh 02, 06, 07).
- App giao đồ ăn gọi API bản đồ / thanh toán / tin nhắn (cảnh 10) — "ví dụ để dễ hình dung".
- App AI gọi API của một hãng AI (cảnh 11) — "giả sử".
- Cảnh 13: "nhiều dịch vụ, nhất là API AI, mỗi lần gọi đều có giá" — nhận định chung, không nêu giá cụ thể.
- Cảnh 15: ba chỗ hay lộ key (kho mã công khai, nhóm chat, code phía người dùng) — nhận định của Claude; "kho mã" và
  "code phía người dùng" khớp với khuyến cáo của Google.
- Cảnh 18: "xoá file rồi lưu lại là chưa đủ, vì bản lưu cũ vẫn còn key" — suy luận từ việc Git lưu lịch sử (GitHub quét
  toàn bộ lịch sử chính vì vậy).
- Ẩn dụ ổ cắm (từ MDN) + công tơ điện (của kênh), thực đơn quán ăn (của kênh).

## Cảnh author_insight (19)
Claude viết: ba thói quen (key ở file bí mật / biến môi trường và loại khỏi kho mã; gọi API tính tiền từ máy chủ; giới hạn,
xoá, đổi key định kỳ theo Google). Cảnh 20 (phân biệt khoá được phép lộ và khoá bí mật) cũng là nhận định của Claude.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật:
1. Bạn đã từng lỡ đưa key lên GitHub hay gửi trong nhóm chat chưa? Chuyện gì xảy ra sau đó?
2. Trong dự án của bạn, key được cất ở đâu?
3. Bạn từng nhận hoá đơn API bất ngờ chưa?

## Cần chọn cách đọc
`pronounce.py scan` trên cloud không có VieNeu — chạy lại ở nhà. Nên nghe kỹ: **API** ("ây pi ai" kiểu Anh hay đánh vần
"a pê i"), **API key**, **HTTP**, **GET / POST**, **MDN**, **Mozilla**, **Google Cloud**, **GitHub**, **Supabase**.

## Nguồn
- https://developer.mozilla.org/en-US/docs/Learn_web_development/Extensions/Client-side_APIs/Introduction
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Overview
- https://docs.cloud.google.com/docs/authentication/api-keys-use
- https://docs.cloud.google.com/docs/authentication/api-keys-best-practices
- https://docs.github.com/en/code-security/secret-scanning/introduction/about-secret-scanning
- https://supabase.com/docs/guides/api/api-keys
