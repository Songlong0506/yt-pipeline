# Ghi chú nghiên cứu — Cho AI agent chạy lệnh trên máy bạn: 'hộp cát' bảo vệ thế nào?

Lựa chọn khi chạy không có người: viết đúng chủ đề chủ kênh đã chọn, bỏ qua bước lập 6 đề xuất. Ẩn dụ chủ đạo
là **hộp kính** (linh vật Hộp ngồi trong) với **cửa file** chỉ mở vào thư mục dự án và **cửa mạng** có người gác
cầm danh sách tên miền. Tập này tránh trùng tập `2026-11-prompt-injection` (cách tấn công) — chỉ nhắc injection
một câu ở cảnh 03 rồi chuyển sang lớp phòng thủ khi agent *đã* bị lừa.

Nguồn: [A] Anthropic Engineering, [B] bài cùng tên trên claude.com (bản đầu, có chỗ biên tập dở — chỉ dùng phần
trùng khớp với [A]), [C] ChatGPT Learn — Sandbox, [D] Claude Code Docs — Sandboxing, [E] OpenAI Codex — Agent
approvals & security, [F] AutoCoder.dev (nguồn thứ cấp, chỉ dùng làm bối cảnh, không lấy số liệu).

## Dữ kiện đã kiểm chứng

### Hỏi quyền và "mệt mỏi phê duyệt" (cảnh 01–02)
- Claude Code mặc định chạy theo mô hình hỏi quyền: chỉ đọc, xin phép trước khi sửa file hoặc chạy lệnh; một số
  lệnh an toàn như `echo`, `cat` được tự cho phép. — [A]
- Bấm "approve" liên tục làm chậm và dẫn tới **approval fatigue** (mệt mỏi phê duyệt): người dùng không còn chú ý
  kỹ mình đang duyệt gì, khiến việc phát triển kém an toàn hơn. — [A]
- Cụm "hỏi quyền chỉ an toàn bằng mức tỉnh táo của người bấm" là diễn giải của kịch bản, không phải trích dẫn.

### Prompt injection là bối cảnh (cảnh 03)
- Anthropic nêu rủi ro "đặc biệt trong trường hợp prompt injection", ví dụ Claude xoá file bạn không định xoá. — [A], [B]
- Hộp cát nhằm đảm bảo "ngay cả một prompt injection thành công" cũng bị cô lập. — [A]

### Hỏi quyền ≠ hộp cát (cảnh 04)
- "Sandboxing and approvals are different controls that work together. The sandbox defines technical boundaries.
  The approval policy decides when the agent must stop and ask before crossing them." — [C]
- Ví dụ thợ sửa ống nước / phòng tắm là ví dụ minh hoạ do kịch bản đặt ra.

### Hộp cát dựng ở tầng hệ điều hành, bọc cả tiến trình con (cảnh 05)
- Claude Code dựng hộp cát trên tính năng của hệ điều hành: **bubblewrap** trên Linux, **Seatbelt** trên macOS; áp
  dụng cho cả script, chương trình, tiến trình con mà lệnh sinh ra. — [A], [D]
- Codex: hộp cát áp dụng cho các lệnh được sinh ra (git, trình quản lý gói, bộ chạy test), dùng cơ chế gốc của từng
  hệ điều hành (macOS, Linux, WSL2, Windows). — [C]

### 84 phần trăm (cảnh 06)
- "In our internal usage, we've found that sandboxing safely reduces permission prompts by 84%." — [A]
- Trong hộp, lệnh chạy không cần hỏi; chạm ra ngoài thì người dùng được báo ngay và chọn cho hay không. — [A]

### Ba chế độ của Codex (cảnh 07)
- `read-only`: agent xem được file nhưng không sửa file hay chạy lệnh nếu chưa được duyệt. `workspace-write`: đọc,
  sửa trong workspace và chạy lệnh thường ngày trong ranh giới đó — "the default low-friction mode for local work".
  `danger-full-access`: chạy không có hộp cát, "removes the filesystem and network boundaries". — [C]
- Chế độ toàn quyền = `sandbox_mode = "danger-full-access"` + `approval_policy = "never"`. — [C]

### Tường file (cảnh 08–10)
- Hai ranh giới: **filesystem isolation** (chỉ truy cập/sửa thư mục nhất định — ngăn agent bị injection sửa file hệ
  thống nhạy cảm) và **network isolation** (chỉ kết nối server được duyệt — ngăn rò thông tin hay tải mã độc). — [A]
- Mặc định ghi được: thư mục làm việc (và thư mục con), một thư mục tạm theo người dùng, các thư mục thêm bằng
  `--add-dir`; chặn sửa mọi thứ bên ngoài. — [A], [D]
