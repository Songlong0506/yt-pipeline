# Ghi chú nghiên cứu — Đứt cáp quang biển: vì sao mạng chậm đi chứ không mất hẳn?

Chủ đề do chủ kênh chọn từ mục 💡 Ý tưởng (chạy không có người — bỏ bước lập 6 đề xuất theo yêu cầu).
Góc nhìn: không đọc tin mà giải thích đường truyền vật lý — Internet quốc tế của Việt Nam đi qua vài tuyến cáp biển
+ đường đất liền; đứt một tuyến thì lưu lượng dồn sang làn còn lại → **tắc đường chứ không phải cấm đường**; nội dung
có máy chủ trong nước không phải ra biển; vì sao sửa lâu. Khác tập CDN (bản sao gần người dùng — chỉ nhắc 1 câu ở
cảnh 12) và tập DNS.

## Ẩn dụ chủ đạo (dựng trong `shared.js`, tái dùng mọi cảnh)

- Bản đồ **Biển Đông** vẽ nét tay: Việt Nam bên trái, Hồng Kông trên phải, Singapore dưới; mũi tên "sang Mỹ" ra mép phải.
- Tuyến cáp = **làn cao tốc phát sáng** dưới biển; gói tin = **xe hộp nhỏ**; cửa ngõ nhà mạng = **trạm thu phí**;
  bộ định tuyến = **nút giao có barie** (cảnh 09); tuyến đất liền = **đường bộ ngoằn ngoèo** qua Lào–Thái–Malaysia.
- **Tàu sửa cáp** chậm rãi tiến ra giữa biển (cảnh 15, 16, 21).
- Màu cố định cả tập: cáp/đường đang chạy tốt, trong nước = `--acc2` ngọc · kẹt, đường vòng, độ trễ = `--acc` cam ·
  đường đất liền, máy chủ gốc = `--acc3` tím · sự cố = `--warn`.
- ⚠ **Bản đồ**: giản lược, không cần đúng tỉ lệ. Nếu vẽ các quần đảo thì ghi đúng "Hoàng Sa", "Trường Sa" thuộc Việt Nam;
  không vẽ đường biên giới tranh chấp. Không dùng logo nhà mạng/báo — chỉ chữ. Tít báo ở cảnh 01 là chữ tự viết.
- Cảnh `spot`: 02, 14. Short a = 08+09, Short b = 15+16 (phải đẹp ở 9:16).

## Dữ kiện đã kiểm chứng (mỗi dòng → nguồn)

- **Gần như toàn bộ dữ liệu quốc tế đi qua cáp biển; vệ tinh chỉ là phần rất nhỏ** (TeleGeography: vệ tinh chỉ chiếm
  0,37% dung lượng quốc tế của Mỹ theo FCC; Wikipedia: cáp biển mang ~99% dữ liệu qua đại dương; Vietcetera: 95% lưu lượng
  viễn thông quốc tế). [S7][S9][S5] (cảnh 03)
- **Cáp ở vùng nước sâu to cỡ ống nước tưới vườn; sợi quang mảnh như sợi tóc; gần bờ bọc thêm lớp giáp và chôn dưới
  đáy biển.** [S7] (Wikipedia: đường kính ~25 mm [S9]) (cảnh 04)
- **Việt Nam có 8 tuyến cáp quang biển đi quốc tế** (Dân trí, VTC 28/8/2026); VnExpress/Vietnam+ chỉ liệt kê 6 tuyến
  chính đang dùng: AAG, IA, AAE-1, APG, ADC, SJC2 (không tính SMW-3, TVH cũ). Kịch bản nói "khoảng tám tuyến". [S4][S3][S1][S2] (cảnh 05)
- **SJC2 (và ADC) cập bờ ở Quy Nhơn.** [S3][S5] (cảnh 05)
- **ADC nối Việt Nam với Hồng Kông, Singapore, Nhật Bản; AAG nối Đông Nam Á với Mỹ.** [S1][S2] (cảnh 05)
- **Tuyến đất liền VSTN của VNPT: vận hành 4/8/2025, dài ~3.900 km, qua Việt Nam–Lào–Thái Lan–Malaysia–Singapore,
  thiết kế 4 Tbps; vai trò dự phòng cho cáp biển.** [S6] (cảnh 06)
- **Việt Nam còn một số tuyến đất liền nhưng lưu lượng quốc tế vẫn chủ yếu phụ thuộc cáp biển.** [S4] (cảnh 06)
- **Các công ty rải dung lượng trên nhiều tuyến cáp, nên khi một tuyến hỏng lưu lượng vẫn chạy qua tuyến khác.** [S7] (cảnh 07)
- **Sự cố cuối 8/2026: 4/8 tuyến (SJC2, AAE-1, AAG, IA) gặp sự cố; nhà mạng cân tải, điều tiết lưu lượng sang tuyến
  biển còn lại và tuyến đất liền (VNPT dùng VSTN); Viettel chuyển một phần lưu lượng sang cáp đất liền qua Lào tới
  Singapore, bổ sung 1,5 Tbps trước 31/8/2026.** [S1][S2][S3][S4] (cảnh 08)
  — Lưu ý: SJC2 lỗi ngày 25/6 theo VnExpress/Vietnam+, VTC ghi 25/8; kịch bản chỉ nói "cuối tháng tám, bốn trên tám
  tuyến cùng gặp sự cố" (thời điểm cả bốn cùng lỗi), không nêu ngày từng tuyến.
