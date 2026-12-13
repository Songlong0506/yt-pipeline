# Ghi chú nghiên cứu — Cái khoá xanh trên trình duyệt: HTTPS giấu dữ liệu bằng cách nào?

Chủ đề do chủ kênh chọn từ mục 💡 Ý tưởng (chạy không có người — bỏ bước lập 6 đề xuất theo yêu cầu).
Góc nhìn: cái bắt tay TLS dùng mã bất đối xứng ("ổ khoá mở sẵn ai cũng khoá được, chỉ máy chủ mở") **chỉ để trao
một bí mật chung**, rồi chuyển sang mã đối xứng nhanh. Và nói thẳng: ổ khoá = "đã mã hoá", KHÔNG phải "web này tốt".

## Ẩn dụ chủ đạo (dựng trong `shared.js`, tái dùng mọi cảnh)

- Trái: **Trình duyệt** = linh vật Hộp + laptop. Phải: **Máy chủ** = tủ máy chủ vẽ tay. Giữa: con đường/đường ống,
  có **Kẻ Rình** (bóng người trùm mũ cầm kính lúp — nhân vật tự vẽ, không phải người thật).
- Màu cố định cả tập: ổ khoá mở sẵn (khoá công khai) = `--acc` cam · chìa riêng (khoá riêng) = `--acc3` tím ·
  bí mật chung / cặp chìa đối xứng / đường ống mã hoá = `--acc2` ngọc · ổ khoá giả của kẻ ở giữa = `--warn`.
- Tên miền minh hoạ đều là tên giả: `nganhang-vidu.vn` / `nganhamg-vidu.vn`. Không dùng logo/giao diện thật
  (biểu tượng "tune" của Chrome tự vẽ lại bằng SVG).

## Dữ kiện đã kiểm chứng (mỗi dòng → nguồn)

- **HTTP thường là chữ rõ**: header, cookie, nội dung form đi dạng đọc được qua mọi chặng (router quán cà phê, nhà
  mạng…); ai trên đường cũng đọc được, và còn **sửa được** — nhà mạng từng chèn quảng cáo vào trang HTTP. [S1] (cảnh 02)
- **Chỉ 11% người tham gia hiểu đúng nghĩa ổ khoá** (nghiên cứu của Chrome năm 2021). [S5] (cảnh 03)
- **Mã hoá đối xứng**: hai bên dùng cùng một khoá phiên; nhanh — nên dùng cho toàn bộ dữ liệu sau bắt tay. [S1][S2][S3]
  (cảnh 04, 08)
- **Bất đối xứng (khoá công khai/khoá riêng)**: khoá công khai lấy từ chứng chỉ; thứ khoá bằng khoá công khai chỉ
  khoá riêng của máy chủ mở được (kiểu trao khoá RSA cổ điển: client gửi "premaster secret" khoá bằng khoá công khai,
  server giải bằng khoá riêng). [S3] (cảnh 06, 07)
  - Lưu ý độ chính xác: ẩn dụ "bỏ bí mật vào hộp, bấm ổ khoá của máy chủ" khớp **kiểu trao khoá RSA** (TLS ≤ 1.2).
    TLS 1.3 đã bỏ RSA key exchange — cảnh 12 nói rõ bản mới làm khác (mỗi bên góp một nửa). [S3][S4]
- **Bất đối xứng quá chậm cho lưu lượng lớn** → TLS dùng nó để dựng khoá rồi chuyển sang mã đối xứng. [S1][S2] (cảnh 08)
- **Tấn công người đứng giữa / vì sao cần chứng chỉ**: chứng chỉ gắn khoá công khai với tên miền, được tổ chức cấp
  chứng chỉ (CA) ký; trình duyệt/hệ điều hành có sẵn danh sách chứng chỉ gốc tin cậy; trình duyệt kiểm tra chuỗi chữ ký,
  tên miền khớp, còn hạn; sai thì hiện cảnh báo. [S1][S2] (cảnh 09, 10) — kịch bản cố ý **không đọc chữ "CA"**
  (VieNeu dễ đọc thành "ca"), chỉ nói "tổ chức cấp chứng chỉ".
