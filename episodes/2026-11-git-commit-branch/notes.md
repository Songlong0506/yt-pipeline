# Ghi chú tập: Git lưu lịch sử code bằng cách nào? Commit, branch thực ra là gì

Chủ đề do chủ kênh chọn (từ 💡 Ý tưởng), viết ở chế độ không có người (unattended).
Góc nhìn: **không dạy lệnh**. Giải thích commit là ảnh chụp cả dự án (snapshot, không phải diff), branch chỉ là
một con trỏ ~41 byte, HEAD là con trỏ "bạn đang ở đây"; từ đó detached HEAD và rebase hết đáng sợ.

Ẩn dụ chủ đạo xuyên suốt tập (nên vẽ trong `scenes/shared.js` để tái dùng):
- **Commit = tấm ảnh polaroid** treo trên dây phơi; mũi tên "cha" chỉ ngược từ ảnh mới về ảnh trước.
- **Branch = nhãn dán** (main cam, testing tím, feature…) dán ở góc ảnh, trượt sang ảnh mới khi commit.
- **HEAD = biển ghim "bạn đang ở đây"** — Hộp cầm biển, cắm lên một nhãn (hoặc thẳng vào ảnh khi detached).
- Bên trong ảnh: quy ước hình của blog GitHub — **tròn = commit, tam giác = tree, vuông = blob**.

## Nguồn

1. **Pro Git — 1.3 What is Git?** — https://git-scm.com/book/en/v2/Getting-Started-What-is-Git%3F
2. **Pro Git — 3.1 Branches in a Nutshell** — https://git-scm.com/book/en/v2/Git-Branching-Branches-in-a-Nutshell
3. **Pro Git — 3.6 Rebasing** — https://git-scm.com/book/en/v2/Git-Branching-Rebasing
4. **Pro Git — 10.2 Git Objects** — https://git-scm.com/book/en/v2/Git-Internals-Git-Objects
5. **Pro Git — 10.3 Git References** — https://git-scm.com/book/en/v2/Git-Internals-Git-References
6. **Pro Git — 10.4 Packfiles** — https://git-scm.com/book/en/v2/Git-Internals-Packfiles
7. **git-checkout docs, mục DETACHED HEAD** — https://git-scm.com/docs/git-checkout#_detached_head
8. **git-reflog docs** — https://git-scm.com/docs/git-reflog
9. **git-pack-refs docs** — https://git-scm.com/docs/git-pack-refs
10. **GitHub Blog (Derrick Stolee) — Commits are snapshots, not diffs** — https://github.blog/open-source/git/commits-are-snapshots-not-diffs/
11. **freeCodeCamp — A Visual Guide to Git Internals** — https://www.freecodecamp.org/news/git-internals-objects-branches-create-repo/
12. **AlgoMaster — How Git Works Internally** — https://blog.algomaster.io/p/how-git-works-internally

## Dữ kiện dùng trong kịch bản (kèm nguồn)

- **Commit là snapshot, không phải diff** (cảnh 03): "every time you commit… Git basically takes a picture of what
  all your files look like at that moment and stores a reference to that snapshot." [1][10][11]
- **Hệ thống đời cũ lưu theo thay đổi** (cảnh 03): CVS, Subversion, Perforce "think of the information they store as a
  set of files and the changes made to each file over time (delta-based version control)". [1]
- **File không đổi không lưu lại** (cảnh 04): "if files have not changed, Git doesn't store the file again, just a link to
  the previous identical file it has already stored." [1] — "Only objects that changed are new. Everything else is
  referenced again." [12]. Con số "1 file trong 100 file" là **ví dụ giả sử** (lời đọc nói "Giả sử").
- **Ba loại đối tượng** (cảnh 05): blob = nội dung file, *không chứa tên file*; tree = danh sách mục (tên, loại, mode,
  mã băm) của một thư mục, trỏ tới blob/tree con; commit = trỏ tới tree gốc + author/committer, thời gian, lời nhắn +
  danh sách commit cha. [4][10] (Có loại thứ tư là tag object — không nhắc trong video cho gọn. [5])
