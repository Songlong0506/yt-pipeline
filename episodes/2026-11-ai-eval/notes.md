# Ghi chú nghiên cứu — Làm sao biết AI của bạn chạy đúng? Chuyện 'eval'

## Dữ kiện đã kiểm chứng (mỗi dữ kiện kèm nguồn)

- **Eval (đánh giá) là gì**: đo xem AI có cho ra kết quả "đúng, bám nguồn, đầy đủ, an toàn" cho một
  tác vụ cụ thể hay không — thay cảm nhận chủ quan bằng điểm số lặp lại được, so sánh được giữa các
  phiên bản. [Nguồn: testmuai]
- **Phân biệt "model eval" vs "system eval"**: model eval chấm model gốc trên benchmark công khai (để
  chọn nhà cung cấp); system eval chấm cả hệ thống của bạn (prompt + truy xuất + công cụ + rào chắn) để
  quyết định có "lên thật" không. Chỉ system eval mới chặn được việc deploy lỗi. [Nguồn: testmuai]
- **Vì sao "thử vài câu thấy ổn" (vibe check) không đủ**:
  - Điểm trên bảng xếp hạng "không nhìn thấy kho tài liệu của bạn, nên không biết câu trả lời có bám đúng
    tài liệu hay không". [Nguồn: testmuai]
  - Chất lượng thật phụ thuộc prompt, lớp truy xuất, chính sách riêng — benchmark công khai không đo. [Nguồn: testmuai]
- **Bộ test / golden dataset (bộ câu hỏi mẫu + đáp án)**:
  - Bắt đầu nhỏ: 30–50 ca phủ một hành trình người dùng, chạy trong vài phút để chạy được mỗi lần commit.
    [Nguồn: testmuai]
  - Anthropic: "20–50 tác vụ đơn giản lấy từ các lỗi thật là một khởi đầu tốt", làm theo kiểu 80/20 lúc đầu.
    [Nguồn: Anthropic demystifying-evals]
  - Lấy từ dữ liệu thật (kể cả câu hỏi lỗi, lệch chủ đề), đừng bịa câu "sạch đẹp". [Nguồn: testmuai]
  - Mỗi lỗi lọt ra production biến thành một ca test chạy mãi mãi → cùng một lỗi không lọt lần hai (giống
    hồi quy / regression test). [Nguồn: testmuai]
- **Cách chấm — hai nhóm**:
  - **Chấm bằng code / so khớp đáp án (reference-based)**: Exact Match, BLEU, ROUGE, BERTScore — so với
    đáp án mẫu. Tốt cho phân loại, trích xuất, đầu ra có cấu trúc; *hỏng* với câu trả lời mở vì nhiều cách
    diễn đạt đúng khác nhau. Ví dụ của nguồn: một câu trả lời SAI lại đạt 0.917 token-F1/ROUGE-L, còn một
    câu diễn đạt lại ĐÚNG chỉ được 0.214. [Nguồn: testmuai]
  - Anthropic: ưu tiên code-based grader lúc đầu — "nhanh, rẻ, khách quan, tái lập được, dễ debug" nhưng
    "giòn với các biến thể hợp lệ". [Nguồn: Anthropic demystifying-evals]
  - **Chấm reference-free** (không cần đáp án mẫu): chấm dựa trên câu hỏi + ngữ cảnh lấy được —
    faithfulness/groundedness (bám nguồn, bắt bịa), answer relevance (trả lời có đúng câu hỏi không),
    completeness (có đầy đủ để hành động không). [Nguồn: testmuai]
- **LLM chấm bài (LLM-as-judge)**: dùng một LLM để tự động chấm đầu ra của LLM khác theo tiêu chí
  (relevance, accuracy, coherence…) — mở rộng việc chấm câu mở ra hàng nghìn ca. [Nguồn: confident-ai]
  - Ba kiểu chính: (1) chấm một đầu ra, không đáp án mẫu; (2) chấm một đầu ra có đáp án mẫu để hiệu chỉnh;
    (3) so sánh cặp (pairwise) — đưa hai câu, chọn câu tốt hơn (kiểu Chatbot Arena). [Nguồn: confident-ai]
  - "LLM judge khớp với người review khoảng 85% số lần — cao hơn mức hai người khớp nhau." [Nguồn: confident-ai]
