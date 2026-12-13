# Ghi chú nghiên cứu — Vì sao web tải nhanh dù server ở tận bên kia địa cầu? CDN và cache

Chủ đề do chủ kênh chọn từ mục 💡 Ý tưởng (chạy không có người — bỏ bước lập 6 đề xuất theo yêu cầu).
Góc nhìn: cache = giữ sẵn bản sao để khỏi đi lấy lại (vì sao lần đầu chậm, lần sau nhanh) → CDN = đặt bản sao ở máy
chủ biên gần người dùng → ranh giới: thứ giống nhau cho mọi người (ảnh, CSS, script) thì cache, dữ liệu cá nhân thì không.

## Ẩn dụ chủ đạo (dựng trong `shared.js`, tái dùng mọi cảnh)

- Bản đồ thế giới vẽ nét tay, nhìn từ giữa Thái Bình Dương: trái là Việt Nam (nhà của linh vật Hộp), phải là bờ Tây
  nước Mỹ (nhà máy có ống khói = **máy chủ gốc**).
- Ba tầng bản sao (Cloudflare tự dùng ẩn dụ "chuỗi cửa hàng tạp hoá thay vì đi tới trang trại" [S1]):
  **tủ lạnh nhà mình** = cache trình duyệt · **tiệm tạp hoá đầu ngõ** = máy chủ biên của CDN · **nhà máy** = máy chủ gốc.
- Màu cố định cả tập: đường đi xa/độ trễ = `--acc` cam · kho biên, cache hit, đường ngắn = `--acc2` ngọc ·
  máy chủ gốc = `--acc3` tím · dữ liệu cá nhân = `--warn`.
- Không dùng logo thật (Cloudflare, Steam chỉ ghi chữ). Tên người trong cảnh 15 (An, Bình, Chi) là tên minh hoạ.

## Dữ kiện đã kiểm chứng (mỗi dòng → nguồn)

- **Khoảng cách Việt Nam – bờ Tây nước Mỹ ≈ 13.000 km đường chim bay** (cảnh 01, 02): tự tính bằng công thức
  haversine (bán kính Trái Đất 6.371 km) — TP.HCM (10,776°B; 106,700°Đ) → Los Angeles (34,052°B; 118,244°T) ≈ 13.135 km;
  Hà Nội → Los Angeles ≈ 12.316 km. Kịch bản nói "khoảng mười ba nghìn cây số" (theo TP.HCM, vì cảnh mở đầu ở Sài Gòn).
- **Tín hiệu trong cáp quang ≈ 200.000 km/giây** (chiết suất ~1,5, tức ~2/3 tốc độ ánh sáng trong chân không
  299.792 km/s). [S6] (cảnh 02)
- **Đi–về 13.000 km tối thiểu ≈ 130 ms**: 2 × 13.135 km ÷ 200.000 km/s ≈ 131 ms — tính từ hai dữ kiện trên, giả định
  cáp chạy thẳng theo đường ngắn nhất. [S6] (cảnh 02)
- **Thực tế còn lâu hơn**: gói tin hiếm khi đi đường ngắn nhất, mỗi chặng thêm độ trễ xử lý/xếp hàng/truyền; ví dụ
  New York – Sydney (~16.000 km) lý thuyết 160 ms nhưng thực tế 200–300 ms. [S6] (cảnh 02; con số NY–Sydney chưa đọc
  trong lời, để dành nếu muốn dẫn chứng)
- **Mỗi kết nối TCP mới tốn một lượt đi–về trước khi gửi được dữ liệu** (bắt tay ba bước). [S7] (cảnh 03)
- **Bắt tay mã hoá (TLS) diễn ra sau bắt tay TCP và thường thêm một lượt đi–về**: TLS 1.3 kết nối mới = client hello →
  server hello + "Finished" → client "Finished" (một lượt); TLS 1.0–1.2 dài hơn; khi vào lại trang, TLS 1.3 có chế độ
  0-RTT bỏ được lượt này. [S8] (cảnh 03) — kịch bản nói "thường thêm một lượt" vì tình huống là lần đầu mở trang.
- **Người dùng thấy "khựng" khi trễ quá ~100–200 ms**; quá 300 ms bị coi là ì ạch. [S6] (cảnh 03)
- **Cache = lưu bản sao ở chỗ tạm để lấy nhanh hơn; trình duyệt cache HTML, JavaScript, ảnh lên ổ cứng; lần sau phần
  lớn nội dung có sẵn nên tải nhanh hơn nhiều.** [S1] (cảnh 04)
