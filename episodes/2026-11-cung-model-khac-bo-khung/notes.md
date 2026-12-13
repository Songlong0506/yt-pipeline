# Ghi chú nghiên cứu — Cùng một model, sao công cụ này code giỏi hơn công cụ kia?

Chạy không có người (`unattended`), chủ đề do chủ kênh chọn, bỏ qua bước lập 6 đề xuất.
Khác tập `agent-vs-chatbot` (định nghĩa vòng lặp) và `context-engineering` (ngữ cảnh nói chung): tập này trả lời vì sao
cùng động cơ mà xe chạy khác nhau. Cảnh 05 nhắc rõ phần vòng lặp đã có tập riêng; cảnh 22 nhắc phanh/hộp cát đã có tập riêng.

## Dữ kiện đã kiểm chứng

| Cảnh | Dữ kiện dùng trong lời đọc | Nguồn | Đọc từ |
|---|---|---|---|
| 01, 06 | GPT-5.5: Cursor 87,2% chạy đúng chức năng, Codex 61,5%; cùng model, cùng tuần; chênh 25,7 điểm | [E] | bài gốc |
| 02 | Cursor chạy cả model Claude và GPT; Claude Code chạy Claude; Codex chạy GPT | [E], [E2], [C2] | bài gốc |
| 03 | "Agent = Model + Harness"; harness là mọi thứ trong agent trừ model | [B] | bài gốc |
| 06 | Endor chỉ nêu các khả năng về nguyên nhân, không tách biến | [E] | bài gốc |
| 07 | deepagents-cli 52,8 → 66,5 trên Terminal Bench 2.0, giữ nguyên gpt-5.2-codex, 17/02/2026 | [L] | bài gốc |
| 08 | 169 bài SWE-bench Verified, cửa sổ 20.480 token, cùng Qwen3.6: giải trọn 43 → 72 | [P] | bản HTML arXiv |
| 08 | Bộ khung đóng băng, không chỉnh lại, giúp 3 model khác: Devstral 22 → 53, Nemotron 16 → 25, Qwen3.8 32 → 54 | [P] | bản HTML arXiv |
| 09 | Cửa sổ 262.144 token: Verified 102 / 101, Pro 101 / 99 (FeatureBench vẫn tăng F2PF 23,9% → 30,7%) | [P] | bản HTML arXiv |
| 09 | 4 model mở chạy local, nén 4 bit; chưa thử model hosted | [P] | bản HTML arXiv |
| 09 | Tác giả là người viết bộ khung Yuj được đánh giá | [P] | bản HTML arXiv |
| 10 | Nhóm đối chứng gửi nguyên lịch sử, dừng khi không còn vừa cửa sổ, kể cả bản vá dở | [P] | bản HTML arXiv |
| 11 | Bắt đầu cắt ở nửa cửa sổ; giữ nguyên 4 kết quả mới nhất; cũ hơn rút ngắn theo tầng, giữ đầu và cuối, có dấu lược; lịch sử đầy đủ vẫn lưu | [P] | bản HTML arXiv |
| 12 | `clear_tool_uses_20250919`: xoá kết quả công cụ cũ nhất trước, thay bằng placeholder | [D] | tài liệu gốc |
| 12 | "compaction isn't sufficient" với việc dài nhiều phiên | [A] | bài gốc |
| 12 | Tóm tắt/rút gọn có thể làm rơi chi tiết | [C1] (khi tóm tắt lúc đổi model) | bài gốc |
| 13 | Claude Code tự thử lại lỗi tạm thời, mặc định tới 10 lần, backoff luỹ thừa; không chạy lại khi đã xong tool call vì có thể chạy hai lần | [CC] | tài liệu gốc |
| 14 | Agent thử biến thể của cùng một cách sai, có trace hơn 10 lần | [L] | bài gốc |
| 15 | Bộ phát hiện theo luật, không gọi model: lệnh hỏng lặp lại, lỗi giống hệt, đọc lại mà không sửa; nhắn model thử cách khác | [P] | bản HTML arXiv |
| 15 | Model có thể đi tiếp đường cũ nếu tin mình đúng | [L] | bài gốc |
| 16 | Viết xong, tự đọc lại, thấy đúng, dừng mà không chạy test | [L] | bài gốc |
| 16 | "Claude declares victory on the entire project too early" | [A] | bài gốc |
| 17 | Sensor quan sát sau khi agent làm để tự sửa; test, linter là loại tất định, nhanh | [B] | bài gốc |
| 18 | Có tool `read_lints` mà Codex không gọi đều; phải thêm dòng dặn thẳng | [C2] | bài gốc |
| 18 | Chặn lúc sắp dừng, nhắc đối chiếu yêu cầu (PreCompletionChecklistMiddleware) | [L] | bài gốc |
| 19 | Sensor khó bắt hiểu sai yêu cầu, làm thừa tính năng; không nói rõ yêu cầu thì sensor không biết đúng sai | [B] | bài gốc |
| 20 | Mỗi dòng AGENTS.md dựa trên một hành vi xấu của agent, "almost completely resolved them all" | [H] | bài gốc |
| 21 | Model OpenAI dùng patch, Anthropic dùng thay chuỗi, đúng định dạng được huấn luyện | [C1] | bài gốc |
| 21 | Bỏ reasoning traces của GPT-5-Codex: tụt 30% trên Cursor Bench | [C2] | bài gốc |
| 23 | Phần trong (hãng) / phần ngoài (người dùng) | [T] | trang gốc |
| 25 | Bản có bộ khung dùng nhiều lượt gọi, token và thời gian hơn | [P] | bản HTML arXiv |
| 25 | Guardrail là cách chữa tạm, sẽ thừa khi model tốt lên | [L] | bài gốc |
| 25 | Kết quả dao động, Endor nêu biên ±2–3 điểm | [E] | bài gốc |

