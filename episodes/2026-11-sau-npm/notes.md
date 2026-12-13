# Ghi chú nghiên cứu — Cài một gói npm mà mất sạch khoá: sâu lây qua thư viện

## Lựa chọn (unattended)

Chủ kênh đã chọn sẵn chủ đề này. Bỏ bước lập 6 đề xuất. Không hỏi thêm.

Style ghim theo kênh đang bật: `so-tay`. Không tự đổi.

Lời đọc giữ ở mức khái niệm: script chạy lúc cài, token sẵn có bị lấy, token đó dùng để đăng lại gói của nạn nhân, dấu nguồn gốc vẫn hợp lệ vì dây chuyền thật bị lợi dụng. Không viết các bước khai thác, không ghi lệnh lấy token, không ghi tên file mã độc hay đường dẫn chỗ trú.

Ba đợt không được cộng số vào nhau:

- Tháng 9/2025: vòng đầu của họ Shai-Hulud (Sonatype).
- 22/4/2026: một sâu tự lan khác, The Hacker News gọi là CanisterSprawl. Lời đọc chỉ nói "một sâu khác" trong tháng tư.
- 11/5/2026: Mini Shai-Hulud, vụ TanStack và dấu nguồn gốc.
- 4/8/2026: đợt Sonatype vẫn gọi là Mini Shai-Hulud, đếm phiên bản riêng.

## Dữ kiện đã kiểm chứng

Mỗi dòng là dữ kiện dùng trong lời đọc, kèm nguồn.

