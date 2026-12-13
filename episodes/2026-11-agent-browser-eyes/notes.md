# Ghi chú nghiên cứu — AI agent tự lướt web thay bạn: nó 'nhìn' trang web bằng cách nào?

Lựa chọn khi chạy không có người: viết đúng chủ đề chủ kênh đã chọn, bỏ qua bước lập 6 đề xuất. Ẩn dụ chủ đạo là
**trang web hai lớp**: lớp ảnh màu (cho người, và cho agent chụp màn hình) và lớp khung chữ đánh nhãn `@e1`, `@e2`
(cho agent đọc cây trợ năng). Ví dụ xuyên suốt: form đặt bàn ở một quán lẩu hư cấu "Quán Lẩu Nhà Mây".
Tập này tránh trùng các tập `agent-vs-chatbot` (vòng lặp), `mcp-usbc` (MCP), `agent-sandbox` (hộp cát) và
`prompt-injection` — chỉ nhắc injection một câu ở cảnh 18 làm lý do để trả quyền cho người.

Slug: lệnh `new_episode.py` tự thêm tiền tố tháng, nên slug là `2026-11-agent-browser-eyes`.

Nguồn:
- [A] LangChain — How We Optimized Browser Use for Deep Agents (Sydney Runkle, 3/11/2026) — blog kỹ thuật, có số đo.
- [B] Claude Docs — Computer use tool (tài liệu chính hãng Anthropic).
- [C] vercel-labs/agent-browser — README (nguồn gốc).
- [D] agent-browser docs — Snapshots. [D2] agent-browser docs — Security.
- [E] Microsoft — Playwright MCP README.
- [F] MDN — Accessibility tree. [F2] MDN — aria-label.
- [G] Tessera — bài về agent-browser (7/11/2026) — **thứ cấp**, chỉ dùng cho cách đặt vấn đề, mọi dữ kiện kỹ thuật lấy từ [C]/[D].
- [H] Littlewolf Labs News — OpenCode Browse (7/11/2026) — **thứ cấp** (trích bài X của @opencode và trang sản phẩm;
  trang `opencode.ai/browse` trả 404 khi kiểm tra nên không đọc được bản gốc).

## Dữ kiện đã kiểm chứng

### Bối cảnh (cảnh 02)
- Agent cá nhân "plan cross-country road trips, cancel unused subscriptions, and list cars for sale, all on sites with
  no public APIs". — [A]
- "DataDome saw agentic browser requests jump 4.7x in September alone." — [A] (LangChain dẫn lại DataDome; lời đọc
  ghi rõ "theo LangChain"/hãng DataDome. Không rõ so với tháng nào — lời đọc chỉ nói "tăng gấp 4,7 lần, chỉ riêng tháng Chín".)
- Giải thích "API là cổng riêng để máy gọi vào" là diễn giải của kịch bản.

### Cách một: chụp màn hình + toạ độ (cảnh 04–08)
- Computer use cho Claude "screenshot capabilities and mouse/keyboard control"; công cụ gồm `screenshot`, `left_click`,
  `type`, `zoom`… — [B]
- Model trả toạ độ dạng `"coordinate": [x, y]`; ví dụ trong tài liệu có `[500, 300]`. Sau một loạt thao tác, Claude
  thường kết thúc bằng `screenshot` để quan sát kết quả. — [B]
- "Coordinates are in screenshot pixels" — toạ độ tính trên ảnh mình gửi; nếu thu nhỏ ảnh thì phải phóng toạ độ ngược
  lại. Ảnh phải vừa giới hạn kích thước của model, API không tự thu nhỏ. — [B]
- Bảng xử lý sự cố: "Clicks consistently offset in one direction" → toạ độ áp lên màn hình khác cỡ mà không đổi tỉ lệ;
  "on macOS Retina displays, account for the 2x device pixel ratio". — [B]
- "Clicks land in the right area but miss the target" → mục tiêu quá nhỏ, mất chi tiết khi thu nhỏ; "Claude clicks the
  wrong element entirely" → hướng dẫn mơ hồ hoặc "visually similar elements nearby". — [B]
- Giới hạn: "Claude might make mistakes or hallucinate when outputting specific coordinates". — [B]
- Mỗi ảnh chụp "roughly 1,000–1,800 input tokens each"; vòng lặp dài tích ảnh rất nhanh. — [B]
- (Không đưa vào lời đọc) Ảnh chụp trung bình 89 KB mỗi lần trong lượt chạy WebTailBench. — [A]
- Ví dụ nút "Đặt bàn"/"Đặt cọc" giống nhau là ví dụ minh hoạ.

