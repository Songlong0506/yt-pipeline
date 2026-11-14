# Xưởng video YouTube bằng Claude Code

Pipeline làm video giải thích bằng **hoạt hình viết bằng code**, chạy bằng Claude Code trong VS Code:

```
 /draft-scripts            ✋ BẠN DUYỆT             /make-video                    ✋ BẠN XEM          /publish
 ───────────────►  script.json (draft)  ───►  approved ───────────────►  video + 2 Shorts  ───►  rendered ─────────►  hẹn giờ đăng
 nghiên cứu, viết   + viết phần trải          giọng đọc → cảnh HTML →        + thumbnail             YouTube (riêng tư
 nháp 3 kịch bản    nghiệm của bạn            tự soát → render 16:9/9:16                             đến giờ đăng)
```

Bạn chỉ làm hai việc: **duyệt kịch bản** (thêm góc nhìn của bạn) và **xem video trước khi đăng**.
Đó cũng là thứ giúp kênh không bị YouTube coi là "nội dung sản xuất hàng loạt".

---

## 1. Cài đặt (Windows)

**Cách nhanh:** bấm đúp `Xuong-video.bat`. Máy chưa có môi trường thì nó hỏi *"Cai dat ngay bay gio [Y,N]?"* →
bấm **Y** là tự cài hết (Python 3.12 và ffmpeg qua `winget` nếu thiếu, `.venv`, thư viện, Chromium), rồi mở giao diện.
Cài lỗi giữa chừng (mất mạng…) thì bấm đúp lại, bước nào xong rồi sẽ được bỏ qua. Chạy riêng phần cài:
`powershell -ExecutionPolicy Bypass -File scripts\setup.ps1`. Claude Code CLI vẫn cài riêng (xem cuối mục này).

Cài bằng tay:

```powershell
# 1. Python 3.10+ (tick "Add to PATH" khi cài) và ffmpeg
winget install Python.Python.3.12
winget install Gyan.FFmpeg
# mở lại terminal để nhận PATH mới

# 2. Thư viện + trình duyệt dùng để render
cd yt-pipeline
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m playwright install chromium

# 3. Kiểm tra
python tools/doctor.py
```

macOS/Linux tương tự (`brew install ffmpeg` / `apt install ffmpeg`).

Mở thư mục bằng VS Code, cài extension **Claude Code**, đăng nhập. Các skill `/draft-scripts`, `/make-video`,
`/publish` tự có trong khung chat vì nằm trong `.claude/skills/`.

Các nút Claude trong giao diện Xưởng video gọi lệnh `claude`. Nên cài Claude Code CLI bằng PowerShell:
`irm https://claude.ai/install.ps1 | iex`, chạy `claude` một lần để đăng nhập, rồi mở lại `Xuong-video.bat`.
Nếu chỉ có extension VS Code thì Xưởng video vẫn tự tìm bản `claude` đi kèm extension. Không tìm thấy thì ghi
đường dẫn vào `channel.yaml → studio.claude_bin`. Chạy `python tools/doctor.py` để xem đang dùng bản `claude` nào.

## Giao diện (khuyên dùng)

