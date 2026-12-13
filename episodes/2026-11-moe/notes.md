# Ghi chú nghiên cứu — Model nghìn tỉ tham số mà vẫn chạy nhanh: Mixture of Experts

Chủ đề do chủ kênh chọn (mục 💡 Ý tưởng). Góc nhìn: ẩn dụ bệnh viện — "lễ tân" (router)
chỉ gọi vài chuyên khoa phù hợp thay vì bắt mọi bác sĩ khám. "To như 47 tỉ nhưng chạy như 13 tỉ".

## Dữ kiện đã kiểm chứng (đều có nguồn)

- **Model dày đặc (dense)** dùng 100% tham số cho mỗi token: mọi phép tính đều chạy qua toàn bộ mạng.
  [nguồn: NVIDIA glossary, buildfastwithai]
- **MoE** thay khối mạng truyền thẳng (feed-forward / FFN) trong mỗi lớp transformer bằng **nhiều "chuyên gia"
  (expert)** — mỗi chuyên gia là một mạng con — cộng thêm một **router (gating network)**. [nguồn: NVIDIA, Raschka FAQ]
- **Router** là một mạng nhỏ: với mỗi token, nó chấm điểm từng chuyên gia rồi chọn ra **top-k** chuyên gia điểm cao
  nhất, phần còn lại không chạy. Kết quả của các chuyên gia được trộn theo trọng số. [nguồn: dev.to shrsv, NVIDIA]
  - Ví dụ chấm điểm token "database": Expert 2 = 0.61, Expert 4 = 0.25, Expert 3 = 0.09, Expert 1 = 0.05 → chọn 2 cao nhất.
- **Tham số tổng (total)** rất lớn nhưng **tham số hoạt động (active)** mỗi token thì nhỏ → đó là lý do model to mà
  vẫn nhanh. [nguồn: tất cả]
- **Mixtral 8x7B**: 46,7 tỉ tham số tổng; dùng **top-2 trong 8** chuyên gia mỗi lớp; tốc độ suy luận
  **tương đương model ~12–13 tỉ** tham số (≈ 12,9 tỉ active). [nguồn: Mistral, buildfastwithai, cameronrwolfe]
- **DeepSeek-V3**: **671 tỉ** tham số tổng, chỉ **37 tỉ active** mỗi token (**~5,5%**, khoảng 1/18); **256 chuyên gia**
  mỗi lớp, **top-8**, cộng 1 chuyên gia dùng chung (shared). [nguồn: buildfastwithai, DeepSeek-V3 report]
- Xu hướng 2026: tỉ lệ active ~5,5% như DeepSeek-V3 là mức "tiên tiến"; thiết kế cũ (trước 2024) active 25–30% nay
  bị coi là thô. [nguồn: buildfastwithai]
- **Cân tải (load balancing)**: nếu không ép, router dồn token vào vài chuyên gia quen → "expert collapse" (số còn lại
  thành vô dụng). Khi huấn luyện phải thêm "load balancing loss" / định tuyến ngẫu nhiên để các chuyên gia được dùng
  đều. [nguồn: NVIDIA]
- **Chuyên gia KHÔNG phải chuyên gia theo chủ đề của con người** (không có "chuyên gia Toán", "chuyên gia Code" gọn
  gàng). Phân tích model Mixtral trên ArXiv / sinh học / triết học **không thấy phân hoá theo lĩnh vực**; cái router
  học được chủ yếu là **mẫu cú pháp / token** (vd token thụt lề, token `self` trong Python hay vào cùng một chuyên gia;
  các token liên tiếp hay vào cùng chuyên gia). [nguồn: Mixtral paper qua Maarten Grootendorst, Raschka]

## Ẩn dụ chủ đạo
**Bệnh viện**: bệnh nhân (token) → **lễ tân/phân loại (router)** → chỉ gọi **vài chuyên khoa phù hợp** sáng đèn, các
phòng khác tối. So cạnh một "phòng khám dày đặc" phải lôi **tất cả bác sĩ** ra khám mọi ca → chậm và tốn.
(Lưu ý: ẩn dụ "chuyên khoa" chỉ để dễ hình dung việc *chọn ít phần để chạy*; trong phần thực tế có đính chính rằng
chuyên gia MoE thật sự không chia theo chủ đề gọn như khoa bệnh viện.)

## Cảnh author_insight (16)
**Do Claude viết** (nhận định có cơ sở, không phải trải nghiệm thật). Nội dung: đừng tưởng router chọn "đúng chuyên
gia lĩnh vực" cho câu hỏi của bạn — chuyên gia MoE không chia theo chủ đề như khoa bệnh viện (dẫn phân tích Mixtral).
Chất lượng trả lời không đều giữa các chủ đề đến từ **dữ liệu huấn luyện phủ không đều** + định tuyến học theo mẫu
token, chứ không phải "thiếu một ông chuyên gia". Hệ quả khi chọn model: số **tham số tổng** to không hứa hẹn giỏi đều
mọi mặt; nên thử model bằng đúng loại việc của mình, và đừng loại một MoE chỉ vì "active" nhỏ — nó cố tình vậy.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Bạn từng gặp một model MoE giỏi mảng này mà kém hẳn mảng khác chưa? Mảng nào?
2. Khi chọn model để dùng, bạn nhìn con số "tham số tổng" hay "active", hay chỉ thử thực tế?
3. Có lần nào con số tham số to làm bạn kỳ vọng sai về chất lượng không?

## Cần chọn cách đọc (pronounce) — chủ kênh nghe rồi quyết, Claude KHÔNG tự thêm
`pronounce.py scan` không báo từ nào bị đọc kiểu tiếng Việt (không có phiên âm tone 1–6). Các từ tiếng Anh
(AI, model, token, router, expert, Mixtral, DeepSeek, database, laptop, RAM) đều được VieNeu đọc bằng phiên âm
tiếng Anh — để nguyên, không thêm vào từ điển.

Hai chỗ nên nghe lại khi thu giọng (không chắc 100%, nhưng đã né trong lời đọc):
- **Chữ cái "K" đứng một mình**: VieNeu đọc "K" thành "ka" (không phải "kây"). → đã viết lại "top-K" thành
  **"top-hai"** để tránh. Nếu chủ kênh muốn giữ thuật ngữ "top-K"/"top-2" thì nghe thử `pronounce.py try` trước.
- **"DeepSeek V3"**: "V3" được đọc thành "vê ba" (kiểu Việt) — nghe khá tự nhiên, tạm giữ. Nếu muốn đọc "vi ba"
  hay "version 3" thì chủ kênh chọn bằng tai.

## Nguồn
- NVIDIA — Mixture of Experts (glossary): https://www.nvidia.com/en-us/glossary/mixture-of-experts/
- dev.to (shrsv) — MoE Explained Simply: https://dev.to/shrsv/mixture-of-experts-moe-explained-simply-how-modern-ai-models-get-bigger-without-getting-slower-25mm
- buildfastwithai — What Is Mixture of Experts (MoE)? (2026): https://www.buildfastwithai.com/blogs/mixture-of-experts-moe-explained
- Maarten Grootendorst — A Visual Guide to Mixture of Experts: https://newsletter.maartengrootendorst.com/p/a-visual-guide-to-mixture-of-experts
- Sebastian Raschka — MoE vs. Dense LLMs (FAQ): https://sebastianraschka.com/faq/docs/mixture-of-experts.html
- Cameron R. Wolfe — Mixture-of-Experts (MoE) LLMs: https://cameronrwolfe.substack.com/p/moe-llms