### Những chỗ Claude suy luận từ nguồn, chủ kênh nên xem
- Cảnh 09, "chỗ càng chật, bộ khung càng tạo khác biệt": suy ra từ số liệu [P], không phải câu nguyên văn. FeatureBench ở cửa sổ rộng vẫn tăng F2PF, nên lời đọc chỉ nói "hai trong ba bộ đề".
- Cảnh 12, "cắt quá tay có thể mất chi tiết": [C1] nói về tóm tắt lúc đổi model, được áp sang việc cắt kết quả.
- Cảnh 14, "chỉ tốn thêm tiền": suy ra từ cách tính phí theo token.
- Cảnh 23, xếp "cách thử lại" vào phần trong: [T] liệt kê vòng lặp công cụ, quản lý ngữ cảnh, sub-agent, prompt có sẵn; việc thử lại lấy từ [CC].
- Cảnh 24, "dòng chữ thì agent có thể bỏ qua": suy ra từ [C2] và phân loại tất định/không tất định của [B].

### Giới hạn của số liệu (đã nói trong video, cảnh 06, 09)
- **[E] là so sánh hai sản phẩm**, không phải thí nghiệm tách biến; bộ đề thiên về bài bảo mật; Endor là hãng bán sản phẩm bảo mật. Các bảng sau có số khác (Cursor + GPT-5.5 có lúc 84,9%), nên 87,2/61,5 là ảnh chụp tháng 4/2026. Video nói rõ "công bố tháng tư năm nay".
- **[P]**: mỗi bài chạy một lượt mỗi nhánh, gói bộ khung thử nguyên cụm chứ không tách từng luật, một số hàng dùng phiên bản bộ khung sớm hơn, tác giả là người viết bộ khung.
- **Short `a`** gồm cảnh 03 + 08 nên không có câu giới hạn của cảnh 09; đã đưa vào phần mô tả của Short.

### Đã đọc nhưng không dùng
- OpenAI "Harness engineering" (openai.com/index/harness-engineering): trả về 403, không đọc được nên không dẫn.
- Endor Labs, bài Fable 5 (Cursor 72,6% / Claude Code 59,8%): bài tự ghi ngày chạy mâu thuẫn và Cursor phục vụ lẫn hai biến thể model, nên không đưa vào.
- Con số "6x" do blog thứ cấp gán cho một bài Stanford/MIT và các số SEAL: không tìm được bản gốc.
- Thoughtworks về sensor: trùng ý với [B].

