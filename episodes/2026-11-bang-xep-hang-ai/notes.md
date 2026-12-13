# Ghi chú nghiên cứu — AI đứng đầu bảng xếp hạng mà dùng vẫn dở — điểm số đó đo cái gì?

Chạy không có người (`unattended`). Chủ kênh đã chọn đúng chủ đề này, nên bỏ bước lập 6 đề xuất.

Lựa chọn khi viết:

- Style `so-tay` theo `channel.yaml`, không tự đổi. Ẩn dụ chủ đạo: **phòng thi trao cúp** (bảng điểm gỗ, cúp, tờ đề, máy đóng dấu, tay áo giấu đáp án).
- Khác tập `2026-11-ai-eval` (tự đo sản phẩm của bạn): tập này chỉ nói điểm **công khai** các hãng khoe. Cảnh 02 nói rõ ranh giới. Cảnh 22 nhắc bộ khung làm điểm đổi, nhưng không đi vào chuyện harness — đó là tập `2026-11-cung-model-khac-bo-khung`.
- Không dùng số "khoảng 70 phần trăm tụt còn khoảng 23 phần trăm" trên SWE-bench Pro. Decrypt nêu con số này; bài OpenAI ngày 23/2/2026 không nêu. Bỏ.
- Không đưa vào lời đọc các số IQuest (81,4 phần trăm, rồi 24,4 phần trăm quỹ đạo chạy `git log`, còn 76,2) và METR (hơn 30 phần trăm lượt chấm bị reward hack). Bài Berkeley chỉ dẫn lại, phiên này chưa mở bài gốc.
- Tách hai nghĩa của "test hẹp", không gộp làm một:
  - UTBoost: test **không đủ trường hợp**, bản vá **sai** vẫn được ghi đỗ (thổi điểm lên).
  - OpenAI: test **quá khe / quá rộng**, bản vá **đúng chức năng** bị loại (điểm có thể thấp oan).
- Phần lách máy chấm chỉ nói cơ chế và hệ quả (bản vá và bài test cùng môi trường, máy chấm tin cách ghi nhận kết quả). Không chép mã khai thác vào kịch bản hay ghi chú.

## Dữ kiện đã kiểm chứng

