# Ghi chú nghiên cứu — Gõ tên miền là ra web: DNS tra 'danh bạ Internet' thế nào?

Chủ đề do chủ kênh chọn từ mục 💡 Ý tưởng (chạy không có người — bỏ bước lập 6 đề xuất theo yêu cầu).
Góc nhìn: không liệt kê định nghĩa, kể **chuyến đi của một câu hỏi**: máy bạn → người tra hộ (resolver) → gốc →
đuôi .vn → máy chủ của tên miền. Điểm nhấn thực tế: bộ nhớ đệm + thời hạn TTL — lý do tra lần sau nhanh, cũng là lý do
sửa DNS xong phải chờ.

Không trùng tập CDN (`2026-11-cdn-cache`): tập đó chỉ nhắc DNS một câu ("cuốn danh bạ chỉ đường tới kho biên");
tập này đi sâu vào cách tra và TTL của bản ghi DNS. Có thể nhắc chéo trong mô tả nếu muốn.

## Lựa chọn khi chạy không có người

- Slug `2026-11-dns-tra-ten-mien`. Tên miền minh hoạ **tiembanh.vn** (không phải web thật nào được nhắc tới; hình có
  nhãn "tên miền minh hoạ"). Địa chỉ IP trong hình dùng dải dành cho tài liệu `203.0.113.10` (cũ) và `198.51.100.20`
  (mới) để không trỏ vào máy chủ thật nào. Tên máy chủ `ns1.nhacungcap…`, `shop.tiembanh.vn`, `banhmi…vn` đều là minh hoạ.
- Ghi `.vn` (có dấu chấm) trong lời đọc: VieNeu đọc thống nhất "chấm vê nờ". Viết "vn" trơn thì nó đọc kiểu Anh "vi en",
  nghe lệch với "tiembanh.vn".
- Nói "Trung tâm Internet Việt Nam" thay vì "VNNIC" (VieNeu đánh vần VNNIC kiểu Việt); chữ VNNIC chỉ hiện trên hình.
- Không đọc lệnh `ipconfig /flushdns` thành tiếng, chỉ nói "lệnh ipconfig"; lệnh đầy đủ hiện trên hình.
- 4 cảnh `author_insight` (20–23) thay vì 1, vì phần "sửa DNS xong phải chờ" là điều người xem cần nhất.

## Ẩn dụ chủ đạo (dựng trong `shared.js`, tái dùng mọi cảnh)

- **Cây tên miền mọc ngược**, gốc ở đỉnh khung (màu `--acc3` tím): gốc = dấu chấm ẩn → cành lớn `.vn` (cạnh `com`,
  `org`, `jp` mờ) → cành con `tiembanh` → lá `www`. Mỗi tầng có một **trạm gác** nhỏ với cuốn sổ chỉ ghi tầng ngay dưới.
- **Bưu tá "người tra hộ"** (resolver): mũ lưỡi trai, túi đeo chéo màu `--acc`, làm việc ở **bưu cục nhà mạng**.
- **Linh vật Hộp** = máy của bạn, đưa **phong bì** câu hỏi "tiembanh.vn ở đâu?".
- **Giấy nhớ vàng có đồng hồ cát** = bản ghi được nhớ kèm hạn dùng (TTL); **bảng ghim** = bộ nhớ đệm.
- Màu cả tập: đường đi của câu hỏi = `--acc` cam · câu trả lời / địa chỉ / trúng bộ nhớ = `--acc2` ngọc ·
  cây và các trạm máy chủ = `--acc3` tím · bản cũ / "không có tên này" = `--warn`.
- Đổi nhịp `data-look="spot"`: cảnh 04 (file HOSTS.TXT) và 18 ("DNS lan truyền" là hiểu nhầm).
- Không dùng logo: Cloudflare, Google, Amazon, VNNIC chỉ ghi bằng chữ.

## Dữ kiện đã kiểm chứng (mỗi dòng → nguồn)

