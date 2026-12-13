# Ghi chú nghiên cứu — Vì sao AI xem được ảnh, nghe được tiếng? Model đa phương thức

Viết nháp tự động (unattended) từ chủ đề chủ kênh đã chọn trong 💡 Ý tưởng. Bỏ qua bước lập đề xuất theo yêu cầu.

**Lựa chọn của Claude khi viết** (không có người để hỏi):
- Ví dụ xuyên suốt: **tấm hoá đơn quán cà phê** + câu hỏi "tổng bao nhiêu tiền?" (ví dụ minh hoạ, không phải dữ kiện).
- Ẩn dụ chủ đạo: **băng chuyền token** đổ vào miệng linh vật Hộp (vai "bộ não" model). Token chữ viền cam, token ảnh
  viền ngọc (có hoạ tiết mảnh ảnh), token âm thanh viền tím. Các trạm: cắt mảnh → bộ mã hoá → cầu chuyển đổi → xếp chung dòng.
- Tên riêng khó đọc (CLIP, LLaVA) **không đọc ra trong lời**, chỉ hiện thành nhãn trên hình — vì VieNeu đang đọc hai từ này
  như tiếng Việt (xem mục "Phát âm").
- Nối tiếp tập **Token** (2026-11-token-context), **Embedding** (2026-11-embedding) và **Cơ chế chú ý** (2026-11-attention):
  cảnh 03 và 13 có thẻ nhỏ "Xem tập: …".
- Cảnh đổi nhịp `data-look="spot"`: 06 (đếm token của một ảnh) và 16 (32 token mỗi giây). Shorts: a = cảnh 05+06, b = cảnh 15+16.

## Dữ kiện đã kiểm chứng

- **Ảnh cắt thành mảnh, mảnh được đối xử như từ** (cảnh 05): bài ViT "An Image is Worth 16x16 Words" (Dosovitskiy et al.,
  Google Research, arXiv 10/2020): "we split an image into patches and provide the sequence of linear embeddings of these
  patches as an input to a Transformer. Image patches are treated the same way as tokens (words)". (ViT)
- **Nhãn vị trí cộng vào mảnh** (cảnh 08): "We split an image into fixed-size patches, linearly embed each of them, add
  position embeddings, and feed the resulting sequence of vectors to a standard Transformer encoder." (ViT, Figure 1)
  → Lời đọc chỉ nói "biết mảnh nào nằm ở đâu", không nói chi tiết 1D/2D.
- **Vì sao không cho mỗi điểm ảnh một token** (cảnh 07): "Naive application of self-attention to images would require that
  each pixel attends to every other pixel. With quadratic cost in the number of pixels, this does not scale to realistic
  input sizes." (ViT). Ảnh 1000×1000 = 1.000.000 điểm ảnh (phép tính). Mảnh 28×28 = 784 điểm ảnh → "gần tám trăm" (phép tính).
- **Số mảnh / token của một ảnh với Claude** (cảnh 06): "Claude processes images in patches instead of pixels. Each patch is a
  28×28-pixel block of the image, referred to as a visual token. An image, therefore, costs ⌈width/28⌉ × ⌈height/28⌉ visual
  tokens." Bảng trong tài liệu: ảnh 1000×1000 px → **1.296 token** → lời đọc "khoảng một nghìn ba trăm". (Claude docs — Vision)
- **Tính tiền theo token, có mức trần** (cảnh 06): "To estimate cost, multiply the token count by the per-token price";
  ảnh vượt giới hạn cạnh dài / số token tối đa thì bị thu nhỏ trước khi xử lý ("This caps the token cost"). (Claude docs)
- **Bộ mã hoá hình ảnh là một Vision Transformer, ra một vector cho mỗi mảnh** (cảnh 09): "The vision encoder is a Vision
  Transformer or a Vision Transformer variant. It takes an image, splits it into patches … and produces a sequence of patch
  embeddings." (FutureAGI). Bên trong ViT là self-attention giữa các mảnh (ViT).
  → "một nét chữ, một con số, một mép giấy" là cách nói hình ảnh hoá cho đặc trưng, không phải nhãn thật model xuất ra.