Bấm đúp **`Xuong-video.bat`** (hoặc `python tools/studio.py`) → trình duyệt mở http://127.0.0.1:8770.
Ở đó bạn làm được cả quy trình bằng chuột: xem các tập, sửa kịch bản, duyệt, bấm Claude viết nháp / dựng video /
sửa theo yêu cầu, chạy từng bước (giọng, render, thumbnail, ảnh soát), xem video, Shorts và xem thử từng cảnh.
Đăng YouTube: ở tập đã render bấm **📤 Hẹn giờ đăng YouTube** → chọn giờ (mặc định là khung giờ trống kế tiếp),
xem kế hoạch (giờ của video dài và từng Short, mô tả sẽ dùng), tick "Tôi đã xem lại video" → **Upload & hẹn giờ**.
Video lên ở chế độ riêng tư và YouTube tự công khai đúng giờ — máy không cần bật lúc đó. Upload xong tập chuyển sang
**Đã hẹn đăng**; qua giờ công khai của video cuối cùng thì tự thành **Đã đăng** (không cần bấm Đánh dấu đã đăng). Cần kết nối YouTube một lần
(mục 5). Vẫn dùng được `/publish` trong khung chat Claude. Đóng cửa sổ đen để tắt giao diện.
Đăng TikTok: bấm **🎵 Đăng TikTok** → chọn giờ, chọn *Ai được xem*, bật/tắt bình luận/Duet/Stitch → tick xác nhận.
Các Short được xếp lịch và **Xưởng video tự đăng khi tới giờ** — nên lúc đó máy phải bật và giao diện phải đang mở
(xem mục 5b). Trạng thái từng Short hiện ngay dưới khung "Video đã xong".

**Chạy song song**: Claude làm được vài việc cùng lúc (mặc định tối đa 3, đổi ở `channel.yaml → studio.claude_parallel`).
Trong 💡 Ý tưởng, tick **Chọn nhiều** ở vài chủ đề rồi bấm **✦ Viết nháp N chủ đề song song**: mỗi chủ đề một phiên Claude
riêng. Trong lúc đó vẫn bấm được dựng video cho tập khác. Tab **📊 Bảng việc** hiện các làn đang chạy, việc đang chờ kèm lý do và các việc vừa xong: bấm việc của một tập để sang
trang tập đó (khung nhật ký nằm ngay trên trang), việc không gắn tập thì xem ngay trong tab. Để không giẫm chân nhau: mỗi tập chỉ chạy một việc một lúc. Render, tạo giọng, kiểm tra… vẫn chạy từng
lệnh một (nặng máy), và toàn máy chỉ render một tập một lúc, kể cả render do Claude tự chạy khi dựng video. "Đề xuất 10 chủ đề" và "viết nháp N kịch bản" (Claude tự chọn chủ đề) không chạy chồng lên nhau
hay lên việc viết chủ đề đã chọn, để khỏi trùng chủ đề. Lưu ý: mỗi việc tốn hạn mức Claude riêng, chạy 3 việc là hết
hạn mức nhanh gấp khoảng 3 lần.

**💰 Chi phí**: mỗi việc Claude làm (đề xuất chủ đề, viết kịch bản, dựng video, sửa theo yêu cầu) đều được ghi
số tiền, số token và thời gian chạy vào `state/costs.jsonl`. Xem ở nút **💰 Chi phí** (theo tháng, theo loại việc,
theo tập), ở dòng phụ dưới tiêu đề mỗi tập và ở từng việc trong 📊 Bảng việc. Trong terminal: `python tools/costs.py`.
Số tiền do Claude Code báo theo giá API — nếu bạn dùng gói Pro/Max thì đó là chi phí quy đổi, không bị tính thêm.
Đặt tỉ giá và ngân sách tháng trong `channel.yaml → costs`.

**Model cho từng việc** (⚙ Cài đặt): chọn model riêng cho *Đề xuất chủ đề*, *Viết kịch bản*, *Dựng video* và
*Rà soát hình ảnh* (subagent bên trong Dựng video — chỉ chọn được dòng model: opus/sonnet/haiku/fable). Trống = model
mặc định của Claude Code. Áp dụng khi AI là Claude Code; phiên dở dang luôn tiếp tục bằng đúng model đã chạy nó.
Lưu ở `state/studio.json` (máy này).

**Style làm video** (⚙ Cài đặt): chọn cách dựng video cho các tập sắp tới — mỗi style là một thư mục trong `styles/`
(giao diện, mẫu cảnh/thumbnail, `guide.md` quy tắc hình ảnh cho Claude). Có sẵn *Sổ tay hoạt hình* (`so-tay`, mặc định),
*Bảng phấn*, *Phẳng, sáng*. Tập mới ghim style đang bật; khi còn nháp đổi được ở ô **Style** trong tab Kịch bản; bấm
**Duyệt** là style được khoá vào tập — đổi style kênh sau đó không ảnh hưởng tập đã duyệt. Thêm style mới: chép
`styles/so-tay/` thành thư mục mới rồi sửa `style.yaml` + `guide.md`; nó hiện ngay trong ⚙ Cài đặt.