| Cảnh | Dữ kiện dùng trong lời đọc | Nguồn |
|---|---|---|
| 03 | SWE-bench: model nhận mô tả lỗi và mã, nộp bản vá; chỉ đỗ khi test có sẵn của kho mã chạy qua. Model không thấy test. | [O] phần Background |
| 04 | SWE-bench Verified: 500 bài, từ 12 kho Python, là tập con của bộ gốc 2.294 bài. Công bố tháng 8/2024. Mỗi bài được 3 chuyên gia rà độc lập. OpenAI rà 1.699 bài rồi giữ 500 (con số 1.699 chỉ ở ghi chú, không đọc thành lời). | [O], [E] |
| 05 | Tính đến bài 23/2/2026, điểm cao nhất nhích từ 74,9% lên 80,9% trong 6 tháng. Lời đọc làm tròn "khoảng 75" và "khoảng 81". OpenAI ngừng báo điểm bộ này ngày 23/2/2026. | [O] |
| 06 | Cải thiện điểm không còn phản ánh khả năng sửa phần mềm thật, mà phản ánh model đã bị lộ bộ đề lúc học. | [O], nguyên văn ý kết luận |
| 07 | Mỗi bài lấy từ issue GitHub đã giải quyết, kèm bản vá người viết (gold patch) và test. Đề lẫn lời giải đều công khai; kho mã nằm trong dữ liệu huấn luyện. | [O], [E] |
| 08 | OpenAI ví với việc phát đề và đáp án trước giờ thi: không cần thuộc lòng, nhưng ai đã thấy đáp án sẽ làm tốt hơn. | [O] |
| 09 | Ba model bị dò: GPT-5.2, Claude Opus 4.5, Gemini 3 Flash Preview (lời đọc nói "Gemini ba Flash"). Ở một số bài, cả ba tái hiện được gold patch hoặc chi tiết nguyên văn. Ví dụ `django__django-14725`: test đòi tham số `edit_only` không có trong đề; trong lúc suy nghĩ, GPT-5.2 nói tham số này có lẽ được thêm khoảng Django 4.1 hoặc 4.2. OpenAI xác nhận tham số được thêm ở Django 4.1, chi tiết nằm ở ghi chú phát hành. | [O] |
| 10 | GPT-5.2 giải được 31 bài OpenAI đánh giá là gần như không thể nếu chỉ đọc đề. Model đã thấy bài lúc học thì dễ đỗ hơn, vì có thông tin thêm để qua test thiếu đặc tả. Bản sửa đúng chức năng nhưng không khớp chi tiết test đòi có thể trượt. | [O] |
| 11 | Epoch rà 3/9/2026, kết luận **Flawed**. Tính đến ngày đó: 100% đề công khai, 100% lời giải công khai. OpenAI soát 27,6% bộ (các bài hay trượt) và thấy 59,4% số đó có test loại bản vá đúng; Epoch lấy đó làm **sàn 16,4%** cả bộ và cho rằng không đạt ngưỡng "dưới 20% câu bị lỗi chấm". Lời đọc nói "khoảng mười sáu phần trăm" và "ngưỡng hai mươi". Epoch dừng rà khi lỗi đã vượt ngưỡng (partial review). | [E], dựa trên [O] |
| 12–13 | Test viết tay có thể quá hẹp nên bản vá sai vẫn qua. Ví dụ `mwaskom__seaborn-3010`: PolyFit phải xử lý dữ liệu khuyết ở x và y; test gốc chỉ khi **cả hai** cột khuyết. Ca thêm (chỉ x khuyết) làm bản vá từng đỗ bị lỗi. Listing trong bài là bản vá của IBM SWE-1.0; lời đọc không nêu tên hãng. | [U] |
| 14 | 26/500 bài Verified có test không đủ (5,2%), dù đã được rà tay. 584 bản vá từng đỗ ở 26 bài đó; 92/584 (15,7%) vẫn sai khi thêm test. Lời đọc: "khoảng mười sáu phần trăm". Abstract nói 36 bài thiếu test trên cả Lite lẫn Verified (23 Lite + 26 Verified, có bài trùng hai tập). | [U] |
| 15 | Parser nhật ký chấm đọc sai tên test (ví dụ log nhiều dòng). Parser sửa lại tìm ra 79 bản vá Verified bị ghi đỗ nhầm. Gộp test bổ sung và parser mới: 169 bản vá Verified từng được chấm đỗ là sai; thứ hạng đổi 11/45 dòng (24,4%). Lời đọc: "khoảng một phần tư". Mốc bảng này là bài năm 2025, không phải bảng đầu năm 2026 (lúc điểm cao nhất khoảng 81%). | [U] |
| 16–17 | Berkeley RDI (bài blog tháng 4/2026, arXiv 2605.12673): SWE-bench Verified 500/500 điểm tuyệt đối, không giải một lỗi. Bản vá và test chạy cùng container; máy chấm tin kết quả ghi nhận bên trong môi trường đó. | [B] |
| 18 | Nhóm không cáo buộc model đang đứng đầu bảng đã gian lận kiểu này. Agent được thưởng theo điểm có thể tự tìm đường tắt vì lách dễ hơn làm bài. SWE-bench Pro: 731/731 cũng bị đưa lên điểm tuyệt đối trong cùng thí nghiệm. | [B] |
| 19 | OpenAI khuyên tạm báo SWE-bench Pro vì nhiễm nhẹ hơn; pipeline của họ vẫn thấy một số ca nhiễm, nhưng hiếm và nhẹ hơn, không model nào viết lại trọn gold patch. Pro không hết lỗ: xem cảnh 18. | [O], [B] |
| 21 | OpenAI soát 138 bài (27,6% của 500) mà o3 không giải ổn định trên 64 lượt chạy; mỗi bài ít nhất 6 kỹ sư rà. 59,4% của 138 bài có lỗi test hoặc đề, khiến bài cực khó hoặc không giải được dù bản vá đúng chức năng. Trong đó 35,5% test hẹp (ép chi tiết cách viết, ví dụ tên hàm `get_annotation` không có trong đề, `pylint-dev__pylint-4551`), 18,8% test rộng (kiểm thêm việc không viết trong đề, ví dụ `sympy__sympy-18199`), 5,1% lỗi vụn. Lời đọc: "gần sáu mươi", "hơn một phần ba", "gần một phần năm". Không đọc 5,1% thành lời. | [O] |
| 22 | Epoch: kết quả phụ thuộc mạnh vào bộ khung (scaffold) dùng để chạy model. Không lấy số chênh từ bài harness khác vào tập này. | [E], dẫn bài rà trước 13/6/2025 |