- **CLIP học từ cặp ảnh–chú thích trên mạng, trò đoán đúng 1 trong 32.768 câu** (cảnh 10): "CLIP learns from text–image pairs
  that are already publicly available on the internet"; "given an image, predict which out of a set of 32,768 randomly sampled
  text snippets, was actually paired with it in our dataset." Mục tiêu tương phản (contrastive) kéo ảnh và chú thích đúng về
  gần nhau. Công bố 05/01/2021. (OpenAI — CLIP)
- **Lớp chuyển đổi chỉ là một ma trận chiếu, đưa đặc trưng ảnh về cùng kích cỡ token chữ** (cảnh 11): LLaVA: "We consider a
  simple linear layer to connect image features into the word embedding space … a trainable projection matrix W to convert
  Z_v into language embedding tokens H_v, which have the same dimensionality as the word embedding space in the language
  model." (LLaVA paper). Bản LLaVA 1.5 trở đi dùng MLP 2 lớp (FutureAGI) — lời đọc nói về bản gốc.
- **Giữ nguyên hai bên, chỉ dạy lớp chuyển đổi** (cảnh 11): LLaVA giai đoạn 1: "we keep both the visual encoder and LLM weights
  frozen, and maximize the likelihood … with trainable parameters θ = W (the projection matrix) only", trên 595K cặp ảnh–chú
  thích lọc từ CC3M. (LLaVA paper). Giai đoạn 2 mới mở khoá cả model chữ — lời đọc chỉ nói "khi dạy" theo tinh thần giai đoạn 1.
- **Token ảnh và token chữ xếp chung một dãy** (cảnh 12): "images are converted into tokens with the same embedding size as
  the original text tokens, allowing the LLM to process both text and image input tokens together after concatenation."
  (Raschka — Unified Embedding Decoder). "The decoder reads the concatenated sequence of projected visual tokens and the user's
  text tokens, then generates a response one token at a time." (FutureAGI)
- **Token chữ "chú ý" tới token ảnh** (cảnh 13): ảnh/âm thanh "arrive as tokens the decoder can attend to" (FutureAGI); ở kiểu
  cross-attention, "language tokens as queries and visual tokens as keys and values" (FutureAGI — Flamingo).
  → Cảnh dây 'tổng' nối tới dòng "Tổng cộng" là **minh hoạ cơ chế**, không phải bản đồ chú ý đo được.
- **Hai cách lắp** (cảnh 14): (1) model chữ có sẵn + bộ mã hoá + bộ nối (LLaVA, NVLM, Pixtral; hoặc Q-Former, cross-attention);
  (2) "native early fusion" — "Meta's model card describes Llama 4 as mixture-of-experts models that incorporate early fusion
  for native multimodality". (FutureAGI)
- **Âm thanh → phổ log-Mel → bộ mã hoá, cắt đoạn 30 giây** (cảnh 15): Whisper "Input audio is split into 30-second chunks,
  converted into a log-Mel spectrogram, and then passed into an encoder." (OpenAI — Whisper). Phổ âm: trục ngang thời gian,
  trục dọc tần số (trầm–bổng), độ đậm = năng lượng (kiến thức nền về spectrogram).
- **32 token mỗi giây âm thanh, 1 phút ≈ 1.920 token; video = khung hình + tiếng** (cảnh 16): Gemini API: "Audio: 32 tokens per
  second", "A 60-second audio clip is approximately 32 * 60 = 1,920 tokens"; "Video: 263 tokens per second". (Google — Gemini
  tokens). "chia thành lát theo thời gian, mỗi lát thành token" là cách nói đơn giản hoá; con số 32 token/giây là của Gemini,
  không phải mọi model.
- **Giới hạn khi đọc ảnh** (cảnh 17): "Claude might hallucinate or make mistakes when interpreting low-quality, rotated, or very
  small images under 200 pixels"; "coordinate and localization outputs are approximate"; "approximate counts … might not always
  be precisely accurate, especially with large numbers of small objects"; ảnh to bị thu nhỏ "might, for example, make text less
  legible". (Claude docs). CLIP cũng yếu ở đếm vật (OpenAI — CLIP, Limitations). Ảo giác thị giác: "the model invents content
  not in the image" (FutureAGI).
