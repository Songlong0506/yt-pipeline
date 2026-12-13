# Ghi chú nghiên cứu — Agent Skills là gì? Dạy AI một quy trình chỉ bằng một file chữ

Chủ đề do chủ kênh chọn (từ 💡 Ý tưởng). Viết ở chế độ không có người (unattended), bỏ bước lập 6 đề xuất.

**Lựa chọn của Claude khi viết:**
- Góc nhìn: trả lời đúng hai câu hỏi của người xem — *khác gì prompt dài* (chương "Skill khác prompt", cảnh 13–14)
  và *khác gì MCP* (chương "Skill khác MCP", cảnh 15–17). Trục giữa của tập là **tiết lộ dần** (cảnh 08–12).
- Ẩn dụ chủ đạo: một góc thư viện — **kệ sách** (mỗi skill là một cuốn, chỉ lộ gáy = tên + mô tả), **bàn đọc**
  (= ngữ cảnh của agent, chỗ sách được mở ra), **ổ cắm trên tường** (= MCP, dây cáp nối ra công cụ). Linh vật Hộp
  là agent. Câu chốt: "MCP cho agent tay chân, skill cho agent bí quyết".
- Tránh trùng tập cũ: tập MCP (`2026-11-mcp-usbc`) nói về giao thức kết nối N×M → tập này chỉ nhắc MCP một cảnh (15)
  để phân vai. Tập context engineering (`2026-11-context-engineering`) có nhắc "nạp đúng lúc" chung chung → tập này
  đi sâu vào cơ chế cụ thể của skill (3 tầng, số token, script), không lặp lại phần "context rot".
- Ví dụ xuyên suốt "báo cáo tuần" (`bao-cao-tuan`) và ví dụ "phân loại issue" là **ví dụ minh hoạ** do Claude đặt ra.
- Phép tính 100 skill × 100 token (cảnh 11) là **ví dụ tính nhẩm** dựa trên con số "~100 token mỗi skill" và
  "SKILL.md nên dưới 5.000 token" của đặc tả — không phải số đo thực tế. Trên hình có chip "ví dụ tính nhẩm".
- Tên sản phẩm (Claude, Codex, Cursor, Visual Studio Code, GitHub) chỉ hiện bằng chữ, **không dùng logo**.
- Giao diện: mặc định của kênh (`paper`), không ghim theme. Độ dài ước tính 6:01 (22 cảnh) — có thể dài thêm khi thu giọng thật.

## Nguồn

1. **Anthropic Engineering — Equipping agents for the real world with Agent Skills** (16/10/2025) — https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills
2. **Claude — Skills explained: How Skills compares to prompts, Projects, MCP, and subagents** — https://claude.com/resources/articles/skills-explained
3. **Claude — Introducing Agent Skills** (cập nhật 18/12/2025) — https://claude.com/resources/articles/skills
4. **Agent Skills — Specification** (agentskills.io) — https://agentskills.io/specification (và trang tổng quan https://agentskills.io/home)
5. **Claude Docs — Skill authoring best practices** — https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices
6. **Vercel — Agent skills explained: An FAQ** (26/01/2026) — https://vercel.com/blog/agent-skills-explained-an-faq
7. **Google Cloud — Agent skills: What are they and how do they work?** (cập nhật 19/08/2026) — https://cloud.google.com/discover/ai-agent-skills
8. **OpenAI — Build skills (Codex)** — https://developers.openai.com/codex/skills
9. **Cursor Docs — Agent Skills** — https://cursor.com/docs/context/skills
10. **VentureBeat — Anthropic launches enterprise 'Agent Skills' and opens the standard** (18/12/2025) — https://venturebeat.com/technology/anthropic-launches-enterprise-agent-skills-and-opens-the-standard

## Dữ kiện đã kiểm chứng (kèm nguồn)

- **Prompt "trôi"**: hai người hỏi cùng một việc mà ra kết quả khác nhau vì dùng chữ khác nhau; quy ước quy trình bị
  thất lạc; nếu quy ước chỉ nằm trong lịch sử chat của ai đó thì không review, không cập nhật có hệ thống được. [6]
  → cảnh 03.
