# Ghi chú nghiên cứu — Mở hộp đen AI: người ta soi vào bên trong model bằng cách nào?

> Viết nháp tự động (unattended) theo chủ đề chủ kênh đã chọn trong 💡 Ý tưởng. Bỏ qua bước lập 6 đề xuất theo yêu cầu.
> Lựa chọn Claude tự đưa ra khi không có người hỏi: xem mục "Lựa chọn khi viết" cuối file.

## Dữ kiện đã kiểm chứng

### Hộp đen & lời tự giải thích (cảnh 01, 02, 14, 19)
- **36 + 59**: model (Claude 3.5 Haiku) dùng "multiple computational paths that work in parallel": một đường
  "computes a rough approximation of the answer", đường kia "focuses on precisely determining the last digit of the sum".
  Khi được hỏi cách tính, "it describes the standard algorithm involving carrying the 1."
  — Anthropic, *Tracing the thoughts of a large language model* (27/3/2025).
  → Video nói "khác hẳn cách nhớ một mà model tự kể" (không khẳng định "không hề có bước nhớ một").
  → "cỡ chín mươi mấy" là cách nói gần đúng cho "rough approximation" — hình vẽ vùng 88–97 chỉ là minh hoạ.
- **"Hàng tỉ con số"**: model ngôn ngữ lớn có hàng tỉ tham số — kiến thức nền chung (tập Q4/local LLM đã dùng). Không gắn số cụ thể.
- **Diễn giải cơ chế (mechanistic interpretability)**: "reverse engineering the computational mechanisms and
  representations learned by neural networks" — Bereska & Gavves (2024), arXiv:2404.14082.

### Nơ-ron đa nghĩa, chồng chập (cảnh 04–06)
- "model neurons are often polysemantic — representing a mixture of many unrelated concepts" — Circuit Tracing (methods, 2025).
- "Neural networks represent more features than they have neurons" (giả thuyết chồng chập / superposition) — Bereska & Gavves.
  Methods 2025: "models must represent more concepts than they have neurons."
- "each concept is represented across many neurons, and each neuron is involved in representing many concepts"
  — Anthropic, *Mapping the Mind of a Large Language Model* (21/5/2024).
- Ví dụ "con mèo / giá vàng / mã trang web" ở cảnh 05 là **ví dụ minh hoạ** (lời đọc có "Giả sử"), không phải nơ-ron thật.
- Ẩn dụ "3 bóng đèn → 7 tín hiệu" (2³ − 1 = 7 kiểu bật khác "tắt hết"): minh hoạ của Claude cho ý "tổ hợp".

### Tách thành đặc trưng (cảnh 07–10)
- Sparse autoencoder / dictionary learning: "decompose neural network activations into individual component features";
  "reconstructs activation vectors as sparse linear combinations" — Bereska & Gavves. Video gọi là "mạng phụ giống cuốn từ điển",
  "mỗi lúc chỉ vài cái bật" (sparse).
- **Lần thử đầu (5/10/2023)**: "a layer with 512 neurons" → "more than 4000 features", ví dụ "DNA sequences, legal language,
  HTTP requests, Hebrew text, nutrition statements"; đặc trưng là "patterns (linear combinations) of neuron activations"
  — Anthropic, *Towards Monosemanticity*. (Video: "chuỗi gen" = DNA sequences.)
- **Claude 3 Sonnet (21/5/2024)**: "We successfully extracted millions of features from the middle layer of Claude 3.0 Sonnet."
  Đặc trưng cầu Cổng Vàng sáng với tên cầu bằng tiếng Anh, Nhật, Trung, Hy Lạp, **Việt**, Nga, và với **ảnh** cây cầu.
  — *Mapping the Mind*.
- **Vặn to đặc trưng**: "Altering the feature had made Claude effectively obsessed with the bridge, bringing it up in answer
  to almost any query"; khi hỏi về hình dạng của nó, model nhận mình là cây cầu — *Mapping the Mind*; *Golden Gate Claude* (23/5/2024).
