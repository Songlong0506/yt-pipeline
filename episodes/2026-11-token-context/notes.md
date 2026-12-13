# Ghi chú nghiên cứu — Token là gì & vì sao AI "quên" khúc giữa

## Góc nhìn của tập
Gộp hai thứ người xem hay nhầm: **token** (đơn vị AI đọc & tính tiền) và **cửa sổ ngữ cảnh**
(giới hạn token của một lần gọi). Thông điệp chính: cửa sổ **to hơn không có nghĩa là nhớ tốt hơn**
("lạc ở giữa"). Thêm một lát cắt riêng cho người Việt: tiếng Việt tốn nhiều token hơn tiếng Anh → đắt hơn.

## Dữ kiện đã kiểm chứng (kèm nguồn)
- Token là đơn vị văn bản sau khi được cắt nhỏ; model không đọc theo từ hay chữ cái mà theo **subword**
  (mảnh từ): từ quen giữ nguyên, từ hiếm bị tách thành nhiều mảnh. — hướng dẫn tokenization (devxbhuvn; Microsoft Learn "Understanding tokens").
- Quy ước ước lượng của lập trình viên: tiếng Anh ~**4 ký tự ≈ 1 token**, ~**0,75 từ ≈ 1 token**. — nguồn tokenization như trên.
- **Tiếng Việt tốn nhiều token hơn tiếng Anh**: trên tokenizer kiểu GPT-2/RoBERTa tới ~**4,54×**;
  tokenizer đa ngữ hiện đại vẫn làm phồng ~**1,4–3,7×** tuỳ dòng model. → trong tập nói "gấp hai, ba lần, thậm chí hơn".
  — "Egalitarian Language Representation in Language Models: It All Begins with Tokenizers" (arXiv 2409.11501); GreenNode blog.
- Dịch vụ AI **tính phí theo token**, tách **token vào** (prompt) và **token ra** (sinh ra); token ra thường đắt hơn vài lần.
  Tháng 10/2026, giá trung vị khoảng **0,75 USD / 1 triệu token vào** và **3 USD / 1 triệu token ra** (≈ gấp 4×); chênh lệch giữa các model tới >600×.
  — tổng hợp bảng giá 2026 (morphllm, benchlm). Trong tập chỉ nói "mỗi triệu token", "đắt gấp vài lần" cho khỏi lỗi thời.
- **Cửa sổ ngữ cảnh** = số token tối đa xử lý trong một lần gọi, **gồm cả input lẫn output**; vượt quá thì phần cũ bị cắt.
  Năm 2026: nhiều model ở mức **200 nghìn**, một số lên **1 triệu**, có loại tới **2 triệu** token. — các bảng so sánh context window 2026.
- API thường **không giữ trạng thái**: giữa các lượt chat, toàn bộ hội thoại được **gửi lại từ đầu** mỗi lần → chat càng dài càng tốn token và dễ chạm trần. — kiến thức nền về API LLM.
- **"Lost in the middle" (Liu et al., 2023)**: đặt tài liệu chứa câu trả lời ở nhiều vị trí khác nhau trong ngữ cảnh.
  Hiệu năng **cao nhất khi thông tin ở đầu/cuối**, **tụt mạnh khi ở giữa** → đường cong **hình chữ U** (primacy + recency bias).
  Xuất hiện ở mọi model thử nghiệm (GPT-3.5, Claude, MPT, Longchat); **model cửa sổ dài cũng không thoát**. — arXiv 2307.03172.

## Lưu ý minh hoạ
- Chuỗi số/token trên màn hình, cỡ cửa sổ "cả cuốn sách", các mức giá cụ thể: chỉ là **ví dụ minh hoạ**, không phải số đo thật của một model cụ thể.
- Con số "gấp 2–3 lần" cho tiếng Việt là khoảng ước lượng từ nguồn, không phải phép đo trên một tập văn bản cố định.

## Cảnh author_insight (20)
**Claude viết** (nhận định có cơ sở từ "lost in the middle", chưa phải trải nghiệm thật của chủ kênh).
Nội dung: đừng nhồi hết ngữ cảnh rồi tin AI đọc hết; đặt thông tin quan trọng ở đầu/cuối; cắt bớt tài liệu loãng; nhắc lại yêu cầu ngay trước câu hỏi.
Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
- Lần nào bạn nhét nhiều ngữ cảnh mà AI vẫn bỏ sót? Nó sót cái gì, nằm ở đâu trong prompt?
- Bạn đổi cách sắp xếp (đưa phần quan trọng lên đầu/xuống cuối) rồi kết quả tốt lên ra sao?
- Mẹo nào bạn hay dùng để giữ prompt gọn mà vẫn đủ ngữ cảnh?

## Nguồn
- Liu et al. (2023) — Lost in the Middle: How Language Models Use Long Contexts: https://arxiv.org/abs/2307.03172
- Egalitarian Language Representation in Language Models: It All Begins with Tokenizers (arXiv 2409.11501): https://arxiv.org/abs/2409.11501
- Context, Tokens and Context Windows — A Developer's Guide (devxbhuvn): https://medium.com/@devxbhuvn/context-tokens-and-context-windows-a-developers-guide-to-how-ai-models-understand-your-code-f0ce20583bff
- AI Context Window Explained — Why 1 Million Tokens Matters (lumichats): https://lumichats.com/blog/ai-context-window-explained-why-1-million-tokens-matters-2026