- **Cache hit / cache miss**: hit = cache có sẵn nội dung; miss = không có, CDN chuyển yêu cầu về máy chủ gốc rồi lưu
  lại để lần sau là hit. [S1] (cảnh 05, 10)
- **Xoá cache trình duyệt → mọi trang tải như lần đầu**, tạm thời chậm hơn. [S1] (cảnh 05)
- **Hạn dùng**: máy chủ ghi trong header (`Cache-Control: max-age=…`, TTL); còn hạn = "fresh" dùng luôn, quá hạn =
  "stale". `max-age=604800` = 1 tuần (ví dụ lấy đúng từ MDN). [S4][S1] (cảnh 06)
- **Kiểm tra lại (revalidation)**: trình duyệt gửi `If-None-Match` kèm ETag (ví dụ "33a64df5" lấy từ MDN); chưa đổi →
  `304 Not Modified`, không có phần thân nên rất nhẹ; đã đổi → `200 OK` kèm bản mới. [S4] (cảnh 07, 20)
- **CDN = nhóm máy chủ phân tán theo địa lý, cache nội dung gần người dùng**; gồm máy chủ gốc (bản chính, nơi sửa
  nội dung), máy chủ biên ở các PoP, và DNS chỉ người dùng tới máy chủ biên gần. [S2][S3] (cảnh 08, 09, 10)
- **Cloudflare có máy chủ CDN ở "335+ thành phố"** (trang Learning Center, đọc 08/11/2026). [S1] (cảnh 09)
  — số này thay đổi theo thời gian; nếu render muộn nên kiểm tra lại.
- **Máy chủ gốc đỡ việc, chủ web đỡ tiền băng thông** (offload, giảm chi phí băng thông). [S2][S3] (cảnh 13)
- **Nhiều yêu cầu cùng lúc cho một file chưa có → kho biên chỉ gửi một yêu cầu về gốc rồi chia cho tất cả**
  (request collapsing / cache lock). [S5][S4] (cảnh 13)
- **Tải đột biến được phân tán qua nhiều máy chủ/trung tâm dữ liệu** (load balancing, Anycast). [S2][S3] (cảnh 13)
- **Cloudflare mặc định chỉ cache theo đuôi file trong danh sách (ảnh, CSS, JS, phông chữ, …), không cache HTML hay
  JSON**; không cache khi có `private`/`no-store`/`no-cache`, hoặc có `Set-Cookie`. [S5] (cảnh 14)
- **Cache dùng chung + nội dung cá nhân = rò rỉ**: phản hồi cá nhân lưu ở cache dùng chung có thể bị người khác lấy;
  dùng `Cache-Control: private` để chỉ trình duyệt của người đó lưu; `no-store` = không cache nào được lưu. [S4] (cảnh 15)
- **Sự cố Steam 25/12/2015** (thông báo của Valve 30/12/2015): Steam Store bị tấn công DoS; đối tác cache web triển
  khai cấu hình cache, cấu hình thứ hai cache nhầm lưu lượng của người đã đăng nhập; từ 11:50 đến 13:20 giờ PST
  (~1,5 giờ) trang của khoảng 34 nghìn người dùng có thể đã hiện cho người khác; có trang chứa địa chỉ thanh toán,
  lịch sử mua hàng, email, 4 số cuối điện thoại, 2 số cuối thẻ. Không lộ số thẻ đầy đủ hay mật khẩu. [S9] (cảnh 16)
- **Trang có phần riêng vẫn dùng chung được ảnh/CSS/script từ cache** — suy ra từ việc cache tính theo từng URL/tài
  nguyên riêng lẻ [S4] và CDN cache các file tĩnh của trang [S2][S5]. (cảnh 17) Kịch bản không nói "nhanh bằng".
- **Không thể xoá bản đã lưu với `max-age` dài ở cache trung gian/trình duyệt**; máy chủ "mất quyền kiểm soát" URL
  đó cho tới khi hết hạn; tải lại/xoá lịch sử chỉ tác động máy người bấm. [S4] (cảnh 18)
- **Cache busting**: đổi URL khi nội dung đổi (số phiên bản hoặc mã băm trong tên file) để file tĩnh cache lâu
  (mẫu phổ biến: `max-age` 1 năm). [S4] (cảnh 19)
- **HTML (tài nguyên chính) không đổi URL được → nên `no-cache` + ETag/Last-Modified để luôn hỏi lại, nhận 304 nếu
  chưa đổi**; CDN cho phép xoá cache (purge) qua bảng điều khiển/API. [S4][S1] (cảnh 20)
