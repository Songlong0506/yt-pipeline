# Ghi chú nghiên cứu — Vì sao AI hiện chữ từng chữ — và vì sao chữ đầu lâu nhất?

Chủ đề do chủ kênh chọn từ mục 💡 Ý tưởng (viết nháp tự động, không có người — các lựa chọn ghi ở cuối file).
Góc nhìn: hai pha bên trong model — **"đọc đề"** (prefill: đọc song song cả prompt) và **"viết bài"**
(decode: sinh từng token một) — rồi nói nhẹ vì sao máy chủ gộp nhiều người vào một mẻ (batching).

Ẩn dụ chủ đạo: **bàn thi của Hộp** — tờ đề (prompt) có thanh tiến trình "đọc đề"; máy đánh chữ gõ từng token;
sổ nháp = KV cache; phần máy chủ: tủ "bộ não" (trọng số model) chở bằng xe đẩy sang chip, và **băng chuyền**
nhiều tờ giấy cùng chạy dưới một máy đánh chữ (batching).

## Dữ kiện đã kiểm chứng

1. **Hai pha: prefill và decode.** Prefill xử lý các token của prompt song song; decode sinh từng token một,
   mỗi token sinh ra được gắn vào và đưa lại vào model để sinh token kế; dừng khi gặp token kết thúc hoặc chạm
   giới hạn độ dài. — Databricks; vLLM (mục 2.2); Anyscale; Baseten. *(cảnh 03, 04, 07)*
2. **Vì sao decode không song song được:** token mới phụ thuộc mọi token trước nó; "computation at different
   iterations cannot be parallelized due to the data dependency". — vLLM (mục 2.2). *(cảnh 04)*
   Ví dụ "Hà" → "Nội" là **minh hoạ** (chip "ví dụ minh hoạ" trên hình), không khẳng định cách tách token thật.
3. **Vì sao prefill song song được:** toàn bộ token của prompt đã biết trước → tính bằng nhân ma trận–ma trận,
   tận dụng song song của GPU. Prefill tạo ra key/value của các token prompt (KV cache) để decode dùng lại.
   — vLLM (mục 2.2); Baseten ("Prefill: processes the prompt and builds the initial KV cache"). *(cảnh 08)*
4. **Streaming:** model bắt đầu gửi câu trả lời trước khi viết xong; cải thiện đáng kể *cảm giác* phản hồi nhanh.
   — Anthropic, "Reducing latency" mục 3. Việc "tắt streaming thì tổng thời gian vẫn vậy" suy ra từ định nghĩa
   (streaming chỉ thay đổi lúc gửi, không thay đổi lúc sinh). *(cảnh 05)*
5. **TPOT ví dụ:** "a TPOT of 100 milliseconds/tok would be 10 tokens per second per user, or ~450 words per minute,
   which is faster than a typical person can read." — Databricks. *(cảnh 06)*
6. **Model không tự nhớ giữa các lượt:** "each text generation request is independent and stateless"; hội thoại
   nhiều lượt = đưa các tin nhắn trước vào lại request. — OpenAI Docs, Conversation state. App thường có prompt
   hệ thống/lời dặn dài và ngữ cảnh RAG dùng lại qua các lượt. — Future AGI (mục Prefix caching). *(cảnh 07)*
7. **Đọc đề rẻ trên mỗi token:** "The addition of 512 input tokens increases latency less than the production of
   8 additional output tokens in the MPT models." — Databricks. *(cảnh 09)*
8. **Đề dài thì TTFT tăng rõ:** "As input prompts lengthen, time to generate the first token starts to consume a
   substantial portion of total latency." — Databricks; "TTFT grows with prompt length" — Future AGI. *(cảnh 09, 10)*
9. **Đề ngắn thì prefill ≈ một bước sinh token:** "The initial ingestion ('prefill') of the prompt 'What is the
   capital of California: ' takes about as much time as the generation of each subsequent token." — Anyscale.
   *(cảnh 10)* — "mấy chục lượt" là cách nói minh hoạ, không phải số đo.
10. **TTFT gồm gì:** TTFT = thời gian xử lý prompt + sinh token đầu (Databricks); "Prefill latency plus queue
    time" (Future AGI); định nghĩa TTFT từ lúc gửi prompt tới token đầu (Anthropic). Model suy nghĩ "use internal
    reasoning tokens before producing a response" (OpenAI Docs, Reasoning). *(cảnh 11)*
    Không nhắc độ trễ mạng vì không có nguồn đo cụ thể.