- **Rubric (bảng tiêu chí chấm)**: Anthropic khuyên lập rubric rõ ràng, có cấu trúc để chấm *từng khía cạnh*
  của tác vụ, và chấm mỗi khía cạnh bằng một LLM-judge riêng thay vì dùng một judge chấm hết. [Nguồn: Anthropic]
  - Dùng rubric đạt/không đạt kèm ví dụ, thay vì thang điểm số (điểm số bị dồn cụm một cách giả tạo). [Nguồn: testmuai]
- **Thiên lệch của máy chấm (phải biết để phòng)**:
  - Position bias: judge so cặp thiên về câu đứng trước.
  - Verbosity bias: thích câu dài, dài dòng hơn câu gọn.
  - Self-preference: một số model thiên vị đầu ra của chính "họ hàng" mình (GPT-4 thích chính nó cao hơn ~10%).
  - Non-determinism: cùng đầu vào vẫn ra điểm khác nhau giữa các lần chạy.
  - Thang điểm quá mịn (hơn 1–5) cho kết quả tuỳ tiện. [Nguồn: confident-ai]
- **Phải kiểm 'máy chấm vs người chấm' có khớp không**:
  - testmuai: "Một máy chấm chưa từng đối chiếu với người là một ẩn số, nên hãy mang tỉ lệ khớp của nó như
    mức tin cậy gắn vào mọi con số nó báo." Chỗ người và máy bất đồng là dấu hiệu rubric còn mơ hồ.
  - Anthropic: "LLM-as-judge phải được hiệu chỉnh sát với chuyên gia người để tin rằng chênh lệch giữa người
    chấm và máy chấm là nhỏ"; nên soi các ca bất đồng, viết lại rubric mơ hồ, bắt judge chỉ ra bằng chứng
    cho phán quyết, và cố định (pin) phiên bản model/rubric/prompt của judge. [Nguồn: Anthropic, testmuai]
  - Anthropic: "Bạn sẽ không biết máy chấm có chạy tốt không trừ khi bạn đọc transcript và điểm của nhiều lần chạy."
- **G-Eval**: khung làm judge ổn định hơn bằng chuỗi suy luận (chain-of-thought): sinh các bước đánh giá từ
  tiêu chí rồi mới cho điểm. Single-output G-Eval đạt ~95.1% khớp với người, pairwise Arena G-Eval ~94.6% —
  vượt BLEU/ROUGE ở tác vụ cần hiểu ngữ nghĩa. [Nguồn: confident-ai]

## Cảnh author_insight (16)

Phần này **Claude viết** ở dạng nhận định/lời khuyên có cơ sở (từ các nguồn trên), KHÔNG phải trải nghiệm
thật của chủ kênh. Nội dung: sai lầm hay gặp khi mới làm ("thử vài câu thấy ổn" rồi lên thật thì hỏng ở các
ca rìa/câu hỏi lệch chủ đề mà mình chưa thử), và mẹo dựng bộ test tối thiểu (bắt đầu 20–50 ca lấy từ lỗi/log
thật, mỗi lỗi lọt ra thành một ca test mới).

**Gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:**
1. Có lần nào bạn/đội bạn "thử vài câu thấy ổn" rồi lên thật thì hỏng không? Hỏng ở loại câu hỏi nào
   (câu rìa, câu lệch chủ đề, câu dài)?
2. Bộ test đầu tiên của bạn gồm bao nhiêu ca, lấy từ đâu (log thật, than phiền của người dùng…)? Con số thật là bao nhiêu?
3. Bạn từng gặp cảnh "máy chấm khen nhưng người đọc thấy sai" chưa? Bạn phát hiện và xử lý thế nào?

## Nguồn

- testmuai — The Complete Guide to LLM Evaluation: https://www.testmuai.com/blog/llm-evaluation/
- Confident AI — Why LLM-as-a-Judge is the Best LLM Evaluation Method:
  https://www.confident-ai.com/blog/why-llm-as-a-judge-is-the-best-llm-evaluation-method
- Anthropic (Engineering) — Demystifying evals for AI agents:
  https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
- Anthropic (Claude Platform Docs) — Define success criteria and build evaluations:
  https://platform.claude.com/docs/en/test-and-evaluate/develop-tests
