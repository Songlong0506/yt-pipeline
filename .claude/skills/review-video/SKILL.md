---
name: review-video
description: Rà soát độc lập hình ảnh của một tập — xem lại từng cảnh bằng "con mắt mới" để bắt lỗi lệch bố cục, sai hướng mũi tên, chấm/nhãn không nằm đúng chỗ, chữ tràn, hình không khớp lời — rồi sửa. Dùng khi chủ kênh nói "rà soát", "soát lại video", "cảnh bị lệch", "/review-video <tập>", và được /make-video gọi trước khi render.
argument-hint: "<tập> [chỉ-xem] [cảnh 02,11,16]"
---

# Rà soát hình ảnh một tập

Tập: `$0`. Có chữ `chỉ-xem` trong `$ARGUMENTS` → **chỉ báo lỗi, không sửa file** (chế độ /make-video dùng khi
giao bước này cho subagent). Có danh sách cảnh (vd `cảnh 02,11,16`) → chỉ rà các cảnh đó.

Mục đích: người viết cảnh thường "thấy cái mình định vẽ" thay vì cái thật sự hiện ra. Bước này nhìn ảnh như
người xem lần đầu, **giả định có lỗi cho tới khi tự mắt thấy là không có**. `snap.py` chỉ bắt được chữ tràn/chồng —
lệch căn giữa, mũi tên sai hướng, chấm nằm ngoài vòng tròn… phải nhìn mới thấy.

## Bước 1 — Hồ sơ
`python tools/snap.py <tập> --review` → đọc `build/snaps/review.md` (lời đọc, hình dự kiến, đường dẫn ảnh,
cảnh báo tự động của từng cảnh). Nếu `timing.json` chưa có → chạy `python tools/voice.py <tập>` trước.

Đọc `guide.md` của style tập — đường dẫn nằm ở dòng `Style:` của `python tools/check.py <tập>`. Rà soát theo quy tắc
của **đúng style đó** (mục "Khi rà soát" trong guide), không áp quy tắc của style khác.

## Bước 2 — Xem từng cảnh
Với **mỗi** cảnh (và mỗi ảnh 9:16 nếu cảnh nằm trong Short, mỗi thẻ hook): mở ảnh lưới bằng Read. Không xem
lướt nhiều cảnh rồi kết luận chung. Soi theo danh sách dưới đây, ghi lại mọi điểm nghi ngờ.

**Lệch / sai vị trí** (lỗi hay gặp nhất)
- Khối được định căn giữa (tiêu đề, sơ đồ, nhóm thẻ) có lệch trái/phải/lên/xuống không? Khoảng trống hai bên có đều?
- Các phần tử cùng hàng/cột có thẳng hàng, cùng cỡ, cách đều nhau không?
- Chấm, nhãn, mốc đặt trên một đường/vòng/trục (timeline, vòng lặp, biểu đồ) có nằm **đúng trên** đường đó không?
  Chấm chạy theo đường có đi qua đúng các mốc không?
- Mũi tên có chỉ đúng hướng luồng mà lời đọc mô tả không? Có nối đúng hai khối, đầu mũi tên chạm khối đích không?
  Hai mũi tên "đi" và "về" có ngược chiều nhau không?
- Phần tử bị xoay/nghiêng ngoài ý muốn, hoặc mất góc xoay (mũi tên đáng lẽ chỉ xuống lại chỉ ngang)?
- Nội dung trong thẻ có cân theo chiều dọc không, hay dồn lên trên và để trống nửa dưới?
- Ở khung **đầu cảnh** (khi nhiều phần tử chưa hiện), bố cục có bị dồn một góc không? (gợi ý: `V.settle`)

**Chữ**
- Chữ tràn khung/thẻ, bị cắt, xuống dòng xấu (một chữ lẻ ở dòng cuối), dấu tiếng Việt bị cắt ở mép trên/dưới.
- Chữ chồng lên hình/chữ khác, nhãn đè lên đường nối.
- Chữ quá nhỏ để đọc trên điện thoại (dưới khoảng 3vmin ở 16:9, 3.4vmin ở 9:16).