- **DNS là "danh bạ của Internet", đổi tên miền thành địa chỉ IP**; IP giống số nhà để tìm đúng máy. [S1] (cảnh 01, 03)
- **Trước DNS, cả mạng dùng chung một file HOSTS.TXT do trung tâm NIC giữ, mọi máy tải về bằng FTP**; tải phân phối
  tăng theo bình phương số máy, máy chủ NIC quá tải; các tổ chức phải chờ NIC sửa file mới đổi được địa chỉ; giải pháp
  là không gian tên phân cấp. [S4 — mục 2 "Introduction"] (cảnh 04)
- **RFC 1034 và RFC 1035 ra tháng 11/1987** (chuẩn DNS hiện hành, thay cho RFC 882/883). [S4][S5] (cảnh 04)
  — Kịch bản nói "tới năm 1987, cách làm mới được chốt thành tiêu chuẩn", không nói DNS "ra đời" năm 1987.
- **Không gian tên là một cây; gốc có nhãn rỗng; tên miền là chuỗi nhãn từ nút đó lên tới gốc, viết từ cụ thể nhất (trái)
  tới gốc (phải)**. [S4 — mục 3.1] (cảnh 05). Dấu chấm cuối là gốc; `vn` là TLD; mỗi tầng chỉ biết tầng ngay dưới. [S3] (cảnh 05, 06)
- **Gốc không biết IP của tên miền, chỉ trả về máy chủ của TLD (.vn); máy chủ TLD trả về máy chủ có thẩm quyền (bản ghi NS)
  của tên miền; máy chủ có thẩm quyền giữ bản ghi thật và trả IP**. [S1][S2][S3] (cảnh 06, 08, 09, 10)
- **Đuôi .vn do VNNIC (Trung tâm Internet Việt Nam) quản lý**; máy chủ của .vn là `a.dns-servers.vn` … `h.dns-servers.vn`
  (dùng trong hình cảnh 08). [S8] (cảnh 06, 08)
- **Máy tính hỏi một "recursive resolver"; resolver thay mặt đi hỏi gốc → TLD → máy chủ có thẩm quyền rồi trả lời**;
  phần lớn người dùng dùng resolver của nhà mạng; có lựa chọn khác như 1.1.1.1 của Cloudflare. [S1][S2] (cảnh 07)
  8.8.8.8 là resolver công cộng (ví dụ trong bảng của [S3]; trang xoá bộ nhớ của Google Public DNS [S14]). (cảnh 07)
- **Truy vấn lặp: máy chủ không có câu trả lời thì trả về lời chỉ dẫn (referral) tới máy chủ ở tầng thấp hơn**. [S1] (cảnh 08, 09)
- **Máy chủ có thẩm quyền trả IP kèm giá trị TTL**. [S3] (cảnh 10)
- **Một lần tra khi chưa có gì trong bộ nhớ đệm thường gồm 8 bước** (Cloudflare liệt kê). [S1] (cảnh 11)
- **Hệ thống gốc: 13 tên, do 12 tổ chức độc lập vận hành; ngày 08/11/2026 có 2048 bản đang chạy**; danh sách có các
  bản đặt tại Hà Nội và TP.HCM. [S7] (cảnh 12). Cloudflare viết "hơn 600" [S2] — số cũ, kịch bản dùng số của root-servers.org
  và nói "hơn hai nghìn". Số này thay đổi theo thời gian; nên xem lại nếu render muộn.
- **Bộ nhớ đệm DNS có ở trình duyệt, hệ điều hành (stub resolver) và resolver của nhà mạng; mỗi nơi giữ bản ghi trong
  khoảng thời gian do TTL quy định**. [S1] (cảnh 13)