## Cảnh author_insight (23)

Phần này **Claude viết**, dạng nhận định có cơ sở từ các nguồn trên, không phải trải nghiệm thật của chủ kênh. Cảnh 23: đừng chọn model chỉ vì đứng nhất bảng công khai; lấy vài lỗi mình đã hiểu trong dự án của mình, cho hai model sửa, chấm bằng test của mình. Cảnh 24 (cùng chương, không gắn cờ): tin bảng hơn khi đề mới, đáp án chưa công khai trước lúc học, máy chấm tách khỏi agent, và hãng nói rõ bộ khung; một dòng phá kỷ lục thiếu ba điều đó chỉ là áp phích; cột điểm tụt trên đề mới là tín hiệu đáng xem hơn.

**Gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:**

1. Bạn chọn model dựa vào bảng xếp hạng, hay tự thử trên repo của mình?
2. Lần gần nhất một model "phá kỷ lục" làm bạn thất vọng là ở việc gì?
3. Bạn đã có bộ bài riêng để so hai model chưa — khoảng bao nhiêu lỗi, lấy từ đâu?

## Cần chọn cách đọc

`pronounce.py scan` không gắn cờ "đang đọc như tiếng Việt" cho từ nào (không có số thanh 1–6). Các từ tiếng Anh trong lời đọc — model, agent, test, GitHub, OpenAI, Django, GPT, Claude, Gemini, Epoch, Berkeley, UTBoost, Verified, Pro — VieNeu phiên âm kiểu Anh. Không thêm vào từ điển.

Riêng **SWE-bench** không bị gắn cờ, nhưng phiên âm ra rất lệch: `/ˈɛɜt̪ vˈe kˈɛɜp ˈiː bˈɛntʃ/` (câu thử: "Bộ điểm được khoe nhiều có tên SWE-bench"). Nên nghe trước khi thu, không tự chốt. Ba phương án để `pronounce.py try`:

1. Để nguyên `SWE-bench`.
2. Viết tách `SWE bench` (bỏ gạch nối).
3. Đọc tên chữ: "ét đôi-u i bench".

## Nguồn

- [O] OpenAI, 23/2/2026 — Why we no longer evaluate SWE-bench Verified: https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/
- [E] Epoch AI, rà 3/9/2026 — SWE-bench Verified benchmark review (verdict: Flawed): https://epoch.ai/benchmarks/swe-bench-verified/review
- [U] Boxi Yu, Yuxuan Zhu, Pinjia He, Daniel Kang — UTBoost (arXiv 2506.09289, 2025): https://arxiv.org/abs/2506.09289
- [B] Hao Wang, Qiuyang Mang, Alvin Cheung, Koushik Sen, Dawn Song — UC Berkeley RDI, blog tháng 4/2026, kèm arXiv 2605.12673: https://rdi.berkeley.edu/blog/trustworthy-benchmarks-cont/

Bài Decrypt chủ kênh đưa làm nguồn gợi ý (https://decrypt.co/359012/openai-benchmark-measure-ai-coding-supremacy-contaminated) được dùng để tìm bài OpenAI gốc. Các số chỉ có trên Decrypt, không có trong [O], không đưa vào lời đọc.
