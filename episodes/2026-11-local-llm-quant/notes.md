# Ghi chú nghiên cứu — Chạy LLM trên máy mình: 'Q4' là gì, cần RAM bao nhiêu?

## Dữ kiện đã kiểm chứng (mỗi dòng kèm nguồn)

- **Quantization (lượng tử hoá) là gì**: chuyển trọng số model từ số thực 16-bit (FP16) sang
  số nguyên ít bit hơn (8-bit, 4-bit), giúp giảm RAM cần dùng 50–75% mà chất lượng giảm rất ít. [S1]
- **Mỗi trọng số tốn bao nhiêu**:
  - FP16 (đầy đủ): 2 byte/trọng số → ~2B GB cho model B tỉ tham số (7B ≈ 14 GB). [S1][S3]
  - Q8: ~1 byte/trọng số → ~B GB (7B ≈ 7–8 GB). Chất lượng giảm <0,5% so với FP16, "gần như không mất". [S1]
  - Q4_K_M: ~0,5–0,6 byte/trọng số → ~0,6B GB (7B ≈ 4,2–4,5 GB). Chất lượng giảm 1–3% trên MMLU,
    "hầu như không nhận ra ở phần lớn tác vụ". [S1][S3]
  - Q3: ~0,48B GB (7B ≈ 3,3 GB), chất lượng giảm 5–10%, thấy rõ ở toán và suy luận. [S1]
  - Q2: giảm 15–25%, mất chất lượng đáng kể. [S1]
- **Quy tắc ngón tay cái 0,6 GB mỗi tỉ tham số** (ở mức Q4): 7B ≈ 5 GB, 70B ≈ 42 GB.
  Cộng thêm 2–8 GB (hoặc ~30% bộ nhớ) cho hệ điều hành, ứng dụng và bộ nhớ ngữ cảnh (KV cache). [S3]
- **Tên Q4_K_M giải mã**: Q = quantized (đã lượng tử hoá); 4 = số bit; K = K-Quants (kỹ thuật trộn độ chính xác,
  giữ 4-bit cho phần lớn, dùng 6-bit cho các lớp nhạy cảm); M = Medium (bản cân bằng; còn bản nhẹ S và nặng L). [S1]
- **Các mức theo RAM/VRAM** (khuyến nghị): 6–8 GB → Q4_K_M; 12–16 GB → Q5_K_M; 24 GB trở lên → Q8. [S1]
- **Bảng RAM tối thiểu theo cỡ model (Q4_K_M)**: 7B ≈ 4,2 GB (cần 8 GB), 8B ≈ 4,8 GB (cần 8 GB),
  13B ≈ 7,8 GB (cần 16 GB), 70B ≈ 42 GB (cần 64 GB). [S3]
- **Khả năng theo bậc RAM**: 8 GB → tới ~9B; 16 GB → tới ~14B ("điểm ngọt"); 32 GB → tới ~35B; 64 GB → tới ~78B. [S3]
- **Tràn ra RAM/đĩa (offload)**: khi model không vừa VRAM phải đổ sang CPU RAM → chậm 5–10 lần. [S1]
- **Quantization còn giúp nhanh hơn** 10–40% vì xử lý số nguyên nhỏ nhanh hơn. [S1]
- **Công cụ chạy local phổ biến**: Ollama (server nền, lệnh một dòng, API kiểu OpenAI, cổng 11434),
  LM Studio (ứng dụng desktop có giao diện, ẩn phần phức tạp), llama.cpp (nhân bên dưới). [S2]
- Lưu ý: KV cache (bộ nhớ ngữ cảnh) phải vừa RAM/VRAM cùng với trọng số; ngữ cảnh càng dài, KV cache càng lớn. [S2][S3]

## Nguồn
- [S1] PromptQuorum — LLM Quantization Explained: https://www.promptquorum.com/local-llms/llm-quantization-explained
- [S2] Pinggy — Top Local LLM Tools and Models: https://pinggy.io/blog/top_5_local_llm_tools_and_models/
- [S3] ModelFit — How Much RAM Do You Need for a Local LLM? (2026): https://modelfit.io/guides/how-much-ram-for-local-llm/

## Cảnh author_insight (18)
Claude viết (dạng nhận định có cơ sở từ nguồn, KHÔNG phải trải nghiệm thật). Nội dung: Q4_K_M là lựa chọn
mặc định đáng dùng cho máy phổ thông; sai lầm hay gặp là cố nhét model to ở quant thấp (Q2/Q3) thay vì
chọn model nhỏ hơn ở Q4 — thường model nhỏ bản Q4 trả lời tốt và ổn định hơn; khi thấy đáp ứng kém hẳn
(lặp từ, bịa, quên ngữ cảnh) thường là do quant quá thấp hoặc ngữ cảnh/KV cache đẩy model tràn ra đĩa.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật:
1. Bạn từng chạy model nào trên máy mình (RAM bao nhiêu), bản quant nào thấy "đủ xài"?
2. Có lần nào bạn ép model to chạy quant thấp rồi thấy nó tệ hẳn không? Biểu hiện ra sao?
3. Với việc gì bạn vẫn phải dùng bản trên mây vì bản local đáp ứng kém?