- Codex: mặc định quyền ghi giới hạn trong workspace đang mở; sửa file ngoài workspace phải xin phép. — [E]
- **Protected paths**: ngay trong thư mục được ghi, Claude Code vẫn chặn ghi vào file cấu hình `.claude`, hook,
  `.mcp.json`, file khởi động shell (`.bashrc`, `.zshrc`), `.gitconfig`, `hooks` và `config` trong `.git`. Lý do:
  "A command that could edit those files could grant itself permissions, or add a hook or MCP server that Claude
  Code runs outside the sandbox." — [D]
- Codex: trong `workspace-write`, `.git`, `.agents`, `.codex`, `.aws` ở gốc workspace được bảo vệ chỉ đọc. — [E]
- **Đọc rộng hơn ghi**: mặc định lệnh trong hộp cát của Claude Code đọc được "most of the machine, including
  credential files such as `~/.ssh` and `~/.aws/credentials`"; muốn chặn phải đặt `filesystem.denyRead` /
  `credentials`. — [D] (Chỉ khẳng định cho Claude Code, không suy rộng sang Codex.)
- Biến môi trường được kế thừa, kể cả bí mật trong đó (có tuỳ chọn xoá/che). — [D] (không đưa vào lời đọc)

### Tường mạng (cảnh 11–13)
- Lệnh trong hộp **không có đường ra mạng trực tiếp**: Linux/WSL2 dùng network namespace riêng; macOS chặn mọi kết
  nối trừ tới proxy của hộp cát. — [D]
- Proxy chạy **bên ngoài** hộp cát, kiểm tra hostname của từng kết nối với danh sách tên miền cho phép;
  **danh sách lúc đầu trống**; lần đầu gặp tên miền mới thì hỏi người dùng (tuỳ chế độ quyền). — [A], [D]
- Codex: mặc định agent chạy với **mạng tắt**; `workspace-write` giữ mạng tắt trừ khi bật trong cấu hình. — [E]
- Mục tiêu: "a compromised Claude Code can't steal your SSH keys, or phone home to an attacker's server." — [A]
- Tường mạng có hai mục tiêu: ngăn agent bị injection "leaking sensitive information or downloading malware". — [A]
  (cảnh 13 — chiều vào)
- Khi lệnh chạm ra ngoài hộp, người dùng "will be notified immediately" và chọn cho hay không. — [A] (cảnh 12)

### Thiếu một bức là thủng (cảnh 14–15)
- "Effective sandboxing requires both filesystem and network isolation. Without network isolation, a compromised
  agent could exfiltrate sensitive files like SSH keys; without filesystem isolation, a compromised agent could
  easily escape the sandbox and gain network access." — [A]
- Tài liệu: thiếu tường file, agent bị chiếm có thể "backdoor system resources to gain network access"; khi tắt
  tường file, lệnh có thể ghi những file mà lệnh sau sẽ chạy/đọc (file khởi động shell, file trên `$PATH`,
  `~/.claude/settings.json`) "and use them to widen its own access on the next run". — [D]
- Chi tiết "thêm tên miền lạ vào danh sách được phép" ở cảnh 15 là ví dụ minh hoạ cho việc sửa file cấu hình để
  nới quyền (đúng tinh thần [D]), không phải một vụ việc có thật.

### Kẽ hở (cảnh 16–17)
- "Sandboxing reduces risk but is not a complete isolation boundary." — [D]
- Proxy quyết định theo hostname và **mặc định không giải mã/soi nội dung TLS**; cho phép tên miền rộng như
  `github.com` "can create paths for data exfiltration"; có thể bị lách bằng domain fronting. — [D]
  (Ẩn dụ "chỉ nhìn tên trên phong bì, không mở thư" là diễn giải của kịch bản.)
- `excludedCommands`: lệnh được liệt kê chạy **ngoài** hộp cát — không giới hạn file, không qua proxy, "runs with
  your full access". — [D]
- "Unsandboxed retry escape hatch": lệnh bị chặn thì Claude có thể xin chạy lại ngoài hộp
  (`dangerouslyDisableSandbox`); tài liệu khuyên từ chối khi đang thử hộp, và có chế độ strict để tắt lối này. — [D]
- Chọn "Yes, and don't ask again" lưu một luật cho phép vào settings, tên miền đó được phép cả ở các phiên sau. — [D]
  Bối cảnh thêm: một lần duyệt được lưu lại trở thành chính sách thường trực — [F] (thứ cấp, chỉ để tham khảo).

### Đừng để khoá trong hộp (cảnh 18)
- Claude Code on the web chạy mỗi phiên trong một hộp cát cách ly trên đám mây; thông tin nhạy cảm (khoá git,
  khoá ký) **không bao giờ nằm trong hộp**. Proxy riêng xử lý git: trong hộp chỉ có một credential phạm vi hẹp;
  proxy kiểm tra nội dung (vd. chỉ được push lên nhánh đã cấu hình) rồi mới gắn token thật trước khi gửi lên
  GitHub. — [A]

### Mẹo áp dụng (cảnh 19–20)
- Codex có ba chế độ: `read-only`, `workspace-write` (mặc định cho việc ở máy), `danger-full-access` (bỏ hết ranh
  giới file và mạng, "should be used only when you want the agent to act with full access"). — [C]