- "The features we found represent a small subset of all the concepts learned by the model" — *Mapping the Mind* (chưa dùng trong lời đọc, để dành nếu cần).

### Đồ thị truy vết (attribution graph) (cảnh 11–16)
- Nút = "active features, token embeddings from the prompt", cùng output logits và error nodes; cạnh = "linear effects between nodes"
  — Circuit Tracing (methods, 27/3/2025). Video gọi "attribution graph" là **đồ thị truy vết**.
- **Dallas → Texas → Austin**: "Claude first activating features representing 'Dallas is in Texas'"; "The Texas features and the
  say a capital features jointly upweight the probability of the model saying Austin." — *On the Biology of a LLM* + blog Tracing.
- **Can thiệp**: "inhibiting the 'Dallas' cluster causes the model to output other state capitals"; thay Texas bằng California
  → "Sacramento". — *Biology*; blog Tracing.
- **Bài thơ "grab it" / "rabbit"**: "Claude plans ahead"; sửa trạng thái "rabbit" → câu kết bằng "habit"; tiêm "green" → câu kết
  bằng "green". — blog Tracing. (Video chỉ nhắc trường hợp "green".)
- **Đa ngôn ngữ**: hỏi "opposite of small" bằng Anh/Pháp/Trung → "the same core features for the concepts of smallness and
  oppositeness activate", gọi ra khái niệm "lớn" rồi dịch sang ngôn ngữ câu hỏi; Claude 3.5 Haiku chia sẻ "more than twice the
  proportion of its features between languages" so với model nhỏ hơn. — blog Tracing.
  → Lời đọc: "Model càng lớn, phần dùng chung giữa các thứ tiếng càng nhiều" (blog trình bày phần dùng chung tăng theo cỡ model,
  dẫn chứng bằng so sánh Haiku với một model nhỏ hơn; nếu chủ kênh muốn chặt hơn: "model lớn hơn thì dùng chung nhiều hơn").

### Giới hạn (cảnh 17, 18)
- Model thay thế: "each layer's MLP output is replaced by its reconstruction by all CLTs"; "our replacement model may use different
  mechanisms from the underlying model." Error nodes: "the portion of each MLP output in the underlying model left unexplained by the CLT."
  — methods.
- **Khoảng một nửa**: CLT 18 lớp (model nhỏ thử nghiệm, KHÔNG phải Claude) "matches the underlying model's next-token completion on 50%
  of a diverse set" of prompts — methods. Video nói rõ "với một model nhỏ để thử".
- "Even on short, simple prompts, our method only captures a fraction of the total computation"; "a few hours of human effort to
  understand the circuits"; "prompts with only tens of words" — blog Tracing.
- "our attribution graphs provide us with satisfying insight for about a quarter of the prompts we've tried" — *Biology*.
- "the attribution graphs provide hypotheses about mechanisms operating in the underlying model"; kiểm bằng "perturbation experiments
  (inhibiting and exciting features)" — *Biology*; methods.

### Công cụ mở (cảnh 20)
- 29/5/2025 Anthropic mở mã thư viện tạo attribution graph cho "popular open-weights models", đã dùng với Gemma-2-2b và Llama-3.2-1b;
  giao diện khám phá trên Neuronpedia — *Open-sourcing circuit tracing tools*.
- "Model đóng chỉ gọi qua mạng thì chưa soi được": suy ra trực tiếp từ việc phương pháp cần đọc hoạt động bên trong model
  (trọng số + kích hoạt), mà API của model đóng không cung cấp. Đây là nhận định của Claude, không trích nguyên văn.

## Cảnh author_insight (19)
**Claude viết** (nhận định có cơ sở, KHÔNG phải trải nghiệm thật của chủ kênh). Cảnh 19 + cảnh 20 (mẹo đi kèm):
- Sai lầm hay gặp: hỏi AI "vì sao" rồi tin lời giải thích là sự thật về cách nó làm. Cơ sở: ví dụ 36 + 59 (model kể "nhớ một",
  bên trong chạy hai đường song song).
