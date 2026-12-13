# Ghi chú tập: CI/CD là gì? Dây chuyền tự động đưa code từ máy bạn ra sản phẩm

Chủ đề do chủ kênh chọn (từ 💡 Ý tưởng), viết ở chế độ không có người (unattended), bỏ qua bước lập 6 đề xuất.
Góc nhìn: dùng **ẩn dụ dây chuyền sản xuất** — mỗi cú push đặt một kiện hàng code lên băng chuyền, đi qua trạm build,
test, quét bảo mật; trạm nào đỏ thì dừng băng. Trả lời thẳng câu "ai bấm nút?" bằng cách tách rõ
**Continuous Integration** / **Continuous Delivery** (một người bấm nút) / **Continuous Deployment** (không còn nút).

Ẩn dụ chủ đạo xuyên suốt tập (nên vẽ trong `scenes/shared.js` để tái dùng):
- **Băng chuyền** chạy ngang, con lăn quay; đầu băng = laptop của dev, cuối băng = khu **staging** (phòng trưng bày)
  → **bục có nút bấm** → cửa hàng **production**.
- **Kiện hàng carton dán nhãn `</>`** = một thay đổi code; sau trạm build được bọc màng + đóng dấu **artifact**.
- **Trạm** = buồng máy có **đèn tín hiệu trên nóc** (xanh `--ok` / đỏ `--warn`) — gợi đèn andon ở cảnh 08.
- **Cổng `main` có ổ khoá** = branch protection (không cho gộp khi kiểm tra chưa xanh).
- Linh vật Hộp đóng vai dev / công nhân / khán giả; không nhầm với kiện hàng carton (kiện hàng màu giấy kraft, có `</>`).
- Không vẽ logo GitHub/Jenkins/Toyota — chỉ ghi tên bằng chữ thường.

## Nguồn

1. **Martin Fowler — Continuous Integration** (bản viết lại 2023) — https://martinfowler.com/articles/continuousIntegration.html
2. **Martin Fowler — Continuous Delivery (bliki)** — https://martinfowler.com/bliki/ContinuousDelivery.html
3. **Martin Fowler — Deployment Pipeline (bliki)** — https://martinfowler.com/bliki/DeploymentPipeline.html
4. **Martin Fowler — Continuous Integration Certification** — https://martinfowler.com/bliki/ContinuousIntegrationCertification.html
5. **continuousdelivery.com (Jez Humble)** — https://continuousdelivery.com/
6. **AWS — What is Continuous Delivery?** — https://aws.amazon.com/devops/continuous-delivery/
7. **GitHub Docs — Understanding GitHub Actions** — https://docs.github.com/en/actions/get-started/understand-github-actions
8. **GitHub Docs — About protected branches** — https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches
9. **GitHub Docs — Managing environments for deployment** — https://docs.github.com/en/actions/managing-workflow-runs-and-deployments/managing-deployments/managing-environments-for-deployment
10. **GitHub Docs — Push protection** — https://docs.github.com/en/code-security/secret-scanning/introduction/about-push-protection
11. **Lean Enterprise Institute — Andon** — https://www.lean.org/lexicon-terms/andon/
12. **Vercel — What is a CI/CD pipeline?** (nguồn chủ kênh đưa) — https://vercel.com/i/ci-cd-pipeline
13. **CodeAnt AI — What Is a CI/CD Pipeline? (2026)** (nguồn chủ kênh đưa; blog của hãng bán công cụ review — chỉ dùng
    cho các ý trùng với nguồn khác hoặc lời khuyên thực hành chung) — https://codeant.ai/blogs/what-is-a-ci-cd-pipeline-requirements-development-process-and-best-practices

## Dữ kiện dùng trong kịch bản (kèm nguồn)

- **Cảnh 01** — "git push rồi đi pha cà phê, quay lại đã lên web" là **giả sử** (lời đọc nói "Giả sử"). Pipeline =
  chuỗi bước tự động đưa thay đổi từ commit tới production: build, test, deploy. [12][13]
- **Cảnh 02** — Fowler: "The many-month integration that I saw in the 1980s"; dự án "stuck in an integration hell,
  where every time they fix an integration bug, two more pop up". [1] Chi tiết "mỗi người code riêng hàng tuần" là mô tả
  kiểu Pre-Release Integration trong [1] (làm riêng từng phần, ghép một lần trước khi phát hành).
- **Cảnh 03** — Release thủ công phụ thuộc trí nhớ một người: "Releases stop depending on one person's memory of the
  deploy procedure". [13] CI là một cách làm, không phải công cụ: "Continuous Integration — as it was originally described
  and named by Kent Beck … — has nothing to do with tools. At the beginning it was a human workflow". [4]
  Chữ CD có hai nghĩa (Delivery / Deployment). [2][6][12]