- **Các bước bắt tay**: chào (phiên bản, bộ mã hoá hỗ trợ, số ngẫu nhiên) → máy chủ chọn bộ mã + gửi chứng chỉ →
  trình duyệt kiểm tra chứng chỉ → hai bên tạo khoá phiên → mỗi bên gửi "Finished" đã mã hoá (chứa băm của cả bắt tay)
  để chắc không bị sửa giữa chừng. [S2][S3] (cảnh 11)
- **Bắt tay xảy ra trước khi có dữ liệu trang** (sau bắt tay TCP, trước khi gửi HTTP). [S2][S3] (cảnh 11)
- **TLS 1.3 / Diffie-Hellman tạm thời**: mỗi bên tạo khoá tạm (ephemeral), trao tham số, tự tính ra cùng bí mật —
  bí mật không được gửi đi; khoá riêng dài hạn của máy chủ **chỉ dùng để ký**; nhờ đó có **forward secrecy**: lộ khoá
  riêng sau này vẫn không giải được phiên cũ. TLS 1.3 không hỗ trợ RSA key exchange. [S2][S3][S4] (cảnh 12)
- **Ba lời hứa của TLS**: bí mật (confidentiality), toàn vẹn — sửa dữ liệu thì bị phát hiện, kết nối thất bại
  (integrity), xác thực máy chủ (authentication). [S1][S4] (cảnh 13)
- **Được mã hoá**: nội dung, header, cookie, đường dẫn URL và query, form. [S1] (cảnh 13)
- **Không được giấu**: tên miền (lộ qua SNI và DNS), IP máy chủ, lượng dữ liệu, thời điểm/tần suất; TLS không giấu độ
  dài dữ liệu. HTTPS chỉ bảo vệ trên đường truyền — tới máy chủ là chữ rõ, máy chủ thấy hết. [S1][S4] (cảnh 14)
