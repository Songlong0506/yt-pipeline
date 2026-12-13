# Ghi chú nghiên cứu — RAG hay fine-tune: khi nào dùng cái nào

Góc nhìn của tập: KHÁC tập "RAG là gì" (chỉ giải thích RAG). Tập này là một **cây quyết định**.
Quy tắc một câu: RAG khi cần đổi **KIẾN THỨC** (dữ kiện thay đổi, cần trích nguồn);
fine-tune khi cần đổi **HÀNH VI** (giọng, định dạng). Và vì sao thực tế thường dùng **cả hai**.

## Dữ kiện đã kiểm chứng (mỗi dòng → nguồn)

- Nguyên tắc cốt lõi: "RAG dùng cho dữ kiện (facts), fine-tune dùng cho hành vi (behavior)".
  Sai lầm phổ biến nhất là dùng fine-tune để "dạy dữ kiện". — [metacto], [futureagi]
- Model fine-tune KHÔNG có được kiến thức nó chưa từng được huấn luyện; nó vẫn sẽ bịa
  rất tự tin về dữ kiện ngoài dữ liệu huấn luyện, chỉ là bịa đúng giọng/định dạng của bạn. — [futureagi], [metacto]
- Nghiên cứu (Ovadia et al., 2024): RAG ổn định hơn fine-tune (unsupervised) cho việc nạp kiến thức,
  cả kiến thức cũ lẫn kiến thức hoàn toàn mới; "LLM khó học dữ kiện mới qua fine-tune không giám sát". — [arxiv 2312.05934]
- Cập nhật kiến thức: với RAG, đổi dữ kiện = cập nhật/đánh chỉ mục lại tài liệu, không cần train lại.
  Với fine-tune, dữ kiện bị "nướng" vào trọng số và sẽ cũ đi ngay khi dữ liệu đổi. — [winder], [metacto]
- Trích nguồn: RAG có truy vết sẵn — mỗi câu trả lời chỉ ra đoạn tài liệu làm căn cứ;
  model fine-tune thì không thể trích nguồn. — [winder]
- RAG là lựa chọn mặc định cho khoảng ~80% ứng dụng doanh nghiệp. — [winder]
- Dùng RAG khi: kiến thức đổi nhanh hơn tốc độ bạn train lại được, cần trích nguồn,
  hoặc kho tài liệu lớn hơn cửa sổ ngữ cảnh của model. — [metacto]
- Fine-tune thắng ở 2 việc: (1) khóa phong cách/định dạng (giọng, persona, schema JSON cố định mà
  prompt không giữ nổi); (2) "chưng cất" (distillation) — train model nhỏ theo đầu ra của model lớn để
  đạt chất lượng gần tương đương với chi phí suy luận rẻ hơn nhiều. — [winder]
- Fine-tune nhẹ (LoRA) cho phân loại/trích xuất chỉ cần khoảng 200–500 ví dụ được tuyển chọn,
  không cần hàng nghìn. Nhưng làm sạch & gắn nhãn kể cả 1.000 ví dụ cũng có thể tốn 1–2 tuần của
  một kỹ sư giàu kinh nghiệm. — [winder]
- Hệ lai (hybrid) là kiến trúc mặc định 2026: tầng HÀNH VI (fine-tune: giọng, schema, chính sách) +
  tầng KIẾN THỨC (RAG: dữ kiện biến động, trích nguồn) + tầng chỉ dẫn (prompt theo từng yêu cầu).
  Kết quả: dữ kiện tươi từ truy xuất, hành vi khóa từ fine-tune, chi phí suy luận thấp hơn. — [winder], [futureagi]
- Thứ tự thực tế: làm RAG trước để chứng minh use case → tìm lỗi còn lại (lệch định dạng, giọng thiếu
  nhất quán) → fine-tune một model nhỏ xử lý đúng các lỗi đó → chạy model fine-tune trong chính pipeline RAG. — [winder]
- Trong RAG, phần lớn lỗi là lỗi truy xuất (retrieval), không phải lỗi sinh (generation);
  rerank là "đòn bẩy chất lượng lớn nhất". — [winder]
- Một lựa chọn thứ ba năm 2026: ngữ cảnh dài + prompt caching (giảm giá phần tiền tố tới ~90%)
  đôi khi rẻ/đơn giản hơn dựng RAG đầy đủ. — [metacto] (nhắc thoáng, không đi sâu)

## Quy tắc quyết định dùng trong cây (tập trung, dễ nhớ)

Hỏi: "Lỗi của mình là gì?"
- Trả lời SAI/THIẾU dữ kiện, cần nguồn, dữ kiện hay đổi  → **đổi KIẾN THỨC → RAG**
- Trả lời ĐÚNG dữ kiện nhưng SAI giọng/định dạng/phong cách → **đổi HÀNH VI → fine-tune**
- Vừa cần dữ kiện tươi vừa cần giọng/định dạng cố định → **cả hai (hybrid)**

## Cảnh author_insight (08)

Claude viết (dạng nhận định có cơ sở từ nguồn, KHÔNG phải trải nghiệm thật của chủ kênh):
sai lầm hay gặp là nhảy vào fine-tune để "nhồi" tài liệu nội bộ — tốn tiền, dữ kiện vẫn cũ, lại
không trích được nguồn; nên thử RAG trước, chỉ fine-tune khi vấn đề là hành vi.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Bạn từng chọn RAG hay fine-tune cho dự án/việc cụ thể nào? Vì sao chọn vậy?
2. Có lần nào chọn nhầm (vd fine-tune để nhồi dữ kiện) rồi phải đổi sang cách kia không? Chuyện gì xảy ra?
3. Mẹo nào bạn rút ra mà người mới hay bỏ qua (vd: thử RAG trước, hoặc khi nào fine-tune mới đáng)?

## Nguồn

- [winder] Winder.AI — "RAG vs Fine-Tuning: A 2026 Decision Framework"
  https://winder.ai/rag-vs-fine-tuning-2026-decision-framework/
- [metacto] MetaCTO — "RAG vs Fine-Tuning vs Other LLM Techniques: Choosing the Right Approach"
  https://www.metacto.com/blogs/rag-vs-fine-tuning-vs-other-llm-techniques-choosing-the-right-approach
- [arxiv 2312.05934] Ovadia et al. (2024) — "Fine-Tuning or Retrieval? Comparing Knowledge Injection in LLMs"
  https://arxiv.org/abs/2312.05934
- [futureagi] Future AGI — "RAG vs Fine-Tuning: A 2026 Decision Framework"
  https://futureagi.com/blog/rag-vs-fine-tuning-decision-framework-2026/
