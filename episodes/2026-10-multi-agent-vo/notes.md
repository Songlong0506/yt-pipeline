# Ghi chú nghiên cứu — Vì sao đội nhiều AI agent hay 'vỡ' — và cách giữ cho nó tỉnh

Chủ đề do chủ kênh chọn (ideas/topics.json → chosen). Góc nhìn: thủ phạm thật là **ngữ cảnh (context)**,
không phải câu lệnh. Các kiểu hỏng: nhiễm độc ngữ cảnh, quá nhiều công cụ, "lạc ở giữa"; và vì sao thêm
agent lại nhân lỗi lên.

## Dữ kiện đã kiểm chứng (mỗi dòng → nguồn)

- **"Context engineering" ≠ "prompt engineering".** Prompt engineering tối ưu một câu lệnh lúc thiết kế;
  context engineering tối ưu *toàn bộ* token nạp vào model mỗi lượt: system prompt, câu hỏi, dữ liệu truy xuất,
  lịch sử hội thoại, định nghĩa công cụ, kết quả công cụ, bộ nhớ. → [Sourcegraph]
- **Model KHÔNG đọc ngữ cảnh đều nhau.** Hiệu năng giảm dần khi input dài ra. → [Sourcegraph]
- **"Lost in the middle" (lạc ở giữa).** Model dùng thông tin tốt nhất khi nó nằm ở ĐẦU hoặc CUỐI ngữ cảnh,
  và tệ hẳn đi khi thông tin quan trọng nằm ở GIỮA. Cửa sổ ngữ cảnh to hơn "chỉ cho bạn thêm phần giữa"
  ("give you more middle"). → [Sourcegraph], gốc: Liu et al. "Lost in the Middle" (arXiv 2307.03172)
- **Chất lượng tụt sớm hơn giới hạn rất nhiều.** Một nghiên cứu của Databricks thấy độ chính xác của model
  bắt đầu giảm quanh mốc ~32.000 token — lâu trước khi chạm trần hàng triệu token. → [Firecrawl]
- **Bốn kiểu hỏng của ngữ cảnh** (gốc do Drew Breunig hệ thống hoá):
  1. **Nhiễm độc ngữ cảnh (poisoning):** một thông tin sai/ảo lọt vào ngữ cảnh rồi bị tham chiếu lặp đi lặp lại.
     Ví dụ: khi Gemini 2.5 chơi Pokémon, một mục tiêu sai bị ghi vào "việc cần làm" và model mắc kẹt, loay hoay
     hàng giờ không thoát ra được. → [Breunig], [Firecrawl]
  2. **Phân tâm (distraction):** ngữ cảnh phình to tới mức model chỉ chăm chăm vào lịch sử, quên cả những gì
     đã học lúc huấn luyện. → [Breunig], [Firecrawl]
  3. **Rối (confusion):** thông tin thừa/không liên quan trong cửa sổ làm câu trả lời kém đi — model cố dùng
     *mọi thứ* được đưa, kể cả khi điều đó hại cho việc. Model trả lời KÉM đi khi có nhiều công cụ hơn. → [Breunig], [Firecrawl]
  4. **Xung đột (clash):** các phần ngữ cảnh mâu thuẫn nhau, không có "trọng tài" để phân xử. → [Breunig], [Firecrawl]
- **Quá nhiều công cụ (tool-set bloat):** nhiều công cụ chồng chéo khiến model chọn nhầm; "models perform worse
  with more tools available". Cách chữa không phải cửa sổ to hơn mà là *tuyển chọn*: ít token nhưng tín hiệu cao,
  đặt thông tin quan trọng ở đầu/cuối, nạp đúng lúc cần (just-in-time) thay vì nhồi sẵn tất cả. → [Sourcegraph], [Firecrawl]
- **Vì sao thêm agent lại NHÂN lỗi lên (Cognition / Devin):**
  - Hai nguyên tắc để agent chạy ổn: (1) **chia sẻ ngữ cảnh** — chia sẻ cả *vết làm việc đầy đủ* (full trace),
    không chỉ vài tin nhắn lẻ; (2) **mỗi hành động mang theo một quyết định ngầm**, các quyết định mâu thuẫn
    nhau → kết quả hỏng. → [Cognition]
  - Khi subagent chỉ nhận một bản tóm tắt hoặc một câu mô tả việc con, nó thiếu ngữ cảnh của các quyết định
    phía trên → hiểu sai việc, cho ra kết quả không khớp với tổng thể. → [Cognition]
  - Năm 2025, cho nhiều agent cộng tác chỉ tạo ra hệ *mong manh*: việc ra quyết định bị phân tán, ngữ cảnh
    không chia sẻ đủ kỹ giữa các agent. → [Cognition]
  - Khuyến nghị mặc định: **một agent tuyến tính, đơn luồng** — một mạch ngữ cảnh liên tục, chạy tuần tự,
    không bị chẻ ngữ cảnh nên không có vấn đề phối hợp. Cách này đi xa hơn phần lớn người ta tưởng. → [Cognition]

## Ẩn dụ hình ảnh dùng trong tập
- Cửa sổ ngữ cảnh = một thanh dung lượng/cái cốc đầy dần rồi tràn; vùng giữa bị mờ ("lạc ở giữa").
- Nhiễm độc = một giọt mực đỏ (thông tin sai) rơi vào cốc rồi loang ra mọi câu trả lời sau.
- Thêm agent nhân lỗi = domino: một lỗi nhỏ ở agent đầu đổ sang các agent sau; nhiều agent chuyền việc rồi lệch pha.
- Quá nhiều công cụ = bảng điều khiển đầy nút, model lưỡng lự không biết bấm nút nào.

## Cảnh author_insight (08)
**Do Claude viết** (nhận định có cơ sở từ nguồn, KHÔNG phải trải nghiệm thật). Nội dung: trước khi thêm agent,
hãy thu gọn ngữ cảnh và bớt công cụ; nếu một agent đã loạn vì ngữ cảnh thì nhân lên nhiều agent chỉ loạn hơn;
mặc định nên bắt đầu bằng một agent đơn luồng, chỉ tách việc khi việc con thật sự độc lập và có thể kiểm chứng riêng.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật:
1. Bạn từng ghép mấy agent cho việc gì, và nó "vỡ" ở bước nào (chuyền việc? tóm tắt? công cụ trùng)?
2. Mẹo nào thực sự cứu được — thu gọn ngữ cảnh, bớt công cụ, hay gộp lại thành một agent?
3. Có lần nào thêm agent lại khiến mọi thứ tệ hơn rõ rệt không? Kể con số/tình huống cụ thể nếu nhớ.

## Nguồn
- [Sourcegraph] Context engineering — https://sourcegraph.com/blog/context-engineering
- [Firecrawl] Agentic AI trends — https://www.firecrawl.dev/blog/agentic-ai-trends
- [Breunig] How Long Contexts Fail — https://www.dbreunig.com/2025/06/22/how-contexts-fail-and-how-to-fix-them.html
- [Cognition] Don't Build Multi-Agents — https://cognition.com/blog/dont-build-multi-agents
- (gốc "Lost in the Middle") Liu et al. 2023 — https://arxiv.org/abs/2307.03172
