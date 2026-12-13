# Ghi chú nghiên cứu — Săn vé thì web sập? 'Phòng chờ ảo' giữ cho trang bán vé sống sót

Chủ đề do chủ kênh chọn từ mục 💡 Ý tưởng (chạy không có người — bỏ bước lập 6 đề xuất theo yêu cầu).
Góc nhìn: thêm máy chủ không kịp (đám đông dồn tới trong vài giây, máy mới cần vài phút; kho vé và thanh toán có giới hạn
cứng) → phòng chờ ảo hứng đám đông ở rìa mạng, phát số thứ tự, cho vào đều đặn vừa sức → phân biệt ba lớp: giới hạn
tần suất, phòng chờ (kiểm soát nhập), cắt bớt tải.

## Ẩn dụ chủ đạo (dựng trong `shared.js`, tái dùng mọi cảnh)

- Tranh cuộn nằm ngang (khung dọc: xếp dọc): **đám đông** người que → **cổng ngoài / sảnh chờ** ở rìa mạng (máy phát số,
  bảng "Đang phục vụ", đồng hồ đếm lùi) → **cửa quay** (cho vào từng người) → **cửa hàng / quầy bán vé** bên trong, có
  **tủ ngăn kéo kho vé** (mỗi ngăn một ghế) và **máy quẹt thẻ thanh toán** (chỗ hẹp).
- Chương "Ba lớp bảo vệ": ba vòng rào đồng tâm quanh quầy bán vé (ngoài → trong: giới hạn tần suất, phòng chờ, cắt bớt tải).
- Màu cố định cả tập: đám đông / tải = `--acc` cam · phòng chờ, cho vào đều, kết quả tốt = `--acc2` ngọc ·
  quầy bán vé, kho vé, thanh toán (giới hạn cứng) = `--acc3` tím · lỗi / quá tải / bot = `--warn`.
- Không dùng logo thật (Ticketmaster, Cloudflare, AWS chỉ ghi chữ), không vẽ ca sĩ. Robot nhỏ = "bot" tự vẽ.

## Dữ kiện đã kiểm chứng (mỗi dòng → nguồn)

- **Sự cố Ticketmaster 15/11/2022** (cảnh 02): mở bán trước (Verified Fan presale) vé The Eras Tour; theo Ticketmaster,
  lượng bot tấn công và người không có mã mời làm hệ thống nhận **3,5 tỉ lượt yêu cầu ("total system requests"),
  gấp 4 lần mức đỉnh trước đó**; họ **"slowed down some sales and pushed back others"** để ổn định hệ thống, đổi lại
  thời gian chờ trong hàng dài hơn. [S10] Nhiều người **chờ trong hàng hàng giờ** với thông báo "technical
  difficulties". [S11] — Lời đọc gọi là "hãng bán vé rất lớn ở Mỹ" (không nói "lớn nhất" vì không có nguồn so sánh).
- **Ví dụ 200.000 người trong một phút trước giờ mở bán → hơn 3.000 yêu cầu/giây trung bình, đỉnh còn nhọn hơn quanh
  giờ công bố** (cảnh 03): lấy đúng ví dụ ước lượng trong [S4] (200.000 ÷ 60 ≈ 3.333). Lời đọc có "giả sử", hình có nhãn
  "ví dụ minh hoạ".
- **Thêm máy chủ tự động không kịp** (cảnh 04): AWS công bố số đo cho Amazon ECS — với metric mặc định 60 giây,
  **thời gian để kích hoạt thêm máy là 363 giây (≈ 6 phút)** và **từ lúc kích hoạt đến khi task mới chạy là 386 giây
  (≈ 6,4 phút)**; bản metric 20 giây mới rút còn 86 + 109 giây (≈ 3 phút 15 giây). [S7] Lời đọc dùng "khoảng sáu phút"
  cho cả hai (386 s ≈ 6,4 phút, làm tròn xuống); hình ghi "≈ 12 phút" tổng. Nếu muốn nhắc bản cải tiến: "vẫn hơn ba phút".
  — Lưu ý: đây là số đo một dịch vụ, một cấu hình; không suy ra cho mọi nền tảng. Lời đọc nói rõ "theo số đo Amazon công
  bố cho dịch vụ container của họ, với cài đặt mặc định".