1. Chuỗi thư viện: một gói kéo theo gói khác. Câu "giả sử bạn cài một gói để gọi ra ngoài…" là ví dụ minh hoạ, không phải số đo. — cách nói trong kịch bản, cảnh 02.
2. Tên gói và người bảo trì có thể vẫn đúng trong khi chỉ một bản bị nhiễm. Gói có thể vẫn chạy đúng việc trong khi máy đã bị lấy khoá. Sonatype liệt kê "gói nổi tiếng, người bảo trì quen, bản trước từng sạch, bản có provenance" là các tín hiệu không chứng minh bản đang tải là sạch. — Sonatype, 5/8/2026, mục "Trust Is Still the Attack Vector" và câu "The package can continue working as expected while the surrounding environment is compromised."
3. npm chạy script của gói lúc cài (trước khi xong hoặc ngay sau khi xong: preinstall, install, postinstall, và prepare với nguồn không phải kho). Nếu chưa tắt, script chạy với quyền của người đang cài. — tài liệu npm-install-scripts (CLI 12) nói các hook này; OWASP NPM Security Cheat Sheet mô tả postinstall chạy lệnh tuỳ ý lúc cài.
4. Token ở đây là chìa đăng gói (npm), chìa sửa mã (GitHub), chìa mây. Sâu lấy chìa đang có trên máy, không cần "phá két". Mức khái niệm, không liệt kê file. — Sonatype (đợt 4/8/2026): malware tìm npm, GitHub, cloud, CI/CD và các loại chìa khác trên máy lập trình hoặc máy dây chuyền, rồi dùng quyền đăng để đăng thêm gói. The Hacker News 22/4/2026: postinstall lấy credential rồi dùng token npm ăn cắp để đẩy bản nhiễm.
5. Không đăng thư viện vẫn có thể mất chìa mây, chìa GitHub, mật khẩu để cạnh dự án. Máy dây chuyền thường giữ token để tự đăng. — Sonatype: tìm credential mây, GitHub, CI/CD, database, SSH… trên máy lập trình, máy chạy dây chuyền, máy dựng. Không đọc tên file trong lời.
6. Vòng lan: gói nạn nhân được quyền đăng bị gắn script nhiễm, tăng số phiên bản, đẩy lên kho. Người sau cài đúng tên quen. — Sonatype, chu trình 5 bước trong bài 5/8/2026. The Hacker News 22/4/2026 mô tả cùng kiểu với token npm.
7. Vòng này đã có từ tháng 9/2025: Shai-Hulud không dừng ở một lần lấy trộm, dùng token vừa lấy để đầu độc thêm gói. — Sonatype, mục "How Shai-Hulud Persists and Evolves".
8. Tháng 4/2026 có một sâu khác: script lúc cài, token npm bị lấy, bản nhiễm được đẩy lên kho. — The Hacker News, 22/4/2026. Bài đặt tên CanisterSprawl. Lời đọc không dùng tên này, không kể danh sách gói, không kể chỗ gửi dữ liệu đi.
9. Provenance (dấu nguồn gốc) cho biết gói được dựng ở đâu và bằng cách nào. npm nói rõ: có provenance không có nghĩa là gói không chứa mã độc. Dấu nối tới mã nguồn và hướng dẫn dựng để người tải tự xét. — npm Docs, "Generating provenance statements", mục "Provenance limitations".
10. Ngày 11/5/2026, đợt Mini Shai-Hulud: 84 bản trên 42 gói `@tanstack`, sau đó lan tới ít nhất 170 gói (tổng, không phải 42 cộng thêm 170). — SLSA blog, 15/5/2026 (84 bản, 42 gói TanStack, "spread to 170+ packages"). Snyk: cùng 84/42, và "at least 170 affected packages" tính đến cuối ngày. Lời đọc nói "ít nhất một trăm bảy mươi".
11. `@tanstack/react-router` hơn 12,7 triệu lượt tải mỗi tuần theo npm API, do Snyk dẫn. Lời đọc làm tròn thành "hơn mười hai triệu" và ghi "theo Snyk". — Snyk, bài TanStack.
12. Lần đăng đầu của các gói TanStack không phải token npm lấy trên máy cá nhân. Mã lạ chạy trong dây chuyền GitHub Actions thật, dùng token ngắn hạn mà bước dựng đó được phép xin. Con dấu ghi đúng kho, đúng workflow, đúng nhánh, và chữ ký là chữ ký thật. — SLSA blog, 15/5/2026. Snyk cũng nói các bản này được đăng bằng danh tính OIDC của chính pipeline TanStack.
13. Nhiều bài gọi đó là SLSA Build Level 3. Nhóm SLSA nói attestation đúng là hợp lệ về mật mã, nhưng nền tảng dựng không đạt cách ly mức 3. Provenance sẵn của npm là mức 2: gắn gói với kho và dây chuyền thật, chặn gói giả đội tên (kẻ lạ không tạo được dấu từ kho thật), nhưng không cô lập bản dựng khỏi cache bị nhiễm và không cho phép bước dựng đọc được danh tính ký. — SLSA blog, 15/5/2026, các mục "Did valid SLSA provenance protect against these exploits?" và "What SLSA can help with".
14. Vì vậy "thấy có dấu" chưa đủ. Phải hỏi dấu đang chứng minh điều gì. Đợt tháng năm qua mặt vì dấu sinh ra từ đúng dây chuyền sau khi mã lạ đã ở bên trong. — cùng bài SLSA; npm Docs nói dấu không chứng minh hết mã độc.
15. Ngày 4/8/2026, Sonatype theo dõi một đợt mới, vẫn trong họ này. Bài đăng 5/8/2026 đếm 2.225 phiên bản (mã sonatype-2026-005579). Đó là ảnh chụp lúc đăng, không phải số cuối. Cơ chế lời đọc dùng: script lúc cài, lấy token, đăng tiếp. Cùng tên Mini Shai-Hulud với đợt tháng năm, nhưng không cộng hai con số. — Sonatype, 5/8/2026.
16. Trusted publishing: đăng từ dây chuyền bằng OIDC, mỗi lần một token sống ngắn, gắn workflow đã khai, không cần token npm sống lâu. Cần npm CLI từ 11.5.1 và Node từ 22.14.0. Bật trusted publishing vẫn còn cửa token cũ, trừ khi tắt token: npm khuyên "Require two-factor authentication and disallow tokens". Nếu không tắt, token cũ vẫn đăng được. — npm Docs, "Trusted publishing for npm packages".
17. Token ngắn hạn không chặn mã đang chạy trong đúng bước được phép xin token. Đợt tháng năm là kiểu đó. Đừng cho bước nào chạy mã từ đề xuất sửa của người lạ cái quyền xin token đăng. — SLSA blog: mã trong workflow tin cậy đã lấy token OIDC của chính job; `pull_request_target` chạy mã từ fork trong ngữ cảnh kho gốc nằm ngoài phạm vi SLSA và nên tránh hoặc chặn chặt. Lời đọc chỉ giữ nguyên tắc, không mô tả cách làm.
18. Dây chuyền cần đăng nhập để cài gói riêng tư thì token ở bước cài nên chỉ được đọc. Token có quyền đăng không nằm ở bước cài. — npm Docs, mục "Handling private dependencies": dùng granular access token chỉ đọc khi `npm ci` gói riêng; bước đăng dùng OIDC.
19. Từ npm 12, script cài của dependency bị chặn mặc định. Chỉ chạy nếu được ghi vào `allowScripts`. Duyệt mặc định ghim đúng phiên bản đã cài (`tên@số`). Bật theo tên, không ghim số (`--no-allow-scripts-pin`), thì mọi bản sau của gói đó đều được chạy script. — npm Docs, npm-install-scripts v12.
20. Bản npm cũ hơn: cài với cờ bỏ qua script (`--ignore-scripts` hoặc `ignore-scripts=true`). Đánh đổi: gói cần biên dịch có thể chưa chạy, phải bật lại sau khi đã xem. Tắt script lúc cài không chặn mã khi chạy ứng dụng, `npm test` hay `npm start`. — OWASP NPM Security Cheat Sheet, mục ignore run-scripts.
21. File khoá giữ đúng bản đã cài, nên máy không tự nhảy lên bản mới nhất. Số phiên bản cao hơn không có nghĩa là sạch. File khoá chỉ an toàn nếu bản ghi trong đó sạch — nếu đã ghim nhầm bản nhiễm thì khoá giữ luôn bản nhiễm. Phần "kẹp không tự làm sạch" là suy ra từ cảnh báo của Sonatype (phải biết đúng bản mình đang dùng; đừng tưởng số cao hơn là sạch), không phải một nghiên cứu riêng. — Sonatype, 5/8/2026.
22. Xoá thư mục cài chưa đủ. Gỡ mã độc và chỗ trú trước, rồi mới đổi token. Đổi trước thì thứ còn sống lấy luôn chìa mới. Sau đó dựng lại từ bản đã kiểm, trên máy sạch, không lấy tiếp bản vừa nhiễm. — Sonatype: "Remove the malware and any persistence before revoking credentials, then rebuild from known-good components." Lời đọc không nêu tên file chỗ trú.
23. Đừng cài bản mới ngay trong ngày nó ra. Chờ, đọc phần thay đổi, rồi hãy lên. Câu "cài ngay trong ngày là lúc bản nhiễm dễ đi theo lệnh cài nhất" là cách nói của cơ chế lan (bản mới là thứ người khác sẽ cài) cộng lời khuyên OWASP "hold-off on upgrading immediately", không phải số đo. — OWASP NPM Security Cheat Sheet.

