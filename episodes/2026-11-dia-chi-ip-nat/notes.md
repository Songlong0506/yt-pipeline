# Ghi chú nghiên cứu — Địa chỉ IP là gì — và vì sao cả nhà dùng chung một IP?

Viết nháp trên Claude Code cloud ngày 16/11/2026 (không có người, chủ đề #4 trong `ideas/suggestions.json`).
Khác tập đã chọn "Gõ tên miền là ra web: DNS" (tên miền → địa chỉ) và "CDN và cache": tập này nói chính cái địa chỉ,
chuyện IPv4 không đủ, dải địa chỉ riêng, NAT và IPv6.

## Dữ kiện đã kiểm chứng (có nguồn)
- **RFC 791 (9/1981)**: "Addresses are fixed length of four octets (32 bits)." Phần đầu gói tin có Source Address và
  Destination Address. → cảnh 03, 04 ("đặc tả từ năm 1981", "ba mươi hai bit").
- 2^32 = 4.294.967.296 ⇒ "khoảng bốn phẩy ba tỉ" — phép tính từ 32 bit. → cảnh 04.
- **NRO (3/2/2011)**: "the free pool of available IPv4 addresses is now fully depleted" — không còn địa chỉ IPv4 nào để
  IANA cấp cho năm RIR. "Deploying IPv6 is now a requirement, not an option". → cảnh 05, 18.
  (Lời đọc gọi NRO là "tổ chức điều phối tài nguyên số Internet" — tên đầy đủ: Number Resource Organization.)
- **RFC 1918 (2/1996)**: ba dải riêng 10.0.0.0–10.255.255.255, 172.16.0.0–172.31.255.255, 192.168.0.0–192.168.255.255;
  lý do: "conserve the globally unique address space"; ví dụ máy không cần kết nối trực tiếp ra ngoài: bảng thông tin ở
  sân bay, máy tính tiền. → cảnh 06, 08.
- **RFC 3022 (1/2001)**: NAPT ánh xạ (địa chỉ riêng, cổng riêng) sang một địa chỉ đăng ký và một cổng được cấp; binding
  được tạo khi phiên đi ra đầu tiên bắt đầu và xoá khi phiên cuối kết thúc; "sessions are uni-directional, outbound from the
  private network"; chiều vào chỉ tới được máy nội bộ khi "the target service port is statically mapped". → cảnh 10–15.
- **RFC 6598 (4/2012)**: dải 100.64.0.0/10 dùng "to number the interfaces that connect CGN devices to Customer Premises
  Equipment" (NAT cấp nhà mạng). → cảnh 16, 20.
- **RFC 8200 (7/2017)**: "IPv6 increases the IP address size from 32 bits to 128 bits." 2^128 ≈ 3,4 × 10^38 — một số có
  39 chữ số (phép tính). → cảnh 17.

## Phần là ví dụ / suy luận (không phải dữ kiện)
- Địa chỉ 192.168.1.5 / .7, cổng 51000, 40001, 40002, 8080 — ví dụ minh hoạ.
- Ẩn dụ khách sạn (số nhà = IP công cộng, số phòng = IP riêng, lễ tân = router, sổ = bảng NAT) — ẩn dụ của kênh.
- Cảnh 15: camera "tự gọi ra máy chủ trung gian" — suy luận từ RFC 3022 (phiên đi ra được cho qua); không khẳng định
  camera cụ thể nào làm vậy.
- Cảnh 16: "nhà mạng cũng có thể đặt thêm một lễ tân" — RFC 6598 cho thấy cơ chế tồn tại; **không** nói nhà mạng Việt Nam
  nào đang dùng (chưa có nguồn).
- Cảnh 18: "IPv4 cùng NAT vẫn đang chạy song song ở rất nhiều nơi" — nhận định chung, không kèm số; nếu muốn con số tỷ lệ
  IPv6 (ví dụ thống kê của Google), cần mở nguồn rồi mới thêm.

## Cảnh author_insight (19)
Claude viết: hai hiểu lầm (sợ lộ IP 192.168; tưởng NAT là tường lửa) và lời khuyên chỉ mở chuyển tiếp cổng khi cần,
cập nhật thiết bị phía sau. Cảnh 20 (xem địa chỉ WAN của router để biết có NAT hai lớp) cũng là mẹo của Claude, dựa trên
RFC 1918/6598.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật:
1. Bạn đã từng phải mở cổng cho camera, NAS hay máy chơi game chưa? Vướng ở đâu?
2. Router nhà bạn nhận địa chỉ WAN dạng nào — công cộng hay 100.64…?
3. Bạn đã thử bật IPv6 ở nhà chưa, có khác gì không?

## Cần chọn cách đọc
`pronounce.py scan` trên cloud không có VieNeu — chạy lại ở nhà. Nên nghe kỹ: **IPv4 / IPv6** ("i pê vê bốn"? "ai pi vi
bốn"?), **Wi-Fi**, **NAT** ("nát"? đánh vần "N-A-T"?), **router**, **bit**. Các địa chỉ số đã viết bằng chữ trong lời đọc.

## Nguồn
- https://www.rfc-editor.org/rfc/rfc791
- https://www.rfc-editor.org/rfc/rfc1918
- https://www.rfc-editor.org/rfc/rfc3022
- https://www.rfc-editor.org/rfc/rfc6598
- https://www.rfc-editor.org/rfc/rfc8200
- https://www.nro.net/ipv4-free-pool-depleted
