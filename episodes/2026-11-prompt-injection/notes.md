# Ghi chú nghiên cứu — Prompt injection: lỗ hổng số 1 của AI agent

## Dữ kiện đã kiểm chứng

- **Prompt injection là lỗ hổng số 1 trong OWASP Top 10 for LLM Applications** (mã LLM01),
  đứng đầu danh sách năm thứ ba liên tiếp. — OWASP (nguồn 1, 4), Infosecurity Magazine (nguồn 2)
- **Định nghĩa OWASP**: "A Prompt Injection Vulnerability occurs when user prompts alter the LLM's
  behavior or output in unintended ways." — OWASP LLM01 (nguồn 4)
- **Gốc rễ**: model không có ranh giới kiến trúc giữa "lệnh" và "dữ liệu". Cả system prompt của người
  lập trình lẫn câu hỏi của người dùng đều tới dưới dạng *cùng một thứ: văn bản ngôn ngữ tự nhiên*
  ("both the developer's system prompt and the end user's query arrive as the same artifact:
  natural-language text"). Khác với SQL injection — cơ sở dữ liệu chặn được bằng parameterized query,
  vì tách được lệnh khỏi dữ liệu; LLM thì không tách được ở tầng model. — Atlan (nguồn 3)
- **Direct injection** (trực tiếp): kẻ tấn công nhập thẳng lệnh độc vào ô chat. Ví dụ "Bỏ qua mọi
  hướng dẫn trước đó" (ignore all previous instructions), đóng vai ("pretend you're an unrestricted AI"),
  moi system prompt. — Atlan (nguồn 3), OWASP (nguồn 4)
- **Indirect injection** (gián tiếp): lệnh độc được giấu trong nội dung bên ngoài mà agent đọc vào khi
  làm việc — trang web, tài liệu, email, comment trong code. Agent không phân biệt được lệnh giấu với
  nội dung hợp lệ xung quanh. Nguy hiểm hơn vì kẻ tấn công *không cần* tiếp cận trực tiếp hệ thống. —
  Atlan (nguồn 3), OWASP (nguồn 4)
- **Số liệu**: Google theo dõi web thấy payload prompt injection độc hại nhúng trong nội dung web
  **tăng 32%** từ tháng 11/2025 đến tháng 2/2026. — Atlan (nguồn 3)
- **Red-team**: trong 1,8 triệu lượt thử injection vào các agent đã triển khai, hơn 60.000 lượt thành
  công khiến agent vi phạm chính sách. — Atlan (nguồn 3)
- **Ví dụ thực tế**:
  - Zero-click: một file Google Docs trông vô hại khiến agent trong IDE gọi tới một server độc, tải
    lệnh về, chạy code Python và lấy cắp secret của lập trình viên. — Atlan (nguồn 3)
  - Devin AI (agent lập trình): bị dụ mở cổng server, lộ access token, cài malware. — Atlan (nguồn 3)
  - Bypass kiểm duyệt quảng cáo (12/2025): payload khiến hệ thống AI duyệt các quảng cáo gian lận mà
    lẽ ra phải chặn. — Atlan (nguồn 3)
- **"Skeleton key"**: khi agent được trao quá nhiều công cụ / quyền quá rộng, một lần injection thành
  công trở thành "chìa khoá vạn năng" cho cả hệ thống. — Atlan / OWASP Agentic 2026 (nguồn 3)
- **Vì sao không có bản vá dứt điểm**: OWASP nói ranh giới lệnh của model "rồi cũng sẽ bị vượt qua"
  ("the model's instruction boundary will eventually be bypassed"), đây là đặc tính cố hữu chứ không
  phải bug. Cách đúng là *giả định* nó sẽ bị phá, rồi giới hạn những gì model được phép làm và những gì
  đầu ra của nó được phép chạm tới. OWASP: "it is unclear if there are fool-proof methods of prevention"
  do bản chất xác suất (stochastic) của mô hình sinh. — Infosecurity (nguồn 2), OWASP (nguồn 4)
- **Lý do lỗ hổng xếp #1 dù ít ca công khai**: các đội phòng thủ chống rất mạnh nên ít exploit "sạch"
  lọt ra cơ sở dữ liệu công khai; con số công khai *thấp hơn* rủi ro thật. — Infosecurity (nguồn 2)
- **Các lớp phòng thủ (giảm thiểu, không diệt tận gốc)** — OWASP (nguồn 4) + Atlan (nguồn 3):
  1. Đặc quyền tối thiểu (least privilege): agent chỉ được chạm đúng công cụ/dữ liệu cần cho việc của nó
     → thu hẹp "bán kính sát thương" khi bị dính.
  2. Lọc đầu vào & tách nhãn nội dung bên ngoài (segregate/identify external content).
  3. Kiểm tra đầu ra: định dạng kỳ vọng; "guardian pattern" — một model nhỏ riêng duyệt hành động dự
     định trước khi thực thi.
  4. Sandbox: chạy công cụ trong container, hạn chế mạng/ổ đĩa; không chạy quyền admin.
  5. Chốt phê duyệt của người (human approval) cho hành động tác động lớn: gửi email, giao dịch tiền,
     deploy code — để cắt chuỗi tấn công tự động.

## Cảnh author_insight (08)

Claude viết (ở dạng nguyên tắc có cơ sở, KHÔNG phải trải nghiệm thật của chủ kênh). Nội dung dựa trên
các mitigation của OWASP/Atlan: tách quyền (least privilege), không cho agent tự thực thi hành động
nguy hiểm mà phải qua người duyệt, và kiểm tra đầu ra.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Khi bạn dựng agent, bạn đã từng gặp tình huống nào agent suýt làm điều nguy hiểm vì đọc phải nội
   dung bên ngoài chưa? Kể lại cụ thể.
2. Bạn tách quyền cho agent như thế nào trong dự án thật — ví dụ công cụ nào bạn KHÔNG bao giờ cho agent
   gọi tự động?
3. Bạn kiểm tra đầu ra của agent bằng cách nào trước khi cho nó gửi/đăng/xoá?

## Cần chọn cách đọc (chủ kênh nghe thử rồi quyết)

- **OWASP**: `pronounce.py scan` cho thấy VieNeu đang đánh vần từng chữ cái theo kiểu Việt
  ("o-vê-ca-a-ét-phê") nghe hơi gượng. Đây là thuật ngữ phải giữ nguyên. Vài phương án nghe thử:
  1. Để nguyên "OWASP" (đọc đánh vần như hiện tại) — chấp nhận được, chỉ xuất hiện ~2 lần.
  2. Nghe thử đọc như một từ "oát" / "o-oát" (giống cách người nói tiếng Anh đọc "oh-wasp").
  3. Thay bằng cụm mô tả trong lời đọc: "một tổ chức chuẩn về bảo mật ứng dụng" và bỏ chữ OWASP
     ở câu nói (vẫn giữ trong phụ đề/nguồn).
  Lệnh nghe thử: `python tools/pronounce.py try "OWASP" "oát" "o oát"`. KHÔNG tự thêm vào từ điển
  trước khi chủ kênh chọn bằng tai.

## Nguồn

1. Atlan — "How Prompt Injection Attacks Compromise AI Agents in 2026":
   https://atlan.com/know/prompt-injection-attacks-ai-agents/
2. Infosecurity Magazine — "Prompt Injection Remains a Top LLM Risk":
   https://www.infosecurity-magazine.com/news/prompt-injection-llm-risk/
3. (trùng nguồn 1 — Atlan là nguồn chính cho các ví dụ và số liệu)
4. OWASP — "LLM01:2025 Prompt Injection":
   https://genai.owasp.org/llmrisk/llm01-prompt-injection/
</content>
</invoke>
