# Ghi chú nghiên cứu — Máy 'bắt bài viết bằng AI' có đáng tin? Nó đoán dựa vào đâu

Chủ đề do chủ kênh chọn trong Xưởng video (chạy không có người). Không lập 6 đề xuất.

**Góc nhìn của tập**: máy dò không "nhìn thấy" AI — nó đo xem chữ có *dễ đoán* quá không. Vì vậy văn của
người viết tiếng Anh như ngoại ngữ, văn khoa học, văn đã được AI chuốt lại dễ bị báo nhầm. Kết luận cân bằng:
công cụ đang tốt lên, nhưng điểm số chỉ là cớ để xem kỹ hơn, không phải bằng chứng.

**Khác tập `2026-11-ai-bia-tu-tin`**: tập kia nói về lỗi của *model* (đoán bừa mà tự tin). Tập này nói về
*công cụ đoán ai đã viết* một văn bản. Hai tập chỉ chạm nhau ở ý "con số tự tin ≠ đúng" (cảnh 02), không lặp nội dung.

**Ẩn dụ chủ đạo**: "Máy soi chữ" (ống kính + đồng hồ kim "độ dễ đoán" + đèn xanh/vàng/đỏ) dùng từ cảnh 01 tới 16;
"Cán cân bằng chứng" dùng ở cảnh 17, 20, 21. Linh vật Hộp đóng vai người viết bài.

## Dữ kiện đã kiểm chứng

### Cơ chế (cảnh 03–07)
1. **Perplexity** = mức "bất ngờ" của một đoạn chữ so với những gì model ngôn ngữ đã học; chữ càng dễ đoán thì
   perplexity càng thấp, máy dò càng nghiêng về "AI viết". Ví dụ gốc: "I'd like a cup of ___" → coffee/tea/water
   (dễ đoán) so với "spiders" (rất bất ngờ). — Ars Technica 2023 (trích Margaret Mitchell, Hugging Face).
   Cảnh 04 Việt hoá thành "Cho mình một ly… cà phê / nhện" — **ví dụ minh hoạ phỏng theo**, không phải số liệu.
2. **Model sinh chữ bằng cách đoán từ dễ xảy ra nhất** → văn AI thường có perplexity thấp hơn văn người.
   — Van Vlasselaer et al. 2026 (mục "How do GenAI detectors work?"); Ars Technica 2023.
   Lời đọc dùng chữ "hay chọn" (không nói "luôn chọn") cho đúng mức độ.
3. **Burstiness** = độ biến thiên độ dài và cấu trúc câu; người viết thường dài ngắn xen kẽ, văn AI đều hơn.
   Cả hai thước đo đều có ngoại lệ (người viết đều đều vẫn có). — Ars Technica 2023; Van Vlasselaer et al. 2026.
4. **Chấm theo đoạn**: Turnitin chia bài thành các đoạn gối lên nhau, mỗi đoạn được model chấm xác suất 0–1
   (người hay AI), rồi ước lượng bao nhiêu phần bài do AI viết. — Van Vlasselaer et al. 2026 (mục Turnitin).
5. **Công cụ mới học từ dữ liệu lớn**: Pangram huấn luyện trên khoảng 28 triệu văn bản người viết, mỗi văn bản
   có một bản AI viết lại cùng chủ đề/giọng/độ dài ("mirror prompt"). Lời đọc nói chung "hàng triệu bài người viết,
   đặt cạnh bản do AI viết lại", không nêu tên hãng. — Van Vlasselaer et al. 2026 (mục Pangram).
6. **Máy dò không biết quá trình viết** — chỉ có văn bản hoàn chỉnh. HEPI (phần trả lời bình luận của tác giả):
   "Absence of AI use is not observable in a finished text." Cảnh 03 diễn đạt lại ý này.

### Ai dễ bị báo oan (cảnh 08–13)
7. **Hiến pháp Mỹ**: dán một đoạn Hiến pháp Mỹ vào GPTZero → "likely to be written entirely by AI". Lý do (lời
   người tạo GPTZero): văn bản này xuất hiện lặp đi lặp lại trong dữ liệu huấn luyện. — Ars Technica 2023.
   Lời đọc gọi là "một công cụ dò phổ biến" (không nêu tên).