- **Cảnh 04** — Dịch vụ CI theo dõi nhánh chính, mỗi commit thì checkout và build đầy đủ; ví dụ "Jenkins, GitHub Actions,
  Circle CI". [1] Workflow GitHub Actions là file YAML trong `.github/workflows`, chạy khi có sự kiện như push. [7]
  "Pipeline as code: store pipeline definitions in version control". [12]
- **Cảnh 05** — "Each workflow run executes in a fresh, newly-provisioned virtual machine." [7] Lỗi do khác môi trường giữa
  máy các dev là lý do phải build ở môi trường tham chiếu. [1] Trạm build: resolve dependencies, compile, tạo artifact;
  dừng khi "compilation or dependency failure". [12][13]
- **Cảnh 06** — Kim tự tháp test: unit (mỗi commit, kết quả trong vài giây), integration (qua API, kết nối database),
  end-to-end (cả luồng người dùng); tầng dưới lọc lỗi trước tầng đắt hơn. [12]
- **Cảnh 07** — Linter, vulnerability scanner nằm trong khâu kiểm tra tự động. [1] Quét thư viện có lỗ hổng và bí mật lộ
  trong pipeline. [12][13] GitHub push protection "blocks pushes that contain secrets before they reach your repository". [10]
  (Không nói trong video: push protection cho repo phải bật riêng; bản cho tài khoản cá nhân bật mặc định với repo public.)
- **Cảnh 08** — Andon: tiếng Nhật nghĩa là "đèn"; công nhân Toyota kéo dây khi gặp sự cố, dây chuyền dừng "after the product
  reaches a predetermined position" (fixed-position stop) để "defects never passed on". [11]
  GitHub branch protection "Require status checks before merging": mọi status check bắt buộc phải qua mới được gộp vào
  nhánh được bảo vệ. [8] *Lưu ý (không nói trong video)*: theo [13], repo **private** trên gói GitHub Free không bật được
  branch protection — nếu chủ kênh muốn nói thêm thì cần kiểm lại trang gói GitHub.
- **Cảnh 09** — Kent Beck: "nobody has a higher priority task than fixing the build". [1] Cách tốt nhất thường là revert
  commit lỗi, quay về "last-known good build". [1][4] "XP guideline of a ten minute build". [1] Pipeline nhiều chặng: chặng
  commit nhanh, chặng sau chậm hơn — "This suite might take a couple of hours to run". [1][3]
  Kent Beck "đặt ra CI": "Continuous Integration was developed as a practice by Kent Beck as part of Extreme Programming in
  the 1990s"; "named by Kent Beck". [1][4]
- **Cảnh 10** — Chạy song song: bộ test độc lập chạy song song xong "in roughly the time of the slowest suite rather than
  the sum of all of them"; cache dependencies tránh làm lại phần cài đặt. [12] Job GitHub Actions mặc định chạy song song. [7]
- **Cảnh 11** — Định nghĩa CI: "each member of a team merges their changes into a codebase … at least daily. Each of these
  integrations is verified by an automated build (including test)". [1] Xung đột phát hiện sau vài giờ dễ gỡ; "Conflicts
  that stay undetected for weeks can be very hard to resolve." [1]
- **Cảnh 12** — Continuous Delivery: mọi thay đổi qua pipeline thành artifact sẵn sàng triển khai, đã thử ở staging; khác
  Deployment ở bước duyệt thủ công. [6][12] Môi trường "increasingly production-like". [2] "The release to production is a
  business decision." [1] GitHub environments cho phép đặt "Required reviewers" — job chờ một người duyệt. [9]
- **Cảnh 13** — Continuous Deployment: "every change goes through the pipeline and automatically gets put into production,
  resulting in many production deployments every day"; "In order to do Continuous Deployment you must be doing Continuous
  Delivery." [2] Cần test coverage mạnh, rollback, giám sát. [12][13]
- **Cảnh 14** — Tổng kết ai bấm nút, suy ra từ [2][6]: Delivery = "the final decision to deploy … is triggered by the
  developer" [6]; Deployment = "without explicit approval" [6]. "Trưởng nhóm" là **ví dụ**.
- **Cảnh 15** — "Build once, promote everywhere" [12]; "If staging and production get separately built binaries, staging
  verified nothing." [13] Mã `v1.4.2 · #a3f9` trên hình là ví dụ minh hoạ.
- **Cảnh 16** — Canary: chuyển một phần nhỏ lưu lượng sang bản mới trước; blue-green: chuyển lưu lượng giữa hai môi trường
  hoàn chỉnh, có đường lui rõ ràng. [12][5] Ví dụ nhà bán lẻ: "deployed its new online system first to its employees, then to
  an invited set of premium customers, and finally to all customers." [2]