**Khớp lời đọc**
- Mỗi cue có làm hiện ra đúng thứ lời đọc nói tới ngay lúc đó không? Có khung nào hình đứng yên quá 5 giây?
- Con số, tên trên hình có trùng với lời đọc và `script.json` không?

**Đúng style** (mục "Khi rà soát" trong `guide.md` của style tập — với `so-tay`: hình chính đủ to, máy quay không cắt
nhãn, linh vật Hộp phản ứng đúng lời, ẩn dụ nhất quán, không 3 cảnh liền nhau cùng bố cục)
- Mỗi điểm trong danh sách đó, xem cảnh có đạt không. `HÌNH NHỎ` trong hồ sơ là dấu hiệu hình chính quá nhỏ.

**9:16 (Shorts)**: bố cục dọc có được sắp lại (không chỉ co nhỏ bản ngang)? Có phần nào nằm sát mép/ngoài vùng an toàn?
Hình chính có bị đẩy xuống vùng phụ đề (~1/4 dưới khung) không?

**Cả tập**: `python tools/snap.py <tập> --overview` — cùng khái niệm có cùng màu, kicker/tiêu đề cùng vị trí giữa các cảnh?

Khi nghi ngờ mà ảnh lưới quá nhỏ: chụp riêng khung đó `python tools/snap.py <tập> --scene XX --at <giây>` rồi
xem lại. Muốn đo cho chắc (ví dụ chấm có nằm trên vòng không) → đọc HTML của cảnh và tính toạ độ.

## Bước 3 — Ghi kết quả
Ghi `build/snaps/review-findings.md`, mỗi cảnh một dòng trạng thái:

```
## Cảnh 11 — LỖI
- [chặn] t=6.2s: 4 chấm "chặng" nằm ngoài vòng tròn, lệch ~3vmin sang phải. Nghi do transform căn giữa.
- [nên sửa] 9:16: nhãn "quyết định" đè lên đường vòng.
## Cảnh 12 — OK
```

Mức: **[chặn]** = người xem nhận ra ngay (lệch, sai hướng, chữ tràn/chồng, hình sai lời) ·
**[nên sửa]** = kém đẹp nhưng không sai. Mỗi lỗi ghi thời điểm, khung 16:9 hay 9:16, mô tả cụ thể và phỏng đoán
nguyên nhân nếu có. Không ghi lời khen chung chung.

Chế độ `chỉ-xem` → dừng ở đây, trả về nội dung file này (tóm tắt: số cảnh OK, danh sách lỗi theo cảnh).

## Bước 4 — Sửa (khi không ở chế độ chỉ-xem)
1. Sửa từng lỗi theo quy tắc `CLAUDE.md` mục 3 và `guide.md` của style tập. Lỗi lặp lại ở nhiều cảnh → tìm nguyên nhân chung trước
   (ví dụ `shared.js`, một helper dùng sai) thay vì vá từng chỗ.
2. Chụp lại đúng cảnh vừa sửa (`--scene XX`, thêm `--portrait` nếu nằm trong Short), mở ảnh, xác nhận đã hết lỗi
   và không sinh lỗi mới. Tối đa 3 vòng mỗi cảnh.
3. `python tools/check.py <tập>` → hết lỗi.
4. Nếu tập đã có video trong `output/`: render lại — `python tools/render.py <tập>` (chỉ cảnh đã sửa render mới,
   cảnh khác lấy từ bộ nhớ đệm; Shorts chứa cảnh đã sửa cũng được ghép lại), rồi
   `python tools/snap.py <tập> --video output/<slug>.mp4` và xem ảnh. Không đổi `status`, không upload.
5. Cập nhật `review-findings.md` (đánh dấu đã sửa) và báo cáo ngắn: cảnh nào lỗi gì, đã sửa ra sao, còn tồn đọng gì.