- **Giờ cao điểm truy cập dịch vụ nước ngoài chậm hơn; mạng nhìn chung vẫn ổn định nhờ dự phòng.** [S1][S2] (cảnh 08, 09, 20)
- **Độ trễ hàng đợi: khi gói tin đến nhanh hơn router xử lý, gói phải chờ trong bộ đệm.** [S11] (cảnh 09)
- **Gói tin mất thì TCP gửi lại** (cơ chế truyền lại của TCP). [S12] (cảnh 09)
- **Ánh sáng trong cáp ≈ 200.000 km/giây.** [S11] (cảnh 10). "Đường vòng dài thêm 2.000 km → +20 ms mỗi lượt đi–về"
  là **ví dụ minh hoạ** tự tính (2 × 2.000 ÷ 200.000 = 0,02 s); lời đọc có "giả sử", hình có nhãn "ví dụ minh hoạ".
- **Trang web/dịch vụ đặt máy chủ trong nước không bị ảnh hưởng.** [S4][S3] (cảnh 01, 11)
- **VNIX = hệ thống trao đổi lưu lượng Internet trong nước giữa các ISP, giữ lưu lượng trong nước không phải đi quốc tế.**
  [S10] (cảnh 11). Kịch bản nói "ví dụ qua trạm trung chuyển Internet quốc gia" vì các nhà mạng lớn còn kết nối trực tiếp với nhau.
- **CDN đặt bản sao nội dung gần người dùng.** [S13] (cảnh 12 — chỉ nhắc, chi tiết ở tập 2026-11-cdn-cache)
- **Khoảng 2/3 sự cố do tàu đánh cá và neo tàu kéo lê; động đất, hỏng thiết bị là phần còn lại; cá mập cắn cáp cực
  hiếm; ~200 sự cố/năm toàn cầu (theo ICPC).** [S7] — sạt lở đáy biển: [S8] (cảnh 13).
  (Vietcetera có câu "cá mập cắn cáp ~10 lần/năm" — mâu thuẫn với TeleGeography nên KHÔNG dùng.)
- **Từ 2022 tới 8/2026: gần 40 sự cố cáp biển, trung bình ~10 lỗi/năm.** [S1][S3] (cảnh 14)
- **Tháng 2/2023 cả 5 tuyến đang chạy khi đó cùng gặp sự cố** [S4][S8]; **tới cuối tháng 11/2023 mới sửa xong hết,
  một phần vì tàu sửa gần đó đang bận** [S8]. (cảnh 14)
