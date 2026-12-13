# Ghi chú nghiên cứu — AI agent khác chatbot ở điểm nào? Cái vòng lặp quyết định

## Dữ kiện đã kiểm chứng

- **Chatbot = vào chữ → ra chữ, một nhịp rồi dừng.** Chatbot nhận đầu vào và trả về văn bản, không trực tiếp
  thực hiện hành động bên ngoài. "Nó có thể nói cho bạn cách làm, chứ không tự đi làm." — Redis blog; urbantechdaily.
- **Agent = LLM + công cụ + VÒNG LẶP.** Agent "lập luận về mục tiêu, gọi công cụ bên ngoài, quan sát kết quả,
  lập lại kế hoạch dựa trên điều vừa học, và tiếp tục cho tới khi xong việc." — Redis blog.
- **Định nghĩa vòng lặp (urbantechdaily):** "làm một hành động, quan sát kết quả, rồi quyết định làm gì tiếp theo
  dựa trên kết quả đó." Đây là điểm khác cốt lõi so với chatbot.
- **Anthropic — định nghĩa agent vs workflow:**
  - Workflow: "hệ thống nơi LLM và công cụ được điều phối theo những đường code định sẵn."
  - Agent: "hệ thống nơi LLM tự điều khiển tiến trình và việc dùng công cụ của chính nó, giữ quyền kiểm soát cách
    hoàn thành nhiệm vụ."
  - Đặc trưng agent: "LLM dùng công cụ dựa trên phản hồi từ môi trường, trong một vòng lặp."
  - Nguồn: https://www.anthropic.com/engineering/building-effective-agents
- **Mẫu ReAct (Reasoning + Acting):** LLM đan xen suy luận và hành động. Mỗi vòng: (1) phân tích mục tiêu + lịch sử,
  lập kế hoạch bước tiếp; (2) chọn công cụ + nhập liệu; (3) framework chạy công cụ, trả kết quả để LLM quyết định
  tiếp. — Redis blog, dẫn paper ReAct (Yao et al., 10/2022, arxiv 2210.03629).
- **Bộ nhớ:** ngắn hạn giữ trạng thái qua các bước trong một phiên; dài hạn lưu hồ sơ/quy tắc/kiến thức qua nhiều
  phiên. Chatbot thường "phạm vi phiên" — không tự mang trạng thái giữa các phiên nếu không có lớp bộ nhớ ngoài.
  — Redis blog. (Lưu ý: bộ nhớ dài hạn là chủ đề của tập [[agent-memory]], tập này chỉ nhắc một nhịp.)
- **Agent có "tác dụng phụ" (side effect):** agent đọc/ghi vào hệ thống bên ngoài, không chỉ nói về việc làm.
  Rủi ro: hành động không thể hoàn tác → cần người kiểm duyệt với việc rủi ro cao (huỷ đơn, hoàn tiền, thanh toán).
  — Redis blog; urbantechdaily.
- **Vòng lặp cho phép xoay sở khi lỗi (error recovery):** "An agent keeps going, chains steps together, and can
  recover when something fails." Vì agent quan sát kết quả mỗi bước, một bước lỗi làm nó đổi hướng (vd báo người
  dùng) thay vì mù quáng đi tiếp. — WebSearch (eesel/make.com agent loop), khớp mô tả loop của Redis/urbantechdaily.
- **Khi nào dùng chatbot vs agent (Redis bảng tổng hợp):**
  - Chatbot hợp khi: tra cứu thông tin, trả lời câu lặp đi lặp lại, dẫn người dùng theo cây quyết định định sẵn;
    đầu ra chỉ-đọc, đường đi đoán trước được, một lần suy luận là xong.
  - Agent xứng đáng khi: bài toán mở, không hardcode được một đường cố định; thao tác trên nhiều hệ thống;
    số bước không biết trước.
