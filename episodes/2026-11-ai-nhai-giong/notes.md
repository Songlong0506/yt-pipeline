# Ghi chú nghiên cứu — Vài giây giọng nói là đủ để AI nhái giọng bạn — nó làm thế nào?

Viết nháp tự động (unattended) từ chủ đề chủ kênh đã chọn trong 💡 Ý tưởng. Bỏ qua bước lập đề xuất theo yêu cầu.

**Lựa chọn của Claude khi viết** (không có người để hỏi):
- Tình huống xuyên suốt: **cuộc gọi "Mẹ đây, chuyển giúp mẹ ít tiền"** — ví dụ minh hoạ, không phải vụ việc có thật.
  Lời đọc mở bằng "Thử tưởng tượng" để rõ đây là giả định.
- Ẩn dụ chủ đạo: **viên gạch token**. Sóng âm đi qua máy nén thành bức tường gạch 8 tầng (tầng 1 đậm nhất);
  linh vật Hộp đóng vai model, xếp tiếp gạch **cùng tông cam** với đoạn mẫu = đọc tiếp bằng đúng giọng đó.
  Token chữ viền tím, gạch âm thanh màu cam, các thứ "an toàn" (kênh khác, danh bạ) màu ngọc.
- Tên riêng khó đọc (**VALL-E, EnCodec, VieNeu**) **không đọc ra trong lời**, chỉ hiện thành nhãn trên hình. Lời đọc nói
  "một model đọc kiểu mới của Microsoft", "một bộ nén nổi tiếng của Meta", "công cụ mã nguồn mở nhái giọng tiếng Việt".
- Phân biệt với tập **Đa phương thức** (2026-11-multimodal — AI *nghe* tiếng): cảnh 03 nói rõ tập này là chiều ngược lại,
  AI *tạo ra* tiếng. Nối tiếp tập **Token** (cảnh 04) và **Temperature** (cảnh 11) bằng thẻ nhỏ "Xem tập: …".
- Đổi nhịp: `data-look="spot"` ở cảnh 05 (đếm 75 khung × 8 gạch), 13 (ngang giọng thật), 19 (giọng của chính video này);
  cảnh 10 là cận cảnh bức tường gạch; cảnh 17 có chuyển động lớn (biển DỪNG rơi).
- Shorts: **a** = cảnh 08 + 09 (đọc tiếp, không cần học lại), **b** = cảnh 15 + 16 (tai không đáng tin, gọi lại số đã lưu).
  Ước lượng mỗi Short khoảng 37–38 giây.
- Ban đầu viết 18 cảnh (ước tính 5:49, dưới mức 6 phút) → thêm cảnh 10 (hai nhịp đọc tiếp) và 14 (bộ công cụ danh tính
  tổng hợp, gọi video giả) — đều có nguồn. Ước tính hiện tại: **6:32**.

## Dữ kiện đã kiểm chứng

- **Bộ Công an cảnh báo giả giọng người thân** (cảnh 02): bài ngày 08/09/2026 "25 kịch bản lừa đảo … năm 2026", tập trung vào
  5 nhóm thủ đoạn chính; **Nhóm 2: Lừa đảo bằng công nghệ AI, Deepfake, DeepVoice** — "tạo hình ảnh, video, giọng nói giả mạo
  người thân, bạn bè hoặc lãnh đạo cơ quan để vay tiền, yêu cầu chuyển khoản khẩn cấp. Một số trường hợp còn gọi điện thu thập
  mẫu giọng nói nhằm phục vụ cho việc giả mạo". (Bộ Công an)
- **Khoảng 10 giây âm thanh là đủ** (cảnh 02): "Chỉ với khoảng 10 giây âm thanh thu thập từ mạng xã hội, tội phạm có thể nhân bản
  giọng nói…" — cảnh báo của Interpol, theo VTV 06/10/2026. (VTV)
- **Trước đây cần hàng chục giờ thu âm sạch** (cảnh 03): "existing TTS systems are always trained with dozens of hours of
  single-speaker data or hundreds of hours of multi-speaker data"; "it still requires high-quality clean data from the recording
  studio"; các cách cũ cho giọng mới dùng "speaker adaptation" / "fine-tuning". (VALL-E)
  → "vài giây ghi âm bình thường": VALL-E dùng bản ghi 3 giây của người nói chưa từng gặp; dữ liệu huấn luyện của nó vốn
  "contain more noisy speech". Không nói "thu ở đâu cũng được" vì VALL-E 2 ghi rõ độ giống phụ thuộc chất lượng mẫu.
- **Bộ nén âm thanh bằng mạng nơ-ron, vốn để nén gửi qua mạng rồi dựng lại** (cảnh 04): "To compress audio for network
  transmission, codec models are able to encode waveform into discrete acoustic codes and reconstruct high-quality waveform even
  if the speaker is unseen in training." (VALL-E). EnCodec: "real-time, high-fidelity, audio codec leveraging neural networks …
  streaming encoder-decoder". (EnCodec)
