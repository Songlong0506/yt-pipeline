// Dữ liệu dùng chung cho các cảnh về rubric (cảnh 11, 14, 20) — giữ 3 tiêu chí nhất quán cả tập.
// Nạp SAU templates/lib.js.
// Màu khái niệm dùng xuyên suốt:
//   --acc2 (ngọc)  = đáp án mẫu / kết quả / điểm số
//   --acc3 (tím)   = LLM giám khảo (LLM-as-judge)
//   --ok           = đạt      --warn = sai / không đạt      --acc (cam) = nhấn chính
window.RUBRIC = [
  { key: "ground", name: "Bám nguồn", icon: "book",   hint: "có trong tài liệu?" },
  { key: "relev",  name: "Đúng câu hỏi", icon: "target", hint: "trả lời đúng điều được hỏi?" },
  { key: "complete", name: "Đủ ý",     icon: "layers", hint: "đủ để hành động?" },
];