- **Chứng chỉ chỉ chứng minh quyền kiểm soát tên miền**, không nói gì về việc trang có lừa đảo không. [S1] (cảnh 15)
  Let's Encrypt cấp chứng chỉ sau khi tự động kiểm tra bạn kiểm soát tên miền (HTTP-01/DNS-01…). [S7]
  "Miễn phí và tự động" (Let's Encrypt) → [S1].
- **"Gần như mọi trang lừa đảo đều dùng HTTPS"** — Chromium blog 2023. [S5] (cảnh 15)
- **FBI cảnh báo (PSA 10/06/2019)**: "Đừng tin một trang chỉ vì nó có biểu tượng ổ khoá hoặc 'https'". [S6] (cảnh 15)
- **Chrome 117 (đầu 09/2023) thay ổ khoá bằng biểu tượng "tune"** (trung tính, giống nút chỉnh); lý do: ổ khoá không
  nói lên độ tin cậy, mã hoá nên là mặc định; Chrome **vẫn đánh dấu HTTP là không an toàn**. [S5] (cảnh 16)
  - Lưu ý: blog công bố kế hoạch ("scheduled to launch in Chrome 117"); kịch bản nói "từ bản 117 năm 2023". Nếu chủ
    kênh muốn chắc hơn, có thể đổi thành "Chrome công bố sẽ thay…".
- **Chặn TLS ở máy công ty / phần mềm diệt virus**: cài chứng chỉ gốc riêng lên máy rồi giải mã–soi–mã hoá lại; ổ khoá
  vẫn hiện vì máy đã tin chứng chỉ gốc đó. [S1] (cảnh 18)
- **Mẹo người dùng** (cảnh 17): kiểm tra tên miền sai chính tả/sai đuôi; không tin trang chỉ vì có ổ khoá; nghi ngờ
  link trong email/tin nhắn. [S6] — "tự gõ địa chỉ hoặc dùng dấu trang" là suy ra trực tiếp từ khuyến nghị của FBI
  (không bấm link đáng ngờ, xác minh qua kênh khác).

Số liệu có trong nguồn nhưng **chưa dùng** (để dành nếu muốn): năm 2013 chỉ 14% top 1 triệu trang hỗ trợ HTTPS;
2023 hơn 95% lượt tải trang Chrome trên Windows qua HTTPS [S5]; TLS 1.3 bắt tay 1 vòng đi về, TLS 1.2 cần 2 [S1][S3].

## Cảnh author_insight (17, 18)

Hai cảnh "Góc nhìn thực tế" do **Claude viết** — là lời khuyên có cơ sở từ nguồn (FBI [S6], Chromium [S5], [S1]),
KHÔNG phải trải nghiệm thật của chủ kênh: nhìn tên miền chứ đừng nhìn ổ khoá; tự gõ địa chỉ/dùng dấu trang cho ngân hàng,
ví điện tử; không bấm "vẫn tiếp tục" khi gặp cảnh báo chứng chỉ (nhất là wifi lạ); máy công ty có thể soi lưu lượng dù
ổ khoá vẫn hiện.

Gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Bạn đã từng gặp (hoặc suýt bấm vào) một trang lừa đảo mà vẫn có ổ khoá chưa — nó giả dạng thế nào, chi tiết nào
   khiến bạn nhận ra?
2. Bạn từng gặp trang cảnh báo chứng chỉ đỏ ở đâu (wifi khách sạn/sân bay, web nội bộ công ty, chứng chỉ hết hạn)? Lúc
   đó bạn xử lý thế nào?
3. (Góc lập trình viên) Bạn từng làm sập trang vì quên gia hạn chứng chỉ, hay từng bật HSTS / tự động gia hạn chưa?
   [S1] nêu đây là hai việc rẻ nhất nên làm — có thể thêm một câu cho khán giả dev.

## Cần chọn cách đọc (phát âm) — chờ chủ kênh nghe thử

`pronounce.py scan` (08/11/2026): các từ Chrome, cookie, FBI, HTTP, HTTPS, link, wifi đều được VieNeu đọc kiểu Anh — giữ nguyên.

- **TLS** — ⚠ đang đọc như tiếng Việt ("tê lờ ét"), cảnh 11 và 12. Là thuật ngữ chính của tập nên giữ chữ.
  Chưa thêm vào từ điển. Phương án để nghe thử:
  `python tools/pronounce.py try "TLS" "tee el ess" "tea ell ess" "T. L. S."`
  rồi chọn bằng tai → `pronounce.py set "TLS" "<cách>"` (hoặc ghi `"pronounce"` trong script.json của tập).
- Nếu không ưng cách nào: có thể bỏ chữ TLS khỏi lời đọc, nói "cái bắt tay mã hoá" (cảnh 11) và "bản mới nhất của
  giao thức này" (cảnh 12) — hình vẫn ghi chữ "TLS".

## Nguồn

- [S1] HTTPS Explained: What the Padlock Actually Protects (Arnav Sharma, DEV Community):
  https://dev.to/arnavsharma2711/https-explained-what-the-padlock-actually-protects-2he3
- [S2] TLS Handshake Explained: How HTTPS Actually Works (Labeeb Ahmad, DEV Community):
  https://dev.to/labeeb-ahmad/tls-handshake-explained-how-https-actually-works-1eo0
- [S3] What happens in a TLS handshake? (Cloudflare Learning Center):
  https://www.cloudflare.com/learning/ssl/what-happens-in-a-tls-handshake/
- [S4] RFC 8446 — TLS 1.3 (IETF), mục 1 (ba tính chất: authentication, confidentiality, integrity; "TLS does not
  hide the length of the data"): https://www.rfc-editor.org/rfc/rfc8446.html
- [S5] An Update on the Lock Icon (Chromium Blog, 02/05/2023):
  https://blog.chromium.org/2023/05/an-update-on-lock-icon.html
- [S6] Cyber Actors Exploit 'Secure' Websites In Phishing Campaigns (FBI IC3, PSA 10/06/2019):
  https://www.ic3.gov/PSA/2019/PSA190610
- [S7] Challenge Types (Let's Encrypt docs): https://letsencrypt.org/docs/challenge-types/