- **EnCodec của Meta; 75 khung/giây; 8 viên/khung; mỗi viên chọn từ 1.024 mẫu** (cảnh 05): tác giả thuộc Meta AI, FAIR (EnCodec,
  10/2022). Cấu hình VALL-E dùng: "The encoder produces embeddings at 75 Hz for input waveforms at 24 kHz … eight hierarchy
  quantizers with 1024 entries each … EnCodec at 6K bitrates". (VALL-E)
  → 3 giây × 75 = **225 cột** (phép tính; VALL-E ví dụ 10 giây = ma trận 750 × 8). "khoảng một nghìn mẫu" = 1.024.
  Con số '417' trên viên gạch trong hình là **ví dụ minh hoạ**. Các cấu hình bitrate khác có số tầng khác — lời đọc nói
  "một bộ nén … làm thế này" cho đúng cấu hình đang kể.
- **Tầng đầu giữ nét chính như chất giọng, tầng sau sửa phần còn thiếu** (cảnh 06): "tokens from previous quantizers recover
  acoustic properties like speaker identity, while the consecutive quantizers learn fine acoustic details. Each quantizer is
  trained to model the residual from the previous quantizers." (VALL-E). RVQ: "computing the residual after quantization, and
  further quantizing it using a second codebook". (EnCodec)
- **Gạch giữ cả chất giọng lẫn điều kiện thu âm; bộ giải nén dựng lại tiếng** (cảnh 06): "we believe the quantized tokens contain
  sufficient information about the speaker and recording conditions"; "There is an off-the-shelf codec decoder to convert
  discrete tokens into a waveform". (VALL-E)
- **Microsoft, đầu 2023; coi đọc là bài toán model ngôn ngữ; 60.000 giờ, hơn 7.000 người nói** (cảnh 07): arXiv 2301.02111
  (01/2023), tác giả Microsoft; "regard TTS as a conditional language modeling task"; "LibriLight … 60K hours of English speech
  with over 7000 unique speakers". (VALL-E)
- **Xếp dòng: lời đoạn mẫu + câu mới, rồi gạch của đoạn mẫu; model đọc tiếp** (cảnh 08): "We prepend the transcription phoneme of
  the enrolled speech to the phoneme sequence of the given sentence as the phoneme prompt, and use the first layer acoustic token
  of the enrolled speech as an acoustic prefix … VALL-E generates the acoustic tokens for the given text cloning the voice of this
  speaker." (VALL-E §4.3). Lời đọc đơn giản hoá: thực ra chữ được đổi thành âm vị (phoneme) — hình có thể ghi nhãn nhỏ "dãy âm".
  Câu chữ "xin chào cả nhà" / "chuyển giúp mẹ ít tiền" trong hình là ví dụ minh hoạ.
- **Không sửa tham số nào, học trong ngữ cảnh** (cảnh 09): "In-context learning … predict labels for unseen inputs without
  additional parameter updates. For TTS, if the model can synthesize high-quality speech for unseen speakers without fine-tuning,
  the model is believed to have in-context learning capability"; "does not require additional structure engineering, pre-designed
  acoustic features, and fine-tuning as in previous work". (VALL-E)
- **Hai nhịp: model 1 đoán tầng đầu từng viên, tự quyết độ dài/tốc độ; model 2 điền 7 tầng còn lại** (cảnh 10): "For the discrete
  tokens from the first quantizer, we train an autoregressive (AR) decoder-only language model"; "the rate of the generated speech
  should be consistent with the enrolled recording … the AR model is a more natural choice with its flexibility for acoustic
  sequence length prediction"; "for the consecutive stages … NAR can reduce the time complexity from O(T) to O(1)"; "the NAR
  decoder will be called seven times"; "a good trade-off between speech quality and inference speed". (VALL-E)
- **Giữ tiếng vang căn phòng và cảm xúc** (cảnh 11): "VALL-E could keep the acoustic environment (e.g., reverberation) and emotion
  (e.g. anger) of the acoustic prompt". (VALL-E). VALL-E 2 nhắc lại: "preserving the speaker's voice, emotion, and acoustic
  environment". → "Qua cuộc gọi rè rè, chi tiết đó còn khiến người nghe dễ tin hơn" là **suy luận của Claude**, không có số liệu.
- **Bốc thăm có trọng số → mỗi lần một bản khác** (cảnh 12): "we use sampling-based decoding"; "Given a sentence and an enrolled
  recording, we run the inference process twice … the two samples have different lengths and phrase durations, where the first
  has a faster speech rate … the accents of the two samples are different". (VALL-E). "Giọng đọc của kênh này cũng đổi mỗi lần"
  — đúng với VieNeu đang dùng (CLAUDE.md: "VieNeu đọc mỗi lần một khác", có `voice_takes`); không nói VieNeu dùng đúng kiến
  trúc VALL-E.