## Cảnh author_insight (24, 25)

**Claude viết**, dạng nhận định và lời khuyên có cơ sở từ nguồn, không phải trải nghiệm thật của chủ kênh. Câu hỏi gợi ý để thay bằng trải nghiệm thật nếu có:

1. Bạn đã đổi công cụ mà giữ nguyên model chưa? Thấy khác rõ nhất ở đâu (tốc độ, số lần sửa, chất lượng code)?
2. File hướng dẫn nào, hay dòng nào trong đó, giúp agent của bạn làm đúng nhất?
3. Có lỗi nào agent mắc đi mắc lại, và bạn đã chặn nó bằng cách nào (một dòng dặn, một test, một hook)?

## Cần chọn cách đọc

Không có từ nào bị `pronounce.py scan` đánh dấu đọc như tiếng Việt. "AGENTS" và "CLAUDE" viết hoa từng bị đánh dấu ở cảnh 20; đã bỏ khỏi lời đọc và đưa lên hình (chip AGENTS.md, CLAUDE.md).
Nên nghe kỹ khi có giọng thật: "LangChain" (nửa đầu có âm kiểu Việt `lˈaːŋ`), "GPT năm chấm năm".

## Ghi chú dựng hình

- Ẩn dụ chủ đạo (`shared.js`): động cơ, xe trần, xe đủ đồ, kính chắn gió, cần gạt, bánh xe trong bùn, taplô, vô lăng. Linh vật Hộp lần lượt gắn từng món.
- Không dùng logo hãng: Cursor, Codex, Claude, Anthropic, Endor chỉ là chữ thường trên nhãn. Không vẽ chân dung người thật (cảnh 20).
- Cảnh trong Shorts, cần đẹp cả 9:16: 03, 08, 16, 17.
- Đổi nhịp: cảnh 16 (hài), 22 (`data-look="spot"`).

## Nguồn

- [P] Sydney Lewis (26/08/2026), Same Model, Different Harness: Different Coding-Agent Results — https://arxiv.org/abs/2608.26218 (bản đọc: https://arxiv.org/html/2608.26218v1)
- [B] Birgitta Böckeler (02/04/2026), Harness engineering for coding agent users — https://martinfowler.com/articles/harness-engineering.html
- [L] LangChain (17/02/2026), Improving Deep Agents with harness engineering — https://www.langchain.com/blog/improving-deep-agents-with-harness-engineering
- [E] Endor Labs (27/04/2026), GPT-5.5 sets a new code security record with Cursor, not Codex — https://endorlabs.com/learn/gpt-5-5-sets-a-new-code-security-record-with-cursor-not-codex-in-agent-security-league
- [E2] Endor Labs (17/06/2026), Claude Fable 5, take two (chỉ dùng để xác nhận Cursor và Claude Code cùng chạy model Claude) — https://www.endorlabs.com/learn/claude-fable-5-take-two-same-model-different-harness-and-a-very-different-result
- [C1] Cursor (30/04/2026), Continually improving our agent harness — https://cursor.com/blog/continually-improving-agent-harness
- [C2] Cursor (04/12/2025), Improving Cursor's agent for OpenAI Codex models — https://cursor.com/blog/codex-model-harness
- [A] Anthropic (26/11/2025), Effective harnesses for long-running agents — https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents
- [D] Claude API docs, Context editing — https://platform.claude.com/docs/en/build-with-claude/context-editing
- [CC] Claude Code docs, Error reference — https://code.claude.com/docs/en/errors.md
- [H] Mitchell Hashimoto, My AI adoption journey — https://mitchellh.com/writing/my-ai-adoption-journey
- [T] Tessl, Harness engineering — https://tessl.io/patterns/agentic-development-workflow/harness-engineering/
