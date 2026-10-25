---
name: suggest-topics
description: Đề xuất 10 chủ đề video mới có chấm điểm (nhu cầu, khoảng trống, hợp kênh, dễ minh hoạ, sống lâu), không trùng với tập đã làm hoặc chủ đề chủ kênh đã bỏ qua. Ghi ra ideas/suggestions.json để chủ kênh chọn trong giao diện Xưởng video. Dùng khi chủ kênh muốn "gợi ý chủ đề", "đề xuất ý tưởng", "/suggest-topics".
argument-hint: "[số chủ đề, mặc định 10] [hướng gợi ý…]"
---

# Đề xuất chủ đề có chấm điểm

Tham số: `$ARGUMENTS`. Một con số là số chủ đề (mặc định 10). Phần chữ còn lại là hướng chủ kênh muốn ưu tiên.

Skill này **chỉ đề xuất**. Không tạo tập, không viết kịch bản, không sửa `episodes/` hay `ideas/topics.json`.
Không hỏi lại người dùng; nếu phải chọn thì chọn phương án hợp lý nhất.

## Bước 1 — Nắm bối cảnh
1. Đọc `channel.yaml` (ngách, khán giả, giọng văn) và mục 1–2 của `CLAUDE.md`.
2. Đọc `ideas/backlog.md`. Dòng ⭐ là chủ kênh muốn làm sớm. Dòng ghi "có trải nghiệm thật" thì phần kinh nghiệm dễ viết.
3. Chạy `python tools/ideas.py used`. Đây là danh sách **cấm đề xuất lại**: tập đã có, chủ đề đã chọn, chủ đề chủ kênh đã bỏ qua.
   Không đề xuất lại chúng, kể cả khi đổi tên hoặc chỉ đổi góc nhìn chút ít.
   Chỉ được làm "phần tiếp theo" khi nó trả lời một câu hỏi **khác hẳn**. Khi đó ghi rõ trong `angle`.

## Bước 2 — Tìm chủ đề
1. Tìm trên web xem khán giả của ngách đang quan tâm gì trong 2–4 tuần gần đây. Ví dụ: công cụ hoặc phiên bản mới,
   câu hỏi hay gặp trên diễn đàn, khái niệm nhiều người hiểu sai.
2. Tìm nhanh xem các kênh/bài tiếng Việt đã giải thích kỹ chưa. Đó là căn cứ để chấm điểm `gap`.
3. Lập danh sách dài hơn số cần, gồm cả ý từ backlog. Rồi giữ lại những chủ đề tốt nhất, **đa dạng**:
   không quá 3 chủ đề cùng một mảng, có cả chủ đề "thời sự" lẫn chủ đề "kiến thức nền".

## Bước 3 — Chấm điểm (mỗi tiêu chí 1–10, chấm thật, không nương tay)
| Khoá | Tiêu chí | 9–10 | 1–3 |
|---|---|---|---|
| `demand` | Nhu cầu người xem | nhiều người đang hỏi/tìm, có dấu hiệu cụ thể | gần như không ai hỏi |
| `gap` | Khoảng trống nội dung tiếng Việt | chưa ai giải thích rõ, hoặc đa số giải thích sai | đã có nhiều video tốt |
| `fit` | Hợp kênh | đúng ngách và khán giả | lạc đề |
| `visual` | Dễ minh hoạ bằng hoạt hình code | có luồng, sơ đồ, so sánh rõ | chủ yếu là chữ/ý kiến |
| `evergreen` | Sống lâu | 1–2 năm sau vẫn đúng | hết thời sự sau vài tuần |

Đừng tự cộng điểm tổng — `tools/ideas.py` sẽ tính theo trọng số cố định.
`demand` và `gap` phải dựa trên điều đã tìm được. Ghi căn cứ ngắn trong `score_why`.

Chủ đề nhạy cảm (tài chính cá nhân, sức khoẻ, pháp lý, chính trị): chỉ đề xuất nếu giải thích được khái niệm chung có nguồn.

## Bước 4 — Ghi `ideas/suggestions.json` (ghi đè file cũ)
```jsonc
{
  "generated": "2026-10-25T09:00:00",
  "note": "1–2 câu: đã tìm ở đâu, xu hướng chung tuần này",
  "topics": [
    {
      "title": "Tiêu đề làm việc ≤ 70 ký tự, nói rõ lợi ích",
      "question": "Câu hỏi người xem đang thắc mắc",
      "why_now": "Vì sao nên làm bây giờ (1 câu)",
      "angle": "Góc nhìn riêng của kênh — điều khác so với video đã có (1–2 câu)",
      "visual": "Ý tưởng hình ảnh chủ đạo (1 câu)",
      "insight_hint": "Gợi ý chủ kênh có thể kể kinh nghiệm gì",
      "difficulty": "dễ | vừa | khó",
      "from_backlog": false,
      "scores": { "demand": 8, "gap": 7, "fit": 9, "visual": 8, "evergreen": 6 },
      "score_why": "Căn cứ ngắn cho điểm demand/gap",
      "sources": [ { "title": "…", "url": "https://…" } ]
    }
  ]
}
```
Mỗi chủ đề có 1–3 nguồn **thật sự đã mở xem**. Viết tiếng Việt có dấu, câu ngắn.

## Bước 5 — Kiểm tra
1. Chạy `python tools/ideas.py finalize`.
   - Mã 1: sửa lỗi rồi chạy lại.
   - Mã 2 (cảnh báo "gần giống …"): nếu đúng là cùng chủ đề thì **thay** bằng chủ đề khác rồi chạy lại.
     Nếu chỉ trùng từ khoá mà nội dung khác hẳn thì giữ lại, và nói rõ khác ở đâu trong `angle`.
2. Trả lời ngắn: bảng xếp hạng (điểm · tiêu đề), rồi nhắc chủ kênh chọn trong giao diện Xưởng video
   (mục 💡 Ý tưởng), hoặc gõ `/draft-scripts 1 <chủ đề>`.
