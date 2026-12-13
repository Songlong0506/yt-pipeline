# Ghi chú nghiên cứu — Vì sao AI luôn trả về đúng JSON? Cơ chế 'che từ' khi sinh chữ

Chạy `unattended`, chủ đề do chủ kênh chọn. Bỏ qua bước lập 6 đề xuất.

**Lựa chọn đã tự quyết:**
- Slug `structured-output-che-tu`; ẩn dụ chủ đạo: băng chuyền + tấm khuôn + nắp sập (theo gợi ý của chủ kênh).
- Giữ tiêu đề chủ kênh đã chọn dù có chữ "luôn". Cảnh 17 nói rõ các ngoại lệ. Nếu muốn tiêu đề thận trọng hơn thì dùng một trong hai `title_alternatives`.
- Ví dụ hồ sơ "Minh, sinh năm 1990" là **giả định**, không phải kết quả chạy thật; cảnh 13 nói "Giả sử" và hình có chip "ví dụ giả định".
- Khác tập temperature: tập đó nói về cách bốc trong các từ có thể; tập này nói về việc loại từ trước khi bốc (cảnh 09).

## Dữ kiện đã kiểm chứng

| Cảnh | Dữ kiện | Nguồn | Câu gốc / ghi chú |
|---|---|---|---|
| 04 | Trên bộ kiểm tra schema JSON phức tạp của OpenAI: `gpt-4-0613` dưới 40%; `gpt-4o-2024-08-06` có Structured Outputs đạt 100% | OpenAI, bài ra mắt 8/2024 | Số hãng tự đo, hai model khác đời — lời đọc nói rõ. **Trang gốc trả 403 khi tải trực tiếp**, số lấy từ trích đoạn của openai.com trong kết quả tìm kiếm và PureAI nhắc lại. Nên mở trang gốc xem lại trước khi duyệt. |
| 05 | Ở mỗi bước, model tạo vector điểm (logit) trên toàn bộ từ vựng | XGrammar 2 | "produces a logit vector over the vocabulary" (tóm lược) |
| 06, 07 | Token vi phạm bị đánh dấu không hợp lệ; logit đặt thành −∞, tức xác suất 0 sau softmax; mặt nạ theo từng token | XGrammar | "logits to −∞", "effectively assign them zero probability after the softmax operation"; "per-token mask" |
| 06 | Mặt nạ là tập token vẫn còn đi tới được chuỗi hợp lệ | llguidance README | "computes a token mask - a set of tokens from the tokenizer" |
| 08 | Vị trí tất định trong JSON có thể bỏ qua bước bốc | Tian Pan | Nguồn thứ cấp; lời đọc nói "có hệ thống" |
| 09 | Ô bị bịt không trúng dù temperature cao | Suy ra từ XGrammar | Xác suất 0 thì đổi tỉ lệ cũng vẫn là 0 |
| 10 | Schema được biên dịch thành ngữ pháp | Anthropic | "compiling your JSON schemas into a grammar" |
| 10 | Lần đầu dùng schema có độ trễ thêm; lần sau dùng lại | Anthropic, OpenAI | "additional latency while the grammar compiles"; "Compiled grammars are cached for 24 hours from last use" |
| 11 | Regex không xử lý được JSON lồng tuỳ ý; cần ngữ pháp phi ngữ cảnh | XGrammar | "Unconstrained JSON cannot be handled by regex-based methods due to its support for arbitrarily nested lists and objects"; "chồng đĩa" là cách nói dễ hiểu của automat đẩy xuống |
| 12 | Trung bình khoảng 50 μs mỗi lần tính mặt nạ, với từ vựng 128 nghìn token | llguidance README | "approximately 50μs of single-core CPU time for a tokenizer with 128k tokens"; trên JSON Schema Bench trung bình dưới 50 μs, dưới 1% số lần vượt 1 ms; một mặt nạ đầy đủ khoảng 1,5 ms — số do thư viện tự công bố, nên lời đọc nói "trung bình" |
| 12 | OpenAI dùng llguidance cho JSON Schema từ 2025 | llguidance README, nhật ký thay đổi | "LLGuidance shipped in OpenAI for JSON Schema" (2025-05-20) |
| 14 | Structured Outputs vẫn có thể sai | OpenAI, tài liệu API | "Structured Outputs can still contain mistakes" |
| 15 | Đầu vào không liên quan schema có thể gây ảo giác | OpenAI, tài liệu API | "can result in hallucinations if the input is completely unrelated to the schema" |
| 16 | Hỏi "In which country is Paris located?", chỉ cho `france/spain/italy` thì ra "spain"; bản viết hoa ra "France" | Aidan Cooper, 4/2024 | Model `google/gemma-2b-it`, model nhỏ — lời đọc nói "một model nhỏ" |
| 17 | Từ chối có thể không theo schema; chạm `max_tokens` có thể bị cắt | Anthropic, OpenAI | "the refusal message takes precedence over schema constraints"; `stop_reason: "max_tokens"`; trường `refusal` của OpenAI |
| 19 | Trường tuỳ chọn mô phỏng bằng union với `null` | OpenAI, tài liệu API | "a union type with `null`" |
| 20 | Ép định dạng có thể làm giảm suy luận; phân loại thì không | Let Me Speak Freely | "significant decline in LLMs' reasoning abilities under format restrictions"; JSON-mode "performs competitively" ở phân loại |
| 20 | Kết quả trên bị phản biện | .txt, Say What You Mean | Chỉ đọc được trích đoạn tìm kiếm, nên lời đọc chỉ nói "còn bàn cãi" |
| 20 | Model viết theo thứ tự trường | OpenAI, Let Me Speak Freely | "same order as the ordering of keys in the schema". **Lưu ý:** Claude đưa trường bắt buộc lên trước trường tuỳ chọn; muốn giữ thứ tự thì đánh dấu mọi trường là bắt buộc |

