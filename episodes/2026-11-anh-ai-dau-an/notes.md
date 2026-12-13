# Ghi chú nghiên cứu — Ảnh này do AI vẽ? Dấu ẩn trong từng điểm ảnh và 'giấy khai sinh' số

Chủ đề do chủ kênh chọn trong Xưởng video (chạy không có người). Không lập 6 đề xuất.

**Góc nhìn của tập**: so hai lớp dấu được gắn *ngay lúc tạo ảnh* — "giấy khai sinh" C2PA (thông tin có chữ ký
số kẹp theo file, chụp màn hình là rơi) và hoa văn ẩn SynthID (dệt vào điểm ảnh, chịu được nén/cắt nhẹ). Điểm then
chốt: máy soi chỉ nhận ra dấu nó biết, nên kết quả "không phát hiện" gần như chưa nói lên điều gì.

**Khác tập `2026-11-may-do-van-ai`**: tập kia nói về máy *đoán* văn AI sau khi viết (perplexity). Tập này nói về dấu
được *gắn chủ động* lúc tạo ảnh. Cảnh 03 nói rõ sự khác nhau này; không lặp nội dung.

**Khác tập `2026-11-diffusion-image`**: tập kia giải thích AI vẽ ảnh thế nào; tập này không đụng tới cách vẽ.

**Lựa chọn khi chạy không có người (ghi rõ để chủ kênh xem lại)**
- Gợi ý ban đầu nói "mỗi hãng chỉ đọc được dấu của mình". Điều này **đúng với thử nghiệm tháng 9/2026** (Zenodo),
  nhưng từ **07/10/2026** trang SynthID Detector đã đọc được dấu của Google *và* các đối tác (OpenAI, NVIDIA…).
  Kịch bản vì vậy kể theo thứ tự thời gian: cảnh 13 (tháng 9: mỗi máy một hãng) → cảnh 14 (tháng 10: một trang đọc
  cả nhóm, nhưng vẫn chỉ trong nhóm) → cảnh 15–16 (ngoài nhóm thì vô hình). Ý then chốt được diễn đạt lại thành
  "máy soi chỉ thấy dấu nó biết" để vẫn đúng sau 07/10.
- Không nhắc chuyện SynthID cho văn bản và textGrain (OpenAI) — lạc khỏi trọng tâm "ảnh"; để dành nếu muốn làm tập riêng.
- Không nêu tên Kakao/Apple trong lời đọc: Google blog (bản cập nhật 29/10) ghi Apple là đối tác, nhưng trang DeepMind
  vẫn ghi "soon, Apple" → dùng "các đối tác như OpenAI, NVIDIA" cho chắc.
- Slug đổi thành `2026-11-anh-ai-dau-an` (new_episode.py tự thêm tiền tố tháng nên tên ban đầu bị lặp).

**Ẩn dụ chủ đạo** (vẽ trong `shared.js`): "Bức ảnh" polaroid phong cảnh (không người, không logo) · "Tấm thẻ khai sinh"
ghim góc bằng kẹp giấy · "Hoa văn" mờ màu --acc3 chỉ sáng trong kính lúp · "Máy soi" (kính lúp có đèn, mỗi hãng một
"ổ khoá hoa văn" riêng — sóng tròn / răng cưa / chấm lưới). Băng chuyền bốn trạm (cảnh 07, tái dùng ở 10).
Linh vật Hộp đóng vai người xem nghi ngờ (cảnh 01, 03, 06, 13, 17, 18, 19, 20). Cảnh đổi nhịp `spot`: 03, 12.
Tên hãng chỉ xuất hiện dưới dạng chữ, không vẽ logo.

## Dữ kiện đã kiểm chứng

### Bối cảnh (cảnh 01–03)
1. **Ảnh AI ngày càng khó phân biệt bằng mắt** — DeepMind 2023 ("becoming harder to distinguish"); Zenodo 2026
   ("It is now hard to tell whether an image was made by AI"). Cảnh 01 (nhóm chat gia đình) là **tình huống minh hoạ**.