- **Mẹo** (cảnh 18): ảnh rõ, chữ đủ to; đừng cắt mất bối cảnh quan trọng chỉ để phóng chữ; thu nhỏ ảnh nếu không cần chi tiết
  để giảm token; luôn kiểm tra lại kết quả với việc quan trọng. (Claude docs — Image quality guidance, Limitations).
  "Chia tài liệu dài thành vài ảnh" và "trích ra bảng rồi dò lại" là lời khuyên suy ra từ việc ảnh to bị thu nhỏ và từ khuyến
  cáo "verify outputs" — không có số liệu đo.
- **Cách làm "nhận dạng chữ trước rồi đưa chữ vào"** (cảnh 02): nhắc như một cách làm có tồn tại, không nêu tên sản phẩm hay số
  liệu; điểm "đánh rơi bố cục, màu, hình" là hệ quả trực tiếp của việc chỉ giữ chữ.

## Cảnh author_insight (17)
**Claude viết** (nhận định có cơ sở từ tài liệu Claude/CLIP/FutureAGI, KHÔNG phải trải nghiệm thật của chủ kênh). Nội dung:
hiểu chuyện cắt mảnh để đoán chỗ hỏng — ảnh to bị thu nhỏ làm chữ li ti nhoè; ảnh mờ/xoay/quá nhỏ dễ đọc sai; đếm vật nhỏ và chỉ
vị trí chỉ gần đúng; có thể bịa chữ không có trong ảnh. Cảnh 18 nối tiếp bằng mẹo áp dụng.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật:
1. Bạn từng dùng AI đọc ảnh cho việc thật nào (hoá đơn, biểu đồ, ảnh chụp màn hình lỗi, bài viết tay)? Nó làm tốt ở đâu?
2. Có lần nào nó đọc sai một con số hay "bịa" ra một dòng không có trong ảnh không? Ảnh lúc đó thế nào (mờ, dài, chữ nhỏ)?
3. Bạn có mẹo riêng nào làm kết quả khá hơn rõ (cắt ảnh, chụp lại, bảo nó trích bảng, hỏi lại từng phần)?

## Phát âm
- `pronounce.py scan` báo **CLIP** (→ "xê lờ i phê") và **LLaVA** (→ "lơ la va") đang bị đọc như tiếng Việt. Đã viết lại lời đọc để
  không cần đọc hai tên này (chỉ hiện trên hình). Nếu chủ kênh muốn đọc tên ra, cần nghe thử rồi chọn, ví dụ:
  `pronounce.py try "CLIP" "clip" "xi eo ai pi"` · `pronounce.py try "LLaVA" "la va" "lavva"`.
- Các từ còn lại (AI, Claude, embedding, encoder, Gemini, Google, Llama, Meta, model, OpenAI, patch, query, token, transformer,
  vision, Whisper) VieNeu đang đọc kiểu Anh — không cần thêm từ điển.

## Nguồn
- Dosovitskiy et al. (2020) — An Image is Worth 16x16 Words (ViT): https://arxiv.org/abs/2010.11929
- OpenAI — CLIP: Connecting text and images (05/01/2021): https://openai.com/index/clip/
- Liu et al. (2023) — Visual Instruction Tuning (LLaVA): https://arxiv.org/abs/2304.08485
- OpenAI — Introducing Whisper (2022): https://openai.com/index/whisper/
- Anthropic — Claude API docs, Vision: https://platform.claude.com/docs/en/build-with-claude/vision
- Google — Gemini API, Understand and count tokens: https://ai.google.dev/gemini-api/docs/tokens
- FutureAGI — How Multimodal LLMs Work in 2026: https://futureagi.com/blog/exploring-how-multimodal-large-language-models-work/
- Sebastian Raschka — Understanding Multimodal LLMs: https://magazine.sebastianraschka.com/p/understanding-multimodal-llms
- NineTwoThree — Inside a Multimodal LLM (bối cảnh chung, không lấy số liệu): https://www.ninetwothree.co/blog/multimodal-llm