**🧪 Đánh giá model**: chọn một việc (4 việc trên), đầu vào (hướng gợi ý / chủ đề / tập), 2 model cần so sánh và 1 model
giám khảo → xem ước tính chi phí, tick đồng ý → **Bắt đầu so sánh**. Xưởng video tạo cho mỗi bài một bản sao riêng của
repo (mặc định ở thư mục `<tên repo>-evals` cạnh repo, đổi bằng `channel.yaml → studio.eval_dir`), chạy đúng skill của
việc đó bằng từng model (song song, theo hàng chờ chung), đo tự động (check.py, snap.py, đếm cảnh/nguồn/câu dài…), rồi
giám khảo **chỉ đọc** chấm theo tiêu chí lấy từ CLAUDE.md, **2 lượt với thứ tự đảo nhau** — hai lượt chọn khác nhau thì
kết quả là hoà (giám khảo không chắc). Bạn xem hai bài cạnh nhau (tên model ẩn tới khi bạn chọn bài tốt hơn) và có thể
chấm lại bằng giám khảo khác. Bảng *Tổng kết theo model* cộng dồn các lượt đã xong. Tập thật không bị đụng tới; bản sao
không có `.env`/`.secrets` nên không đăng hay gửi Telegram được. Dựng video tốn nhiều (mỗi bài một lần dựng thật) —
nên để "chỉ render bản xem nhanh". Xoá lượt cũ để giải phóng ổ đĩa. Giám khảo cùng dòng với một model dự thi có thể
thiên vị — luôn tự xem lại, và cần vài lượt mới đủ để kết luận.

Claude bị ngắt giữa chừng (hết giới hạn phiên "resets 6:20pm", lỗi, hoặc bạn bấm Dừng) → trang của tập hiện thẻ
**↻ Claude dừng giữa chừng** với nút **Tiếp tục phiên**: Claude nối lại đúng phiên cũ (`claude --resume`), nhớ đủ
những gì đã làm. Nếu hết hạn mức và biết giờ reset, giao diện **tự tiếp tục** khoảng 3 phút sau giờ đó (bỏ dấu
"Tự tiếp tục sau khi reset" để tắt; tối đa 3 lần liên tiếp). Cần để cửa sổ đen của giao diện mở thì mới tự chạy được.

**Dựng video chạy thành ba giai đoạn** — giọng đọc + viết cảnh → rà soát độc lập → render + thumbnail — mỗi giai đoạn
một phiên Claude mới, nối nhau trong cùng một việc trên Bảng việc (log có dòng `▸ Giai đoạn 2/3 …`). Nhờ vậy phiên sau
không phải đọc lại code và ảnh chụp của phiên trước ở mỗi lượt, tốn ít hạn mức hơn hẳn. Cảnh được viết theo lô 4–5 cảnh,
mỗi lô một subagent; kế hoạch hình ảnh và tiến độ ghi ở `episodes/<tập>/build/PROGRESS.md`. Khi dựng video bị ngắt quá
khoảng 50 phút (thường là chờ hạn mức reset), **Tiếp tục phiên** mở một phiên mới làm tiếp đúng giai đoạn đang dở theo
sổ tay đó thay vì `claude --resume` — nối lại một phiên đã nguội phải nạp lại toàn bộ, rất tốn. Sổ chi phí ghi riêng
từng giai đoạn (`phases` trong `state/costs.jsonl`).