### Cách hai: cây trợ năng (cảnh 09–12)
- Trình duyệt dựng DOM rồi dựng cây trợ năng từ DOM, dùng cho công nghệ hỗ trợ như phần mềm đọc màn hình; mỗi đối tượng
  có name, description, role, state (vd. checkbox đã tích/chưa). — [F] (lời đọc nêu ba: tên, vai trò, trạng thái)
- `snapshot` trả về cây trợ năng dạng chữ gọn, mỗi phần tử một nhãn như `@e1`; agent bấm theo nhãn, đọc lại trang,
  lặp lại. `snapshot -i` chỉ giữ phần tử tương tác (nút, link, ô nhập). — [C], [D]
- Ví dụ trong README: snapshot của `example.com` là đúng một dòng `- link "Learn more" [ref=e1]`. — [C]
- Stagehand: `snapshot` "reads the page's accessibility tree and labels interactive elements with IDs"; agent không phải
  đọc HTML thô hay viết selector. — [A]
- Playwright MCP: "interact with web pages through structured accessibility snapshots, bypassing the need for screenshots
  or visually-tuned models"; "No vision models needed"; "Deterministic tool application. Avoids ambiguity common with
  screenshot-based approaches." Toạ độ chỉ là tuỳ chọn bật thêm (`--caps=vision`). — [E]
- Model chỉ đọc chữ cũng lái được trình duyệt — [G] (thứ cấp), cùng ý với "No vision models needed" của [E].
- "A ref keeps pointing at its DOM node while that node exists" — nhãn bám theo phần tử, không theo toạ độ. — [D]
  (Cảnh nút trôi vì quảng cáo chen vào là minh hoạ.) Diễn giải "tất định = cùng lệnh thì trúng cùng một thứ" là của kịch bản.

### Khi trang thay đổi (cảnh 13–14)
- "A click fails, instead of reporting success, when the target is hidden, disabled, outside the viewport, or covered by
  another element such as a consent banner. Dismiss the covering element, take a new snapshot, and retry." — [C]
- Với computer use, kết quả của thao tác không phải chụp ảnh chỉ cần "a short text such as `OK`"; và "Claude sometimes acts
  as if its actions succeeded without explicitly checking their results" — tài liệu khuyên chụp lại sau mỗi bước để kiểm tra. — [B]
- Tình huống banner trồi lên ngay sau khi chụp là ví dụ minh hoạ (cách đặt vấn đề tương tự ở [G]).
- "Refs describe the page at the time of the snapshot. After navigation or a DOM change, take a new snapshot." — [C]
- "When duplicates make the match ambiguous, the action fails without acting." — [D]

### Điểm mù và cái giá (cảnh 15–17)
- Nút chỉ chứa icon SVG, không có chữ, thì không có tên truy cập (accessible name) → cần `aria-label`. — [F2]
- `screenshot --annotate` dán nhãn số `[N]` lên phần tử tương tác, mỗi `[N]` ứng với `@eN`; hữu ích "for unlabeled icons,
  canvas content, or visual layout verification". — [D]
- "The accessibility tree is not the rendered page, so anything that only exists visually is invisible to the agent." — [G]
- LangChain so **bảy** bộ công cụ trên WebVoyager **100 việc** (Claude Sonnet 5.5): mọi bộ làm xong 78–90%; Stagehand 90%
  với **$1,98** tổng; Playwright MCP 78% với **$26,71**, "about 13x the cost". — [A]
- Một lần `navigate` qua MCP server của Browserbase trả về trung vị **~17.000 ký tự**; `run` của Stagehand trả về trung vị
  **117 ký tự**; Stagehand trung bình **10 bước/việc**, Playwright MCP **26**. — [A]
- Kết luận của [A]: lợi ích lớn nhất đến từ công cụ, "mostly from how much they send back to the model and how many turns they take".
- Lưu ý chính xác: cả Stagehand và Playwright MCP đều đọc cây trợ năng — khoảng chênh 13 lần **không phải** chênh giữa ảnh
  chụp và cây chữ, mà do cách thiết kế công cụ. Lời đọc cảnh 16–17 nói đúng như vậy.

### Trả quyền cho người (cảnh 18–20)
- "Instructions on webpages or contained in images might override your instructions or cause Claude to make mistakes." — [B]
- Khuyến nghị an toàn: tránh cho model truy cập dữ liệu nhạy cảm "such as account login information"; người xác nhận các
  quyết định có hậu quả thật "such as accepting cookies, completing financial transactions, or agreeing to terms of service". — [B]