- **Trạm trên bờ đo tín hiệu điện/quang để định vị chỗ hỏng; tàu thả móc (grapnel) kéo lê đáy biển để bắt cáp; ở
  chỗ sâu dùng móc cắt cáp rồi kéo từng đầu lên; nối đoạn mới; cáp sau sửa dài hơn nên nằm hình chữ U trên đáy.** [S9]
  (cảnh 15, 16). Hàn từng sợi quang (fusion splice), đo thử trước khi thả — mô tả quy trình phổ biến trong ngành; nguồn
  phụ: Hackaday "Undersea cable repair" (https://hackaday.com/2024/07/30/undersea-cable-repair).
- **~80 tàu chuyên dụng trên thế giới, phần lớn tập trung rải cáp mới; giấy phép khác nhau theo nước, có nơi kéo dài
  vài tuần (Indonesia 2024, Biển Đỏ tới 8 tuần).** [S8] (cảnh 15)
- **Thời gian sửa trung bình năm 2023 ≈ 40 ngày (SubTel Forum, dẫn trong Recorded Future).** [S8] (cảnh 17)
- **Ở Việt Nam, sửa cáp thường mất từ vài tháng đến nửa năm, có khi tới một năm** [S1]; AAE-1 lỗi từ 2/2026 tới cuối
  8/2026 vẫn chưa xong [S1][S2]. Kịch bản nói "có tuyến kéo dài vài tháng, thậm chí nửa năm". (cảnh 17)
- **Các nhà mạng khai thác những tuyến khác nhau**: VNPT khai thác AAG, APG, AAE-1, SJC2 + VSTN; Viettel sở hữu ADC,
  bổ sung qua IA, APG [S1][S2][S6]. (cảnh 20)

## Cảnh author_insight (18, 19, 20)

Ba cảnh "Góc nhìn thực tế" do **Claude viết** — là nhận định/lời khuyên suy ra từ các dữ kiện trên, KHÔNG phải trải
nghiệm thật của chủ kênh, không có số liệu "đo được":
- 18: thử một trang trong nước + một trang nước ngoài để phân biệt lỗi nhà mình với đường quốc tế (dựa trên dữ kiện
  "dịch vụ trong nước không bị ảnh hưởng"); VPN không tạo thêm cáp mà còn vòng thêm một chặng (suy luận từ đường đi
  vật lý — lời đọc dùng chữ "thường", không khẳng định tuyệt đối).
- 19: với phần mềm gọi API nước ngoài: timeout đủ rộng, thử lại có giãn cách, đảm bảo gửi lại không làm hai lần (nhắc
  tập idempotency), tải sẵn thư viện / dùng bản sao trong nước.
- 20: hai nhà mạng cho hệ thống quan trọng (đánh đổi: chi phí, cấu hình); dời việc không gấp ra ngoài giờ cao điểm.

Gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Lần đứt cáp gần nhất, việc nào của bạn bị ảnh hưởng nhất (gọi API AI, kéo code/thư viện, họp video, chơi game…)?
2. Bạn có phương án dự phòng nào khi cần gọi API nước ngoài không — thử lại, đổi nhà mạng, máy chủ đặt ở đâu?
3. Bạn từng thử VPN hay đổi DNS lúc đứt cáp chưa, kết quả thế nào?

## Cần chọn cách đọc (phát âm)

`pronounce.py scan` (11/11/2026): API, VPN, modem, Singapore, Malaysia, TeleGeography, mili đều đọc kiểu Anh — giữ nguyên.
- "VNPT" (cảnh 06) và "CDN" (cảnh 12) bị đọc như tiếng Việt → đã **viết lại lời đọc** ("một nhà mạng trong nước",
  "mạng phân phối nội dung"); chữ VNPT/CDN chỉ hiện trên hình. Không cần thêm vào từ điển.
- Tên các tuyến (AAG, AAE-1, ADC, SJC2…) chỉ hiện trên hình, không đọc.
- "Hồng Kông" viết kiểu Việt cho dễ đọc. Số liệu viết bằng chữ ("ba nghìn chín trăm cây số", "hai mươi mili giây").

## Ghi chú khác

- Độ dài ước tính ~6 phút (đạt mức dưới của 6–10 phút). Nếu chủ kênh muốn dài hơn, có thể thêm một cảnh về vệ tinh
  (vì sao không thay được cáp) — cần thêm nguồn về dung lượng.
- Sự cố 8/2026 là sự kiện cụ thể, kịch bản dùng làm ví dụ chứ không phải bản tin; nếu render muộn, kiểm tra tình trạng
  sửa chữa mới nhất để không nói sai.

## Nguồn

- [S1] VnExpress, 27/8/2026 — Tuyến cáp quang biển thứ tư gặp sự cố: https://vnexpress.net/tuyen-cap-quang-bien-thu-tu-gap-su-co-internet-viet-nam-bi-anh-huong-5114250.html
- [S2] Vietnam+, 28/8/2026 — Nhà mạng ứng phó ra sao: https://www.vietnamplus.vn/nha-mang-ung-pho-ra-sao-khi-hang-loat-tuyen-cap-quang-bien-dang-gap-su-co-post1133115.amp
- [S3] VTC News, 28/8/2026 — Bốn tuyến cáp quang biển cùng gặp sự cố: https://vtcnews.vn/bon-tuyen-cap-quang-bien-ket-noi-internet-viet-nam-di-quoc-te-cung-gap-su-co-ar1036887.html
- [S4] Dân trí, 28/8/2026 — 4/8 tuyến cáp quang gặp sự cố: https://dantri.com.vn/cong-nghe/48-tuyen-cap-quang-gap-su-co-internet-viet-nam-di-quoc-te-bi-anh-huong-20260828004736880.htm
- [S5] Vietcetera — Những sợi cáp quang mỏng manh…: https://vietcetera.com/vn/nhung-soi-cap-quang-mong-manh-ganh-nen-kinh-te-internet-viet-nam
- [S6] Nhân Dân, 4/8/2025 — Vận hành tuyến cáp đất liền quốc tế VSTN: https://nhandan.vn/chinh-thuc-van-hanh-khai-thac-tuyen-cap-quang-dat-lien-quoc-te-vstn-post898557.html
- [S7] TeleGeography — Submarine Cable FAQs: https://www2.telegeography.com/submarine-cable-faqs-frequently-asked-questions
- [S8] Recorded Future (Insikt Group, 2025) — Submarine Cables Face Increasing Threats: https://www.recordedfuture.com/research/submarine-cables-face-increasing-threats
- [S9] Wikipedia — Submarine communications cable (mục Cable repair): https://en.wikipedia.org/wiki/Submarine_communications_cable
- [S10] VNNIC — About VNIX: https://vnnic.vn/en/vnix/introduction
- [S11] High Performance Browser Networking — Primer on Latency and Bandwidth: https://hpbn.co/primer-on-latency-and-bandwidth/
- [S12] High Performance Browser Networking — Building Blocks of TCP: https://hpbn.co/building-blocks-of-tcp/
- [S13] Cloudflare — What is a CDN?: https://www.cloudflare.com/learning/cdn/what-is-a-cdn/
