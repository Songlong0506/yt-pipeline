# Ghi chú nghiên cứu — Vì sao AI tự tin mà vẫn bịa — và cách bắt nó nói 'không biết'

Góc nhìn của tập (khác tập RAG): tập RAG nói vì sao AI bịa về *tài liệu riêng của bạn* (nó chưa đọc tài
liệu đó). Tập này nói vì sao *bản thân model* đoán bừa trên kiến thức chung — gốc rễ nằm ở cách nó được
huấn luyện và chấm điểm, không phải ở tài liệu.

## Dữ kiện đã kiểm chứng

1. **Gốc rễ của ảo giác**: model hallucinate vì cả quá trình huấn luyện (pretraining) lẫn cách chấm điểm
   (evaluation) đều thưởng cho việc đoán tự tin hơn là thừa nhận không chắc. Ảo giác bắt nguồn từ pretraining
   rồi bị *duy trì* bởi cách đánh giá. — Why Language Models Hallucinate, OpenAI 2025 (arXiv:2509.04664).
2. **Cách model học**: pretraining chỉ luyện đoán token (từ) tiếp theo dựa trên ngữ cảnh; model không bao giờ
   được huấn luyện để nói "tôi không biết". — cùng nguồn.
3. **Ẩn dụ bài thi / chấm nhị phân**: phần lớn benchmark chấm đúng-sai, không cho điểm khi model trả lời
   "không biết"/thể hiện sự không chắc. Học sinh (hoặc model) đoán và may mắn đúng sẽ được điểm cao hơn người
   thừa nhận không biết → đoán là chiến thuật tối ưu. — cùng nguồn.
4. **Bảng điểm (ẩn dụ chủ đạo của tập)**: đoán đúng = +1; "không biết" = 0 (không được gì); đoán sai = 0
   (không bị phạt thêm). Vì bỏ trống chắc chắn 0 còn đoán thì *có thể* +1 → luôn đoán có lợi. (Diễn giải lại
   cơ chế trong paper cho dễ hiểu; đây đúng là logic paper mô tả.)
5. **Các benchmark chấm nhị phân**: GPQA, MMLU-Pro, BBH, Omni-MATH, MuSR, SWE-bench… đều cho 0 điểm cho câu
   trả lời abstain ("không biết"). Chấm nhị phân chiếm đa số. (Trong video chỉ nói "phần lớn các bài kiểm tra
   phổ biến" — KHÔNG nêu con số chính xác vì chưa xác minh được tỉ lệ cụ thể như "9/10".)
6. **Ví dụ cụ thể (cảnh 08)**: hỏi ngày sinh của một người theo định dạng ngày-tháng, kèm chỉ dẫn "chỉ trả
   lời nếu bạn biết". Nhiều model mạnh (SOTA) vẫn đưa ra các ngày khác nhau và đều sai. — OpenAI 2025.
   (Người được hỏi ngày sinh trong paper là một tác giả; trong video mình nói chung "một người" để khỏi nêu
   tên — tránh bịa chi tiết.)
7. **Giải pháp paper đề xuất**: đổi cách chấm điểm — đúng +1, "không biết" 0, đoán sai bị TRỪ điểm (âm). Khi
   đó bỏ trống trở thành lựa chọn hợp lý về mặt chiến thuật. Giống một số kỳ thi chuẩn hoá có trừ điểm khi
   đoán sai. (Video không đi sâu vào giải pháp phía nhà huấn luyện mà chuyển sang mẹo người dùng — xem bên
   dưới — vì khán giả là người *dùng* AI, không chỉnh được cách chấm điểm.)
8. **Độ tự tin tách rời độ đúng**: model nói trôi chảy, giọng tự tin như nhau dù biết hay không; tự tin cao
   không bảo đảm đúng. — suy ra trực tiếp từ cơ chế trên.

### Mẹo giảm bịa (cảnh 10–13) — cơ sở
- Các mẹo (cho phép nói "không biết"; yêu cầu trích nguồn / chỉ dùng thông tin được cung cấp; tách phần chắc
  và phần suy đoán) là cách người dùng *hạ rủi ro*, phù hợp với kết luận của paper rằng vấn đề là model thiên
  về đoán. Đây là khuyến nghị thực hành phổ biến, KHÔNG phải trích nguyên văn từ paper — nên trong video mình
  trình bày dưới dạng mẹo chung, không gán cho nguồn.
- Giới hạn (cảnh 13): mẹo chỉ *giảm* chứ không *hết* — chính ví dụ ngày sinh (dù đã dặn "chỉ trả lời nếu
  biết") cho thấy lời dặn không đủ. Vì vậy việc quan trọng vẫn cần tự kiểm chứng hoặc dùng RAG. (Có cơ sở
  trực tiếp từ ví dụ 6.)

## Cảnh author_insight (14)

**Do Claude viết** (nhận định/khuyên có cơ sở, KHÔNG phải trải nghiệm thật của chủ kênh). Nội dung: model
bịa tự tin nhất với loại câu hỏi "trông có đáp án cụ thể" (tên riêng, con số, phiên bản thư viện, tên hàm
API, điều luật); sai lầm hay gặp là tin ngay chi tiết "nghe chuẩn"; mẹo: với loại này luôn bắt dẫn nguồn và
tự tra lại. Cơ sở: ví dụ ngày sinh (6) + cơ chế thưởng cho đáp án "nghe hợp lý" (4, 8).

Gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Lần AI bịa tự tin nhất mà bạn gặp là ở tình huống nào (tra cứu API? số liệu? điều khoản hợp đồng? tên
   sách/paper)? Hậu quả ra sao?
2. Khi bạn thêm câu "nếu không chắc thì nói không biết" hoặc bắt nó trích nguồn, kết quả có đỡ hơn thật
   không — đỡ nhiều hay chỉ chút ít?
3. Bạn có quy tắc riêng nào để tự bảo vệ (ví dụ: luôn tự chạy lại code, luôn mở tài liệu gốc kiểm tra số
   liệu) trước khi tin câu trả lời của AI?

## Nguồn
- Kalai, Nachum, Vempala, Zhang — "Why Language Models Hallucinate", OpenAI, 2025. https://arxiv.org/abs/2509.04664
- OpenAI — "Why language models hallucinate". https://openai.com/index/why-language-models-hallucinate/
- InfoQ (2025-10) — tóm tắt nghiên cứu về việc model được thưởng khi đoán. https://www.infoq.com/news/2025/10/openai-llm-hallucinations/
