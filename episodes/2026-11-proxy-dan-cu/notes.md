# Ghi chú nghiên cứu — App miễn phí, TV box giá rẻ biến mạng nhà bạn thành trạm trung chuyển

Viết nháp trên Claude Code cloud ngày 16/11/2026 (không có người, chủ đề #6 — thời sự — trong `ideas/suggestions.json`).
Đã đổi tiêu đề so với đề xuất ("App VPN miễn phí…") vì các nguồn chính không khẳng định app VPN miễn phí; nguồn nói về
**bộ thư viện gài trong app**, **phần mềm cho thuê băng thông** và **TV box / thiết bị IoT**. Góc của kênh: giải thích
cơ chế, **không** nêu tên app hay hãng thiết bị cụ thể nào.

## Dữ kiện đã kiểm chứng (có nguồn)

### Layer3 Intel — Residential proxies on the White House network (4/11/2026)
- Phát hiện lưu lượng thoát của proxy dân cư trên AS2650 (mạng của Văn phòng Tổng thống Mỹ / Nhà Trắng).
- Từ **5/10 đến 3/11/2026**: thoát qua mạng này **236 lần**, từ **6 địa chỉ**, trong 26/30 ngày, qua **28 dịch vụ proxy**. → cảnh 02.
- Khoảng một nửa lưu lượng từ 17 giờ tới nửa đêm (giờ miền Đông), gần như không có lúc sáng sớm → Layer3 đoán là thiết bị
  cá nhân trên mạng. "Our data shows the exits, not the device or the person behind them." → cảnh 03.
- Cảnh báo: SDK proxy bảo mật kém có thể cho phép truy cập mạng nội bộ và lây lan ngang như các botnet trước đây. → cảnh 15.
- Dẫn Synthient: botnet **Kimwolf** đạt **ít nhất 2 triệu thiết bị**, phần lớn là thiết bị Android để lộ dịch vụ ADB
  (cổng gỡ lỗi). → cảnh 16.
- Điểm thoát ở nơi xa: Saint Helena, Ascension và Tristan da Cunha — **413 địa chỉ**, hơn 32.000 lần quan sát. → cảnh 07.

### FBI IC3 — PSA I-060525-PSA (5/6/2025)
- Proxy dân cư: proxy "uses real IP addresses assigned to residential users" bởi nhà mạng. → cảnh 05.
- Thiết bị ví dụ: TV streaming devices, digital projectors, aftermarket vehicle infotainment, digital picture frames. → cảnh 12.
- Nhiễm trước khi mua; qua kho app không chính thức; qua app "bắt buộc" có cửa hậu khi cài đặt. → cảnh 12.
- Dấu hiệu: app từ kho không chính thức; đòi tắt Google Play Protect; TV box chung chung quảng cáo "unlocked"/nội dung miễn
  phí; hãng lạ; thiết bị Android không có chứng nhận Play Protect; lưu lượng lạ. Các dấu hiệu này riêng lẻ không chứng minh
  hành vi phạm tội. → cảnh 19.
- Khuyến nghị: theo dõi lưu lượng mạng nhà; kiểm tra thiết bị IoT, cân nhắc ngắt thiết bị nghi nhiễm; tránh kho app không
  chính thức; cập nhật hệ điều hành, phần mềm, firmware. → cảnh 20.

### The Register — Google / IPIDEA (29/1/2026)
- Bên vận hành proxy đôi khi trả tiền cho nhà phát triển app để nhúng SDK proxy; cài app là thiết bị gia nhập mạng. → cảnh 09.
- IPIDEA phát tán phần mềm/SDK quảng bá là cách "monetize" băng thông thừa. → cảnh 10.
- GTIG ghi nhận **hơn 550 nhóm đe doạ** dùng điểm thoát của IPIDEA trong **7 ngày của tháng 1/2026**. → cảnh 08.
- Giảm số thiết bị của IPIDEA "by millions"; IP dân cư ở Mỹ, Canada, châu Âu được ưa chuộng nhất. → cảnh 07, 17.
- Thiết bị bị ghi danh có thể làm bàn đạp tấn công thiết bị khác cùng mạng; IPIDEA ghi danh một số thiết bị vào botnet
  BadBox 2.0, Aisuru, Kimwolf. → cảnh 15, 16.
- Hultquist (Google): "By routing traffic through a person's home internet connection, attackers can hide in plain sight." → cảnh 06.
- Phối hợp với Spur, Lumen Black Lotus Labs, Cloudflare (Cloudflare làm gián đoạn phân giải tên miền); Google không tuyên
  bố đã dẹp hoàn toàn. → cảnh 17, 18.
- "this industry appears to be rapidly expanding" — câu của Google, thấy qua nhiều bài đưa tin (kết quả tìm kiếm). → cảnh 18.

### Hacker News — thảo luận (item 50371246)
- Bình luận tranh luận: có người gọi là bị xâm nhập, có người cho là thoả thuận đã ghi trong điều khoản (ít ai đọc); chủ
  thiết bị thường không thấy lưu lượng dùng vào việc gì. → cảnh 11.

## Phần là ví dụ / suy luận (không phải dữ kiện)
- Ẩn dụ ngôi nhà có cổng ra phố và phong bì mang địa chỉ nhà — ẩn dụ của kênh (nối với tập địa chỉ IP / NAT).
- Cảnh 06: "bị chặn ở địa chỉ này, họ đổi sang nhà khác" — từ thảo luận HN (thuê IP để xoay vòng khi bị chặn); không có số.
- Cảnh 13: "phim vẫn chiếu bình thường, bạn không thấy gì khác lạ" — suy luận, khớp với việc FBI phải liệt kê dấu hiệu.
- Cảnh 14: dấu vết dẫn về địa chỉ nhà trước — suy luận từ định nghĩa proxy dân cư; không nói về hậu quả pháp lý cụ thể.
- Cảnh 20: "để thiết bị rẻ ở mạng khách, tách khỏi máy làm việc" — mẹo của Claude (không có trong PSA của FBI).
- Không dùng: tên các SDK cụ thể và con số "150 app / 5 triệu thiết bị" (chỉ thấy ở một trang đưa tin).

## Cảnh author_insight (19)
Claude viết: danh sách dấu hiệu theo FBI, kèm lưu ý của FBI rằng từng dấu hiệu chưa chứng minh gì. Cảnh 20 (thói quen nên
giữ) cũng là lời khuyên của Claude, phần lớn theo khuyến nghị của FBI.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật:
1. Nhà bạn có TV box / camera / thiết bị thông minh không rõ hãng không? Bạn chọn mua dựa trên gì?
2. Bạn đã từng thấy app nào mời "kiếm tiền từ băng thông thừa" chưa?
3. Router nhà bạn có mạng khách không, bạn có dùng không?

## Cần chọn cách đọc
`pronounce.py scan` trên cloud không có VieNeu — chạy lại ở nhà. Nên nghe kỹ: **proxy**, **TV box**, **Layer3**,
**IPIDEA** (đánh vần "I-P-I-D-E-A"? "ai pi đia"?), **The Register**, **Google Play Protect**, **BadBox**, **Kimwolf**,
**Synthient**, **Saint Helena**, **Cloudflare**, **Spur**, **Lumen**, **botnet**, **Hacker News**.

## Nguồn
- https://layer3intel.com/blog/residential-proxies-white-house-network
- https://news.ycombinator.com/item?id=50371246
- https://www.ic3.gov/PSA/2025/PSA250605
- https://www.theregister.com/2026/01/29/google_ipidea_crime_network/