2. **Có trang kiểm công khai của cả Google và OpenAI**: synthid.com (Google, mở cho mọi người 07/10/2026) — Google blog,
   Ars Technica, Engadget; openai.com/verify và Content Provenance API — OpenAI Help Center.
3. **"Không phải máy dò mọi ảnh AI"**: trang synthid.com ghi rõ không phải máy dò mọi nội dung AI, "không phát hiện"
   không loại trừ file làm bằng AI — AI Native Lab (đọc trang ngày 12/10/2026); Ars Technica: "The website will have a
   disclaimer saying as much."
4. **Dấu được gắn lúc tạo**: SynthID "added the moment content is created" — DeepMind (trang SynthID). C2PA ghi lại nguồn
   gốc "from the moment it is created" — C2PA FAQ. OpenAI phân biệt rõ máy dò bên thứ ba "analyzes the text after
   generation rather than detecting an embedded signal" — OpenAI Help Center (dùng cho ý so sánh ở cảnh 03).

### Giấy khai sinh C2PA (cảnh 04–07)
5. **Content Credentials theo chuẩn mở C2PA** ghi công cụ tạo, thời điểm, lịch sử chỉnh sửa; cũng được hãng máy ảnh,
   toà soạn dùng — OpenAI Help Center; C2PA FAQ. Chuẩn miễn phí bản quyền (royalty-free) — C2PA FAQ.
   Giờ/ngày trên tấm thẻ ở cảnh 04 là **minh hoạ**.
6. **Chữ ký số + hash**: mỗi Content Credential được ký số, chứa hash mật mã của cả ảnh lẫn dữ liệu nguồn gốc; sửa bất
   kỳ chỗ nào làm gãy liên kết → lộ dấu can thiệp. Làm giả "would require breaking current cryptographic standards".
   — C2PA FAQ (SHA-256, chứng chỉ X.509). Lời đọc diễn đạt "ký bằng khoá bí mật" cho dễ hiểu.
7. **Thẻ kẹp theo file, dễ rơi**: "can be lost through everyday actions, such as taking a screenshot or converting a file";
   "platforms, editing tools, and file conversions may remove it" — OpenAI Help Center. C2PA FAQ cũng thừa nhận metadata
   có thể bị gỡ (vô tình hay cố ý).
8. **Thử nghiệm tháng 9/2026**: 10 ảnh AI (5 ChatGPT, 5 Gemini) qua 4 thao tác (xuất Canva, chụp màn hình, gửi WhatsApp,
   đăng Instagram), từng thao tác rồi theo chuỗi; C2PA bị gỡ ngay ở thao tác đầu tiên mọi lần (tỉ lệ sống sót 0 trên 50
   lần kiểm). — Sundaramoorthy, Zenodo 13/09/2026.
   ⚠ Giới hạn: **bản preprint, một tác giả, mẫu nhỏ (10 ảnh)**, chưa bình duyệt. Lời đọc nói "một nhà nghiên cứu thử",
   không khái quát quá mức; hình có chip "bản preprint". Kết luận khớp với cảnh báo của chính OpenAI (dữ kiện 7).

### Hoa văn ẩn SynthID (cảnh 08–12)
9. **SynthID** (Google DeepMind) nhúng dấu trực tiếp vào điểm ảnh, mắt không thấy, máy đọc được — DeepMind 2023; trang
   SynthID; OpenAI Help Center.
10. **Hơn 180 tỉ ảnh và video** đã gắn SynthID — Google blog 07/10/2026 (Ars Technica nhắc lại).
11. **Hai mạng học sâu huấn luyện cùng nhau** (một gắn, một đọc), tối ưu cả việc nhận đúng lẫn khó thấy — DeepMind 2023.
12. **Khác logo ở góc**: dấu truyền thống ở góc ảnh cắt là mất; SynthID nằm trong điểm ảnh, vẫn đọc được sau khi thêm
    bộ lọc, đổi màu/độ sáng, nén JPEG — DeepMind 2023; trang SynthID thêm "cropping… lossy compression".