- **Độ giống phụ thuộc độ dài, chất lượng mẫu, tiếng ồn; VALL-E 2 ngang người thật trên 2 bộ thử; chưa phát hành** (cảnh 13):
  "the similarity, and naturalness depend on the length and quality of the speech prompt, the background noise, as well as other
  factors"; "It is the first of its kind to reach human parity on these benchmarks" (LibriSpeech, VCTK) — "this conclusion is
  drawn solely from experimental results on the LibriSpeech and VCTK datasets"; "we have no plans to incorporate VALL-E 2 into a
  product or expand access to the public". arXiv 2406.05370, 06/2024. (VALL-E 2 paper + trang dự án)
- **Có công cụ mã nguồn mở nhái giọng tiếng Việt chạy trên máy thường** (cảnh 13): VieNeu-TTS — "Vietnamese TTS with instant voice
  cloning • On-device • Real-time CPU inference"; giấy phép Apache-2.0 (channel.yaml). Lời đọc không nêu tên.
- **Chợ đen bán bộ công cụ danh tính tổng hợp, giá rẻ** (cảnh 14): "các chợ đen trên mạng hiện cung cấp cả 'bộ công cụ danh tính
  tổng hợp', gồm video khuôn mặt do AI tạo, giọng nói nhân bản và dữ liệu sinh trắc học, với chi phí thấp" — Interpol, theo VTV.
- **Video giả để gọi trò chuyện trực tiếp, mạo danh lãnh đạo/cơ quan** (cảnh 14): "Criminals generate videos for real time video
  chats with alleged company executives, law enforcement, or other authority figures." (FBI IC3, 03/12/2024)
- **Người nghe chỉ nhận ra giọng giả 73%** (cảnh 15): 529 người, tiếng Anh và tiếng Quan Thoại; "Listeners only correctly spotted
  the deepfakes 73% of the time"; "Increasing listener awareness by providing examples of speech deepfakes only improves results
  slightly"; người tham gia được báo trước là có giọng giả (task briefing). (Mai et al. 2023, PLOS ONE)
  → "cứ 4 giọng giả, khoảng 1 giọng lọt" = 27% (phép tính, ghi trên hình).
- **Số gọi đến cũng giả được** (cảnh 15): "Sometimes these callers 'spoof' the caller ID to make an incoming call appear to be
  coming from a trusted source." (FCC)
- **Cúp máy, gọi lại số đã lưu trong danh bạ, hỏi người nhà khác** (cảnh 16): "do not trust the voice over the phone. Write down
  details, then hang up and call the relative who is supposed to be in trouble. Use the number you have saved in your contacts. If
  you can't reach them, check with other family members or friends". (FCC). FBI: "Verify the identity of the person calling you
  by hanging up the phone … and call the phone number directly." → "đừng bấm gọi lại số vừa gọi đến" suy ra từ việc số gọi đến
  có thể bị giả (FCC).
- **Tài khoản ứng dụng nhắn tin có thể bị chiếm** (cảnh 16): Bộ Công an, Nhóm 5 — "chiếm đoạt tài khoản mạng xã hội … và tiếp tục
  thực hiện các hành vi lừa đảo khác". → "gọi lại bằng số điện thoại thường" là lời khuyên suy ra từ nguyên tắc "kênh khác".
- **Mật khẩu gia đình; không dựa vào thông tin công khai** (cảnh 17): FBI: "Create a secret word or phrase with your family to verify
  their identity." FCC: "Consider using a 'safe word' … If the caller can't remember the safe word, it may be a scammer." Illinois
  AG: "it is important that it not be shared externally or based on information that is publicly available or posted to social
  media". "Tên thú cưng, ngày sinh" là ví dụ minh hoạ cho thông tin hay bị đăng lên mạng.
- **Ba dấu hiệu đỏ: gấp, giữ bí mật, chuyển tiền ngay** (cảnh 17): FCC — "being pressured for information or to send money quickly";
  kẻ gian dặn "please don't let mom and dad know"; đòi chuyển qua app, chuyển khoản, thẻ quà tặng. Illinois AG: "Scammers Pressure
  You to Act Quickly"; "Pay in Unusual Ways".
- **Hạn chế giọng/ảnh công khai, để tài khoản riêng tư** (cảnh 18): FBI — "limit online content of your image or voice, make social
  media accounts private". Illinois AG: đoạn âm thanh "often readily available through videos posted to social media accounts".
- **Giọng của video này là giọng tổng hợp** (cảnh 19): `channel.yaml → voice.backend: vieneu`, TikTok `is_aigc: true`.
  ⚠ Nếu chủ kênh đổi sang thu giọng thật (`backend: recorded`), **phải sửa câu này**.