- **Resolver dùng bộ nhớ đệm chung: tên vừa có người hỏi thì người sau được trả lời ngay**. [S2] (cảnh 14)
- **Resolver nhớ cả bản ghi NS: có NS của TLD thì bỏ qua gốc; phải hỏi gốc là trường hợp hiếm, thường sau khi bộ nhớ bị xoá**. [S1] (cảnh 14)
- **TTL là số giây một bản ghi được phép lưu trong bộ nhớ đệm trước khi phải hỏi lại** (số nguyên 32 bit). [S5 — mục 3.2.1, 4.1.3][S10] (cảnh 15)
- **TTL do người quản lý bản ghi đặt** (Cloudflare cho chọn từ 60 giây tới 1 ngày, mặc định "Auto" = 300 giây). [S9] (cảnh 15)
- **Ví dụ 3600 giây = 1 tiếng** là ví dụ minh hoạ, không phải giá trị mặc định nào. Cloudflare Learning lấy ví dụ bản ghi A
  có TTL 14.400 giây (4 tiếng). [S11] (cảnh 15, 17, 20)
- **Đánh đổi: TTL dài tra nhanh hơn nhờ trúng bộ nhớ nhưng thay đổi lâu có hiệu lực; TTL ngắn thì ngược lại, nhiều truy
  vấn hơn**. [S9][S3] (cảnh 16)
- **"DNS propagate" thực chất là chờ bộ nhớ trên các resolver hết hạn, không phải bản ghi được sao chép đi khắp nơi**. [S3] (cảnh 18)
  Cloudflare cũng lưu ý bộ nhớ trong máy có thể làm thời gian chờ dài hơn TTL. [S9] — vì vậy lời đọc nói "phụ thuộc phần lớn
  vào hạn dùng cũ", không nói "đúng bằng".
- **Cảnh 17 là tình huống minh hoạ** ("giả sử… hạn còn năm mươi phút"), suy từ cơ chế ở [S1][S3].
- **Đổi nhà cung cấp DNS = đổi bản ghi NS ở tầng cha; TTL điển hình của bản ghi NS là 172.800 giây (2 ngày); một số resolver
  nhớ TTL của NS ở máy chủ tầng cha**. [S12 — bước 4, 6] (cảnh 19)
- **Hạ TTL trước khi chuyển, chờ TTL cũ hết, rồi mới đổi; chạy ổn thì nâng TTL lên lại** (AWS khuyên 60–900 giây khi chuyển). [S12 — bước 4, 6, 9][S3] (cảnh 20)
- **Giữ server cũ chạy song song qua thời gian chờ** — suy ra trực tiếp từ việc resolver còn giữ địa chỉ cũ tới hết TTL
  [S1][S3]; không có số liệu riêng. (cảnh 21)
- **Bộ nhớ đệm âm**: câu trả lời "không có tên này" (NXDOMAIN) cũng được lưu, với thời hạn lấy từ bản ghi SOA. [S6 — mục 3, 5]
  `ipconfig /flushdns` xoá được cả các mục âm này trong máy. [S13] (cảnh 22, 23)
- **`nslookup` (Windows) và `dig` (Linux, macOS) để kiểm tra tên trỏ về đâu**. [S3] `ipconfig /flushdns` xoá bộ nhớ DNS của
  Windows. [S13] Google Public DNS có trang Flush Cache [S14], Cloudflare 1.1.1.1 có trang Purge Cache [S15]. (cảnh 23)
  "dig còn hiện số giây hạn dùng còn lại" (chi tiết trên hình) — là hành vi chuẩn của dig (cột TTL trong kết quả); chủ kênh
  muốn chắc thì chụp màn hình thật để đối chiếu khi dựng.

## Cảnh author_insight (20, 21, 22, 23)

Bốn cảnh "Góc nhìn thực tế" do **Claude viết**, KHÔNG phải trải nghiệm thật của chủ kênh. Nội dung là mẹo và sai lầm hay gặp,
có cơ sở từ nguồn (AWS Route 53 [S12], RFC 2308 [S6], Microsoft [S13], KAI Networks [S3]): hạ TTL trước khi chuyển server;
để server cũ chạy song song; bẫy "mở thử trước khi tạo bản ghi" (bộ nhớ đệm âm); cách kiểm tra bằng nslookup/dig, so nhiều
resolver, xoá bộ nhớ trong máy và trên Google/Cloudflare.

Gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Bạn từng trỏ tên miền sang server mới rồi ngồi chờ mãi không thấy web mới chưa? Chờ bao lâu, lúc đó TTL là bao nhiêu?
2. Bạn kiểm tra DNS bằng cách nào: nslookup, dig, trang kiểm tra trực tuyến, hay hỏi bạn bè dùng nhà mạng khác mở thử?
3. Bạn từng dính bẫy "không có tên này" (mở thử tên miền phụ trước khi tạo bản ghi) hoặc tắt server cũ quá sớm chưa?

## Cần chọn cách đọc (phát âm) — chờ chủ kênh nghe thử

`pronounce.py scan` (08/11/2026): DNS, IP, cache, resolver, server, nslookup, dig, ipconfig, Cloudflare, Google, Amazon,
Linux, macOS, Windows, Enter, www đều được VieNeu đọc kiểu Anh — giữ nguyên. "tiembanh.vn" đọc "tiêm banh chấm vê nờ".

- **TTL** — ⚠ đang đọc như tiếng Việt ("tê tê lờ"), chỉ có ở cảnh 15 (một lần, ngay sau đó giải thích "nghĩa là thời gian
  sống"). Giữ chữ vì người xem sẽ gặp đúng chữ này trong trang quản lý DNS. Chưa thêm vào từ điển. Phương án để nghe thử:
  `python tools/pronounce.py try "TTL" "tee tee el" "T. T. L." "ti ti eo"`
  rồi chọn bằng tai → `pronounce.py set "TTL" "<cách>"` (hoặc ghi `"pronounce"` trong script.json của tập).
  Nếu "tê tê lờ" nghe vẫn tự nhiên (nhiều người Việt cũng đọc vậy) thì để nguyên.
- Bộ quét liệt kê "vn" là /vi en/ vì nó tách từng chữ; trong câu, `.vn` được đọc "chấm vê nờ" (đã thử bằng `pronounce.py show`).
- Số "một một một một", "tám tám tám tám", "ba nghìn sáu trăm" đã viết bằng chữ cho dễ đọc.

## Nguồn

- [S1] What is DNS? (Cloudflare Learning Center): https://www.cloudflare.com/learning/dns/what-is-dns/
- [S2] DNS server types (Cloudflare Learning Center): https://www.cloudflare.com/learning/dns/dns-server-types/
- [S3] DNS là gì? Nguyên lý hoạt động của DNS (KAI Networks): https://kainetworks.vn/dns-la-gi-nguyen-ly-hoat-dong-cua-dns/
- [S4] RFC 1034 — Domain Names: Concepts and Facilities (11/1987): https://www.rfc-editor.org/rfc/rfc1034.txt
- [S5] RFC 1035 — Domain Names: Implementation and Specification (11/1987): https://www.rfc-editor.org/rfc/rfc1035.txt
- [S6] RFC 2308 — Negative Caching of DNS Queries: https://www.rfc-editor.org/rfc/rfc2308.txt
- [S7] Root Servers (root-servers.org, đọc 08/11/2026): https://root-servers.org/
- [S8] .vn — Root Zone Database (IANA): https://www.iana.org/domains/root/db/vn.html
- [S9] Time to Live (TTL) — Cloudflare DNS docs (cập nhật 16/04/2026): https://developers.cloudflare.com/dns/manage-dns-records/reference/ttl/
- [S10] What is time-to-live (TTL)? (Cloudflare Learning Center): https://www.cloudflare.com/learning/cdn/glossary/time-to-live-ttl/
- [S11] DNS A record (Cloudflare Learning Center): https://www.cloudflare.com/learning/dns/dns-records/dns-a-record/
- [S12] Making Route 53 the DNS service for a domain that's in use (AWS): https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/migrate-dns-domain-in-use.html
- [S13] ipconfig (Microsoft Learn): https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/ipconfig
- [S14] Flush Cache — Google Public DNS: https://developers.google.com/speed/public-dns/cache
- [S15] Purge Cache — Cloudflare 1.1.1.1: https://one.one.one.one/purge-cache/
