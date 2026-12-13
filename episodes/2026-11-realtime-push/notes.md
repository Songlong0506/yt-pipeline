# Ghi chú nghiên cứu — Tin nhắn đến tức thì: điện thoại đâu có hỏi server liên tục?

Chủ đề do chủ kênh chọn từ mục 💡 Ý tưởng (chạy không có người — bỏ bước lập 6 đề xuất theo yêu cầu).
Góc nhìn: máy chủ không gõ cửa được điện thoại → bốn cách nghe tin theo thứ tự tiến hoá (hỏi liên tục, hỏi rồi chờ,
loa một chiều Server-Sent Events, cuộc gọi hai chiều WebSocket) → nửa ít ai kể: khi app tắt, hệ điều hành giữ một đường
dây chung với Apple/Google và máy chủ app phải nhờ họ chuyển lời. Khác tập `2026-11-prefill-decode` ("AI hiện chữ từng
chữ" — chỉ nói luồng một chiều của model): tập này về tin nhắn hai chiều và thông báo đẩy; chỉ nhắc "chữ AI hiện dần"
một câu như ví dụ dùng loa một chiều (cảnh 09, 20).

## Ẩn dụ chủ đạo (dựng trong `shared.js`, tái dùng mọi cảnh)

- **Ngôi nhà-điện thoại** (viền mực trung tính) nằm sau **bức tường rào** "cục wifi / mạng di động" — không có số nhà.
  Khi cần nói về nhiều app (chương "Khi app tắt"), ngôi nhà thành **toà nhà nhiều phòng**, mỗi phòng một app; ngủ thì có
  vầng trăng khuyết "Doze".
- **Bưu điện** = máy chủ của app chat (`--acc3` tím), có ông thủ thư, quầy, tủ hồ sơ "tên người dùng → mã địa chỉ".
- **Phong bì** = tin nhắn (`--acc` cam).
- **Tổng đài chung** = dịch vụ đẩy tin của Apple / Google (`--acc2` ngọc), chỉ ghi chữ, **không dùng logo** Apple,
  Google, Firebase hay nhà mạng.
- Bốn cách (ý tưởng hình của chủ kênh): Hộp chạy sang gõ cửa (polling) → Hộp đứng chờ ở quầy (long polling) → cái loa
  phễu một chiều (SSE) → đường ống hai chiều (WebSocket). Thanh tiến trình "Cách 1 · 2 · 3 · 4" ở góc các cảnh 04–11.
- Lỗi / quá tải / mất tin = `--warn`.

## Dữ kiện đã kiểm chứng (mỗi dòng → nguồn)

- **Máy chủ không gọi thẳng được trình duyệt/điện thoại**: thiết bị nằm sau router wifi / mạng 4G, không có địa chỉ để
  máy chủ gửi yêu cầu tới; giao thức web chạy kiểu hỏi–đáp, máy chủ chỉ "nói" được khi đang có một yêu cầu chờ trả lời →
  mọi kết nối đều do client mở. [S1] (cảnh 03)
- **Polling**: client hỏi định kỳ, có hay không máy chủ cũng trả lời ngay; phải chọn giữa nhanh và rẻ — hỏi 5 giây/lần thì
  trễ gần 5 giây, hỏi mỗi giây thì **10.000 người online tạo 10.000 yêu cầu/giây**, gần như toàn trả lời "không có gì".
  [S1] (cảnh 04, 05) — Lời đọc có "giả sử", hình có nhãn "ví dụ minh hoạ".
- **Long polling**: máy chủ giữ yêu cầu, chỉ trả lời khi có sự kiện hoặc hết giờ; client thường gửi yêu cầu mới ngay sau
  khi nhận. [S2 mục 2.1][S1] (cảnh 06)
- **Giới hạn long polling**: mỗi yêu cầu/trả lời mang đủ header ("Header Overhead"); proxy và máy chủ ở giữa có timeout
  không dài; "thường 30 giây là giá trị an toàn hơn" (thử nghiệm thành công tới 120 giây). [S2 mục 2.2, 5.5] Sau mỗi tin
  client phải mở yêu cầu mới kèm header, cookie, xác thực; tin dồn dập thì đóng–mở liên tục. [S1] (cảnh 07) — Lời đọc gọi
  RFC 6202 là "một tài liệu của nhóm đặt chuẩn Internet" (IETF; tài liệu loại Informational, nên không nói "tiêu chuẩn").
- **Server-Sent Events**: `EventSource` mở một kết nối lâu dài tới máy chủ, máy chủ gửi sự kiện dạng `text/event-stream`
  [S4]; mất kết nối thì trình duyệt tự nối lại (trường `retry`) [S5], gửi kèm `Last-Event-ID` để máy chủ gửi tiếp [S1].
  (cảnh 08)
- **SSE chỉ một chiều** (server → client) [S4]; muốn gửi lên phải dùng yêu cầu riêng; hợp với thông báo, giá cổ phiếu, tỉ số,
  stream câu trả lời AI; chat/game hai chiều dày đặc thì nên WebSocket. [S1] (cảnh 09)
- **WebSocket**: giao tiếp hai chiều trên một kết nối TCP, thay cho việc mở nhiều kết nối HTTP / long polling; bắt tay bằng
  yêu cầu HTTP có `Upgrade: websocket`, máy chủ đáp `HTTP/1.1 101 Switching Protocols`; sau đó mỗi bên gửi dữ liệu độc
  lập, bất cứ lúc nào. [S3 tóm tắt, mục 1.2, 1.3] MDN: phiên giao tiếp hai chiều, gửi/nhận mà không cần hỏi lại. [S6]
  (cảnh 10)
- **Cái giá của giữ kết nối**: máy chủ giữ hàng nghìn kết nối mở, mỗi kết nối chiếm bộ nhớ; proxy/load balancer có thể cắt
  kết nối im lặng lâu nên cần heartbeat; WebSocket không tự kết nối lại. [S1] Khung Ping/Pong của WebSocket có thể dùng
  làm keepalive. [S3 mục 5.5.2] (cảnh 11)
- **Doze**: máy rút sạc, nằm yên, tắt màn hình một thời gian → hệ thống tạm ngắt mạng của app, hoãn job/đồng bộ, chỉ mở
  "cửa sổ bảo trì" định kỳ, thưa dần. [S7] **Nhiều app mỗi app giữ một kết nối riêng làm hao pin nhanh**; Android khuyên
  dùng FCM — "một kết nối lâu dài duy nhất tới đám mây, mọi app cần nhắn tin thời gian thực dùng chung". [S7] (cảnh 12, 13)
  — Lưu ý: "hệ điều hành siết mạng của app để giữ pin" có nguồn cụ thể cho Android (Doze). Với iOS chỉ có nguồn cho việc hệ
  thống giữ/hoãn/huỷ thông báo nền tuỳ trạng thái pin [S11][S12]; lời đọc nói chung "hệ điều hành" rồi nêu ví dụ Android.
- **Đường dây chung phía Apple**: thiết bị Apple cần **một kết nối lâu dài** tới máy chủ Apple (qua cổng TCP 5223) [S8];
  APNs quản lý "kết nối IP được mã hoá, lâu dài" tới thiết bị, giữ thông báo khi máy offline rồi chuyển khi máy online. [S9]
  Kết nối nằm im phần lớn thời gian, gần như không tốn pin. [S17] (cảnh 13)
- **Câu "Nếu app nào cũng tự (hỏi/giữ đường riêng) thì pin hao rất nhanh"** (cảnh 02, 12): dựa trên [S7] ("separate
  persistent connections… can deplete the battery rapidly"). Ở cảnh 02 câu này áp cho việc "hỏi máy chủ liên tục" — là
  diễn giải hợp lý (mạng là tài nguyên tốn pin mà Doze phải hạn chế [S7]), không phải số đo.
- **Device token**: APNs cần "địa chỉ" của thiết bị — một device token **riêng cho cả máy lẫn app**; app nhận token khi
  khởi động (đăng ký mỗi lần khởi động) rồi gửi về máy chủ của mình; hai app trên cùng máy không dùng chung token. [S10]
  Phía FCM: registration token định danh duy nhất một bản cài của app. [S13] (cảnh 14)
- **Hành trình một thông báo**: máy chủ app (provider) tạo yêu cầu gồm dữ liệu + định danh thiết bị, gửi tới APNs; APNs xác
  thực rồi chuyển tới thiết bị; hệ điều hành nhận và hiển thị. [S9][S11] Payload tối đa **4 KB** (4096 byte). [S11]
  Khi app ở nền hoặc không chạy, hệ điều hành tự hiện thông báo. [S17] (cảnh 15) — "Thấy bạn không mở app nên máy chủ gửi
  qua Apple/Google" là cách kể đơn giản hoá (máy chủ biết người nhận không có kết nối đang mở); không gắn cho app cụ thể nào.
- **Firebase gửi tới iPhone vẫn qua APNs**: tầng vận chuyển của FCM gồm Android transport layer cho Android và APNs cho
  thiết bị Apple. [S13] (cảnh 16)
- **Mức ưu tiên**: Apple — `apns-priority` 10 = gửi ngay (mặc định), 5 = theo cân nhắc pin của máy, 1 = ưu tiên pin, không
  đánh thức máy. [S11] Android — tin mức thường có thể bị hoãn khi máy ở Doze; mức cao được đánh thức máy; **tin nhắn chat
  nên gắn mức cao** (Firebase lấy chính ví dụ "chat messages"). [S14] (cảnh 17)
- **Thông báo im lặng (background notification)**: Apple coi là ưu tiên thấp, không bảo đảm giao, có thể hoãn; **"đừng gửi
  quá hai hoặc ba cái mỗi giờ"**; app bị buộc thoát thì thông báo đang giữ bị huỷ. [S12] **Hạ mức tin ưu tiên cao**: nếu
  FCM thấy tin mức cao không dẫn tới thông báo hiển thị cho người dùng, tin sau có thể bị hạ xuống mức thường (xét hành vi
  7 ngày). [S14] (cảnh 18)
- **Cố gắng hết sức, không cam kết**: APNs là dịch vụ "best-effort", có thể đảo thứ tự; không giao ngay được thì giữ tối đa
  30 ngày (theo `apns-expiration`); **chỉ giữ một thông báo cho mỗi bundle ID** (thường là cái mới nhất); thông báo có thể
  bị gộp, hoãn, và đôi khi không được giao. [S11] APNs trả thành công chỉ nghĩa là đã nhận để giao, chưa phải đã tới máy.
  [S17] FCM giữ tin tối đa 28 ngày (mặc định 4 tuần). [S15] (cảnh 19)
- **Mẹo chọn cách** (cảnh 20): polling cho dữ liệu đổi chậm (trạng thái đơn hàng); SSE khi máy chủ đẩy là chính (thông báo,
  stream câu trả lời AI); WebSocket khi hai bên cùng gửi liên tục (chat, game); hiểu lầm "realtime thì phải WebSocket".
  [S1] Khi app tắt dùng thông báo đẩy thay vì tự giữ kết nối. [S7]
- **Thông báo = chuông cửa** (cảnh 21): APNs/FCM không bảo đảm giao, có thể gộp/bỏ [S11][S17]; FCM khuyên đưa đủ nội dung
  vào tin để hiện thông báo ngay, không gọi mạng thêm trước khi hiện [S14]; khi có tin bị bỏ, app nên đồng bộ lại với máy
  chủ [S17].
- **Rớt mạng & nối lại** (cảnh 22): WebSocket không tự nối lại, không có sẵn cơ chế chống mất tin [S1]; SSE dùng
  `Last-Event-ID` để gửi tiếp [S1]; thử lại nên **chờ lâu dần (exponential backoff) kèm ngẫu nhiên (jitter)** để dàn đều
  các đợt dồn [S18]; xoá token không còn hợp lệ — FCM trả `UNREGISTERED (404)`, token Android không kết nối 270 ngày bị coi
  là hết hạn [S16]; APNs trả `410 Gone` khi token không còn hợp lệ [S17]. Ví dụ "vào thang máy, đổi wifi sang 4G" là minh
  hoạ đời thường, không phải số liệu.

## Cảnh author_insight (20, 21, 22)

Ba cảnh "Góc nhìn thực tế" do **Claude viết** — là mẹo chọn công nghệ, sai lầm hay gặp và cách xử lý có cơ sở từ nguồn,
KHÔNG phải trải nghiệm thật của chủ kênh:
- Cảnh 20: bảng chỉ đường chọn nhanh polling / SSE / WebSocket / thông báo đẩy. [S1][S7]
- Cảnh 21: coi thông báo đẩy là "chuông cửa", không phải đường chuyển tin chính thức; mở app luôn đồng bộ tin còn thiếu.
  [S11][S14][S17]
- Cảnh 22: rớt mạng là chuyện thường; nối lại có backoff + jitter, gửi tiếp từ tin cuối, dọn token chết. [S1][S16][S17][S18]

Gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Bạn từng làm tính năng realtime chưa (chat, thông báo, bảng điều khiển)? Bạn chọn cách nào trong bốn cách, và vì sao?
2. Chỗ nào hay đứt kết nối nhất — mạng di động, proxy công ty, load balancer cắt kết nối im lặng, hay lúc deploy máy chủ?
3. Thông báo đẩy có bao giờ đến trễ hoặc mất với bạn (hay người dùng của bạn) không — trên iPhone hay Android, và cuối cùng
   do đâu (mức ưu tiên, Doze, token cũ, máy hãng tối ưu pin quá tay)?

## Cần chọn cách đọc (phát âm)

`pronounce.py scan` (09/11/2026): AI, Android, Apple, device, Doze, Events, Firebase, game, Google, iPhone, polling,
Server-Sent, token, WebSocket, wifi đều được VieNeu đọc kiểu Anh — giữ nguyên. Không còn từ nào cần chủ kênh chọn cách đọc.
Các viết tắt dễ bị đọc kiểu Việt (SSE, APNs, FCM, HTTP, TCP, RFC) **chỉ xuất hiện trên hình**, lời đọc dùng tên đầy đủ hoặc
diễn đạt tiếng Việt ("Server-Sent Events", "máy chủ của Apple", "giao thức", "nhóm đặt chuẩn Internet"). Mã "101" đọc là
"một trăm lẻ một"; "4G" viết "bốn gê".

## Lựa chọn khi chạy không có người

- Slug `2026-11-realtime-push` (`new_episode.py` tự thêm tiền tố tháng nên lần chạy đầu tạo nhầm
  `2026-11-2026-11-realtime-push`; đã đổi tên thư mục và sửa `slug` trong script.json).
- Không nêu tên app chat cụ thể nào (Zalo, Messenger…) vì không có nguồn công khai về cách họ triển khai.
- Không dùng con số "bao nhiêu máy / bao nhiêu tin" của Apple/Google vì không có nguồn chính thức cập nhật.
- Shorts: (a) cảnh 12 + 13 "app tắt rồi sao tin vẫn tới — đường dây chung" ≈ 31 s; (b) cảnh 19 + 21 "thông báo đẩy không
  cam kết — coi nó là chuông cửa" ≈ 34 s (ước lượng 4,2 âm tiết/giây, chưa tính đệm).
- Độ dài ước tính cả tập ≈ 6 phút 28 giây (đáy khung 6–10 phút). Có thêm cảnh 16 (Firebase → APNs) và 18 (thông báo im
  lặng, hạ mức ưu tiên) để đủ độ dài và thêm chiều sâu cho nửa "khi app tắt".

## Nguồn

- [S1] Polling, Long polling, SSE và WebSocket là gì? Phân biệt 4 cách làm tính năng realtime (TobyBlog, 26/10/2026):
  https://tobyblog.io.vn/posts/polling-long-polling-sse-va-websocket-la-gi-phan-biet-4-cach-lam-tinh-nang-realtime
- [S2] RFC 6202 — Known Issues and Best Practices for the Use of Long Polling and Streaming in Bidirectional HTTP (IETF,
  04/2011): https://www.rfc-editor.org/rfc/rfc6202.html
- [S3] RFC 6455 — The WebSocket Protocol (IETF, 12/2011): https://www.rfc-editor.org/rfc/rfc6455.html
- [S4] EventSource (MDN): https://developer.mozilla.org/en-US/docs/Web/API/EventSource
- [S5] Using server-sent events (MDN): https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events
- [S6] WebSocket API (MDN): https://developer.mozilla.org/en-US/docs/Web/API/WebSockets_API
- [S7] Optimize for Doze and App Standby (Android Developers):
  https://developer.android.com/training/monitoring-device-state/doze-standby
- [S8] If your Apple devices aren't getting Apple push notifications (Apple Support, 22/08/2023):
  https://support.apple.com/en-us/102266
- [S9] Setting up a remote notification server (Apple):
  https://developer.apple.com/documentation/usernotifications/setting-up-a-remote-notification-server
- [S10] Registering your app with APNs (Apple):
  https://developer.apple.com/documentation/usernotifications/registering-your-app-with-apns
- [S11] Sending notification requests to APNs (Apple):
  https://developer.apple.com/documentation/usernotifications/sending-notification-requests-to-apns
- [S12] Pushing background updates to your App (Apple):
  https://developer.apple.com/documentation/usernotifications/pushing-background-updates-to-your-app
- [S13] FCM Architectural Overview (Firebase): https://firebase.google.com/docs/cloud-messaging/fcm-architecture
- [S14] Set and manage Android message priority (Firebase):
  https://firebase.google.com/docs/cloud-messaging/android-message-priority
- [S15] Setting the lifespan of a message (Firebase):
  https://firebase.google.com/docs/cloud-messaging/customize-messages/setting-message-lifespan
- [S16] Best practices for FCM registration token management (Firebase):
  https://firebase.google.com/docs/cloud-messaging/manage-tokens
- [S17] How Push Notification Delivery Works Internally: APNs and FCM Deep Dive (Clix, 25/04/2025):
  https://blog.clix.so/how-push-notification-delivery-works-internally/
- [S18] Exponential Backoff And Jitter (AWS Architecture Blog, Marc Brooker, 04/03/2015):
  https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/