- **Tên = mã băm 40 ký tự tính từ nội dung** (cảnh 06): SHA-1, 40 ký tự hệ 16, tính từ nội dung + header; Git lưu mọi thứ
  theo mã băm nội dung, không theo tên file. [1][4] Hai nội dung giống nhau → cùng mã → chỉ một đối tượng. [11]
  Đổi nội dung → mã khác → đối tượng mới ("If you change the contents, then you get a different hash"). [10]
  Chuỗi ví dụ `83baae61804e65cc73a7201a7252750c76066a30` lấy từ [4] ('version 1' của test.txt).
  Mã của nội dung đã sửa "version 1." (hình cảnh 06) = `63d7bf04c588cbbc5f5de9442dd074746c22b18c` — tự tính đúng cách
  Git băm blob (`sha1("blob 11\0version 1.\n")`, cùng cách cho ra mã 83baae… ở trên), không bịa.
- Mã băm ngắn trên các ảnh polaroid (a1f3, 7b2e, c94d…) và output `git log` ở cảnh 18 (4b825dc, 9fceb02, lời nhắn
  "sửa menu"…) là **ví dụ minh hoạ**; `1a410ef…` ở cảnh 10 là mã trong ví dụ của [2]/[5].
  *Lưu ý (không nói trong video)*: Git có hỗ trợ kho dùng SHA-256 (64 ký tự), nhưng mặc định và phổ biến vẫn là SHA-1 40 ký tự.
- **Commit cha** (cảnh 07): 0 cha với commit đầu tiên, 1 cha với commit thường, nhiều cha với commit merge. [2][10]
- **Diff được tính khi xem** (cảnh 08): "The diff is dynamically generated from the snapshot data by comparing the root
  trees… Git can compare any two snapshots in time, not just adjacent commits." Cây con có cùng mã băm thì bỏ qua,
  không duyệt vào. [10]
- **Packfile / delta** (cảnh 09): Git định kỳ (quá nhiều loose object, `git gc`, khi push) gói đối tượng vào packfile,
  lưu các phiên bản gần giống dưới dạng delta. Ví dụ trong [6]: file `repo.rb` khoảng 22K (22.044 byte); sau `git gc`,
  bản cũ chỉ chiếm **9 byte** trong pack (lưu dưới dạng delta so với bản mới). Đây là cơ chế lưu trữ; mô hình dữ liệu
  vẫn là snapshot. [6][1]
- **Branch = con trỏ, 41 byte** (cảnh 10): "a branch in Git is actually a simple file that contains the 40 character SHA-1
  checksum of the commit it points to… Creating a new branch is as quick and simple as writing 41 bytes to a file
  (40 characters and a newline)." [2] Cũng xem [12] ("ten 41-byte files").
  *Lưu ý độ chính xác*: Git hiện đại có thể gom ref vào file `packed-refs` hoặc định dạng `reftable` [9], và kho SHA-256
  dùng mã 64 ký tự. Vì vậy lời đọc nói "**Trong cách lưu cơ bản**". Ý chính (tạo branch không chép code, tức thì) vẫn đúng.
- **Hệ thống đời cũ chép cả thư mục khi tạo branch** (cảnh 10, hình): "most older VCS tools branch… copying all of the
  project's files into a second directory. This can take several seconds or even minutes". [2]
- **Commit làm nhãn tiến lên** (cảnh 11): "Every time you commit, the master branch pointer moves forward automatically." [2]
  Commit/tree/blob là bất biến (immutable). [10]
- **HEAD** (cảnh 12): con trỏ đặc biệt, thường là symbolic ref trỏ tới branch hiện tại (`ref: refs/heads/main`). [2][5]
  Chuỗi HEAD → main → commit → tree → files. [12]
- **Checkout/switch** (cảnh 13): dời HEAD sang branch kia và đưa thư mục làm việc về đúng snapshot của branch đó;
  "files in your working directory will change". [2] Không phát lại lịch sử mà đọc tree của commit đích. [12]
- **Rẽ nhánh và tìm điểm chung khi gộp** (cảnh 14): "because we're recording the parents when we commit, finding a proper
  merge base for merging is automatically done for us and is generally very easy to do." [2]