- Chế độ "Auto": ghi/chạy trong workspace tự động, xin phép khi sửa ngoài workspace hoặc dùng mạng. — [E]
- "Choose the narrowest scope… Keep the project boundary as the default; use separate projects or worktrees
  instead of broadening access across unrelated repositories." — [C]
- Chặn đọc khoá: `denyRead` / `credentials` với `~/.ssh`, `~/.aws/credentials` (ví dụ trong tài liệu). — [D]
- Thử hộp: nhờ agent chạy `touch ~/sandbox-probe` — phải báo lỗi (`Operation not permitted` / `Read-only file
  system`); nếu tạo được file mà thư mục home không nằm trong vùng được ghi thì hộp chưa hoạt động. — [D]
- Khuyên chạy chế độ toàn quyền trong máy ảo/container dùng một lần là nhận định của kịch bản, có cơ sở ở [C]
  (cảnh báo về danger-full-access) và [D] (gợi ý chạy cả tiến trình trong dev container / sandbox runtime).

## Cảnh author_insight (19, 20)

Claude viết, ở dạng mẹo/nhận định có cơ sở từ tài liệu chính hãng — **không phải trải nghiệm thật của chủ kênh**,
không có số liệu "đo được". Nội dung: chọn chế độ giữa làm mặc định, chế độ toàn quyền chỉ trong môi trường dùng
xong là bỏ, chặn đọc thư mục khoá, danh sách tên miền hẹp, mỗi dự án một thư mục, thử hộp bằng một lệnh ghi ra
ngoài dự án.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Hằng ngày bạn chạy coding agent ở chế độ nào (hỏi từng bước, tự duyệt trong dự án, hay toàn quyền)? Vì sao?
2. Có lần nào agent làm điều bạn không ngờ (chạy lệnh lạ, sửa file ngoài dự án, gọi tới một trang lạ) khiến bạn
   siết quyền lại không? Bạn đã đổi cấu hình gì?
3. Danh sách tên miền bạn cho phép trong dự án thật gồm những gì — có tên miền nào bạn từng mở rộng quá rồi phải thu hẹp?

## Cần chọn cách đọc

`pronounce.py scan` chỉ báo **SSH** (xuất hiện ở cảnh 10, 12, 14, 19): VieNeu đang đánh vần kiểu Việt
"ét ét hát". Các từ tiếng Anh khác (agent, sandbox, proxy, Seatbelt, bubblewrap, Codex, git, GitHub, container,
danger…) đã được đọc kiểu Anh. Đây là thuật ngữ nên giữ, chủ kênh nghe thử rồi chọn:
1. Để nguyên "SSH" — "ét ét hát" cũng là cách nhiều dân IT Việt vẫn nói, có thể chấp nhận được.
2. Đọc kiểu Anh: `python tools/pronounce.py try "SSH" "es es eitch" "ess ess aitch"`.
3. Viết lại lời đọc thành "khoá đăng nhập máy chủ" ở vài chỗ (giữ chữ SSH trên hình).
KHÔNG tự thêm vào từ điển trước khi chủ kênh chọn bằng tai.

## Ghi chú cho người dựng
- Ẩn dụ chủ đạo (hộp kính, vách file trái / vách mạng phải, ô cửa + người gác + bảng danh sách tên miền, chìa
  khoá vàng = khoá bí mật) nên vẽ một lần trong `scenes/shared.js` và tái dùng mọi cảnh.
- Cảnh 06 là cảnh đổi nhịp (`data-look="spot"`). Cảnh 14 và 15 là cặp đối xứng (bỏ vách mạng / bỏ vách file) —
  có thể dùng `"transition": "cut"` giữa chúng.
- Short a = cảnh 04 + 05, Short b = cảnh 14 + 15 → các cảnh này cần đẹp cả ở khung dọc 9:16.
- Không dùng logo Claude/Codex/GitHub: tên sản phẩm chỉ viết bằng chữ thường.

## Nguồn

- [A] Anthropic Engineering — "Beyond permission prompts: making Claude Code more secure and autonomous" (20/10/2025):
  https://www.anthropic.com/engineering/claude-code-sandboxing
- [B] claude.com — cùng bài (bản đăng lại): https://claude.com/resources/articles/beyond-permission-prompts-making-claude-code-more-secure-and-autonomous
- [C] ChatGPT Learn — Sandbox: https://learn.chatgpt.com/docs/sandboxing
- [D] Claude Code Docs — Configure the sandboxed Bash tool: https://code.claude.com/docs/en/sandboxing
- [E] OpenAI Codex — Agent approvals & security: https://developers.openai.com/codex/agent-approvals-security
- [F] AutoCoder.dev — "AI Coding Agent Orchestration: The 2026 Control Plane" (26/10/2026, thứ cấp):
  https://autocoder.dev/blog/ai-coding-agent-orchestration-control-plane-2026