## Không đưa vào lời đọc

- Expel (12/5/2026) gọi đợt tháng năm là "valid SLSA Build Level 3". Bài của chính SLSA bác cách gọi đó: chữ ký hợp lệ, nhưng provenance của npm là mức 2, nền tảng không đạt cách ly mức 3. Không dùng câu của Expel.
- Snyk có một bảng ghi đợt 11/5/2026 là "373 malicious versions, 169 packages", trong khi mở bài và bài SLSA nói 84 bản trên 42 gói TanStack rồi tổng khoảng 170 gói. Hai cách đếm không trộn. Lời đọc chỉ dùng 84, 42 và "ít nhất 170".
- GitLab Advisory (CVE-2026-45321) ghi khoảng phiên bản 1.161.9 đến trước 1.161.13 cho một gói, còn bảng Snyk ghi số khác nhau từng gói (ví dụ react-router 1.169.5 và 1.169.8). Không đọc một số phiên bản "bản sửa" chung cho cả họ TanStack.
- Không dùng: cách lấy token trong bộ nhớ runner, cấu hình workflow, tên file payload, địa chỉ gửi dữ liệu, danh sách gói tháng tư.

## Cảnh author_insight (23, 24)

Claude viết. Không phải trải nghiệm của chủ kênh. Không có chuyện ngôi thứ nhất, không có số gói "mình đã đếm".

Câu hỏi nếu chủ kênh muốn thay bằng chuyện thật:

1. Project đang làm, `npm ls` in ra khoảng bao nhiêu gói? Con số thật sẽ cụ thể hơn dấu hỏi trong cảnh 23.
2. Dây chuyền đăng gói đang dùng token npm dài hạn, hay trusted publishing? Mục publishing access đã tắt token cũ chưa?
3. Bạn đã tắt script lúc cài rồi gói cần biên dịch không cài xong chưa? Lần đó bạn bật lại từng gói, hay bật cả cây?

## Cần chọn cách đọc

`pronounce.py scan` (12/11/2026): chỉ **SLSA** ở cảnh 13 bị VieNeu đọc như tiếng Việt (`/ˈɛɜt̪ lˈəː2 ˈɛɜt̪ ˈaː/`). Các từ tiếng Anh khác (npm, token, script, GitHub, provenance, TanStack, Sonatype, Snyk, Node, Shai-Hulud…) ra phiên âm tiếng Anh, không thêm vào từ điển.

SLSA là tên chuẩn, phải giữ trong lời. Chưa chọn cách đọc — chủ kênh nghe rồi quyết:

1. Để nguyên `SLSA` (bản scan hiện đang lẫn thanh tiếng Việt).
2. Đọc từng chữ kiểu Anh: "es el es ây".
3. Nói vòng quanh sau lần đầu: "chuẩn ký bản dựng" và chỉ để SLSA trên hình, không trong lời.

Nghe thử: `python tools/pronounce.py try "SLSA" "SLSA" "es el es ây"`. Không tự ghi vào `channel.yaml`.