**⏳ Hàng chờ**: bấm một việc lúc máy đang bận (nút có dấu ⏳) thì việc vào hàng chờ và tự chạy khi đến lượt. Việc của
cùng một tập luôn chạy đúng thứ tự bấm. Hàng chờ nằm ở tab 📊 Bảng việc, bấm **Bỏ khỏi hàng chờ** để huỷ. Tắt giao diện
vẫn giữ hàng chờ (`state/job_queue.json`), mở lại là chạy tiếp. Khi Claude hết hạn mức, các việc AI tạm dừng tới sau giờ
reset, lệnh máy vẫn chạy; tập dựng video bị trả về nháp thì tự rời hàng chờ. Đăng YouTube và TikTok không xếp hàng được:
xác nhận của bạn chỉ có giá trị lúc bấm.

## 2. Thử ngay với tập mẫu

```powershell
python tools/voice.py rag-90s            # giọng "ước lượng" (không tiếng) để thử
python tools/render.py rag-90s           # → episodes/2026-10-rag-90s/output/
python tools/thumb.py rag-90s
```

Xem thử từng cảnh trong trình duyệt, có thanh tua, phụ đề và giọng đọc thật (nếu đã tạo):

```powershell
python tools/serve.py        # mở http://127.0.0.1:8765/... — phím cách: chạy/dừng, ← →: từng khung
```

Thu nhỏ cửa sổ trình duyệt thành khung dọc để xem bố cục Shorts. Sửa file HTML rồi F5 là thấy ngay.

## 3. Quy trình hằng tuần

| Khi nào | Bạn làm | Claude làm |
|---|---|---|
| Chủ nhật | (tự động, xem mục 6) hoặc gõ `/draft-scripts` | đề xuất 6 chủ đề, viết nháp 3 kịch bản có nguồn |
| Thứ 2 | đọc `episodes/*/script.json`, sửa, **xem cảnh `author_insight`** (góc nhìn thực tế), đổi `status` → `"approved"` | — |
| Thứ 2–3 | gõ `/make-video <tập>` cho từng tập | giọng đọc, viết cảnh, soát từng khung, rà soát độc lập, render video + Shorts + thumbnail |
| Bất cứ lúc nào | gõ `/review-video <tập>` | rà lại từng cảnh (lệch, sai hướng, chữ tràn…), sửa và render lại cảnh lỗi |
| Thứ 3 | xem `output/`, góp ý trong chat nếu cần sửa | sửa cảnh, render lại (chỉ cảnh đổi) |
| Thứ 3 | bấm **📤 Hẹn giờ đăng YouTube** (hoặc `/publish <tập>`) → xác nhận | hẹn giờ đăng T2/T4/T6 19:00 và Shorts xen kẽ |

Khoảng 30–45 phút công của bạn cho 3 video dài + 6 Shorts mỗi tuần.

## 4. Giọng đọc

Giọng được khai báo thành **hồ sơ giọng** trong `channel.yaml → voice.profiles` (mỗi hồ sơ = một engine + tham số).
Chọn giọng đang dùng ở **⚙ Cài đặt** trong Xưởng video (có nút ▶ Nghe thử), hoặc sửa `voice.backend`.
Thêm giọng mới — bản VieNeu mới, một giọng ElevenLabs khác… — chỉ là thêm một hồ sơ, không sửa code.

```
python tools/voice.py --profiles                    # các hồ sơ giọng, ● = đang dùng
python tools/voice.py --sample --voice elevenlabs   # đọc thử một câu → state/voice_samples/elevenlabs.wav
python tools/voice.py --list-voices --voice vieneu  # giọng có sẵn của engine (VieNeu / ElevenLabs)
```

Đổi giọng kênh không đụng tới video đã render. Tập nào muốn giữ giọng cũ khi tạo giọng lại: ghi
`"voice": "<hồ sơ>"` trong `script.json` của tập đó.

