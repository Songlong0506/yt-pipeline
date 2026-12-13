# Ghi chú nghiên cứu — AI agent 'nhớ' bằng cách nào?

Chủ đề do chủ kênh chọn (từ 💡 Ý tưởng). Nối tiếp tập **token/context** nhưng trả lời câu hỏi KHÁC:
làm sao agent nhớ **xuyên phiên**, không phải giới hạn trong một lần gọi.

## Dữ kiện đã kiểm chứng (dùng trong kịch bản) + nguồn

- **Bộ nhớ ngắn hạn = chính cửa sổ ngữ cảnh của phiên.** Gồm lời hướng dẫn hệ thống, lịch sử hội thoại
  trong phiên, và định nghĩa các công cụ. Nhanh nhưng tạm thời, phải dựng lại cho mỗi lần gọi model.
  → Phil Schmid, *Memory in Agents* ("short-term memory is the context window itself… reconstructed for each LLM call").
- **Hết phiên là quên.** Model không tự giữ lại gì giữa các lần gọi; mỗi phiên mới bắt đầu lại từ đầu.
  → Mem0 ("disappears once that interaction ends"); Phil Schmid.
- **Bộ nhớ dài hạn = kho lưu bên ngoài model** (cơ sở dữ liệu / vector store / knowledge graph), tồn tại
  xuyên phiên và theo thời gian. "True personalization and 'learning' happens" ở lớp này.
  → Phil Schmid; Mem0 ("persists across sessions and time, typically stored in databases, knowledge graphs, or vector embeddings").
- **Hai chiều của bộ nhớ:**
  - *Write path (ghi vào):* trích những mẩu đáng giữ từ hội thoại, gắn nhãn mô tả (metadata), cất vào kho,
    xử lý trùng lặp (dedupe) — không giữ nguyên cả đoạn chat.
  - *Read path (đọc ra):* lúc suy luận, tìm trong kho theo độ liên quan, xếp hạng, chèn vài kết quả tốt nhất vào prompt.
  → Mem0 ("Write path… Read path… ranks candidates, and injects top results into the prompt").
- **Ba loại bộ nhớ dài hạn** (mượn ý trí nhớ người):
  - *Semantic (dữ kiện/sự thật):* ví dụ "user prefers Python over JavaScript".
  - *Episodic (trải nghiệm):* chuyện đã xảy ra, theo thứ tự, kèm kết quả — như ví dụ mẫu có thật.
  - *Procedural (quy trình):* quy tắc đã thành nếp, ví dụ "always run tests before suggesting deploy".
  → Phil Schmid; Mem0; LangChain *Memory overview* (semantic/episodic/procedural).
- **Cửa sổ to hơn không thay được bộ nhớ.** "more tokens = higher cost and latency"; nhồi quá nhiều thì model
  "starts losing track of what matters in all that noise". Memory giúp chi phí tăng theo *độ liên quan*
  chứ không theo độ dài hội thoại.
  → Mem0.
- **Lạc ở giữa (lost in the middle):** model nhớ tốt ở đầu và cuối ngữ cảnh, tụt ở khúc giữa — đã nói kỹ ở
  tập token/context. Dùng lại làm một trong ba lý do "đừng nhồi hết vào context".
  → Liu et al. (2023), *Lost in the Middle* (arXiv 2307.03172).
- **Ba vấn đề của bộ nhớ dài hạn:** (1) Relevance — lấy nhầm mẩu không liên quan làm giảm chất lượng;
  (2) Memory bloat — lưu tất cả khiến thứ hữu ích khó tìm và tốn công tìm hơn; (3) Need to forget — thông tin
  cũ thành không đáng tin, cần chiến lược xoá/cập nhật.
  → Phil Schmid ("Relevance Problem… Memory Bloat… Need to Forget").

## Ẩn dụ hình ảnh chủ đạo
Bàn làm việc nhỏ (ngắn hạn) chứa vài tờ giấy phiên này; tủ hồ sơ (dài hạn) đứng bên ngoài; khi gặp việc liên quan,
đúng một hồ sơ được rút ra đặt lên bàn rồi agent mới trả lời.

## Cảnh author_insight (18)
Do **Claude viết** ở dạng nhận định/lời khuyên có cơ sở (chọn lưu gì vào bộ nhớ dài hạn; cái giá khi nhồi quá nhiều
vào context; thông tin cũ cần cập nhật/xoá). Không kể ngôi thứ nhất, không bịa số liệu.
Gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Khi tự làm bộ nhớ cho agent/chatbot, bạn đã từng lưu "cho chắc" rồi hối hận vì kho đầy rác chưa? Ví dụ cụ thể?
2. Có lần nào agent trả lời sai vì lôi ra một mẩu ký ức cũ/đã lỗi thời không?
3. Bạn đặt ra quy tắc gì để quyết định "cái này đáng lưu dài hạn" vs "chỉ cần trong phiên"?

## Nguồn
1. Phil Schmid — *Memory in Agents* — https://www.philschmid.de/memory-in-agents
2. Mem0 — *Memory in Agents: What, Why and How* — https://mem0.ai/blog/memory-in-agents-what-why-and-how
3. LangChain — *Memory overview* (docs) — https://docs.langchain.com/oss/python/concepts/memory
4. Liu et al. (2023) — *Lost in the Middle* — https://arxiv.org/abs/2307.03172