- OpenCode Browse (công bố 7/11/2026): MCP server + extension Chromium cho agent lái trình duyệt thật của bạn; "When it's your
  turn, for a login, a 2FA prompt or a payment, they hand the tab back to you and continue once you click Continue";
  có allowlist giới hạn trang. — [H] (thứ cấp)
- agent-browser: auth vault — "Passwords stored in the auth vault are never included in LLM context"; `--allowed-domains`
  chặn tên miền ngoài danh sách; `--confirm-actions` bắt duyệt thao tác nguy hiểm (eval, tải xuống, tải lên). Các điều khiển
  này phải tự bật (opt-in). — [D2]

## Cảnh author_insight (21, 22)

Claude viết, ở dạng mẹo/nhận định có cơ sở từ các nguồn trên — **không phải trải nghiệm thật của chủ kênh**, không có số
liệu "đo được". Cơ sở: đọc cây chữ làm mặc định, chỉ dùng ảnh khi gặp canvas/nút không tên ([D], [E]); kiểm tra lại sau mỗi
bước thay vì tin "OK" ([B]); không đưa thông tin đăng nhập, dùng môi trường ít quyền ([B]) → gợi ý hồ sơ trình duyệt riêng
(nhận định của kịch bản); giữ đăng nhập, mã hai lớp, thanh toán cho người ([B], [H]); allowlist hẹp ([D2], [H]);
đặt `aria-label` cho nút icon ([F2]) — ý "cũng giúp agent bấm đúng" là suy luận từ việc agent đọc tên trong cây trợ năng.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Bạn đã cho agent tự làm việc gì trên trình duyệt (điền form, so giá, kiểm thử web mình làm)? Nó vấp ở bước nào?
2. Bước nào bạn nhất định giữ lại để tự bấm — và đã có lần nào agent suýt bấm một nút bạn không muốn chưa?
3. Bạn dùng công cụ đọc cây chữ hay chụp ảnh? Có trang nào buộc bạn phải bật ảnh chụp (canvas, nút không tên)?

## Cần chọn cách đọc

`pronounce.py scan` không báo từ nào đang bị đọc như tiếng Việt. Mọi từ tiếng Anh (agent, accessibility tree, Playwright,
Vercel, LangChain, DataDome, canvas, cookie, aria-label, Retina…) đều được phiên âm kiểu Anh; MCP đã có trong từ điển kênh.
Hai chỗ nên nghe lại sau khi tạo giọng:
1. "OK" (cảnh 13, 21) — VieNeu đọc gần "ô ka". Nếu nghe lạ: `python tools/pronounce.py try "OK" "okay" "ô kê"`.
2. "e một, e hai" (cảnh 10, 11, 12, 15) — viết bằng chữ Việt để đọc tự nhiên; trên hình vẫn hiện `@e1`, `@e2`.

## Ghi chú cho người dựng
- Ẩn dụ chủ đạo (trang đặt bàn tách hai tấm kính: tấm ảnh màu phía trên, tấm khung chữ nét đứt có nhãn tím `@eN` phía
  dưới; chấm đỏ = cú bấm theo toạ độ; sợi dây tím = nhãn bám vào nút; chìa khoá vàng = thông tin đăng nhập) nên vẽ một lần
  trong `scenes/shared.js` và tái dùng.
- Màu: `--acc` (cam) cho nút "Đặt bàn", `--acc3` (tím) cho nhãn `@eN`/lớp chữ, `--warn` cho chấm bấm trượt/lỗi.
- Cảnh đổi nhịp: 08 và 22 (`data-look="spot"`), 13 (banner trồi lên + rung máy), 16 (biểu đồ cột lớn).
- Cảnh 13 → 14 nối liền hình (`"transition": "cut"`), cùng bố cục trang + terminal.
- Short a = cảnh 09 + 10, Short b = cảnh 13 + 14 → các cảnh này cần đẹp cả ở khung dọc 9:16.
- Không dùng logo LangChain/Vercel/Microsoft/Anthropic/OpenCode: tên chỉ viết bằng chữ thường. Tên quán lẩu là hư cấu.

## Nguồn

- [A] https://www.langchain.com/blog/how-we-optimized-browser-use-for-deep-agents
- [B] https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool
- [C] https://github.com/vercel-labs/agent-browser
- [D] https://agent-browser.dev/snapshots
- [D2] https://agent-browser.dev/security
- [E] https://github.com/microsoft/playwright-mcp
- [F] https://developer.mozilla.org/en-US/docs/Glossary/Accessibility_tree
- [F2] https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Attributes/aria-label
- [G] https://thetesserapress.com/articles/vercel-labsagent-browser (thứ cấp)
- [H] https://news.littlewolflabs.com/posts/2026-11-07-opencode-browse (thứ cấp)
