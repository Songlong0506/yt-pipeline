# Ghi chú nghiên cứu — Vì sao hỏi một câu mà AI trả lời mỗi lần một khác?

Chủ đề do chủ kênh chọn từ mục 💡 Ý tưởng. Góc nhìn: tách bạch hai việc — model
tính xác suất cho từng từ kế tiếp (phần cố định), còn temperature/top-p quyết định
"bốc" từ nào (phần ngẫu nhiên). Ẩn dụ chủ đạo: **bánh xe xác suất** cho từ kế tiếp.

## Dữ kiện đã kiểm chứng

1. **Model sinh ra điểm số (logits) cho MỌI từ trong từ vựng**, rồi qua phép softmax
   thành một **bảng xác suất** cho từ kế tiếp. Nguồn: Raschka; dev.to ("Language models
   output probability distributions, not answers").
2. **Từ kế tiếp được "bốc" (sampling) ra từ bảng xác suất đó.** Mỗi lần bốc có thể ra
   từ khác → cùng một prompt vẫn cho câu khác nhau. Nguồn: cả hai.
3. **Temperature điều chỉnh độ "nhọn" của bảng xác suất** theo công thức
   p_i(T) = exp(z_i/T) / Σ exp(z_j/T), với T > 0. Nguồn: Raschka.
   - T = 1: giữ nguyên bảng softmax.
   - T < 1 (vd 0.5): **làm nhọn** — dồn xác suất về vài ứng viên mạnh nhất.
   - T > 1: **làm phẳng** — ứng viên yếu có thêm cơ hội.
   - **T = 0: chọn tham lam (greedy) — luôn lấy từ điểm cao nhất → xác định, ổn định.**
     (Số 0 không thế vào công thức được vì chia cho 0; cài đặt thực tế là greedy.) Nguồn: Raschka.
   - **Thứ hạng các từ KHÔNG đổi** khi chỉnh temperature — chỉ đổi tỉ lệ xác suất. Nguồn: Raschka.
4. **Top-k**: giữ lại k từ điểm cao nhất, bỏ hết phần còn lại, chuẩn hoá lại rồi mới bốc.
   Số lượng cố định. top_k = 1 ≡ greedy. Nguồn: Raschka; dev.to.
5. **Top-p (nucleus sampling)**: sắp xếp từ cao → thấp, **giữ cụm đầu nhỏ nhất có tổng
   xác suất ≥ p**, rồi bốc trong cụm đó. Số lượng tự co giãn theo độ chắc của model.
   top_p = 0.8 ⇒ giữ các từ cho tới khi gộp đủ 80% xác suất → **cắt bỏ phần đuôi** không đáng tin.
   Nguồn: Raschka; dev.to.
6. **Thứ tự xử lý khi giải mã: temperature trước, rồi lọc top-k/top-p.** Nguồn: Raschka.
7. **Khuyến nghị thực tế** (dev.to):
   - Việc cần chính xác / xác định (trích xuất dữ liệu, phân loại, sinh code):
     temperature 0–0.3 (hoặc 0 = greedy thuần).
   - Việc sáng tạo (viết content, brainstorm): temperature 0.8–1.1, top-p 0.9–0.98.
8. Tư tưởng cốt lõi (dev.to): **"Sampling là việc quản lý độ bất định"** — model đưa ra
   xác suất, còn bộ bốc chữ (sampler) mới quyết định phần nào đáng tin.

Lưu ý diễn đạt: với temperature = 0, các nguồn nói là "xác định/greedy". Ở thực tế qua API
vẫn có thể lệch chút do phần cứng/gộp lô, nên trong lời đọc dùng "gần như luôn như nhau",
không hứa "100% giống hệt".

## Nguồn
- Sebastian Raschka — "Understanding temperature, top_k, and top_p sampling"
  https://sebastianraschka.com/faq/docs/temperature-topk-topp-sampling.html
- shrsv (dev.to) — "LLM Sampling Demystified: Temperature, Top-k, Top-p, Min-p, and Repetition Penalty"
  https://dev.to/shrsv/llm-sampling-demystified-temperature-top-k-top-p-min-p-and-repetition-penalty-4pkh

## Cảnh author_insight (14)
Đoạn "Kinh nghiệm thực tế" do **Claude viết** ở dạng nhận định có cơ sở từ nguồn số 7
(khuyến nghị temperature cao/thấp), **không** phải trải nghiệm thật của chủ kênh và
không có số liệu tự "đo". Chủ kênh có thể thay bằng trải nghiệm thật — vài câu hỏi gợi ý:
- Bạn từng để temperature cao cho một việc cần chính xác (trích xuất, phân loại) rồi bị
  kết quả "trôi" mỗi lần một khác chưa? Chuyện đó xảy ra ở dự án/công cụ nào?
- Có lần nào bạn hạ temperature xuống gần 0 và thấy kết quả ổn định hẳn, đỡ phải chạy lại nhiều lần?
- Bạn thường để temperature bao nhiêu cho việc viết nháp content so với việc gọi API lấy JSON?

## Cần chọn cách đọc (pronounce — chờ chủ kênh nghe thử)
`pronounce.py scan` (chạy 2026-11-08) cho thấy hầu hết từ tiếng Anh được VieNeu đọc theo phiên âm
Anh chuẩn, giữ nguyên chữ được: AI, API, code, JSON, model, prompt, sampling, **temperature** (/tˈɛmpɹɪtʃɚ/ — đọc ổn).

**Một từ cần chủ kênh chọn cách đọc: `top-p`.** VieNeu đang đọc thành /tˈɑːp fˈe/ ("top phe") —
chữ "p" bị đọc như tên chữ cái tiếng Việt, nghe sai. Theo quy tắc, mình KHÔNG tự thêm vào từ điển.
Chủ kênh nghe thử rồi chọn bằng tai, ví dụ:
  `python tools/pronounce.py try "top-p" "top pee" "top pi"`
rồi lưu cách ưng ý bằng `pronounce.py set "top-p" "<cách đọc>"` (chỉ đổi tiếng, phụ đề vẫn hiện "top-p").
Gợi ý 2–3 phương án: "top pee" (đọc "p" kiểu Anh = /piː/), "top pi", hoặc viết tách "top P".
Nếu không muốn dính líu, có thể đổi trong narration gọi là "ngưỡng top-p" và vẫn giữ chữ — nhưng nên
sửa cách đọc thì tự nhiên hơn. Từ `top-k` không xuất hiện trong lời đọc (chỉ nhắc top-p) nên không cần xử lý.