11. **Công thức tổng:** latency = TTFT + TPOT × số token sinh ra; "Output length dominates overall response
    latency" — Databricks. Decode "responsible for most portion of the latency of a single request" — vLLM. *(cảnh 12)*
12. **Decode bị giới hạn bởi băng thông bộ nhớ:** tốc độ sinh token phụ thuộc việc chuyển trọng số model từ bộ nhớ
    GPU vào đơn vị tính nhanh cỡ nào, chứ không phải tốc độ tính. — Databricks; Anyscale ("it currently takes more
    time to load 1MB of data to the GPU's compute cores than it does for those compute cores to perform LLM
    computations on 1MB of data"); vLLM ("memory-bound"). *(cảnh 13)*
13. **Prefill nặng về tính, decode nặng về chuyển dữ liệu; prefill lớn có thể làm khựng decode đang chạy;
    tách hai pha ra GPU riêng (disaggregated prefill/decode).** — Baseten mục 8; Databricks ("Generating the first
    token is typically compute-bound, while subsequent decoding is memory-bound"). *(cảnh 14)*
14. **Batching:** nạp trọng số một lần, dùng cho nhiều chuỗi → dùng băng thông hiệu quả hơn, rẻ hơn — Anyscale;
    "the overhead of moving weights is amortized across the requests in a batch" — vLLM. Mỗi vòng decode, GPU
    sinh một token cho *mọi* request đang chạy — Baseten. *(cảnh 15)* "cả chục người" là cách nói minh hoạ.
15. **Continuous batching / iteration-level scheduling:** sau mỗi vòng, request xong bị gỡ, request mới được thêm;
    "a new request can be processed after waiting for a single iteration, not waiting for the entire batch to
    complete." — vLLM (mục 2.3); Orca (OSDI '22) qua Anyscale; Baseten. *(cảnh 16)*
16. **Đánh đổi throughput/độ trễ:** trên 1 GPU A100, MPT-7B, batch 64: "latency increases by 4x while throughput
    increases by 14x". — Databricks. Khi hệ thống bão hoà, ít cơ hội chèn request mới ngay → độ trễ tăng. —
    Anyscale (phần Latency, QPS=4). *(cảnh 17)*
17. **Cách giảm độ trễ:** chọn model phù hợp (model nhỏ/nhanh hơn), giảm token đầu vào và đầu ra, yêu cầu trả lời
    ngắn, đặt `max_tokens`, bật streaming. — Anthropic, "Reducing latency". TTFT quyết định cảm giác "phản hồi",
    TPOT quyết định cảm giác "nhanh" → nên xem riêng từng thành phần. Việc xử lý hàng loạt (vd PDF) có thể hy sinh
    độ trễ để lấy throughput. — Databricks. *(cảnh 18, 19)*

Lưu ý diễn đạt đã áp dụng:
- Không nói "chữ đầu *luôn* lâu nhất": với đề ngắn, máy rảnh, prefill chỉ ngang một bước decode (Anyscale).
  Lời đọc dùng "thường là quãng lặng dài nhất" và nêu rõ nguyên nhân (đề dài, xếp hàng, nghĩ ngầm).
- Chuyện lưu tạm phần đầu đề (prefix/prompt caching) làm prefill rẻ hơn **không** đưa vào lời đọc — chủ kênh đã
  bỏ qua chủ đề prompt caching; lời đọc chỉ nói "đề phình to thì quãng ba chấm *thường* kéo dài".
- Số liệu Databricks (512 vs 8 token, batch 64 ×14/×4) là số đo trên model/phần cứng cụ thể của họ — lời đọc
  nói rõ "trong một phép đo của Databricks", "Databricks đo trên một GPU".

## Nguồn
- Kwon et al. (SOSP 2023) — Efficient Memory Management for LLM Serving with PagedAttention (vLLM)
  https://arxiv.org/abs/2309.06180
- Databricks (MosaicML) — LLM Inference Performance Engineering: Best Practices
  https://www.databricks.com/blog/llm-inference-performance-engineering-best-practices
- Anyscale — How continuous batching enables 23x throughput in LLM inference
  https://www.anyscale.com/blog/continuous-batching-llm-inference
- Baseten — How to optimize LLM inference speed and reduce costs in production (nguồn chủ kênh gợi ý)
  https://www.baseten.co/blog/how-to-optimize-llm-inference-speed-and-reduce-costs-in-production/
- Future AGI — LLM Inference in 2026 (nguồn chủ kênh gợi ý; blog của nhà cung cấp — chỉ dùng các ý trùng với nguồn khác,
  không dùng các con số "mục tiêu" của họ như TTFT < 500 ms)
  https://futureagi.com/blog/llm-inference-human-prompts-2025/
- Anthropic Docs — Reducing latency
  https://docs.anthropic.com/en/docs/test-and-evaluate/strengthen-guardrails/reduce-latency
- OpenAI Docs — Conversation state: https://platform.openai.com/docs/guides/conversation-state
- OpenAI Docs — Reasoning models: https://platform.openai.com/docs/guides/reasoning

## Cảnh author_insight (18, 19)
Hai cảnh "Kinh nghiệm thực tế" do **Claude viết**, ở dạng lời khuyên có cơ sở từ nguồn (dữ kiện 17: Anthropic
"Reducing latency" + Databricks về TTFT/TPOT và xử lý hàng loạt). **Không** phải trải nghiệm thật của chủ kênh,
không có số liệu tự đo. Chủ kênh có thể thay bằng chuyện thật — vài câu hỏi gợi ý:
- Bạn từng tối ưu "thời gian tới chữ đầu" (TTFT) cho app nào chưa? Thủ phạm hoá ra là gì — prompt hệ thống dài,
  nhét nguyên tài liệu, hay lịch sử chat?
- Có lần nào bạn nhận ra prompt dài làm chậm cả hệ thống (không chỉ một người dùng) không?
- Bạn có đo riêng hai con số "chờ chữ đầu" và "tốc độ mỗi token" không, hay chỉ đo tổng thời gian? Tách ra
  thì thấy gì?

## Cần chọn cách đọc (pronounce)
`pronounce.py scan` (2026-11-08): tất cả từ tiếng Anh còn lại đều được VieNeu đọc theo phiên âm Anh
(token, prefill, decode, streaming, batching, continuous, cache, GPU, Databricks, Anyscale…) — giữ nguyên chữ.

Hai từ viết tắt bị đọc như chữ cái tiếng Việt nên **đã viết lại trong lời đọc** (hình vẫn ghi chữ tắt):
- `TTFT` → VieNeu đọc "tê tê ép tê" ⇒ lời đọc dùng "time to first token" (cảnh 11).
- `KV cache` → VieNeu đọc "ca vê cache" ⇒ lời đọc dùng "key-value cache" (cảnh 08).
Nếu chủ kênh muốn đọc chữ tắt cho gọn, nghe thử rồi chọn bằng tai, ví dụ:
`python tools/pronounce.py try "TTFT" "tee tee eff tee" "T T F T"` và
`python tools/pronounce.py try "KV" "kay vee" "K V"`, rồi `pronounce.py set …` (mình không tự thêm vào từ điển).

## Lựa chọn khi chạy không có người
- **Slug** `2026-11-prefill-decode`; tiêu đề giữ gần đúng tên chủ đề chủ kênh chọn (≤ 70 ký tự).
- **Thứ tự kể:** "viết bài" (decode) trước, "đọc đề" (prefill) sau — dù prefill chạy trước trong thực tế — vì
  phải hiểu "viết từng token tuần tự" thì mới thấy "đọc song song rẻ hơn" là điều bất ngờ (cảnh 09).
  Lời đọc dùng "Giờ tua lại" để nối.
- **Batching nói nhẹ** nhưng chiếm 4 cảnh ngắn (14–17) vì cần đủ để giải thích hai hệ quả người dùng thấy được:
  giờ đông thì chữ đầu tới muộn, và đề siêu dài của người khác có thể làm khựng chữ của mình.
- **Không** đưa prompt caching vào (chủ kênh đã bỏ qua chủ đề này).
- **Shorts:** (a) cảnh 03 + 04 — vì sao viết từng token; (b) cảnh 07 + 11 — chữ đầu chờ những gì.
  Các cảnh này cần bố cục dọc 9:16 (đã ghi trong `visual`).
- Thêm cảnh 10 và 14 để đạt độ dài tối thiểu 6 phút (ước tính ~6:30) mà vẫn có nội dung có nguồn.