**Dữ kiện đã cân nhắc nhưng không dùng:**
- "Chỉ dặn prompt đúng 95–98% số lần" và "giảm 17% ở việc sáng tạo" (Tian Pan): không truy được tới nguồn gốc.
- "Lỗi giảm từ 12% xuống dưới 0,1%": chỉ thấy trên một trang wiki, không kiểm chứng được.

**Giới hạn cần nhớ khi dựng:** tài liệu Claude liệt kê `format` như `date` là được hỗ trợ nhưng không nói rõ có bị ép khi sinh chữ hay không, nên ví dụ cảnh 13 chỉ nói trường là chuỗi. Tài liệu Claude cũng ghi `minimum`/`maximum` không được hỗ trợ, trong khi OpenAI có hỗ trợ — vì khác nhau theo hãng nên kịch bản không đưa vào.

## Nguồn

1. XGrammar — https://arxiv.org/html/2411.15100v3
2. XGrammar 2 — https://arxiv.org/html/2601.04426v1
3. llguidance — https://github.com/guidance-ai/llguidance
4. Willard & Louf — https://arxiv.org/abs/2307.09702
5. OpenAI, Introducing Structured Outputs — https://openai.com/index/introducing-structured-outputs-in-the-api/
6. OpenAI, tài liệu API — https://developers.openai.com/api/docs/guides/structured-outputs
7. Anthropic, tài liệu — https://platform.claude.com/docs/en/build-with-claude/structured-outputs
8. Aidan Cooper — https://www.aidancooper.co.uk/constrained-decoding/
9. Let Me Speak Freely — https://arxiv.org/html/2408.02442v3
10. .txt, Say What You Mean — https://blog.dottxt.ai/say-what-you-mean.html
11. Tian Pan — https://tianpan.co/blog/2026-04-12-structured-outputs-constrained-decoding-eliminating-parsing-failures-production-llm

## Cảnh author_insight (18, 19, 20)

Claude viết, ở dạng nhận định và lời khuyên có cơ sở, không phải trải nghiệm thật của chủ kênh. Danh sách trường nên soi kỹ ở cảnh 18 là nhận định suy ra từ cơ chế (giá trị tự do bên trong dấu nháy), không phải số liệu đo được.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật nếu có:
1. Bạn từng phải viết try/except rồi gọi lại vì AI trả JSON hỏng chưa? Chuyện đó xảy ra ở việc gì?
2. Trường dữ liệu nào từng bị điền bừa dù đúng định dạng? Bạn phát hiện ra bằng cách nào?
3. Sau khi bật structured output, bạn còn giữ bước kiểm tra nào, và đã bỏ bước nào?

## Cần chọn cách đọc

`pronounce.py scan` không báo từ nào bị đọc hẳn như tiếng Việt, và `check.py` không có cảnh báo phát âm. Không thêm gì vào từ điển. Hai chỗ nên nghe lại khi có giọng thật:
- "GPT-4" (cảnh 04): chữ đọc kiểu Anh, số đọc là "bốn". Nghe tự nhiên thì giữ; nếu không, thử viết "GPT bốn" hoặc "GPT four".
- "llguidance" (cảnh 12): đang đọc "L L guidance". Nếu gượng, có thể thử `pronounce.py try "llguidance" "L L guidance" "lờ lờ guidance"` hoặc thay bằng "một thư viện mã nguồn mở".
