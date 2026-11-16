# Ghi chú nghiên cứu — Workflow hay AI agent? n8n tự động hoá khác agent ở chỗ nào

Viết nháp trên Claude Code cloud ngày 16/11/2026 (không có người, chủ đề #2 trong `ideas/suggestions.json`).
Khác tập đã chọn "AI agent khác chatbot ở điểm nào?" (vòng lặp của agent so với chatbot trả lời một lần): tập này so
**workflow** với **agent** — hai thứ hay bị gọi chung là "agent" trong các video kéo thả n8n.

## Dữ kiện đã kiểm chứng (có nguồn)

### Anthropic — Building effective agents
- Workflow: "systems where LLMs and tools are orchestrated through predefined code paths." → cảnh 06.
- Agent: "systems where LLMs dynamically direct their own processes and tool usage, maintaining control over how they
  accomplish tasks." → cảnh 11.
- "They are typically just LLMs using tools based on environmental feedback in a loop." → cảnh 12.
- "Agentic systems often trade latency and cost for better task performance" → cảnh 03.
- Các kiểu workflow được liệt kê: prompt chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer.
  → cảnh 07 (nối chuỗi), 08 (rẽ nhánh), 10 (ba kiểu còn lại).
- Ví dụ của bài: prompt chaining — "Generating Marketing copy, then translating it into a different language" (cảnh 07);
  routing — "Directing different types of customer service queries" (cảnh 08; các loại "hỏi giá / đổi trả / báo lỗi" là
  ví dụ minh hoạ của kênh).
- "Agents can be used for open-ended problems where it's difficult or impossible to predict the required number of steps"
  → cảnh 15.
- Lời khuyên: tìm "the simplest solution possible, and only increasing complexity when needed"; nhiều ứng dụng chỉ cần
  tối ưu một lần gọi model với retrieval và ví dụ trong ngữ cảnh. → cảnh 19.
- "The autonomous nature of agents means higher costs, and the potential for compounding errors." /
  "We recommend extensive testing in sandboxed environments, along with the appropriate guardrails." → cảnh 20.
- Framework "often create extra layers of abstraction that can obscure the underlying prompts" → cảnh 23.

### n8n Docs
- Workflows: "A workflow is a collection of nodes connected together to automate a process." / "Workflows begin execution
  when a trigger condition occurs and execute sequentially…" → cảnh 04.
- Understand agents: "One way to think of an agent is as a chain that knows how to make decisions." / "an agent uses a
  language model to determine which actions to take." → cảnh 11.
- Một lượt chạy của agent: "it may do an initial setup, followed by a run to call a tool, then another run to evaluate the
  tool response and respond to the user." → cảnh 14.
- Advanced AI: n8n cho thêm công cụ (tools) và bộ nhớ (memory) vào workflow AI; có nút AI Agent. → cảnh 14, 18.

## Phần là ví dụ minh hoạ (không phải dữ kiện)
- Tiệm bánh nhận đơn qua form (cảnh 05, 17, 21) — "giả sử", có chip "ví dụ giả sử".
- Khách hỏi "đơn hàng của tôi đâu" và agent tra đơn → vận chuyển (cảnh 13, 15) — "giả sử".
- Ẩn dụ đường ray (workflow) và xe có tài xế (agent) — ẩn dụ của kênh.
- "Phép thử: ai quyết bước tiếp theo?" (cảnh 16) — cách diễn đạt của kênh, rút từ định nghĩa của Anthropic.

## Cảnh author_insight (22)
Claude viết: sai lầm hay gặp là biến mọi thứ thành agent; mẹo vẽ quy trình ra giấy trước; khi dùng agent thì chỉ trao
công cụ cần thiết và đặt bước người duyệt trước việc không quay lại được. Dựa trên lời khuyên "đơn giản trước",
"sandbox + guardrails" của Anthropic — không phải trải nghiệm cá nhân.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật:
1. Bạn đã tự động hoá quy trình nào bằng n8n / Make? Nó là workflow hay agent theo phép thử trong video?
2. Có lần nào bạn dựng agent rồi thấy một workflow đơn giản là đủ (hoặc ngược lại) không?
3. Bạn đặt bước người duyệt ở đâu khi để AI tự làm việc?

## Cần chọn cách đọc
`pronounce.py scan` trên cloud không có VieNeu — chạy lại ở nhà. Nên nghe kỹ: **n8n** (phương án: "n-eight-n" kiểu Anh, "en tám en"), **workflow**, **framework**, **Anthropic**.

## Nguồn
- https://www.anthropic.com/engineering/building-effective-agents
- https://docs.n8n.io/workflows/
- https://docs.n8n.io/advanced-ai/examples/understand-agents/
- https://docs.n8n.io/advanced-ai/