- **Detached HEAD** (cảnh 15–16): HEAD trỏ thẳng vào một commit thay vì một branch; vẫn commit được; khi chuyển về
  branch khác thì không còn gì trỏ tới các commit mới đó → "will be deleted by the routine Git garbage collection
  process, unless we create a reference before that happens"; tạo branch/tag ở đó để giữ; nếu đã rời đi thì tìm lại
  bằng `git reflog`. [7][5]
- **Reflog** (cảnh 16): ghi lại khi nào đầu mút các branch và ref khác được cập nhật trong kho cục bộ; `HEAD@{2}` =
  "where HEAD used to be two moves ago". [8] (Mặc định các mục không còn với tới được bị xoá sau 30 ngày,
  `gc.reflogExpireUnreachable` — không nói trong video.)
- **Rebase** (cảnh 17): không dời commit; lấy diff của từng commit, áp lên đích, tạo commit mới (mã băm mới, giống
  `cherry-pick` liên tiếp); commit cũ vẫn tồn tại tới khi bị dọn rác. [10][3]
- **Đừng rebase commit đã chia sẻ** (cảnh 19): "Do not rebase commits that exist outside your repository and that people
  may have based work on." [3]
- **Đã commit thì khó mất, chưa commit thì dễ mất** (cảnh 19): "you can lose or mess up changes you haven't committed yet,
  but after you commit a snapshot into Git, it is very difficult to lose". [1]
- **`git log --oneline --graph --all`** (cảnh 18): in đồ thị lịch sử, cho thấy branch pointer đang ở đâu. [2]
- Ví dụ "dự án 2 GB, 10 branch = 20 GB" ở cảnh 01 là **giả sử** để phản bác hình dung sai — lời đọc nói "Giả sử", hình có chip "giả sử".

## Cảnh author_insight (18, 19)

**Claude viết** (nhận định/lời khuyên có cơ sở từ nguồn, KHÔNG phải trải nghiệm thật của chủ kênh). Nội dung:
- Cảnh 18: khi bị lạc, hỏi ba câu theo mô hình con trỏ (HEAD chỉ đâu, nhãn nào ở đó, ảnh nào sắp không còn gì giữ) và
  cho Git vẽ đồ thị bằng `git log --oneline --graph --all`.
- Cảnh 19: dán nhãn dự phòng trước khi rebase/thử nghiệm (rẻ, 41 byte); không rebase commit đã chia sẻ; phần chưa
  commit mới là thứ dễ mất.

Câu hỏi gợi ý để chủ kênh thay bằng trải nghiệm thật nếu muốn:
1. Lần nào bạn từng "lạc" trong Git — gặp detached HEAD, tưởng mất code sau rebase, hay checkout nhầm — và lúc đó
   nghĩ theo con trỏ (HEAD/branch/commit) giúp bạn gỡ ra thế nào?
2. Bạn có từng cứu lại commit "mất tích" bằng reflog chưa? Chuyện gì xảy ra trước đó?
3. Nhóm bạn có quy ước gì về rebase (chỉ rebase nhánh cá nhân, cấm force push lên main…) sau một lần "vỡ" không?

## Cần chọn cách đọc

`pronounce.py scan`: mọi từ tiếng Anh đều được VieNeu đọc kiểu Anh, **trừ `HEAD`** (viết hoa) — đang bị đánh vần
như tiếng Việt "hát-e-a-đê" (/hˈaːɜt̪ ˈɛ ˈaː ɗˈe/). `HEAD` là thuật ngữ chính (xuất hiện ở cảnh 02, 12, 13, 15, 16, 18,
20) và phụ đề nên giữ chữ hoa đúng như Git, nên **không** viết lại lời đọc. `pronounce.py show` cho thấy "Head"/"head"
được đọc đúng /hˈɛd/. Phương án để chủ kênh nghe thử rồi chọn (Claude chưa thêm vào từ điển):

1. `"pronounce": { "HEAD": "head" }` trong script.json (chỉ đổi tiếng, phụ đề vẫn là "HEAD") — đề xuất.
2. `"pronounce": { "HEAD": "Head" }` (tương tự, thử nếu bản 1 nghe nhấn sai).
3. Giữ nguyên đánh vần từng chữ (không khuyến nghị — không ai nói "hát e a đê").

Nghe thử: `python tools/pronounce.py try "HEAD" "head" "Head"`.