13. **Trong thử nghiệm tháng 9**, SynthID sống sót mọi thao tác và mọi chuỗi, với cả hai hãng, *khi đọc bằng máy của
    chính hãng đó* — Zenodo 2026.
14. **Không bất tử**: "heavy image cropping, file compression… can make a watermark undetectable" — OpenAI Help Center;
    "isn't foolproof against extreme image manipulations" — DeepMind 2023.
15. **Tìm thấy dấu nghĩa là gì**: ảnh nhiều khả năng do model của hãng tạo *hoặc xử lý*; không cho biết ai làm, vì sao,
    AI làm bao nhiêu phần, nội dung đúng hay sai — OpenAI Help Center. Không phân biệt tạo hẳn hay chỉ sửa — Engadget.
    **Đôi khi báo nhầm (dương tính giả)**: trang synthid.com — theo AI Native Lab.
16. **Hai lớp bổ sung nhau**; ảnh ChatGPT/Codex/API mang **cả hai** — OpenAI Help Center ("Metadata can carry detailed
    information… Watermarks carry less context, but… may survive"). OpenAI gắn SynthID cho ảnh từ 05/2026 — Zenodo;
    AI Native Lab ghi cụ thể 19/05/2026.

### Vì sao "không phát hiện" chưa chắc là thật (cảnh 13–17)
17. **Tháng 9/2026**: ứng dụng Gemini chỉ đọc dấu Google, OpenAI Verify chỉ đọc dấu OpenAI; không có công cụ công khai
    nào đọc cả hai → "not detected" không có nghĩa "not AI" — Zenodo 2026. Ars Technica xác nhận: detector cũ của Google
    chỉ đọc bản SynthID của Google, ảnh ChatGPT có SynthID cũng không bị gắn cờ. SynthID của mỗi đối tác là dấu riêng
    ("distinct watermarks") — Ars Technica.
18. **07/10/2026**: synthid.com mở cho mọi người, đọc dấu của Google và đối tác (OpenAI, NVIDIA, Kakao; Apple "sắp tới"/đã
    có tuỳ bản cập nhật); cần đăng nhập; **khoảng 10 lần kiểm mỗi ngày** — Google blog; DeepMind; Ars Technica; Engadget.
19. **Ngoài nhóm**: có hãng dùng dấu khác (như Meta), có hãng không gắn dấu, model mở trọng số chạy trên máy riêng không
    có cả metadata — Ars Technica. "Can't detect all AI-generated content, since many companies rely on different
    standards" — Engadget.
20. **Ảnh ChatGPT trước 05/2026** nhiều khả năng không mang SynthID — AI Native Lab (suy ra từ ngày áp dụng); lời đọc
    dùng "nhiều khả năng".
21. **Lý do âm tính** (OpenAI tự liệt kê): làm trước khi có tín hiệu; sản phẩm/model/kiểu file không hỗ trợ; metadata bị
    gỡ khi tải lên/tải xuống/chỉnh/chuyển; watermark bị nén, cắt, nhiễu làm hỏng — OpenAI Help Center. Công cụ OpenAI
    "not designed to detect content generated by other AI models" — cùng nguồn.
22. **Ký cho ảnh thật**: Ars Technica đề xuất dùng C2PA ký ảnh thật lúc tạo, "Google's Pixel phones are among the few
    devices doing just that". Máy ảnh ký được khi không có mạng (khoá lưu trong máy) — C2PA FAQ.

## Cảnh author_insight (18, 19)

**Do Claude viết** (nhận định/lời khuyên có cơ sở, KHÔNG phải trải nghiệm thật của chủ kênh, không có số liệu "đo được").
- Cảnh 18: sai lầm hay gặp là chụp màn hình rồi mới kiểm (cơ sở: OpenAI — dùng file gốc, tránh cắt/chuyển định dạng trước
  khi kiểm; dữ kiện 7, 8); tìm bản sớm nhất; kiểm ở trang đọc nhiều hãng + công cụ của chính hãng (dữ kiện 17, 18).
- Cảnh 19: âm tính thì quay về kiểm nguồn và bối cảnh (OpenAI: "Even when no signal is detected, consider the file's source
  and context"); người tạo ảnh AI nên tự gắn nhãn vì watermark/C2PA là để phần mềm đọc, không thay nhãn hiển thị
  (OpenAI Help Center; AI Native Lab).

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật nếu có:
1. Bạn có thói quen kiểm nguồn ảnh trước khi chia sẻ không? Thường kiểm bằng cách nào (tìm ảnh ngược, hỏi người gửi, xem ai đăng đầu tiên…)?
2. Bạn đã thử thả một ảnh AI tự tạo vào synthid.com hoặc openai.com/verify chưa — rồi thử lại sau khi chụp màn hình/gửi qua Zalo? Kết quả có khác không?
3. Bạn từng gặp ảnh nào lan truyền mà sau này mới biết là ảnh AI? Điều gì khiến bạn (hoặc người khác) phát hiện ra?

## Cần chọn cách đọc
- **C2PA** (cảnh 04, 17, 20): `pronounce.py scan` cho thấy VieNeu đang đọc như tiếng Việt (/sˈe hˈaːj fˈe ˈaː/ ≈ "xê hai phê a").
  Thuật ngữ phải giữ. Phương án để nghe thử bằng `pronounce.py try "C2PA" …`:
  1. "see two pee ay" (đọc kiểu Anh, như cách giới công nghệ gọi)
  2. "C two P A" (để VieNeu tự phiên âm từng chữ cái tiếng Anh)
  3. Giữ nguyên cách VieNeu đang đọc ("xê hai phê a") — người Việt vẫn hiểu.
- **NVIDIA** (cảnh 14): VieNeu đọc thành từng chữ cái /ˈɛn vˈiː dˈiː ˈeɪ/ thay vì "en-vi-đi-a". Phương án: "en vidia",
  "in video uh", hoặc bỏ tên này khỏi lời đọc (chỉ nói "các đối tác như OpenAI").
- Nên nghe lại "SynthID" (/sˈɪnθ ˈaɪ dˈiː/ — đúng) và "JPEG" sau khi thu giọng.

## Nguồn
- OpenAI Help Center — Provenance signals in OpenAI-generated content. https://help.openai.com/en/articles/8912793-provenance-signals-in-openai-generated-content
- Sundaramoorthy (Zenodo, preprint 13/09/2026) — A Real-World Robustness Evaluation of AI-Image Provenance: C2PA vs SynthID. https://doi.org/10.5281/zenodo.22734203
- Google blog (07/10/2026, cập nhật 29/10) — Google expands SynthID Detector for AI content. https://blog.google/innovation-and-ai/models-and-research/google-deepmind/synth-id-ai-content/
- Ars Technica (07/10/2026) — Google rolls out improved SynthID AI content detector. https://arstechnica.com/ai/2026/10/google-rolls-out-improved-synthid-ai-content-detector-now-available-globally/
- Google DeepMind — SynthID. https://deepmind.google/models/synthid/
- Google DeepMind (29/08/2023) — Identifying AI-generated images with SynthID. https://deepmind.google/discover/blog/identifying-ai-generated-images-with-synthid/
- C2PA — FAQs. https://c2pa.org/faqs/
- Engadget (07/10/2026) — Google's AI detection website is now available. https://www.engadget.com/2279565/google-synth-id-detector-ai-detection-website-is-now-available/
- AI Native Lab (12/10/2026) — SynthID Detector là gì? https://ainativelab.org/cap-nhat-ai/synthid-detector-kiem-tra-anh-ai