- **Không bật cache toàn bộ cho trang cá nhân** — hệ quả trực tiếp của [S4] (private) và [S5] (Cloudflare chỉ cache
  HTML khi bạn tự tạo luật "cache everything"), minh hoạ bằng [S9]. (cảnh 21)

**Ví dụ minh hoạ, không phải số đo** (cảnh 12): "giả sử sang Mỹ mỗi lượt ~200 ms, kho biên trong nước còn vài chục ms".
Cơ sở: 130 ms là mức tối thiểu lý thuyết và thực tế cao hơn [S6]; độ trễ chặng cuối riêng cáp quang đã 10–20 ms [S6],
nên "vài chục ms" là mức hợp lý cho kho biên gần. Lời đọc có chữ "ví dụ minh hoạ… giả sử", hình có nhãn "ví dụ minh hoạ".
Ý tưởng hình gốc của chủ kênh là "300 ms rút còn 15 ms" — đã đổi thành ≈200 → ≈20 ms cho sát cơ sở trên; chủ kênh
đo thật được thì thay bằng số đo.

## Cảnh author_insight (18, 19, 20, 21)

Bốn cảnh "Góc nhìn thực tế" do **Claude viết** — là sai lầm hay gặp và mẹo có cơ sở từ nguồn (MDN [S4], Cloudflare
[S5], sự cố Steam [S9]), KHÔNG phải trải nghiệm thật của chủ kênh: lỗi "cache cũ" và vì sao tải lại mạnh trên máy mình
không sửa được máy người khác; đổi tên file theo phiên bản/mã nội dung; HTML để luôn hỏi lại + nút xoá cache của CDN;
loại trừ trang đăng nhập/giỏ hàng/thanh toán trước khi bật "cache mọi thứ" và thử bằng hai tài khoản.

Gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Bạn từng bật CDN/cache và thấy thời gian tải tụt hẳn chưa? Nếu có số đo trước/sau (công cụ DevTools, PageSpeed),
   có thể thay luôn ví dụ minh hoạ ở cảnh 12 bằng số thật.
2. Bạn từng dính bug "cache cũ" chưa — sửa xong mà khách vẫn thấy bản cũ? Mất bao lâu mới nhận ra, xử lý bằng cách nào
   (đổi tên file, purge, dặn khách tải lại)?
3. Bạn từng suýt (hoặc đã) cache nhầm một trang có dữ liệu người dùng chưa? Phát hiện ra bằng cách nào?

## Cần chọn cách đọc (phát âm) — chờ chủ kênh nghe thử

`pronounce.py scan` (08/11/2026): cache, CSS, HTML, JSON, script, file, logo, Cloudflare, Steam, miss, mili đều được
VieNeu đọc kiểu Anh — giữ nguyên.

- **CDN** — ⚠ đang đọc như tiếng Việt ("sê đê nờ"), cảnh 08, 09, 11, 17, 20, 21, 22. Là thuật ngữ chính của tập nên
  giữ chữ. Chưa thêm vào từ điển. Phương án để nghe thử:
  `python tools/pronounce.py try "CDN" "see dee en" "C. D. N." "xi đi en"`
  rồi chọn bằng tai → `pronounce.py set "CDN" "<cách>"` (hoặc ghi `"pronounce"` trong script.json của tập).
- "ba trăm lẻ bốn" (mã 304) và "mili giây" đã viết bằng chữ cho dễ đọc.

## Nguồn

- [S1] What is caching? (Cloudflare Learning Center): https://www.cloudflare.com/learning/cdn/what-is-caching/
- [S2] What is a CDN? (Cloudflare Learning Center): https://www.cloudflare.com/learning/cdn/what-is-a-cdn/
- [S3] What is a Content Delivery Network (CDN)? (Akamai Glossary): https://www.akamai.com/glossary/what-is-a-cdn
- [S4] HTTP caching (MDN Web Docs): https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching
- [S5] Default cache behavior (Cloudflare Cache docs, cập nhật 14/09/2026):
  https://developers.cloudflare.com/cache/concepts/default-cache-behavior/
- [S6] Primer on Latency and Bandwidth — High Performance Browser Networking (Ilya Grigorik, O'Reilly):
  https://hpbn.co/primer-on-latency-and-bandwidth/
- [S7] Building Blocks of TCP — High Performance Browser Networking: https://hpbn.co/building-blocks-of-tcp/
- [S8] What happens in a TLS handshake? (Cloudflare Learning Center):
  https://www.cloudflare.com/learning/ssl/what-happens-in-a-tls-handshake/
- [S9] Update on Christmas Issues (Valve, Steam News, 30/12/2015): https://store.steampowered.com/news/19852/