- Mẹo: coi lời tự giải thích là giả thuyết; kiểm bằng hành vi — đổi/xoá phần đầu vào mà AI bảo nó dựa vào rồi hỏi lại
  (cùng tinh thần thí nghiệm thay Texas → California).
- Khi nào dùng công cụ soi: có cho vài model mở cỡ nhỏ; model đóng qua API thì chưa.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật:
1. Bạn từng tin một lời AI giải thích về chính nó (vì sao chọn đáp án, dựa vào đoạn nào) rồi phát hiện sai chưa? Chuyện gì xảy ra?
2. Nếu soi được vào model bạn đang dùng, bạn muốn kiểm tra điều gì trước tiên — và vì sao?
3. Bạn đã thử mẹo "xoá phần AI bảo nó dựa vào rồi hỏi lại" chưa? Kết quả có làm bạn bất ngờ không?

## Cần chọn cách đọc
`pronounce.py scan` không báo từ nào bị đọc như tiếng Việt (AI, Anthropic, Austin, California, Claude, code, Dallas, feature, grab,
green, model, rabbit, Sacramento, Sonnet, Texas đều phiên âm kiểu Anh). Khi thu giọng nên nghe kỹ:
- "Claude 3 Sonnet" (cảnh 09): số "3" sẽ đọc "ba" giữa hai chữ tiếng Anh — nếu nghe gượng, có thể bỏ "3" ("model Claude Sonnet").
- "grab it" (cảnh 15): cụm hai chữ, kiểm tra không bị dính thành "gráp bít".

## Lựa chọn khi viết (unattended)
- Slug `soi-hop-den-ai`, theme mặc định của kênh (paper).
- "attribution graph" dịch là **đồ thị truy vết**; "feature" là **đặc trưng**; "superposition" là **chồng chập**;
  "sparse autoencoder" gọi là **mạng phụ giống cuốn từ điển** (chỉ để tên tiếng Anh trong hình).
- Bỏ năm (2023/2024/2025) khỏi lời đọc vì kênh chưa có tiền lệ đọc năm và số dài khó nghe; mốc thời gian nằm trong nguồn.
- Thêm cảnh 16 (đặc trưng dùng chung giữa các thứ tiếng) để tập đạt 6 phút (ước tính 6:07).
- Shorts: (a) 36 + 59 + bài học "lời tự giải thích là giả thuyết" — cảnh 14, 19; (b) đặc trưng cầu Cổng Vàng + vặn to — cảnh 09, 10.
  Cảnh 10 dùng `data-look="spot"`, cần dựng đẹp cả ở 9:16.
- Cây cầu Cổng Vàng là công trình công cộng; vẽ tay một cây cầu treo chung chung bằng SVG, không dùng ảnh.

## Nguồn
- Anthropic (27/3/2025) — Tracing the thoughts of a large language model: https://www.anthropic.com/research/tracing-thoughts-language-model
- Ameisen et al. (2025) — Circuit Tracing (methods): https://transformer-circuits.pub/2025/attribution-graphs/methods.html
- Lindsey et al. (2025) — On the Biology of a Large Language Model: https://transformer-circuits.pub/2025/attribution-graphs/biology.html
- Bereska & Gavves (2024) — Mechanistic Interpretability for AI Safety: A Review: https://arxiv.org/html/2404.14082
- Anthropic (5/10/2023) — Towards Monosemanticity: https://www.anthropic.com/research/towards-monosemanticity-decomposing-language-models-with-dictionary-learning
- Anthropic (21/5/2024) — Mapping the Mind of a Large Language Model: https://www.anthropic.com/research/mapping-mind-language-model
- Anthropic (23/5/2024) — Golden Gate Claude: https://www.anthropic.com/news/golden-gate-claude
- Anthropic (29/5/2025) — Open-sourcing circuit tracing tools: https://www.anthropic.com/research/open-source-circuit-tracing
