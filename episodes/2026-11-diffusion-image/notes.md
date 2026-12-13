# Ghi chú — AI vẽ ảnh bằng cách nào? (diffusion)

## Nguồn
1. ExplainX — "How Diffusion Image Generation Works"
   https://www.explainx.ai/blog/how-diffusion-image-generation-works
2. AI Weekly — "Diffusion Models Explained"
   https://aiweekly.co/learning-ai/generative-ai/diffusion-models-explained
3. Stable Diffusion Art — "How does Stable Diffusion work?"
   https://stable-diffusion-art.com/how-stable-diffusion-work/

## Dữ kiện → nguồn
- **Quá trình thuận (thêm nhiễu):** lấy ảnh thật, thêm nhiễu từng bước; sau ~1000 bước ảnh thành nhiễu hoàn toàn,
  mất dấu ảnh gốc. Mỗi bước là "pha trộn có trọng số giữa ảnh gốc và nhiễu". → (1), (2)
- **Model học gì:** mạng nơ-ron được huấn luyện để **đoán phần nhiễu** có trong ảnh ở mỗi bước. → (1), (2)
- **Quá trình ngược (sinh ảnh):** bắt đầu từ nhiễu ngẫu nhiên, đoán nhiễu rồi trừ bớt, lặp lại cho tới khi ra ảnh.
  Bước đầu dựng bố cục lớn, giữa thêm cấu trúc, cuối tinh chỉnh chi tiết. → (2)
- **Số bước sinh ảnh:** thường 20–50 bước (Flux/SD3 ~20, DDPM+DPM++ ~25–30; quá 50 bước gần như không cải thiện). → (1)
- **Tốc độ:** FLUX.1.1 Pro sinh ảnh trong ~4,5 giây; kỹ thuật chưng cất rút từ 1000 bước xuống 1–4 bước. → (2)
- **Dẫn hướng bằng câu chữ:** prompt được dịch thành một dãy số (embedding), ảnh hưởng tới việc bóc nhiễu ở **mỗi
  bước** qua lớp cross-attention. → (1)
- **Độ bám câu chữ (CFG):** model đoán hai lần — có prompt và không prompt — rồi khuếch đại phần khác biệt theo một
  "thang". Thang 1 = không dẫn hướng; cao (7–12) bám prompt hơn nhưng giảm đa dạng, kéo quá cao dễ méo/gắt màu.
  "Vùng ngọt" thường 7–12. → (2), (3)
- **Seed / nhiễu đầu vào:** seed quyết định đám nhiễu khởi đầu. **Cùng seed + cùng thiết lập → luôn ra đúng một
  ảnh**; đổi seed → ra bố cục khác. → (1)
- **Không gian nén (latent):** diffusion chạy trên "bản nháp" nén nhỏ hơn ảnh gốc hàng chục lần (SD: latent 4×64×64,
  nhỏ hơn không gian điểm ảnh ~48 lần), cuối mới giải nén thành ảnh đầy đủ → nhanh hơn nhiều. → (3), (1)
- **Không phải ghép ảnh:** model **không lưu** ảnh nào trong người; nó học quy luật nhiễu↔hình rồi sinh ảnh mới
  "thống kê hợp lý", không khôi phục hay dán ảnh có sẵn. → (1)

## Cảnh author_insight (11) — Claude viết
Nội dung (vì sao cùng prompt ra ảnh khác nhau + mẹo viết prompt bớt "hên xui") do **Claude viết**, dựa trên dữ kiện
seed/CFG trong nguồn (1)(2)(3), ở dạng nhận định/lời khuyên có cơ sở — KHÔNG phải trải nghiệm thật của chủ kênh.
Mẹo nêu: giữ cố định seed khi muốn chỉnh dần; tả cụ thể (chủ thể, bối cảnh, ánh sáng); để độ bám ở mức vừa (7–12),
đừng kéo quá cao; đổi seed khi muốn phương án khác hẳn.

Gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Bạn từng gõ y hệt một prompt mà hai lần ra hai ảnh khác hẳn chưa? Lúc đó bạn xử lý sao?
2. Mẹo viết prompt ảnh nào bạn thấy hiệu quả nhất để giảm "hên xui" (seed cố định, negative prompt, tả chi tiết…)?
3. Bạn từng kéo độ bám quá cao và bị ảnh "cháy"/méo chưa? Con số bạn hay dùng là bao nhiêu?

## Phát âm cần lưu ý
- Giữ nguyên chữ tiếng Anh cho VieNeu tự đọc: "prompt", "seed", "pixel". Tránh viết tắt "CFG" trong lời đọc —
  dùng "độ bám câu chữ". Kết quả `pronounce.py scan` ghi bổ sung ở cuối nếu có từ bị báo.