- **Báo công an nơi gần nhất** (cảnh 19): "Khi phát hiện dấu hiệu nghi vấn hoặc trở thành nạn nhân … cần nhanh chóng thông báo cho
  cơ quan Công an nơi gần nhất". (Bộ Công an)

## Cảnh author_insight (18)
**Claude viết** (nhận định có cơ sở từ FBI, Illinois AG và Bộ Công an — KHÔNG phải trải nghiệm thật của chủ kênh). Nội dung: sai lầm
hay gặp là nghĩ giọng mình không có trên mạng (video sinh nhật, livestream, tin nhắn thoại đều dài hơn vài giây); để tài khoản
riêng tư giảm rủi ro nhưng không hết; thứ thật sự bảo vệ là quy trình xác minh cả nhà thống nhất trước. Cảnh 19 nối tiếp bằng
chi tiết "giọng của chính video này là máy" và lời khuyên nói chuyện với bố mẹ.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật:
1. Gia đình bạn có "mật khẩu riêng" để xác minh khi ai đó gọi xin tiền gấp không? Lúc đặt ra, bố mẹ phản ứng thế nào?
2. Kênh này dùng giọng tổng hợp — khi nghe lại, bạn thấy nghe ra được điểm gì khác giọng thật (nhịp, chỗ ngắt, hơi thở)?
3. Bạn hay người quen từng nhận cuộc gọi/tin nhắn thoại đáng ngờ nào chưa? Điều gì khiến bạn nghi (hoặc suýt tin)?

## Cần chủ kênh xem lại
- Cảnh 19: câu "Giọng bạn đang nghe trong video này cũng là giọng tổng hợp" — giữ nếu vẫn dùng VieNeu khi render.
- Cảnh 11 (câu cuối) và 16 ("đừng bấm gọi lại số vừa gọi đến", "gọi bằng số điện thoại thường") là suy luận từ nguồn, không phải
  trích nguyên văn — đã ghi rõ ở trên.
- Chủ đề an toàn tài chính: chỉ đưa khuyến cáo chung của cơ quan chức năng (FCC, FBI, Bộ Công an), không khuyên hành động cụ thể
  với ngân hàng hay pháp lý.

## Phát âm
- `pronounce.py scan`: AI, FBI, Interpol, livestream, Meta, Microsoft, model, temperature, token đều được VieNeu đọc kiểu Anh;
  VTV đọc kiểu Việt ("vê tê vê") — đúng cách người Việt đọc. **Không có từ nào cần chọn cách đọc.**
- "mạng nơ-ron" viết theo tiếng Việt. Các tên VALL-E, EnCodec, VieNeu chỉ hiện trên hình, không đọc.

## Nguồn
- Wang et al. (Microsoft, 01/2023) — Neural Codec Language Models are Zero-Shot TTS Synthesizers (VALL-E): https://arxiv.org/abs/2301.02111
- Défossez et al. (Meta AI, 10/2022) — High Fidelity Neural Audio Compression (EnCodec): https://arxiv.org/abs/2210.13438
- Chen et al. (Microsoft, 06/2024) — VALL-E 2: https://arxiv.org/abs/2406.05370
- Microsoft Research — VALL-E 2 project page, Ethics Statement: https://www.microsoft.com/en-us/research/project/vall-e-x/vall-e-2/
- Bộ Công an (08/09/2026) — 25 kịch bản lừa đảo trên không gian mạng năm 2026: https://www.mps.gov.vn/bai-viet/nang-cao-canh-giac-truoc-25-kich-ban-lua-dao-tren-khong-gian-mang-nam-2026-1788865614
- VTV (06/10/2026) — Deepfake trở thành công cụ lừa đảo tinh vi: https://vtv.vn/deepfake-tro-thanh-cong-cu-lua-dao-tinh-vi-100261006214508191.htm
- Mai et al. (2023, PLOS ONE) — Warning: Humans cannot reliably detect speech deepfakes: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0285333
- FCC — 'Grandparent' Scams Get More Sophisticated: https://www.fcc.gov/consumers/scam-alert/grandparent-scams-get-more-sophisticated
- FBI IC3 (03/12/2024) — Criminals Use Generative AI to Facilitate Financial Fraud: https://www.ic3.gov/PSA/2024/PSA241203
- Illinois Attorney General (03/01/2024) — Phone scammers using AI to mimic voices: https://illinoisattorneygeneral.gov/news/story/consumer-alert-attorney-general-raoul-urges-illinois-residents-to-be-alert-for-phone-scammers-using-ai-to-mimic-voices
- VieNeu-TTS (mã nguồn mở): https://github.com/pnnbao97/VieNeu-TTS