- **Cảnh 17** — Sau khi triển khai: theo dõi tỉ lệ lỗi, độ trễ so với mốc deploy, cảnh báo hoặc tự rollback khi vọt lên;
  giữ artifact cũ để quay lại. [13][12] Lỗi lọt qua chặng sau nên thành test mới ở chặng commit: "any later-stage failure
  leads to new tests in the commit build that would have caught the bug". [1]
- **Cảnh 18** — Ba câu hỏi của Jez Humble (gộp vào mainline ít nhất mỗi ngày; mỗi commit tự build + test; build hỏng thường
  xanh lại trong mười phút). Sau câu đầu "Over half the hands go down" → lời đọc "nhiều đội … rớt ngay câu đầu". [4]
  Jez Humble là đồng tác giả cuốn *Continuous Delivery* (cùng Dave Farley). [2][4]
- **Cảnh 19** — Test chập chờn khiến mọi người "re-run the pipeline until it goes green, and at that point it verifies
  nothing"; "Quarantine flaky tests immediately". [13] Dựng dần: "Automate the build first… Add your existing tests once the
  build is boringly reliable", rồi chặn merge, staging, production; Continuous Deployment là "a destination to grow into
  after continuous delivery is stable". [13] Thứ tự này cũng khớp với [3] (mô hình hoá quy trình hiện tại thành pipeline rồi
  tự động dần).

## Cảnh author_insight (18, 19)

**Claude viết** (nhận định/lời khuyên có cơ sở từ nguồn, KHÔNG phải trải nghiệm thật của chủ kênh). Nội dung:
- Cảnh 18: tự kiểm tra "đội mình có CI thật không" bằng ba câu hỏi của Jez Humble; có công cụ CI chưa chắc là có CI.
- Cảnh 19: sai lầm hay gặp nhất là test chập chờn → bấm chạy lại tới khi xanh → băng chuyền mất giá trị; cách ly và sửa
  ngay. Mẹo dựng từ nhỏ: build mỗi push → thêm test → chặn gộp khi đỏ → staging → tự động lên production sau cùng.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Pipeline đầu tiên bạn dựng tốn bao lâu, và bạn bắt đầu từ trạm nào (chỉ build, hay có test ngay)?
2. Có khoảnh khắc nào pipeline "cứu" bạn khỏi một bug suýt lên production không — trạm nào bắt được, lỗi gì?
3. Bạn hay nhóm từng mắc thói quen "bấm chạy lại tới khi xanh" chưa? Sau đó xử lý test chập chờn ra sao?

(Tham khảo nếu chủ kênh muốn nói về thời gian dựng: Vercel viết "Most teams can get a basic pipeline running in a day, but it
usually takes a few iterations to dial in…" [12] — đây là nhận định của hãng, nếu dùng phải nói rõ "theo Vercel".)

## Phát âm

`pronounce.py scan`: mọi từ tiếng Anh còn lại đều được VieNeu đọc kiểu Anh. Đã xử lý trước khi chủ kênh phải chọn:
- **"CI/CD"** có dấu gạch chéo bị đọc thành "CI *then* CD" → lời đọc viết **"CI CD"** (tiêu đề, thumbnail vẫn giữ "CI/CD").
- **"YAML"** (viết hoa) bị đánh vần kiểu Việt (/ˈi ˈaː mˈəː lˈəː/) → lời đọc cảnh 04 đổi thành "một file cấu hình";
  hình vẫn hiện file `.yml`. Không cần thêm vào từ điển.

## Cần chọn cách đọc

Không còn từ nào bị đánh dấu. Khi tạo giọng thật, nên nghe kỹ: "blue green" (cảnh 16), "Linter" (cảnh 07),
"Jez Humble" (cảnh 18) — nếu VieNeu đọc dở thì dùng `pronounce.py try` để chủ kênh chọn bằng tai.

## Lựa chọn đã đưa ra (chạy không có người)

- Slug `2026-11-ci-cd-pipeline` (`new_episode.py` tự thêm tiền tố ngày nên tạo ra `2026-11-2026-11-…` — đã đổi tên thư mục
  và `slug` về đúng dạng các tập khác).
- Bản đầu dài ~5:46 (< 6 phút) → thêm cảnh 10 (chạy song song + cache) và cảnh 17 (giám sát + tự quay lui), đều có nguồn.
  Độ dài ước tính hiện tại ~6:20.
- Shorts: **a** = cảnh 12 + 13 (Delivery vs Deployment, "khác nhau ở một cái nút"); **b** = cảnh 07 + 08 (quét bảo mật +
  andon/dừng băng). Cảnh 13 có `"transition": "cut"` để nối khớp hình với cảnh 12.
- Không nói tên gói/giá GitHub trong video (dễ lỗi thời).
