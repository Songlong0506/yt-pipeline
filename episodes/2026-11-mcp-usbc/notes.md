# Ghi chú nghiên cứu — MCP là gì? (cổng USB-C cho AI)

## Dữ kiện đã kiểm chứng (có nguồn)
- MCP = **Model Context Protocol**, một **chuẩn mở (open standard)** để nối ứng dụng AI với các hệ thống bên
  ngoài: dữ liệu (tệp, cơ sở dữ liệu), công cụ (tìm kiếm, máy tính), và workflow (prompt dựng sẵn).
  — modelcontextprotocol.io (official intro); Anthropic announcement.
- Do **Anthropic** giới thiệu, công bố **25/11/2024**. — Anthropic news; nhiều nguồn.
- Ẩn dụ chính thức: *"Think of MCP like a USB-C port for AI applications."* — official docs. USB-C: một chuẩn
  chung thay cho nhiều loại dây; MCP: một chuẩn chung thay cho nhiều kiểu tích hợp riêng.
- Vấn đề MCP giải: trước đó **mỗi nguồn dữ liệu cần một bản tích hợp riêng** → khó mở rộng ("fragmented
  integrations"). MCP thay bằng **một giao thức duy nhất**. — Anthropic announcement.
- Kiến trúc 3 lớp:
  - **Host**: ứng dụng chứa LLM (Claude Desktop, Cursor, ChatGPT…).
  - **Client (MCP client)**: nằm trong host, quản lý kết nối tới server, dịch yêu cầu.
  - **Server (MCP server)**: gói một công cụ/nguồn dữ liệu và phơi bày khả năng qua giao diện chuẩn.
  — Descope; official architecture docs.
- Ba "primitive" một server có thể mở ra: **Tools** (hàm AI gọi để làm việc), **Resources** (dữ liệu để đọc),
  **Prompts** (mẫu lệnh dựng sẵn). — Descope; official docs.
- Giao tiếp bằng **JSON-RPC 2.0**, qua **stdio** (cùng máy) hoặc **Streamable HTTP** (qua mạng). — Descope.
- Được hỗ trợ rộng: Claude, ChatGPT, VS Code, Cursor… ("build once, integrate everywhere"). — official docs.
- Quản trị trung lập chuyển về **Linux Foundation / Agentic AI Foundation (cuối 2025)**. — Descope.

## Bài toán N×M (góc nhìn của tập — suy luận toán học, không phải số liệu thực)
- Có **N** ứng dụng và **M** công cụ. Nối tay từng cặp ⇒ cần tới **N × M** bản tích hợp.
- Với một chuẩn chung: mỗi ứng dụng "nói MCP" một lần (N), mỗi công cụ "nói MCP" một lần (M) ⇒ chỉ còn **N + M**.
- Ví dụ minh hoạ: 10 ứng dụng × 10 công cụ = 100 kết nối (N×M) so với 10 + 10 = 20 (N+M). **Đây là ví dụ số học
  minh hoạ**, không phải thống kê thực tế.

## Lưu ý minh hoạ (nói rõ là ví dụ, không bịa dữ kiện)
- Các công cụ ví dụ (email, lịch, cơ sở dữ liệu, GitHub, Figma) chỉ để minh hoạ loại tích hợp, không phải liệt kê
  đầy đủ hay quảng cáo sản phẩm.
- Không nêu con số download/số lượng server cụ thể trong lời đọc (các nguồn vênh nhau) — chỉ nói định tính
  "được rất nhiều công cụ hỗ trợ".

## Cảnh author_insight (16)
Claude viết (góc nhìn thực tế: cấp quyền tối thiểu, chỉ cắm server tin tưởng — không phải trải nghiệm cá nhân).
Nếu muốn thay bằng trải nghiệm thật: MCP server bạn đã dùng là gì? Nó giúp gì so với tự viết tích hợp? Chỗ nào vấp?

## Nguồn
- https://modelcontextprotocol.io/docs/getting-started/intro
- https://www.anthropic.com/news/model-context-protocol
- https://www.descope.com/learn/post/mcp
- (Gợi ý chủ đề nội bộ) https://github.com/datnguyenquy94/news-radar/issues/874