| Engine | Khi nào dùng | Ghi chú giấy phép |
|---|---|---|
| `recorded` | **Khuyên dùng** — giọng thật của bạn | Không vướng gì. Chạy `python tools/voice.py <tập> --record-sheet` để có kịch bản thu từng đoạn |
| `vieneu` | TTS tiếng Việt (CPU hoặc GPU), 25 giọng có sẵn hoặc nhân bản **giọng của chính bạn** từ 3–5 giây mẫu | Model card ghi Apache-2.0, cho phép dùng trong nội dung kiếm tiền; chỉ nhân bản giọng bạn có quyền dùng. `pip install vieneu`, **hoặc** đặt `python` của hồ sơ trỏ tới Python của bản VieNeu-TTS đã cài riêng (không cần cài torch vào repo này). Bản mới (V4…) → thêm hồ sơ thứ hai trỏ tới bản cài mới, nghe thử cả hai rồi mới chuyển |
| `elevenlabs` | Giọng cloud chất lượng cao, không cần GPU | Trả tiền theo ký tự (giọng đã tạo được giữ trong cache). Thêm `ELEVENLABS_API_KEY=…` vào `.env`, điền `voice_id` (xem `--list-voices`), chọn model đọc được tiếng Việt (`--list-models`). Kiểm tra gói của bạn có quyền dùng thương mại |
| `edge` | Làm bản nháp nhanh | Dịch vụ của Microsoft qua thư viện không chính thức — không nên dùng cho video kiếm tiền |
| `command` | Cắm TTS khác (model tự host…) bằng một dòng lệnh | Tự kiểm tra giấy phép. Lưu ý: nhiều model F5-TTS tiếng Việt là **CC-BY-NC** (cấm thương mại) |
| `estimate` | Dựng/duyệt hình trước khi có giọng | Không có tiếng; `upload.py` sẽ từ chối đăng |

Cài thêm `whisperx` (cần GPU NVIDIA) để căn thời gian từng từ chính xác hơn; không có thì pipeline ước lượng theo số âm tiết.

## 5. Kết nối YouTube (một lần)

