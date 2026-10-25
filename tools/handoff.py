"""Làm trên claude.ai rồi nhập vào: tạo prompt tự chứa cho một bước, nhận lại câu trả lời và nhập vào repo.

    python tools/handoff.py prompt ideas [--n 10] [--hint "…"]      # in prompt đề xuất chủ đề
    python tools/handoff.py prompt script [--topic t03] [--hint "…"] # in prompt viết nháp một kịch bản
    python tools/handoff.py import ideas  <file trả lời>             # nhập đề xuất → ideas/suggestions.json
    python tools/handoff.py import script <file trả lời> [--topic t03]  # nhập kịch bản → episodes/<tập>/

Chỉ dùng cho hai bước không cần chạy công cụ: đề xuất chủ đề và viết nháp kịch bản. Dựng video vẫn làm bằng
Claude Code (cần snap/render và tự soát ảnh). Prompt dựng từ chính file skill trong .claude/skills/ nên sửa skill
là prompt đổi theo. Kết quả nhập vào luôn là nháp (status = draft) và được kiểm tra trước khi ghi.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

import ideas
from common import EPISODES, ROOT, load_channel, read_json, write_json
from new_episode import slugify

SKILLS = ROOT / ".claude" / "skills"

INTRO = """Bạn đang làm một bước trong quy trình của kênh YouTube bên dưới, nhưng làm trên claude.ai thay vì trong repo.
Bạn KHÔNG truy cập được repo: các file và kết quả lệnh mà hướng dẫn nhắc tới đã được dán sẵn trong prompt này.
Bỏ qua mọi bước "chạy lệnh", "ghi file", "gửi thông báo", "hỏi chủ kênh" — thay bằng mục CÁCH TRẢ KẾT QUẢ ở cuối.
Hãy dùng công cụ tìm kiếm web để kiểm chứng; chỉ ghi nguồn bạn đã thực sự mở xem. Không hỏi lại — tự chọn phương án hợp lý."""


# ------------------------------------------------------------------ dựng prompt
def skill_body(name: str) -> str:
    text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
    return re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S).strip()


def claude_rules() -> str:
    """Mục 1–2 của CLAUDE.md (nguyên tắc + viết kịch bản)."""
    text = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    m = re.search(r"^## 1\..*?(?=^## 3\.)", text, flags=re.S | re.M)
    return (m.group(0) if m else text).strip()


def channel_info() -> str:
    ch = load_channel()
    keep = {k: ch[k] for k in ("channel", "targets") if k in ch}
    keep.get("channel", {}).pop("watermark", None)
    return json.dumps(keep, ensure_ascii=False, indent=2)


def used_list() -> str:
    label = {"episode": "đã có tập", "chosen": "đã chọn", "dismissed": "chủ kênh bỏ qua", "backlog_done": "✅ backlog"}
    rows = [f"- [{label[r['kind']]}] {r['title']}" + (f" — {r['question']}" if r["question"] else "")
            for r in ideas.used_topics()]
    return "\n".join(rows) or "(chưa có)"


def backlog() -> str:
    return ideas.BACKLOG.read_text(encoding="utf-8").strip() if ideas.BACKLOG.exists() else "(trống)"


def section(title: str, body: str) -> str:
    return f"\n\n==================== {title} ====================\n{body.strip()}"


IDEAS_RETURN = """Trả về DUY NHẤT một khối ```json chứa đúng cấu trúc ở Bước 4 của hướng dẫn (có "note" và "topics").
JSON hợp lệ: không chú thích //, không dấu phẩy thừa. Viết tiếng Việt có dấu. Không cần "id", "total", "state" —
phần mềm tự tính. Trước khối JSON có thể viết 2–3 dòng tóm tắt bảng xếp hạng."""

SCRIPT_RETURN = """Viết đúng MỘT tập. Trả về DUY NHẤT một khối ```json dạng:
{
  "slug": "ten-ngan-khong-dau",
  "script": { … script.json đầy đủ theo mẫu ở CLAUDE.md mục 2, "status": "draft" … },
  "notes": "nội dung notes.md (markdown): từng dữ kiện + nguồn, mục '## Cảnh author_insight (XX)' với 'Claude viết' và 2–3 câu hỏi gợi ý"
}
Bắt buộc: "sources" có ít nhất 3 nguồn thật đã mở xem; đúng một hoặc nhiều cảnh "author_insight": true; 2 "shorts".
JSON hợp lệ: không chú thích //, không dấu phẩy thừa; xuống dòng trong chuỗi viết \\n. Bỏ qua các bước new_episode,
check.py, notify.py — phần mềm tự làm khi nhập."""


def ideas_prompt(n: int = 10, hint: str = "") -> str:
    args = f"{max(1, min(int(n or 10), 15))} {hint}".strip()
    return (INTRO + f"\n\nNgày hôm nay: {date.today():%Y-%m-%d}. Tham số ($ARGUMENTS): {args}"
            + section("HƯỚNG DẪN (skill suggest-topics)", skill_body("suggest-topics").replace("$ARGUMENTS", args))
            + section("channel.yaml (trích)", channel_info())
            + section("CLAUDE.md mục 1–2", claude_rules())
            + section("ideas/backlog.md", backlog())
            + section("Kết quả `python tools/ideas.py used` — CẤM đề xuất lại", used_list())
            + section("CÁCH TRẢ KẾT QUẢ", IDEAS_RETURN))


def script_prompt(topic_id: str = "", hint: str = "") -> str:
    if topic_id:
        _, t = ideas._take(topic_id)
        args = ideas.draft_prompt(t)
    else:
        args = f"1 unattended {hint}".strip()
    return (INTRO + f"\n\nNgày hôm nay: {date.today():%Y-%m-%d}. Tham số ($ARGUMENTS): {args}"
            + section("HƯỚNG DẪN (skill draft-scripts)", skill_body("draft-scripts").replace("$ARGUMENTS", args))
            + section("channel.yaml (trích)", channel_info())
            + section("CLAUDE.md mục 1–2", claude_rules())
            + ("" if topic_id else section("ideas/backlog.md", backlog()))
            + section("Kết quả `python tools/ideas.py used` — không trùng các chủ đề này", used_list())
            + section("CÁCH TRẢ KẾT QUẢ", SCRIPT_RETURN))


# ------------------------------------------------------------------ đọc câu trả lời
def extract_json(text: str) -> dict:
    """Lấy object JSON từ câu trả lời dán vào: ưu tiên khối ```json, không thì từ '{' đầu tới '}' cuối."""
    text = (text or "").strip()
    if not text:
        raise ValueError("Chưa dán câu trả lời của Claude")
    cands = [m.group(1) for m in re.finditer(r"```(?:json[c5]?)?\s*\n(.*?)\n\s*```", text, flags=re.S)]
    cands.sort(key=len, reverse=True)
    if "{" in text:
        cands.append(text[text.index("{"):text.rindex("}") + 1])
    err = None
    for c in cands:
        try:
            data = json.loads(c)
        except json.JSONDecodeError as e:
            err = err or e
            continue
        if isinstance(data, dict):
            return data
    if err:
        raise ValueError(f"JSON không hợp lệ (dòng {err.lineno}, cột {err.colno}: {err.msg}) — nhờ Claude trả lại JSON chuẩn")
    raise ValueError("Không tìm thấy khối JSON trong câu trả lời")


# ------------------------------------------------------------------ nhập kết quả
def import_ideas(text: str) -> dict:
    data = extract_json(text)
    if isinstance(data.get("suggestions"), dict):
        data = data["suggestions"]
    if not isinstance(data.get("topics"), list) or not data["topics"]:
        raise ValueError("Câu trả lời không có danh sách 'topics'")
    for t in data["topics"]:
        if isinstance(t, dict):
            for k in ("id", "total", "state", "similar_to"):
                t.pop(k, None)
    data["generated"] = datetime.now().isoformat(timespec="seconds")
    data["note"] = ("(làm trên claude.ai) " + str(data.get("note") or "")).strip()
    old = ideas.SUGGESTIONS.read_bytes() if ideas.SUGGESTIONS.exists() else None
    write_json(ideas.SUGGESTIONS, data)
    data, errs, warns = ideas.finalize()
    if errs:   # giữ nguyên danh sách cũ nếu bản mới hỏng
        if old is None:
            ideas.SUGGESTIONS.unlink(missing_ok=True)
        else:
            ideas.SUGGESTIONS.write_bytes(old)
        raise ValueError("Chưa nhập — câu trả lời thiếu:\n" + "\n".join("• " + e for e in errs[:12]))
    return {"topics": len(data["topics"]), "warnings": warns}


def check_script(s: dict, notes: str) -> list[str]:
    errs = []
    scenes = s.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        errs.append("không có 'scenes'")
        scenes = []
    if not str(s.get("title", "")).strip():
        errs.append("thiếu 'title'")
    srcs = [x for x in s.get("sources") or [] if isinstance(x, dict) and str(x.get("url", "")).startswith("http")]
    if not srcs:
        errs.append("không có 'sources' (nguồn có url) — quy tắc: không dữ kiện nào thiếu nguồn")
    if not any(isinstance(x, dict) and x.get("author_insight") for x in scenes):
        errs.append("không có cảnh \"author_insight\": true")
    if any(not isinstance(x, dict) or not str(x.get("narration", "")).strip() for x in scenes):
        errs.append("có cảnh thiếu 'narration'")
    if not notes.strip():
        errs.append("thiếu 'notes' (ghi chú nghiên cứu cho notes.md)")
    return errs


def new_dir(slug: str) -> Path:
    base = f"{date.today():%Y-%m}-{slugify(slug) or 'tap-moi'}"
    d, i = EPISODES / base, 2
    while d.exists():
        d, i = EPISODES / f"{base}-{i}", i + 1
    return d


def import_script(text: str, topic_id: str = "") -> dict:
    data = extract_json(text)
    if isinstance(data.get("script"), dict):
        s, notes, slug = data["script"], data.get("notes") or "", data.get("slug") or ""
    elif isinstance(data.get("scenes"), list):      # dán thẳng script.json
        s, notes, slug = data, "", ""
    else:
        raise ValueError("Câu trả lời không có 'script' (hoặc 'scenes')")
    if not isinstance(notes, str):
        notes = json.dumps(notes, ensure_ascii=False, indent=2)
    errs = check_script(s, notes)
    if errs:
        raise ValueError("Chưa nhập — kịch bản thiếu:\n" + "\n".join("• " + e for e in errs))
    if topic_id:
        ideas._take(topic_id)                       # báo lỗi trước khi tạo tập nếu chủ đề không còn
    d = new_dir(slug or str(s.get("slug") or "") or s["title"])
    (d / "scenes").mkdir(parents=True)
    (d / "voice").mkdir()
    s["slug"] = d.name
    s["status"] = "draft"                           # chỉ chủ kênh được duyệt
    write_json(d / "script.json", s)
    head = (f"> Kịch bản viết trên claude.ai, nhập vào Xưởng video lúc {datetime.now():%Y-%m-%d %H:%M}. "
            "Hãy mở thử vài nguồn trước khi duyệt.\n\n")
    if "author_insight" not in notes:
        notes += ("\n\n## Cảnh author_insight\nClaude viết. Bạn có trải nghiệm thật về chủ đề này không? "
                  "Sai lầm nào bạn từng gặp? Khi nào bạn không dùng cách này?\n")
    (d / "notes.md").write_text(head + notes.strip() + "\n", encoding="utf-8")
    if topic_id:
        ideas.mark(topic_id, "chosen")
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "check.py"), d.name, "--stage", "draft"], cwd=str(ROOT),
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return {"dir": d.name, "check_code": r.returncode, "check": (r.stdout + r.stderr).strip()}


# ------------------------------------------------------------------ CLI
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["prompt", "import"])
    ap.add_argument("kind", choices=["ideas", "script"])
    ap.add_argument("file", nargs="?", help="file chứa câu trả lời (import); '-' = đọc stdin")
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--hint", default="")
    ap.add_argument("--topic", default="")
    a = ap.parse_args()
    try:
        if a.cmd == "prompt":
            print(ideas_prompt(a.n, a.hint) if a.kind == "ideas" else script_prompt(a.topic, a.hint))
            return
        if not a.file:
            ap.error("cần file câu trả lời")
        text = sys.stdin.read() if a.file == "-" else Path(a.file).read_text(encoding="utf-8")
        if a.kind == "ideas":
            r = import_ideas(text)
            print(f"✓ Đã nhập {r['topics']} chủ đề vào ideas/suggestions.json")
            for w in r["warnings"]:
                print(f"  ⚠ {w}")
        else:
            r = import_script(text, a.topic)
            print(r["check"])
            print(f"✓ Đã tạo episodes/{r['dir']}/ (status = draft)")
            sys.exit(1 if r["check_code"] == 1 else 0)
    except ValueError as e:
        print(f"✗ {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