- **Nhồi hết chỉ dẫn vào prompt/system prompt làm phình ngữ cảnh**, chỉ dẫn quan trọng bị chôn vùi; prompt truyền thống
  nạp mọi chỉ dẫn từ đầu, phí cửa sổ ngữ cảnh và có thể làm model kém đi. [6][7] → cảnh 04 (con số "mười quy trình" là giả sử).
- **Skill là một thư mục, tối thiểu có file `SKILL.md`**; file bắt đầu bằng YAML frontmatter với hai trường bắt buộc
  `name` và `description`, sau đó là phần thân Markdown chứa hướng dẫn. [1][4] → cảnh 05.
- **Viết bằng ngôn ngữ thường, không cần biết lập trình.** [7] → cảnh 05.
- **`name`**: chữ thường, số, gạch nối, tối đa 64 ký tự, trùng tên thư mục; **`description`**: tối đa 1.024 ký tự, nên nói
  rõ skill làm gì và khi nào dùng. [4][5] → cảnh 06 (tên hiển thị `bao-cao-tuan` theo đúng quy tắc).
- **Anthropic ví việc viết skill như soạn sổ hướng dẫn cho nhân viên mới** ("onboarding guide for a new hire"). [1] → cảnh 07.
- **Thư mục tuỳ chọn**: `scripts/` (code chạy được), `references/` (tài liệu đọc khi cần), `assets/` (mẫu, hình, dữ liệu);
  chỉ `SKILL.md` là bắt buộc. [4][6] → cảnh 07.
- **Tiết lộ dần (progressive disclosure), 3 tầng**: (1) lúc khởi động, agent nạp sẵn `name` + `description` của mọi skill
  vào system prompt (~100 token mỗi skill); (2) khi việc khớp, agent đọc toàn bộ `SKILL.md` (khuyến nghị < 5.000 token,
  < 500 dòng); (3) file phụ, script chỉ nạp khi cần. [1][2][4][7] → cảnh 08–10.
- **Ví dụ skill PDF của Anthropic**: `SKILL.md` trỏ tới `reference.md` và `forms.md`; hướng dẫn điền biểu mẫu tách ra
  `forms.md`, Claude chỉ đọc file đó khi điền biểu mẫu. [1] → cảnh 10.
- **Nhờ vậy cài nhiều skill mà không làm đầy cửa sổ ngữ cảnh**; Google: "cài hàng chục skill với chi phí rất nhỏ". [2][7]
  → cảnh 08, 11. Codex mặc định chỉ dành tối đa 2% cửa sổ ngữ cảnh cho danh sách skill ban đầu [8] (không đưa vào lời đọc).
- **Script**: agent chạy script mà không cần nạp code (hay file đầu vào) vào ngữ cảnh; sắp xếp danh sách bằng sinh token
  tốn hơn nhiều so với chạy thuật toán sắp xếp; code tất định nên kết quả lặp lại được. [1][7] → cảnh 12.
- **Prompt vs skill**: prompt là chỉ dẫn trong cuộc trò chuyện, tạm thời, không giữ qua các cuộc; skill tồn tại qua nhiều
  cuộc và agent tự biết khi nào áp dụng. Mẹo của Anthropic: gõ cùng một prompt lặp lại qua nhiều cuộc → nên làm thành skill;
  việc một lần ("one-off requests") thì dùng prompt. [2] → cảnh 13, 21.
- **Hai cách kích hoạt**: tự động theo `description`, hoặc gọi đích danh. Cursor: gõ `/` rồi tên skill [9]; Codex: `$` hoặc
  `/skills` [8]. Gọi đích danh hữu ích để ép một quy trình hoặc gỡ lỗi khi skill không được áp dụng. [6] → cảnh 14.
- **MCP**: chuẩn mở nối trợ lý AI với hệ thống bên ngoài (Google Drive, GitHub, cơ sở dữ liệu…). [2] → cảnh 15.
- **Phân vai MCP / skill**: "MCP connects Claude to data; Skills teach Claude what to do with that data." Ví dụ của Anthropic:
  "khi truy vấn database, luôn lọc theo khoảng ngày trước" là skill; được truy cập database là MCP. [2] → cảnh 16.
  Google: skill = "procedural memory", MCP = kết nối dữ liệu sống; hai thứ bổ sung nhau, skill thường chứa hướng dẫn cách
  truy vấn MCP server. [7] → cảnh 17. Vercel: "Skills can reference MCP servers". [6]