8. **Stanford 2023**: 7 công cụ dò, 91 bài luận TOEFL (người không nói tiếng Anh bản ngữ) → tỉ lệ báo nhầm trung
   bình 61,22 phần trăm; bài lớp 8 ở Mỹ (88 bài) "near-perfect accuracy". 18/91 bài bị cả 7 công cụ báo; 89/91 bị
   ít nhất một công cụ báo. — Liang et al. 2023. HEPI 2026 nhắc lại số liệu này.
   ⚠ Giới hạn: các công cụ đời 2023, đa số dùng GPT-2 làm nền (nhóm tác giả tự nói). Vì vậy cảnh 09 nói rõ
   "năm 2023", và cảnh 14 đưa kết quả mới hơn (2026) để cân bằng.
9. **Vì sao**: người viết tiếng Anh như ngoại ngữ có vốn từ hẹp hơn, cấu trúc câu đơn giản hơn → perplexity thấp.
   Thí nghiệm: đơn giản hoá từ ngữ bài lớp 8 ở Mỹ → báo nhầm từ 5,19 lên 56,65 phần trăm; nhờ ChatGPT làm giàu từ ngữ
   bài TOEFL → báo nhầm từ 61,22 xuống 11,77 phần trăm. Nghịch lý "muốn khỏi bị nghi lại phải nhờ AI" là nhận xét của
   chính nhóm tác giả ("Paradoxically, to evade false detection…"). — Liang et al. 2023.
10. **Văn khoa học**: 2 công cụ thương mại (Turnitin, Originality), 192 văn bản. Độ chính xác: Turnitin 0,86 (nhân văn)
    → 0,51 (khoa học); Originality 0,96 → 0,58. Lý do tác giả nêu: mật độ thuật ngữ, cấu trúc câu theo khuôn.
    — Hadra et al. 2026. Lời đọc nói "khoảng 86 đến 96" và "khoảng 51 đến 58 phần trăm" (gộp hai công cụ).
11. **Văn được AI chuốt lại**: các thư nghiên cứu (Research Letters) đã đăng trên JAAD; nhờ ChatGPT "enhance the
    readability and flow" → bản gốc 97–100 phần trăm được GPTZero xếp "người viết"; bản làm mượt 75–85 phần trăm bị gắn cờ AI.
    Kết quả tương tự với Originality.AI. — Wang et al., JAAD International 2025 (nhóm tác giả ở các khoa y/sinh học).
    Lưu ý: đây là *có dùng AI* (vùng xám), nên cảnh 13 nói "ý vẫn là của mình, nhưng chữ mang dấu tay của máy",
    và cảnh 19 khuyên hỏi quy định + ghi rõ việc dùng AI (khớp khuyến nghị "transparent disclosure" của bài báo).
    Không có nguồn cho ý "người tự sửa kỹ bằng tay bị báo nhầm" → **không dùng** ý này.

### Cân bằng: máy dò không phải lúc nào cũng sai (cảnh 14–16)
12. **Bỉ 2026**: 4 công cụ (GPTZero, Pangram, Copyleaks, Turnitin), 160 bài; 40 bài người viết (học viên cao học
    không nói tiếng Anh bản ngữ, viết trước 2019) → cả 4 công cụ đều phân loại đúng 100 phần trăm là người viết.
    Bài AI viết trọn vẹn (ChatGPT Deep Research): Turnitin, GPTZero, Copyleaks "completely failed" (Turnitin 100 phần trăm
    bỏ lọt; GPTZero 70 phần trăm + 30 phần trăm gần bỏ lọt; Copyleaks 75 + 25); chỉ Pangram làm tốt. — Van Vlasselaer et al. 2026.
    Lời đọc: "ba trong bốn công cụ gần như bỏ lọt hết".
13. **Không có con số chung**: tỉ lệ báo nhầm dao động mạnh theo công cụ, mẫu bài và cài đặt. — HEPI 2026.
14. **Vanderbilt**: Turnitin công bố tỉ lệ báo nhầm khoảng 1 phần trăm khi ra mắt; Vanderbilt nộp khoảng 75.000 bài năm 2022
    → khoảng 750 bài có thể bị gắn nhầm; trường tắt tính năng dò AI của Turnitin (08/2023). — Vanderbilt 2023; HEPI 2026.
15. **OpenAI**: máy phân loại của OpenAI bắt đúng 26 phần trăm văn AI, báo nhầm 9 phần trăm văn người (trên "challenge set" tiếng
    Anh); ngừng từ 20/07/2023 "due to its low rate of accuracy". — OpenAI 2023.

