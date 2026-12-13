# Ghi chú nghiên cứu — Context engineering: kỹ năng thay thế prompt engineering 2026

## Dữ kiện đã kiểm chứng (mỗi dòng → nguồn)

- **Định nghĩa context engineering (Anthropic):** "tập hợp các chiến lược để tuyển chọn và duy trì
  bộ token (thông tin) tối ưu trong lúc model suy luận, gồm cả thông tin đến từ ngoài phần prompt."
  → [Anthropic]
- **Định nghĩa prompt engineering (Anthropic):** "cách viết và sắp xếp chỉ dẫn cho LLM để có kết quả tốt",
  chủ yếu xoay quanh system prompt. → [Anthropic]
- **Phân biệt cốt lõi:** prompt engineering là *một việc rời* — viết chỉ dẫn hiệu quả; context engineering là
  *quá trình lặp lại* — mỗi lần model chạy lại phải quyết định đưa thông tin gì vào. → [Anthropic]
- **Các thành phần của context (Anthropic):** system prompt · tools (định nghĩa công cụ) · examples (few-shot) ·
  message history (lịch sử hội thoại) · retrieved data (tài liệu truy xuất). → [Anthropic]
- **Context rot:** "khi số token trong cửa sổ ngữ cảnh tăng, khả năng model nhớ/truy xuất chính xác thông tin
  trong đó giảm đi." → [Anthropic]
- **Attention budget (ngân sách chú ý):** LLM có "ngân sách chú ý" giống trí nhớ làm việc của người, cạn dần theo
  mỗi token mới. Nguyên nhân từ kiến trúc transformer: quan hệ từng-cặp-token tăng theo bình phương (n²) nên khi
  chuỗi dài ra, chú ý bị kéo giãn. → [Anthropic]
- **Kỹ thuật Anthropic khuyên:**
  - *Compaction (nén):* tóm tắt lịch sử hội thoại để "làm mới" cửa sổ, giữ lại chi tiết quan trọng (quyết định
    kiến trúc, bug chưa xong). → [Anthropic]
  - *Structured note-taking (ghi chú ngoài):* agent giữ bộ nhớ ngoài (vd file NOTES.md) để lấy lại sau. → [Anthropic]
  - *Sub-agent (chia agent con):* agent chuyên biệt lo một việc hẹp rồi trả về bản tóm tắt gọn cho agent chính.
    → [Anthropic]
  - *Just-in-time retrieval (nạp đúng lúc):* nạp dữ liệu lúc chạy bằng "mã định danh nhẹ" thay vì nạp sẵn tất cả.
    → [Anthropic]
- **Prompt = "how you ask"; context = "what AI knows when you ask":** prompt tối ưu *cách hỏi* (few-shot,
  chain-of-thought, gán vai); context tuyển chọn *toàn bộ môi trường thông tin* (dữ liệu, bộ nhớ, công cụ,
  tài liệu truy xuất) mà model thấy lúc suy luận. → [Decodo]
- **Năm thành phần của context (Decodo):** (1) system instructions — vai, mục tiêu, ràng buộc; (2) conversation
  & task state — lịch sử chat + tiến độ; (3) retrieved documents — tài liệu lấy động; (4) tool outputs — kết quả
  code/API; (5) persistent memory — ghi nhớ xuyên phiên. → [Decodo]
- **Ví dụ thực tế (Decodo):** hỏi trợ lý "Gói Pro có đổi gì không?" — nếu chỉ dựa prompt, model trả lời cũ vì
  dữ liệu huấn luyện có trước lần đổi giá. Thêm truy xuất tài liệu sản phẩm hiện tại → cùng câu hỏi đó trả lời
  đúng, có trích nguồn. → [Decodo]
- **Vì sao prompt "khéo" không cứu được:** prompt coi cửa sổ ngữ cảnh là có sẵn; context engineering chủ động
  tuyển chọn nó. Prompt hay cỡ nào cũng không bù được thông tin bị thiếu — chỉ truy xuất, công cụ và bộ nhớ
  đúng mới bù được. → [Decodo]
- **Ba giới hạn của prompt engineering (Decodo):** (1) không phải mọi thứ liên quan đều nhét vừa một prompt;
  (2) các lượt gọi không thực sự độc lập nếu không có quản lý trạng thái bên ngoài; (3) con người không thể tự tay
  cấp ngữ cảnh mỗi lần. → [Decodo]
- **Bốn kiểu agent "hỏng" vì ngữ cảnh, không phải vì câu chữ (Neo4j):** (1) *thiếu thông tin* — model không có
  dữ kiện cần cho bước tiếp theo; (2) *mất liền mạch* — quên chi tiết cũ giữa quy trình dài; (3) *rối công cụ* —
  chỉ dẫn bị chôn trong nhiễu nên gọi tool sai; (4) *context rot* — thông tin lộn xộn làm nghẽn cửa sổ, chú ý
  loãng, độ chính xác tụt. → [Neo4j]
- **Câu chốt (Neo4j):** "Prompt engineering coi ngữ cảnh là tĩnh, nhưng agent chỉ chạy đáng tin khi ngữ cảnh của
  nó bắt kịp các quyết định mà nó đưa ra." → [Neo4j]
- **Bối cảnh thời điểm:** cụm từ "context engineering" nổi lên giữa 2025, được xem là bước kế thừa của prompt
  engineering; tới 2026 thành kỹ năng chính khi agent chạy theo vòng lặp. → [Neo4j], [Decodo]

## Con số dùng trong video (đều có nguồn, không bịa)

- Quan hệ token tăng theo bình phương n² (transformer) → [Anthropic]. Trong lời đọc nói "theo cấp số nhân/bình
  phương" ở mức khái niệm, không khẳng định con số cụ thể nào khác.
- KHÔNG dùng con số "cắt 80%" từ tiêu đề bài bosio.digital — không mở được/không kiểm chứng, nên bỏ.

## Nguồn

1. Anthropic — *Effective context engineering for AI agents*
   https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
2. Neo4j — *Context Engineering vs Prompt Engineering*
   https://neo4j.com/blog/agentic-ai/context-engineering-vs-prompt-engineering/
3. Decodo — *Context Engineering vs. Prompt Engineering*
   https://decodo.com/blog/context-engineering-vs-prompt-engineering

## Cảnh author_insight (18)

**Do Claude viết** (nhận định có cơ sở từ nguồn, KHÔNG phải trải nghiệm thật của chủ kênh). Nội dung: sai lầm hay
gặp là cứ dán thêm thật nhiều tài liệu khi đầu ra kém, trong khi nên *sửa ngữ cảnh* (thêm đúng cái thiếu, bỏ cái
thừa) thay vì chỉnh câu hỏi; cách chẩn đoán "AI thiếu gì để làm bước này" trước khi viết lại prompt.

Gợi ý câu hỏi để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Có lần nào bạn sửa được đầu ra kém chỉ bằng cách thêm/bớt tài liệu (ngữ cảnh) mà không đụng tới câu hỏi không?
   Cụ thể bạn đã thêm gì, bỏ gì?
2. Bạn từng gặp agent/chatbot gọi sai công cụ hay quên mất yêu cầu giữa chừng chưa? Hồi đó bạn xử lý thế nào?
3. Khi đầu ra sai, bạn hay nghĩ "đổi cách hỏi" hay "đổi thứ mình đưa vào"? Điều gì khiến bạn đổi thói quen đó?
