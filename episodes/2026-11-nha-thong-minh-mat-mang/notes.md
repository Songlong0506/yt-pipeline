# Ghi chú nghiên cứu — Mất mạng là đèn 'đơ': nhà thông minh phụ thuộc cloud thế nào?

Viết nháp trên Claude Code cloud ngày 16/11/2026 (không có người, chủ đề #8 — thời sự — trong `ideas/suggestions.json`).
Góc của kênh: vẽ hai đường đi của một cú bấm và giải thích đánh đổi. **Không** khuyên mua hãng nào, **không** nêu tên hãng
của các thiết bị trong ví dụ (bài gốc có nêu một số hãng; lời đọc chỉ nói loại thiết bị).

## Dữ kiện đã kiểm chứng (có nguồn)

### Do Code That Matters — Home automation overnight success (10/2026)
- Luận điểm: chức năng cốt lõi phải chạy được không cần Internet hay máy chủ của hãng; đám mây chỉ thêm tính năng; thiết
  bị không bao giờ được lấy đi cách điều khiển thông thường. → cảnh 13.
- Nhiệt kế nướng thịt chỉ chạy qua app, ngừng khi công ty đóng cửa: "The hardware outlived the company." → cảnh 07.
- Bộ điều nhiệt: tích hợp của tác giả hỏng sau khi API đổi quanh thời điểm hãng được mua lại; firmware cộng đồng hỗ trợ
  đời 1 và 2. → cảnh 10.
- Tủ lạnh không chỉnh được nhiệt độ vì lỗi app; bộ điều khiển bếp nướng cần Wi-Fi để hiện nhiệt độ; TV thông minh không đổi
  được cổng vào nếu không có Internet. → cảnh 09.
- MQTT là xương sống: thiết bị gửi tin tới broker mà không cần biết ai nhận. Zigbee / Z-Wave (bạn đọc khuyên vì không cần
  cloud); Tasmota (firmware tự do cho ổ cắm, công tắc). → cảnh 14, 15.

### Hacker News — item 50441707 (10/11/2026)
- 1203 điểm, 444 bình luận. → cảnh 02.
- Bình luận đầu: cảm biến nước "phoned home" mỗi 24 giờ; sau khi dịch vụ đóng thì liên tục rớt mạng; chủ nhân ngắt nguồn
  USB mỗi 23 giờ bằng một bo mạch nhỏ. → cảnh 08.
- Cảm biến rò nước chạy cục bộ nhưng thông báo điện thoại đi qua cloud của hãng. → cảnh 11.
- Matter qua Thread cần border router; có người báo thiết bị không tự kết nối lại sau mất điện. → cảnh 17.

### Home Assistant — Perfect Home Automation (19/1/2016)
- "Your system should run at home, not in the cloud." / nhà phải tiếp tục hoạt động khi mất kết nối / "The cloud should be
  treated as an extension to your smart home instead of running it." → cảnh 12.
- Đèn phải dùng được bằng công tắc ở cửa phòng; "devices should fall back to a pre-smart home experience." → cảnh 13.

### Connectivity Standards Alliance — Matter FAQ
- Thêm Matter giúp sản phẩm "use a local connection for greater reliability and responsiveness". → cảnh 16.
- "Matter natively supports Wi-Fi, Ethernet, and Thread." → cảnh 16.
- "Matter-only devices require an internet-connected controller" để điều khiển từ xa. → cảnh 16.
- Matter được triển khai trên nhiều hệ sinh thái lớn (trang giới thiệu Matter của CSA). → cảnh 16.

### MQTT.org
- "MQTT is an OASIS standard messaging protocol for the Internet of Things (IoT)" / "an extremely lightweight
  publish/subscribe messaging transport". → cảnh 14.

## Phần là suy luận / ví dụ (không phải dữ kiện)
- Cảnh 01, 03–05: kịch bản "Internet đứt, Wi-Fi vẫn phát, bấm app không bật được đèn" và hai đường đi — minh hoạ cơ chế
  chung; không nói thiết bị của hãng cụ thể nào đi đường vòng.
- Cảnh 06: lợi ích của đường vòng (điều khiển từ xa, cài đặt nhanh) — nhận định của Claude.
- Cảnh 15: "phải tự cài đặt và tự lo nhiều hơn" — nhận định.
- Ẩn dụ hai đường đi (vòng qua địa cầu / ngắn trong nhà) — của kênh.

## Cảnh author_insight (18)
Claude viết: ba câu hỏi trước khi mua và mẹo rút dây Internet một buổi tối để xem thứ gì còn chạy. Cảnh 19 (không phải thứ gì
cũng cần chạy cục bộ; ưu tiên khoá cửa, cảm biến rò nước, báo cháy) cũng là nhận định của Claude.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật:
1. Thiết bị thông minh nào trong nhà bạn từng "đơ" khi rớt mạng?
2. Bạn có dùng Home Assistant hay bộ điều khiển trong nhà nào không? Vì sao chọn / không chọn?
3. Bạn đã thử rút Internet để xem cái gì còn chạy chưa — kết quả ra sao?

## Cần chọn cách đọc
`pronounce.py scan` trên cloud không có VieNeu — chạy lại ở nhà. Nên nghe kỹ: **Wi-Fi**, **app**, **Hacker News**,
**Home Assistant**, **MQTT** (đánh vần "em-kiu-ti-ti"?), **IoT**, **Zigbee**, **Z-Wave**, **Matter**, **Thread**.

## Nguồn
- https://docodethatmatters.com/home-automation-overnight-success/
- https://news.ycombinator.com/item?id=50441707
- https://www.home-assistant.io/blog/2016/01/19/perfect-home-automation/
- https://csa-iot.org/all-solutions/matter/matter-faq/
- https://mqtt.org/