### Nên dùng điểm số thế nào (cảnh 17–18)
16. **"Đủ để xem kỹ, không đủ để kết tội"**: điểm máy dò không bao giờ là bằng chứng đủ; nên cân bản nháp, lịch sử
    phiên bản, khả năng tự trình bày lại lập luận. — HEPI 2026 (mục learning points 1 và 3). Hai nghiên cứu 2026
    (Van Vlasselaer; Hadra) cùng kết luận: không dùng làm bằng chứng duy nhất.
17. **Sinh viên bị nghi oan**: phải ra hội đồng, bào chữa bằng lịch sử Google Docs cho thấy quá trình nghiên cứu;
    hội đồng không thấy bằng chứng gian lận; căng thẳng khiến bạn ấy bị panic attack. — Ars Technica 2023 (dẫn USA Today).
    Không nêu tên trường/tên người.
18. Khảo sát HEPI 2026: 94 phần trăm sinh viên đại học Anh dùng GenAI cho bài được chấm; tỉ lệ đưa thẳng chữ AI vào bài từ 3 phần trăm
    (2024) lên 12 phần trăm (2026). — HEPI 2026. (Cảnh 02 chỉ dùng con số 94 phần trăm.)

## Cảnh author_insight (19, 20)

**Do Claude viết** (nhận định/lời khuyên có cơ sở, KHÔNG phải trải nghiệm thật của chủ kênh, không có số liệu "đo được").
- Cảnh 19 (người viết): lưu lịch sử phiên bản, giữ dàn ý/bản nháp/ghi chú nguồn (cơ sở: HEPI 16, chuyện sinh viên 17);
  hỏi quy định và ghi rõ đã dùng AI vào đâu (cơ sở: JAAD 11); đừng dán bài vào máy dò khác để cãi vì mỗi công cụ một
  kết quả (cơ sở: HEPI 13, OpenAI 15, cảnh 16).
- Cảnh 20 (người chấm): sai lầm hay gặp là coi con số như kết luận; phép thử "bỏ điểm đi còn đủ lý do để nghi không"
  là đề xuất của tác giả bài HEPI (phần trả lời bình luận); bắt đầu bằng cuộc trò chuyện — Vanderbilt 2023 cũng khuyên
  so với bài trước đó của người học và nói chuyện trực tiếp.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật nếu có:
1. Bạn hoặc người quen từng bị báo "viết bằng AI" oan chưa? Bài đó là loại gì (luận tiếng Anh, báo cáo kỹ thuật, CV…)?
2. Bạn đã chứng minh bài mình tự viết bằng cách nào — lịch sử phiên bản, bản nháp, hay giải thích trực tiếp? Cách nào có tác dụng nhất?
3. Nếu từng thử dán bài tự viết vào máy dò cho vui: kết quả có khác nhau giữa các công cụ không?

## Cần chọn cách đọc
Không có. `pronounce.py scan` cho thấy VieNeu đọc mọi từ tiếng Anh trong tập theo phiên âm tiếng Anh
(AI, burstiness, perplexity, ChatGPT, OpenAI, TOEFL, Turnitin, Vanderbilt, Stanford, Google Docs, chatbot, model)
— không từ nào bị đọc như tiếng Việt. Nên nghe lại "TOEFL" và "burstiness" sau khi thu giọng.

## Nguồn
- Liang et al. — GPT detectors are biased against non-native English writers (Stanford, Patterns 2023). https://arxiv.org/abs/2304.02819
- HEPI (27/08/2026) — AI detectors and the fairness gap. https://www.hepi.ac.uk/2026/08/27/ai-detectors-and-the-fairness-gap-read-the-evidence-before-you-trust-the-score/
- Van Vlasselaer et al. (2026) — Who wrote this? Int. J. Educational Integrity. https://link.springer.com/article/10.1007/s40979-026-00226-w
- Hadra et al. (2026) — Evaluating the accuracy and reliability of AI content detectors. Int. J. Educational Integrity. https://link.springer.com/article/10.1007/s40979-026-00213-1
- Vanderbilt University (16/08/2023). https://www.vanderbilt.edu/brightspace/2023/08/16/guidance-on-ai-detection-and-why-were-disabling-turnitins-ai-detector/
- OpenAI (2023) — New AI classifier for indicating AI-written text. https://openai.com/index/new-ai-classifier-for-indicating-ai-written-text/
- Ars Technica (14/07/2023) — Why AI writing detectors don't work. https://arstechnica.com/information-technology/2023/07/why-ai-detectors-think-the-us-constitution-was-written-by-ai/
- Wang et al. (2025) — ChatGPT-polished writing boosts the risk… JAAD International. https://www.jaadinternational.org/article/S2666-3287(25)00063-X/fulltext