- **Chi phí/độ trễ (Redis, dẫn benchmark arxiv 2506.04301):** trong một benchmark thông lượng, chatbot chuẩn đạt
  tới ~6,4 truy vấn/giây, còn agent ReAct chỉ 1,2–2,6 truy vấn/giây. Lập luận nhiều bước làm giảm thông lượng.
  (Dùng để minh hoạ "agent chậm và tốn hơn", không cần đọc chính xác con số lên hình.)
- **Anthropic — khi KHÔNG nên dùng agent:** "Hãy bắt đầu với prompt đơn giản, tối ưu bằng đánh giá kỹ, và chỉ thêm
  hệ agent nhiều bước khi giải pháp đơn giản không đủ." "Agent đánh đổi độ trễ và chi phí để lấy hiệu năng tốt hơn
  — hãy cân nhắc khi nào đánh đổi đó hợp lý." Rủi ro agent: chi phí cao hơn, lỗi dồn toa (compounding errors).
- **Ví dụ chăm sóc khách hàng (urbantechdaily):** chatbot *đọc* chính sách đổi trả; agent *tự tra đơn hàng, xử lý
  đổi trả, cập nhật tài khoản* qua quyền truy cập hệ thống thật. → dùng làm ẩn dụ chủ đạo: "đọc chính sách" vs
  "tự tạo nhãn đổi trả".

## Ranh giới với các tập khác (theo yêu cầu chủ kênh)
- KHÁC tập multi-agent [[multi-agent-vo]]: tập đó nói vì sao *đội nhiều* agent vỡ. Tập này: một agent ĐƠN.
- KHÁC tập MCP [[mcp-usbc]]: MCP chỉ là chuẩn CẮM công cụ vào. Tập này: định nghĩa agent ở cái VÒNG LẶP hành động,
  không nói về giao thức kết nối.
- Bộ nhớ dài hạn có tập riêng [[agent-memory]] → ở đây chỉ nhắc một nhịp, không đào sâu.

## Nguồn
1. Redis — "AI agent vs chatbot: Key differences explained" (2026-05): https://redis.io/blog/ai-agent-vs-chatbot/
2. UrbanTechDaily — "AI agents vs chatbots 2026": https://urbantechdaily.com/ai-agents-vs-chatbots-2026
3. Anthropic — "Building effective agents": https://www.anthropic.com/engineering/building-effective-agents
4. Yao et al. (2022) — "ReAct: Synergizing Reasoning and Acting in Language Models": https://arxiv.org/abs/2210.03629

- **Vùng ở giữa — "trợ lý" (assistant/copilot):** không chỉ trắng-đen. Nhiều hệ thực tế nằm giữa: trợ lý lập
  trình trong IDE (gợi ý/refactor, lập trình viên duyệt từng bước), copilot soạn email/tài liệu (soạn nháp để
  người xem lại). Chúng chạy vòng lặp nhưng người duyệt mỗi bước. Mức tự chủ là một dải, không phải công tắc.
  — Redis blog ("AI assistants in production"). → cảnh 14.

## Cảnh author_insight (16)
**Claude viết** (nhận định có cơ sở từ Anthropic "building effective agents" + bảng Redis, KHÔNG phải trải nghiệm
thật của chủ kênh). Ý chính: nhiều việc tưởng cần agent nhưng chatbot + vài luật đơn giản (hoặc một lần gọi LLM
có tra cứu) là đủ — vì agent đánh đổi độ trễ, chi phí và rủi ro lỗi dồn toa. Chỉ dùng vòng lặp agent khi đường đi
không đoán trước được. Và ngược lại: việc nhiều bước, đụng nhiều hệ thống, số bước không biết trước thì chatbot
bó tay, phải cần agent.

Gợi ý câu hỏi để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Có dự án nào bạn (hoặc đội) định làm agent nhưng cuối cùng chatbot + if/else là đủ, tiết kiệm được gì?
2. Có việc nào tưởng đơn giản mà hoá ra phải cần vòng lặp agent vì số bước không đoán trước?
3. Lần nào agent "tự tung tự tác" làm hỏng việc (lỗi dồn toa) khiến bạn phải thêm chốt duyệt của người?