- **Mốc thời gian**: Anthropic công bố Agent Skills ngày 16/10/2025 [1]; ngày 18/12/2025 công bố thành chuẩn mở tại
  agentskills.io. [3][10] → cảnh 18.
- **Công cụ hỗ trợ cùng chuẩn**: Codex ("Skills build on the open agent skills standard") [8]; Cursor [9]; Microsoft đưa vào
  VS Code và GitHub [10]; Google liệt kê Claude Code, VS Code, Cursor… [7]. "Viết một lần, dùng ở mọi agent hỗ trợ chuẩn" [4].
  Lưu ý: mỗi công cụ có thêm vài trường riêng (vd `paths` của Cursor, `agents/openai.yaml` của Codex) — lời đọc nói
  "dùng được ở các công cụ hỗ trợ chuẩn này", không hứa chạy y hệt.
- **Mô tả mơ hồ khiến skill không được chọn**: Anthropic liệt kê ví dụ dở "Helps with documents", "Processes data"; mô tả
  phải nêu skill làm gì + khi nào dùng + từ khoá cụ thể; Claude dùng mô tả để chọn giữa có thể hơn 100 skill. [5]
  Cursor: không có mô tả thì agent khó tự chọn skill. [9] → cảnh 19.
- **Codex rút gọn mô tả khi cài nhiều skill** → nên đưa ý chính và từ khoá lên đầu mô tả. [8] → cảnh 20.
- **Mỗi skill một việc** [8]; giữ `SKILL.md` gọn, chi tiết dài tách sang file phụ [4][5]; bước cần chính xác (tính toán,
  gọi API) giao cho script tất định [7][1]. → cảnh 20.
- **Bảo mật**: skill độc có thể cài lỗ hổng hoặc xui agent gửi dữ liệu ra ngoài ("exfiltrate data"); chỉ cài từ nguồn
  tin cậy, đọc kỹ file trước khi dùng. [1] Vercel: coi script trong skill như mọi đoạn code khác mình chạy. [6] → cảnh 21.

## Cảnh author_insight (19, 20, 21)

**Claude viết** — nhận định có cơ sở từ tài liệu chính thức, KHÔNG phải trải nghiệm thật của chủ kênh. Nội dung:
(19) skill viết xong mà agent không dùng → thường do mô tả mơ hồ; mô tả tốt nói rõ làm gì, khi nào dùng, kèm từ khoá;
(20) ý chính để đầu mô tả, mỗi skill một việc, bước phải chính xác thì dùng script;
(21) việc một lần thì dùng prompt; chỉ cài skill từ nguồn tin cậy và đọc trước khi cài.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Bạn đã viết skill cho quy trình nào lặp đi lặp lại trong công việc (vd. chính các skill `/draft-scripts`, `/make-video`
   của kênh này)? Trước khi có skill, bạn dặn AI kiểu gì?
2. Có skill nào viết ra rồi agent lại không chịu dùng không? Bạn sửa mô tả thế nào thì nó mới chịu dùng?
3. Có bước nào bạn từng phải chuyển từ lời dặn sang script vì AI làm lúc đúng lúc sai không?

## Phát âm

- `pronounce.py scan` không còn từ nào bị báo. Chữ "SKILL.md" viết hoa bị đánh vần kiểu Việt, nên lời đọc cảnh 05 viết
  thành "skill chấm md" (trên hình vẫn hiện `SKILL.md`). "VS Code" (đọc kiểu "vê ét") đổi thành "Visual Studio Code" ở cảnh 18.
- Nên nghe thử khi thu giọng: **PDF** (cảnh 10) đang được đọc kiểu Việt "pê đê ép" — cách người Việt hay đọc, có lẽ ổn.
  Nếu muốn đọc kiểu Anh, thử: `python tools/pronounce.py try "PDF" "pee dee eff" "P D F"`.