1. Vào [Google Cloud Console](https://console.cloud.google.com/) → tạo project → **APIs & Services → Library** → bật **YouTube Data API v3**.
2. **OAuth consent screen**: loại *External*, điền tên app, thêm email của bạn vào *Test users*.
3. **Credentials → Create credentials → OAuth client ID → Desktop app** → tải JSON về, đổi tên thành
   `.secrets/client_secret.json`.
4. Chạy thử `python tools/upload.py rag-90s --dry-run`. Lần upload thật đầu tiên sẽ mở trình duyệt để bạn đăng nhập
   tài khoản có kênh YouTube.

Lưu ý:
- Khi app OAuth ở chế độ *Testing*, Google cấp refresh token **hết hạn sau 7 ngày** → mỗi tuần phải đăng nhập lại
  (xoá `.secrets/token.json` nếu báo lỗi token). Chuyển app sang *In production* để tránh việc này
  (sẽ có màn hình cảnh báo "app chưa xác minh" — bạn là chủ app nên vẫn tiếp tục được).
- Đặt thumbnail tuỳ chỉnh cần kênh đã **xác minh số điện thoại**; nếu chưa, upload vẫn chạy và chỉ cảnh báo.
- Theo tài liệu hiện tại của YouTube Data API, `videos.insert` tính vào hạn mức riêng "Video Uploads"
  (giới hạn 100 lần/ngày); `captions.insert` tốn 400 đơn vị hạn mức thường. Dư cho 3 video/tuần.
- `contains_synthetic_media` (khai báo nội dung AI) mặc định tắt: hoạt hình không giống thật và giọng nhân bản
  của chính bạn không cần khai báo theo hướng dẫn của YouTube. Bật lên nếu video có cảnh AI trông như thật
  hoặc giọng của người khác.

## 5a. Nhiều kênh YouTube trong một xưởng

Ví dụ một kênh thời sự và một kênh kiến thức nền. Mỗi kênh có cấu hình (ngách, khán giả, giọng văn, lịch đăng, hashtag),
ngân hàng ý tưởng, lịch hẹn và tài khoản đăng (YouTube, TikTok, số liệu) **riêng**. Code, style, hồ sơ giọng, nhạc và cài đặt
render dùng chung.

1. Tạo kênh: ô chọn kênh trên thanh đầu trang Xưởng video → **＋ Thêm kênh…** (hoặc
   `python tools/channels.py new thoi-su --name "Tên kênh" --niche "…"`).
2. Sửa `channels/<mã>/channel.yaml`: từ khoá gốc (`ideas.seeds`), nguồn tin (`ideas.communities`), `ideas.hot_topics`
   (kênh thời sự nên để cao), lịch đăng, `upload.category_id` (25 = News & Politics), hashtag, mô tả cuối video.
   Mục nào không ghi trong file này (video, voice, music…) lấy từ `channel.yaml` gốc.
3. Chọn kênh trên thanh đầu trang: danh sách tập, 💡 Ý tưởng, 📅 Lịch đăng, giọng đọc và style trong ⚙ Cài đặt đều theo
   kênh đang chọn. Tập mới (kể cả do Claude viết nháp) thuộc kênh đang chọn — ghi trong `script.json → "channel"`.
4. Lần đăng YouTube đầu tiên của kênh mới: trình duyệt mở để đăng nhập — chọn **đúng kênh YouTube**. Lệnh chỉ ghi nhận
   kênh YouTube vừa đăng nhập rồi dừng; xem đúng tên rồi bấm đăng lại. Nên ghi `channel.youtube_id: "UC…"` vào cấu hình kênh:
   từ đó upload.py từ chối mọi token đăng nhập nhầm kênh. Token lưu ở `.secrets/channels/<mã>/`.
5. Số liệu và TikTok cho kênh thêm: `python tools/trends.py login --channel <mã>`, `python tools/tiktok.py login --channel <mã>`.
   `python tools/doctor.py` liệt kê kênh nào đã đăng nhập gì.

Dòng lệnh: lệnh nhận tên tập tự biết kênh của tập; lệnh khác thêm `--channel <mã>` (vd `python tools/ideas.py show --channel thoi-su`).
Hai kênh dùng chung một project Google thì chia chung hạn mức 10.000 đơn vị/ngày — đăng nhiều thì đặt
`client_secret.json` của project khác vào `.secrets/channels/<mã>/`.

## 5c. Số đo cho việc đề xuất chủ đề (tuỳ chọn, chỉ đọc)

`/suggest-topics` chấm điểm nhu cầu bằng số đo thật qua `tools/trends.py`. Hai nguồn chạy ngay không cần cài gì:
gợi ý tìm kiếm của YouTube (`trends.py suggest`) và Hacker News (`trends.py hn`). Ba nguồn còn lại cần kết nối:

| Nguồn | Lệnh | Cần |
|---|---|---|
| Video đã có về một chủ đề, lượt xem so với cỡ kênh | `trends.py youtube "<câu>"` | API key **hoặc** đăng nhập |
| Tập nào của kênh mình chạy tốt (lượt xem, giữ chân) | `trends.py channel` | đăng nhập |
| Câu hỏi trong bình luận → `ideas/backlog.md` | `trends.py comments --save` | đăng nhập |

- **Đăng nhập** (đủ cho cả ba): trong Google Cloud, **APIs & Services → Library** bật thêm **YouTube Analytics API**
  (cùng project ở mục 5), rồi chạy `python tools/trends.py login`. Quyền xin cấp chỉ là *đọc* (`youtube.readonly`,
  `yt-analytics.readonly`), lưu riêng ở `.secrets/token_insights.json` — không đụng tới token dùng để đăng video.
  App OAuth còn ở chế độ *Testing* thì phiên này cũng hết hạn sau 7 ngày như mục 5.
- **API key** (không hết hạn, chỉ cho `youtube`): **Credentials → Create credentials → API key**, giới hạn key cho
  YouTube Data API v3, rồi ghi `YT_API_KEY=…` vào `.env`.

Mỗi lần tìm video mới tốn khoảng 102 đơn vị hạn mức YouTube Data API (project mặc định có 10.000/ngày, **dùng chung
với việc đăng video**). Vì vậy kết quả được giữ 24 giờ và có trần `channel.yaml → ideas.quota_per_day` (mặc định 2.000).
Muốn tách hẳn khỏi hạn mức đăng video: tạo API key ở một project Google Cloud khác.

Từ khoá gốc và danh sách nơi quét tin nằm ở `channel.yaml → ideas` — sửa cho hợp ngách của bạn.
Kiểm tra đã kết nối gì: `python tools/trends.py status`.

## 5b. Kết nối TikTok (một lần) — tự đăng Shorts

`tools/tiktok.py` đăng các Short 9:16 đã render lên TikTok qua *Content Posting API* (Direct Post).

1. Vào [TikTok for Developers](https://developers.tiktok.com/) → **Manage apps → Connect an app** (loại *Desktop*).
   Thêm sản phẩm **Login Kit** và **Content Posting API**, bật **Direct Post**, xin quyền `user.info.basic` + `video.publish`.
2. Trong Login Kit khai báo **Redirect URI** `http://localhost:8771/callback/` (đổi được ở `channel.yaml → tiktok.redirect_uri`).
3. Chép *Client key* và *Client secret* vào `.env`:
   ```
   TIKTOK_CLIENT_KEY=...
   TIKTOK_CLIENT_SECRET=...
   ```
4. Chạy `python tools/tiktok.py login` → trình duyệt mở trang TikTok → đăng nhập tài khoản của kênh và cho phép.
   Token lưu ở `.secrets/tiktok_token.json`, tự làm mới (refresh token sống khoảng 1 năm).
5. Thử: `python tools/tiktok.py rag-90s --dry-run` (xem Short nào, giờ nào, caption gì — không đăng).

Lưu ý quan trọng:
- **App chưa qua kiểm duyệt (audit) của TikTok chỉ đăng được ở chế độ riêng tư** ("Chỉ mình tôi") và tài khoản TikTok
  phải để riêng tư. Dùng giai đoạn này để chạy thử, rồi gửi app đi kiểm duyệt trên developers.tiktok.com để đăng công khai.
  Hộp thoại chỉ cho chọn những quyền riêng tư mà TikTok cho phép với tài khoản của bạn.
- **API của TikTok không có hẹn giờ** (khác YouTube). Xếp lịch chỉ ghi vào `episodes/<tập>/tiktok.json`; tới giờ, việc đăng
  thật do `python tools/tiktok.py due` làm. Xưởng video đang mở thì tự chạy lệnh này mỗi phút. Muốn đăng mà không cần
  mở giao diện: tạo tác vụ trong **Task Scheduler** chạy `python tools\tiktok.py due` (trong thư mục repo) mỗi 5–10 phút.
- Máy tắt và lỡ giờ quá `tiktok.max_late_hours` (mặc định 6 giờ) → Short tự dời sang khung giờ trống kế tiếp, không đăng dồn.
- Mỗi lần xếp lịch, bạn **tự chọn quyền riêng tư** (quy định giao diện của TikTok: không được chọn sẵn).
- `tiktok.is_aigc: true` gắn nhãn "nội dung tạo bằng AI" của TikTok — nên bật vì giọng đọc là giọng tổng hợp.
- Có cấu hình Telegram (`notify.py`) thì mỗi lần đăng xong / lỗi / bị dời giờ đều có tin nhắn báo.
- Lệnh khác: `tiktok.py status` (hàng đợi), `tiktok.py cancel <tập> [a]` (bỏ lịch), `tiktok.py <tập> --privacy … --now` (đăng ngay).

## 6. Tự động viết nháp mỗi tuần

**Cách 1 — Claude Desktop (dễ nhất):** mở Claude Desktop → tab **Code** → **Routines → New routine → Local**:
- Folder: thư mục repo này · Lịch: *Weekly*, Chủ nhật 20:00 · Permission mode: *Accept edits*
- Instructions: `/draft-scripts 3 unattended`
- Bấm **Run now** một lần, chọn "always allow" cho các quyền được hỏi để các lần sau chạy không bị dừng.
- Máy phải bật và app phải mở lúc đến giờ (bật *Keep computer awake* trong Settings nếu cần).

**Cách 2 — Task Scheduler / cron:** dùng `scripts/weekly-draft.ps1` (Windows) hoặc `scripts/weekly-draft.sh`,
hướng dẫn đặt lịch có trong đầu mỗi file. Cần Claude Code CLI đã đăng nhập.

**Thông báo Telegram (tuỳ chọn):** copy `.env.example` → `.env`, điền token bot và chat id.
Claude sẽ nhắn khi có kịch bản mới hoặc video render xong.

## 7. Tuỳ biến

- **Thương hiệu**: `channel.yaml → brand.colors` (ghi đè biến màu), font trong `assets/fonts` + `templates/base.css`.
- **Thẻ hook Shorts / thumbnail**: `templates/hook.html`, `templates/thumb.html`; làm riêng cho một tập bằng
  `episodes/<tập>/scenes/hook_<id>.html` hoặc `episodes/<tập>/thumb.html`.
- **Nhạc nền**: mặc định tự tổng hợp (không lo bản quyền). Muốn dùng nhạc riêng (vd từ YouTube Audio Library):
  đặt file vào `assets/music/` và khai báo `music.file`.
- **Tốc độ render**: `video.workers` (số cảnh render song song), `video.screenshot_format: jpeg` nhanh gấp đôi PNG với theme giấy (mặc định của kênh). Đo từng khâu: `render.py <tập> --scenes 03 --profile`.
  Nền đứng yên mặc định; thêm `data-bg-motion="on"` vào `<body>` của cảnh nếu muốn nền trôi nhẹ (render chậm hơn).

## 8. Lỗi thường gặp

| Lỗi | Cách xử lý |
|---|---|
| `Không thấy ffmpeg` | cài ffmpeg, mở lại terminal, `ffmpeg -version` phải chạy được |
| `Executable doesn't exist … chromium` | `python -m playwright install chromium` |
| `Lời đọc trong script.json đã đổi…` | chạy lại `python tools/voice.py <tập>` |
| `lib.js không khởi động` | sai đường dẫn `../../../templates/lib.js` trong cảnh |
| Lỗi múi giờ trên Windows | `pip install tzdata` |
| `invalid_grant` khi upload | token hết hạn → xoá `.secrets/token.json` rồi chạy lại |
| TikTok báo `unaudited_client_can_only_post_to_private_accounts` | app chưa kiểm duyệt: để tài khoản TikTok riêng tư + chọn "Chỉ mình tôi", hoặc gửi app đi kiểm duyệt |
| TikTok báo token hết hạn | chạy lại `python tools/tiktok.py login` |

## Cấu trúc

```
channel.yaml          cấu hình kênh             CLAUDE.md        "luật" cho Claude
templates/            base.css · lib.js · scene.html · hook.html · thumb.html
tools/                voice · render · snap · serve · thumb · check · upload · notify · new_episode · doctor · music
  common.py           cửa chung của các tool (code ở core, channel_config, episode, episode_status…)
  studio.py           khởi động Xưởng video — code ở tools/studio_app/ (máy chủ, việc nền, hàng chờ…) và studio_app/web/ (giao diện)
tests/                test tự động: python -m unittest discover -s tests
.claude/              settings.json (quyền) · skills/{draft-scripts, make-video, review-video, publish}
ideas/                backlog.md · proposals-*.md
episodes/<tập>/       script.json · notes.md · scenes/ · voice/ · build/ · output/ · published.json
assets/fonts/         Be Vietnam Pro, JetBrains Mono (giấy phép SIL OFL)
```
