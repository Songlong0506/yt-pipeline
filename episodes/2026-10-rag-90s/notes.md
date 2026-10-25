# Ghi chú nghiên cứu — RAG là gì? (tập mẫu)

## Dữ kiện đã kiểm chứng
- RAG (Retrieval-Augmented Generation) kết hợp mô hình sinh văn bản với bước truy xuất tài liệu từ một kho bên ngoài
  lúc trả lời. — Lewis et al. 2020
- Mô hình ngôn ngữ chỉ biết dữ liệu đến thời điểm huấn luyện và không biết tài liệu riêng của tổ chức nếu không
  được cung cấp trong ngữ cảnh. — Lewis et al. 2020 (phần động cơ), Anthropic 2024
- Chất lượng truy xuất cải thiện rõ khi bổ sung ngữ cảnh cho từng đoạn và thêm bước rerank. — Anthropic, Contextual Retrieval
- Embedding biểu diễn văn bản thành vector; văn bản có nghĩa gần nhau cho vector gần nhau. (kiến thức nền)

## Lưu ý minh hoạ
- "Sổ tay nhân viên", số ngày phép (12/14 ngày) là **ví dụ hư cấu** để minh hoạ, không phải dữ liệu thật.
- Dãy số vector trên màn hình là minh hoạ; "1.536 số" là kích thước của một số model embedding phổ biến, chỉ mang tính ví dụ.

## Cảnh author_insight (08)
Đây là nội dung mẫu. Trước khi đăng, thay bằng trải nghiệm thật của bạn, ví dụ:
- Hệ RAG bạn từng làm gặp vấn đề gì đầu tiên?
- Thay đổi nào làm kết quả tốt lên nhiều nhất?
- Bạn sẽ khuyên người mới bắt đầu điều gì?

## Nguồn
- https://arxiv.org/abs/2005.11401
- https://www.anthropic.com/news/contextual-retrieval