- **Thêm máy chủ ứng dụng không tự làm rộng giới hạn phía sau**; cơ sở dữ liệu đặt chỗ và dịch vụ thanh toán chỉ chịu được
  một phần nhỏ lượng người cùng lúc ("Adding application servers does not automatically increase those downstream
  limits"). [S4] (cảnh 05)
- **Kho vé phải tự quyết ai giữ được ghế** bằng ràng buộc / cập nhật có điều kiện / giao dịch; phòng chờ không thay
  được việc này; được vào cửa hàng không có nghĩa là có vé; hết vé thì nên báo thẳng. [S4] (cảnh 05, 14)
- **Quá tải tự làm nặng thêm** (cảnh 06): việc dồn đống, máy hết bộ nhớ và sập, sự cố một phần lan ra cả hệ thống
  (cascading failure); việc thử lại có thể nhân lưu lượng lên gần 3 lần. [S8] Hàng chờ đứng im không giải thích khiến
  người dùng tải lại, mở thêm tab. [S4][S5] "Cho tất cả vào thì hỏng với tất cả" ("admitting everyone and failing for
  everyone"). [S5]
- **Phòng chờ ảo chạy trên mạng biên**: Cloudflare Waiting Room chạy trên Workers ở trung tâm dữ liệu gần người dùng
  nhất, trên mạng "hơn 300 thành phố ở hơn 100 quốc gia". [S1][S2] Trang chờ phục vụ từ CDN / trang tĩnh thì rẻ, tách
  khỏi đường đặt vé. [S4][S5][S6] (cảnh 07)
- **Số thứ tự lưu trong cookie, giữ chỗ khi tải lại**: mỗi người nhận một cookie; với FIFO, cookie chứa thời điểm lần đầu
  vào phòng chờ để xếp thứ tự. [S2][S3] Tải lại / đóng tab không làm mất chỗ nhờ token/cookie có chữ ký. [S5][S4]
  (cảnh 08) — "Bấm tải lại liên tục chẳng giúp lên hàng nhanh hơn" suy ra trực tiếp từ việc thứ tự dựa vào thời điểm vào
  ghi trong cookie [S3] (ở chế độ FIFO).
- **Trang chờ của Cloudflare tự làm mới mỗi 20 giây** để cập nhật thời gian chờ ước tính. [S2] (cảnh 08)
- **Hai ngưỡng**: "total active users" (tối đa người cùng lúc) và "new users per minute" (người mới mỗi phút); người dùng
  được tính là đang hoạt động trong "session duration" phút kể từ yêu cầu cuối. [S1][S2] (cảnh 09)
- **Ví dụ 1.000 phiên mua cùng lúc, mỗi phiên ~2 phút → ≈ 8 người mới mỗi giây** (1.000 ÷ 120). [S4] — ước lượng
  kế hoạch, không phải thông số. (cảnh 10)
- **Ước tính thời gian chờ = số người phía trước ÷ tốc độ cho vào**; ví dụ 12.000 người, 20 người/giây → ~10 phút; thanh
  toán chậm làm ước tính lỗi thời ngay; nên báo khoảng / ước chừng. [S4][S5] (cảnh 11) Con số "tụt từ 20 xuống 10, đồng
  hồ thành ~20 phút" trong hình là minh hoạ tính lại từ cùng công thức.
- **Vé vào có chữ ký, có thời hạn; máy chủ phía sau từ chối nếu không có** — AWS Virtual Waiting Room: đổi số thứ tự lấy
  token có chữ ký, giới hạn thời gian (JWT); ai tìm ra đường thẳng vào backend sẽ bị chuyển về phòng chờ. [S6] Phải kiểm
  ở mọi lối (API giữ chỗ, thanh toán), không chỉ trang HTML. [S4] (cảnh 12)
- **FIFO hay ngẫu nhiên**: Cloudflare có hai cách — FIFO thưởng người vào sớm; Random để phân phối công bằng hơn. [S3]
  Với vé hiếm có giờ mở cố định, FIFO thành cuộc đua giây đầu mà kịch bản nhanh nhất thắng; cách kết hợp: phòng chờ mở
  trước giờ, bốc thăm thứ tự một lần lúc mở bán, người đến sau xếp sau theo FIFO. [S5][S4] (cảnh 13) — "Đến sớm 15 phút
  hay sát giờ cơ hội như nhau" là diễn giải của [S5] ("arriving at 9:59:59 is no worse than arriving at 9:45").
- **Ba cơ chế khác nhau** — giới hạn tần suất (theo từng client, trả `429` + `Retry-After`), kiểm soát nhập (còn chỗ cho
  thêm một người không), cắt bớt tải (đã quá sức thì bỏ gì); giới hạn tần suất "không làm gì được khi một triệu client tử
  tế cùng đến"; hệ thống chịu đột biến cần cả ba. [S5] (cảnh 15, 16, 18)
- **Mã 429 Too Many Requests**: client gửi quá nhiều yêu cầu trong một khoảng thời gian; có thể kèm `Retry-After` báo bao
  lâu nữa thử lại. [S9] (cảnh 15) — "Retry-After: 60" trong hình là ví dụ minh hoạ (MDN dùng 3600).
- **Cắt bớt tải theo mức quan trọng**: Google gắn mỗi yêu cầu một trong bốn mức criticality (CRITICAL_PLUS, CRITICAL,
  SHEDDABLE_PLUS, SHEDDABLE); quá tải thì từ chối mức thấp trước; từ chối chỉ có ích khi rẻ hơn nhiều so với phục vụ;
  có thể trả kết quả giản lược. [S8] Ví dụ tắt gợi ý / thống kê trước thanh toán. [S5] (cảnh 17)

## Cảnh author_insight (19, 20, 21)

Ba cảnh "Góc nhìn thực tế" do **Claude viết** — là sai lầm hay gặp và mẹo có cơ sở từ nguồn, KHÔNG phải trải nghiệm thật
của chủ kênh:
- Cảnh 19: trang chờ lại phụ thuộc vào chính hệ thống cần bảo vệ (tra kho vé mỗi lần hỏi vị trí). Phép tính
  100.000 trình duyệt × hỏi mỗi 5 giây = 20.000 yêu cầu/giây lấy từ ví dụ trong [S4].
- Cảnh 20: trang chờ là trang tĩnh ở rìa mạng, đường trả lời vị trí tách khỏi kho vé; trình duyệt hỏi lại lệch nhau
  ngẫu nhiên (jitter) để tránh các đợt sóng đồng loạt. [S4][S5]
- Cảnh 21: ngưỡng sức chứa lấy từ thử tải, không đoán; đặt theo khâu yếu nhất; tự hạ tốc độ cho vào khi phía sau chậm,
  nâng lại từ từ [S4][S5]; ngày thường để chế độ "passthrough" (cho đi thẳng) để thu số liệu lưu lượng thật. [S3]

Gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Bạn từng làm hệ thống chịu tải đột biến (mở bán, khuyến mãi, đăng ký học phần…) chưa? Chỗ nào sập trước tiên —
   database, thanh toán hay chính trang chờ?
2. Bạn đặt ngưỡng "bao nhiêu người cùng lúc" bằng cách nào — thử tải, đoán, hay chỉnh dần trong lúc chạy? Có lần nào đặt
   sai không?
3. Bạn từng là người săn vé / săn sale kẹt ở phòng chờ chưa — đồng hồ chờ có đúng không, và bạn có bấm F5 không?

## Cần chọn cách đọc (phát âm)

`pronounce.py scan` (08/11/2026): Amazon, Cloudflare, concert, container, Google, mili, sale, Swift, Taylor,
Ticketmaster, tour đều được VieNeu đọc kiểu Anh — giữ nguyên. "bot" kiểm bằng `pronounce.py show`: /bˈɑːt/, kiểu Anh, ổn.
"CDN" (bị đọc kiểu Việt "sê đê nờ") đã được viết lại thành "các máy chủ rìa mạng" trong lời đọc cảnh 20 — không cần
thêm vào từ điển. Không còn từ nào cần chủ kênh chọn cách đọc. Mã "429" và "F5" chỉ xuất hiện trên hình / hook Short,
lời đọc viết "bốn trăm hai mươi chín" và "tải lại".

## Lựa chọn khi chạy không có người

- Slug `2026-11-virtual-waiting-room`.
- Hook không dùng số người xếp hàng cụ thể (tránh bịa) — chỉ "cả nghìn người" trên màn hình minh hoạ.
- Shorts: (a) cảnh 04 + 05 "vì sao thêm máy chủ không cứu được" ≈ 38 s; (b) cảnh 08 + 11 "bấm F5 có giúp lên hàng + đồng
  hồ chờ tính thế nào" ≈ 36 s (ước lượng 4,2 âm tiết/giây, chưa tính đệm).
- Độ dài ước tính cả tập ≈ 6 phút 30 giây (đáy khung 6–10 phút).

## Nguồn

- [S1] How Waiting Room makes queueing decisions on Cloudflare's highly distributed network (Cloudflare Blog, 20/09/2023):
  https://blog.cloudflare.com/how-waiting-room-queues/
- [S2] About — Cloudflare Waiting Room docs (cập nhật 16/04/2026): https://developers.cloudflare.com/waiting-room/about/
- [S3] Queueing method — Cloudflare Waiting Room docs: https://developers.cloudflare.com/waiting-room/reference/queueing-methods/
- [S4] System Design Interview: Design a Virtual Waiting Room for High-Demand Ticket Sales (Benjamin Dickman, 12/09/2026):
  https://benjamindickman.com/blog/system-design-interview-design-a-virtual-waiting-room-for-high-demand-ticket-sales/
- [S5] Waiting Rooms & Admission Control (syntaqx): https://www.syntaqx.com/docs/architecture/admission-control
- [S6] Introducing AWS Virtual Waiting Room (AWS Compute Blog, 10/02/2022):
  https://aws.amazon.com/blogs/compute/introducing-aws-virtual-waiting-room/
- [S7] Deep dive: Auto scaling response times on Amazon ECS (AWS Containers Blog, 03/11/2026):
  https://aws.amazon.com/blogs/containers/deep-dive-auto-scaling-response-times-on-amazon-ecs/
- [S8] Handling Overload — Site Reliability Engineering, chương 21 (Google): https://sre.google/sre-book/handling-overload/
- [S9] 429 Too Many Requests (MDN Web Docs): https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status/429
- [S10] Taylor Swift | The Eras Tour Onsale Explained (Ticketmaster, 19/11/2022):
  https://business.ticketmaster.com/press-release/taylor-swift-the-eras-tour-onsale-explained/
- [S11] Ticketmaster Breaks Down What Happened During Taylor Swift Ticket Saga (NBC Chicago):
  https://www.nbcchicago.com/news/local/ticketmaster-breaks-down-what-happened-during-taylor-swift-presale-snafu/2999756/
