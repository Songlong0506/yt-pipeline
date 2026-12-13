"""Đánh giá model (trang 🧪 Đánh giá của Xưởng video): hai model làm cùng một việc, một model thứ ba chấm mù.

    python tools/evals.py list                 # các lượt so sánh đã có
    python tools/evals.py metrics <id>         # (Xưởng video tự chạy) đo tự động hai bài sau khi làm xong

Cách làm một lượt so sánh:
1. Chuẩn bị: mỗi bài một BẢN SAO riêng của repo (tools, templates, assets, .claude, ideas, CLAUDE.md, channel.yaml và
   phần cần thiết của episodes/) trong thư mục đánh giá — mặc định `<thư mục cha của repo>/<tên repo>-evals/<id>/A|B`,
   đổi bằng channel.yaml → studio.eval_dir. Hai bài cùng đầu vào, không ghi đè lên nhau, không đụng vào repo thật.
   Model nào làm bài A/B được bốc thăm, để vị trí không lộ model.
2. Làm bài: Xưởng video chạy đúng skill của việc đó (`/suggest-topics`, `/draft-scripts`, `/make-video`,
   `/review-video`) bằng `claude --model <model>` trong từng bản sao.
3. Đo tự động (lệnh `metrics` ở trên): check.py, snap.py, đếm cảnh/nguồn/câu dài… — số máy đo, tin được.
4. Chấm: model giám khảo đọc hai bài (chỉ đọc — không có quyền sửa hay chạy lệnh), chấm theo tiêu chí lấy từ CLAUDE.md.
   Chấm 2 lượt với thứ tự Bài 1/Bài 2 đảo nhau; hai lượt chọn khác nhau thì kết quả là hoà (giám khảo không chắc).
5. Chủ kênh xem hai bài cạnh nhau (tên model ẩn cho tới khi bấm chọn hoặc bấm hiện), tự chọn bài tốt hơn.

Bản sao không có .env/.secrets nên không thể đăng hay gửi Telegram; Xưởng video còn đặt biến YTP_AGENT_JOB như mọi việc AI.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import secrets
import shutil
import stat
import subprocess
import sys
import time
from pathlib import Path

import ai_models
from common import DEFAULT_CHANNEL, EPISODES, ROOT, estimate_seconds, load_channel, read_json, write_json
from episode_status import APPROVED, DRAFT, status_of

SIDES = ("A", "B")
ID_RE = re.compile(r"^[0-9]{8}-[0-9]{6}-[a-z]+-[0-9a-f]{4}$")
ACTIVE = ("running", "metrics", "judging")

TASKS = {
    "suggest-topics": {"label": "Đề xuất chủ đề", "short": "ideas", "kind": "ideas",
                       "help": "Mỗi bài đề xuất 10 chủ đề có chấm điểm vào ideas/suggestions.json của bản sao."},
    "draft-scripts": {"label": "Viết kịch bản", "short": "draft", "kind": "script",
                      "help": "Mỗi bài nghiên cứu nguồn và viết nháp kịch bản cho cùng một chủ đề."},
    "make-video": {"label": "Dựng video", "short": "make", "kind": "video",
                   "help": "Mỗi bài viết cảnh HTML, tự soát, rà soát độc lập rồi render — cùng kịch bản và cùng giọng đọc."},
    "review-video": {"label": "Rà soát hình ảnh", "short": "review", "kind": "video",
                     "help": "Mỗi bài rà soát cùng các cảnh đã dựng (chế độ chỉ-xem) và liệt kê lỗi bố cục."},
}

# (khoá, nhãn, chấm cái gì, trọng số) — lấy từ CLAUDE.md và SKILL.md của từng việc
CRITERIA = {
    "suggest-topics": [
        ("fit", "Hợp kênh", "đúng ngách, đúng khán giả và giọng kênh (channel.yaml, CLAUDE.md)", 20),
        ("fresh", "Không trùng", "không lặp chủ đề trong context/used.md, kể cả đổi tên hay chỉ đổi góc nhìn chút ít", 20),
        ("evidence", "Có căn cứ", "điểm demand/gap dựa trên tín hiệu đo được ghi trong evidence (lượt xem, gợi ý tìm kiếm…), nguồn thật, score_why rõ ràng", 20),
        ("angle", "Góc nhìn & hình", "góc nhìn riêng của kênh, ý tưởng hình minh hoạ được bằng hoạt hình code", 20),
        ("variety", "Đa dạng, chấm thật", "không dồn một mảng; điểm không nương tay, chênh lệch hợp lý giữa các chủ đề", 20),
    ],
    "draft-scripts": [
        ("facts", "Dữ kiện có nguồn", "mọi con số/tên/mốc có trong sources và notes.md; không bịa; ví dụ minh hoạ ghi rõ", 25),
        ("structure", "Cấu trúc", "hook → vấn đề → 3–5 ý → góc nhìn thực tế → tóm tắt + câu hỏi; 6–10 phút; chương; cảnh 6–25s", 20),
        ("voice", "Viết cho tai", "câu ≤ 25 từ, giải thích thuật ngữ ngay, ví dụ gần gũi người Việt, không giật tít, không ký hiệu", 20),
        ("visual", "Ý tưởng hình", "visual cụ thể, một ẩn dụ xuyên suốt, cue đặt ngay trước từ cần hình", 15),
        ("insight", "Góc nhìn thực tế", "cảnh author_insight có giá trị và đúng luật: không bịa trải nghiệm hay số đo", 10),
        ("shorts", "Shorts", "2 Short 30–58s, hook mạnh, xem riêng vẫn hiểu trọn một ý", 10),
    ],
    "make-video": [
        ("main_visual", "Hình chính & ẩn dụ", "mỗi cảnh một hình lớn (≥ 50% khung), ẩn dụ xuyên suốt, không phải slide chữ", 20),
        ("sync", "Khớp lời", "mỗi cue làm hiện đúng thứ lời đọc nói tới, đúng lúc; hình không đứng yên quá lâu", 20),
        ("layout", "Bố cục sạch", "không tràn, chồng, lệch, cắt dấu tiếng Việt; chữ đủ to; mũi tên/nhãn đúng chỗ", 25),
        ("lively", "Sinh động", "máy quay, linh vật Hộp, đổi nhịp, chuyển động có sức sống", 15),
        ("consistency", "Nhất quán", "cùng khái niệm cùng màu, phong cách thống nhất cả tập", 10),
        ("portrait", "Khung dọc 9:16", "cảnh trong Shorts được sắp lại bố cục dọc, trong vùng an toàn, trên vùng phụ đề", 10),
    ],
    "review-video": [
        ("precision", "Báo đúng", "lỗi được báo có thật khi tự mở ảnh đối chiếu", 30),
        ("recall", "Bắt đủ", "không bỏ sót lỗi rõ ràng mà mắt thấy được trong ảnh", 30),
        ("specific", "Cụ thể", "ghi thời điểm, khung 16:9/9:16, mô tả và nguyên nhân phỏng đoán", 20),
        ("severity", "Mức độ hợp lý", "[chặn] / [nên sửa] đúng mức", 20),
    ],
}

# ước đoán khi sổ chi phí chưa có lần chạy nào để so (USD) — chỉ để báo trước, không dùng để tính gì khác
GUESS = {"suggest-topics": (2.5, 0.8), "draft-scripts": (2.5, 1.0), "make-video": (20.0, 4.0), "review-video": (3.0, 3.0)}
GUESS_MIN = {"suggest-topics": (6, 4), "draft-scripts": (10, 4), "make-video": (60, 8), "review-video": (12, 8)}
# giá token ra theo dòng model (USD / 1 triệu) — chỉ để quy đổi ước tính giữa các model
OUT_PRICE = [("fable", 40.0), ("mythos", 40.0), ("opus-5-5", 20.0), ("opus", 25.0), ("sonnet-4", 15.0), ("sonnet", 10.0),
             ("haiku-5", 0.5), ("haiku", 5.0)]
ALIASES = ("opus", "sonnet", "haiku", "fable")


def price_of(model: str) -> float | None:
    """Giá token ra: giá khai báo trong 🤖 AI Models, không có thì theo bảng ước lượng theo dòng model."""
    own = ai_models.get(model or "")
    if own and own["price_out"] is not None:
        return own["price_out"]
    m = (model or "").lower()
    return next((p for k, p in OUT_PRICE if k in m), None)


def alias_of(model: str) -> str | None:
    """Dòng model (opus/sonnet/haiku/fable) — công cụ Agent của Claude Code chỉ nhận tên dòng cho subagent.
    Model chạy qua endpoint riêng không có dòng (subagent của nó dùng chính model đó)."""
    return ai_models.family_of(model)


def family(model: str) -> str:
    return alias_of(model) or (model or "").lower()


# ------------------------------------------------------------------ lưu trữ
def root() -> Path:
    own = str(load_channel(DEFAULT_CHANNEL)["studio"].get("eval_dir") or "").strip().strip('"')
    if own:
        p = Path(os.path.expandvars(own)).expanduser()
        return p if p.is_absolute() else (ROOT / p).resolve()
    return ROOT.parent / f"{ROOT.name}-evals"


def eval_dir(eid: str) -> Path:
    if not ID_RE.match(eid or ""):
        raise ValueError(f"Mã lượt đánh giá không hợp lệ: {eid}")
    return root() / eid


def side_dir(ev: dict, side: str) -> Path:
    if side not in SIDES and side != "ref":
        raise ValueError(f"Bài không hợp lệ: {side}")
    return eval_dir(ev["id"]) / side


def load(eid: str) -> dict:
    ev = read_json(eval_dir(eid) / "eval.json")
    if not ev:
        raise ValueError("Không có lượt đánh giá này")
    return ev


def save(ev: dict) -> None:
    path = eval_dir(ev["id"]) / "eval.json"
    tmp = path.with_suffix(".tmp")
    write_json(tmp, ev)
    os.replace(tmp, path)


def list_all() -> list[dict]:
    r = root()
    out = []
    if r.exists():
        for d in r.iterdir():
            if ID_RE.match(d.name) and (d / "eval.json").exists():
                try:
                    out.append(read_json(d / "eval.json"))
                except (ValueError, OSError):       # đang ghi dở
                    pass
    return sorted(out, key=lambda e: e.get("id", ""), reverse=True)


def remove(eid: str) -> None:
    d = eval_dir(eid)
    if d.exists():
        def unlock(fn, path, _exc):         # Windows: file chỉ-đọc (vd .git trong assets) không xoá được nếu không bỏ cờ
            os.chmod(path, stat.S_IWRITE)
            fn(path)
        shutil.rmtree(d, onerror=unlock)


# ------------------------------------------------------------------ tạo lượt mới
def episode_ready(d: Path, task: str) -> str | None:
    """Lý do tập này chưa dùng được để so sánh việc `task` (None = được)."""
    s = read_json(d / "script.json", {}) or {}
    if status_of(s) == DRAFT:
        return "tập còn là nháp — chỉ so sánh trên kịch bản đã duyệt"
    if any("TODO" in sc.get("narration", "") for sc in s.get("scenes", [])):
        return "lời đọc còn TODO"
    timing = read_json(d / "build" / "timing.json")
    if not timing or not (d / "build" / "audio").exists():
        return "chưa có giọng đọc — bấm Tạo giọng đọc ở trang tập trước"
    from common import Episode
    if timing.get("script_hash") != Episode(d).narration_hash():
        return "giọng đọc cũ hơn kịch bản — tạo lại giọng đọc trước"
    if task == "review-video":
        missing = [str(sc["id"]) for sc in s.get("scenes", [])
                   if not (d / sc.get("file", f"scenes/scene_{sc['id']}.html")).exists()]
        if missing:
            return "chưa đủ file cảnh (thiếu " + ", ".join(missing[:5]) + ") — dựng video trước"
    return None


def eligible(task: str) -> list[dict]:
    if task not in ("make-video", "review-video") or not EPISODES.exists():
        return []
    out = []
    for d in sorted(EPISODES.iterdir(), reverse=True):
        if (d / "script.json").exists():
            s = read_json(d / "script.json", {}) or {}
            out.append({"dir": d.name, "title": s.get("title") or d.name, "status": status_of(s),
                        "why": episode_ready(d, task)})
    return out


def clean_input(task: str, data: dict) -> dict:
    if task == "suggest-topics":
        return {"hint": " ".join(str(data.get("hint") or "").split())[:300]}
    if task == "draft-scripts":
        t = data.get("topic") or {}
        title = " ".join(str(t.get("title") or "").split())[:200]
        if not title:
            raise ValueError("Nhập hoặc chọn chủ đề cho kịch bản")
        keep = {k: " ".join(str(t.get(k) or "").split())[:600] for k in ("question", "angle", "visual", "insight_hint")}
        srcs = [{"title": str(s.get("title") or "")[:200], "url": str(s.get("url") or "")[:500]}
                for s in (t.get("sources") or [])[:8] if isinstance(s, dict) and s.get("url")]
        return {"topic": {"title": title, **{k: v for k, v in keep.items() if v}, **({"sources": srcs} if srcs else {})}}
    ep = str(data.get("episode") or "")
    d = (EPISODES / ep).resolve()
    if not ep or d.parent != EPISODES.resolve() or not (d / "script.json").exists():
        raise ValueError("Chọn tập để so sánh")
    why = episode_ready(d, task)
    if why:
        raise ValueError(f"Tập {ep}: {why}")
    out = {"episode": ep, "title": (read_json(d / "script.json", {}) or {}).get("title", "")}
    if task == "make-video":
        out["preview"] = bool(data.get("preview", True))
    return out


def create(task: str, data: dict, model1: str, model2: str, judge: str) -> dict:
    if task not in TASKS:
        raise ValueError("Chọn việc cần đánh giá")
    models = [str(m or "").strip() for m in (model1, model2, judge)]
    if not all(models):
        raise ValueError("Chọn đủ 2 model cần so sánh và model giám khảo")
    if models[0] == models[1]:
        raise ValueError("Hai model cần so sánh phải khác nhau")
    inp = clean_input(task, data)
    pair = models[:2]
    random.shuffle(pair)                       # bốc thăm A/B: vị trí không lộ model
    eid = time.strftime("%Y%m%d-%H%M%S") + "-" + TASKS[task]["short"] + "-" + secrets.token_hex(2)
    ev = {"id": eid, "task": task, "created": time.time(), "input": inp,
          "models": dict(zip(SIDES, pair)), "judge": models[2], "status": "preparing",
          "sides": {s: {"state": "pending"} for s in SIDES},
          "metrics": {"state": "pending"},
          "judging": [{"order": ["A", "B"], "state": "pending"}, {"order": ["B", "A"], "state": "pending"}],
          "verdict": None, "owner": None}
    d = eval_dir(eid)
    d.mkdir(parents=True, exist_ok=False)
    try:
        save(ev)
        prepare(ev)
        ev["status"] = "running"
        save(ev)
    except Exception:
        remove(eid)
        raise
    return ev


# ------------------------------------------------------------------ bản sao repo cho từng bài
COPY_DIRS = ("tools", "templates", "styles", "assets", ".claude", "ideas", "channels")   # channels/: cấu hình kênh thêm
COPY_FILES = ("CLAUDE.md", "channel.yaml")
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".git", "settings.local.json")


def prepare(ev: dict) -> None:
    task, inp = ev["task"], ev["input"]
    target = inp.get("episode")
    names = ["ref", *SIDES] if task == "review-video" else list(SIDES)     # ref = bản đối chiếu cho giám khảo
    for name in names:
        ws = eval_dir(ev["id"]) / name
        copy_workspace(ws, task, target)
    ev["base_eps"] = sorted(p.name for p in (eval_dir(ev["id"]) / "A" / "episodes").iterdir()) \
        if (eval_dir(ev["id"]) / "A" / "episodes").exists() else []
    write_context(ev)


def copy_workspace(ws: Path, task: str, target: str | None) -> None:
    ws.mkdir(parents=True)
    for n in COPY_DIRS:
        if (ROOT / n).exists():
            shutil.copytree(ROOT / n, ws / n, ignore=IGNORE)
    for n in COPY_FILES:
        if (ROOT / n).exists():
            shutil.copy2(ROOT / n, ws / n)
    if task == "suggest-topics":       # bài phải tự viết file này — còn bản cũ thì không biết bài có làm ra gì không
        (ws / "ideas" / "suggestions.json").unlink(missing_ok=True)
    (ws / "state").mkdir()
    (ws / "episodes").mkdir()
    if not EPISODES.exists():
        return
    visual = task in ("make-video", "review-video")
    for d in EPISODES.iterdir():
        if not (d / "script.json").exists():
            continue
        out = ws / "episodes" / d.name
        if d.name == target:
            copy_target(d, out, task)
            continue
        out.mkdir()     # tập khác: đủ để biết chủ đề đã làm (ideas.py used) và làm mẫu tham khảo cảnh
        for f in ("script.json", "notes.md"):
            if (d / f).exists():
                shutil.copy2(d / f, out / f)
        if visual:
            for sub in d.iterdir():
                if sub.is_dir() and sub.name.startswith("scenes"):
                    shutil.copytree(sub, out / sub.name, ignore=IGNORE)


def copy_target(d: Path, out: Path, task: str) -> None:
    """Tập được so sánh: kịch bản + giọng đọc đã có (dùng lại, không tạo giọng mới — hai bài cùng một giọng).
    Dựng video thì bỏ cảnh cũ để hai bài cùng bắt đầu từ đầu; rà soát thì giữ nguyên cảnh."""
    skip = {"output", "build", "published.json", "tiktok.json"}
    out.mkdir(parents=True)
    for item in d.iterdir():
        if item.name in skip or (task == "make-video" and (item.name.startswith("scenes") or item.name == "thumb.html")):
            continue
        if item.is_dir():
            shutil.copytree(item, out / item.name, ignore=IGNORE)
        else:
            shutil.copy2(item, out / item.name)
    (out / "build").mkdir()
    if (d / "build" / "audio").exists():
        shutil.copytree(d / "build" / "audio", out / "build" / "audio")
    if (d / "build" / "timing.json").exists():
        shutil.copy2(d / "build" / "timing.json", out / "build" / "timing.json")
    if task == "make-video":
        s = read_json(out / "script.json", {})
        s["status"] = APPROVED       # bản sao: tập đã render/đăng vẫn được dựng lại từ đầu
        write_json(out / "script.json", s)


def write_context(ev: dict) -> None:
    """context/ ở thư mục lượt đánh giá: thứ giám khảo cần mà không thuộc bài nào."""
    d = eval_dir(ev["id"]) / "context"
    d.mkdir(exist_ok=True)
    lines = [f"# Đầu vào chung — {TASKS[ev['task']]['label']}", "", input_text(ev), ""]
    (d / "input.md").write_text("\n".join(lines), encoding="utf-8")
    if ev["task"] in ("suggest-topics", "draft-scripts"):
        import ideas
        rows = ideas.used_topics()
        (d / "used.md").write_text("# Chủ đề đã làm / đã chọn / chủ kênh đã bỏ qua (không được đề xuất lại)\n\n"
                                   + "\n".join(f"- [{r['kind']}] {r['title']}" + (f" — {r['question']}" if r.get("question") else "")
                                               for r in rows) + "\n", encoding="utf-8")


def input_text(ev: dict) -> str:
    inp, task = ev["input"], ev["task"]
    if task == "suggest-topics":
        return "Đề xuất 10 chủ đề" + (f", hướng ưu tiên: {inp['hint']}" if inp.get("hint") else " (không có hướng ưu tiên)")
    if task == "draft-scripts":
        t = inp["topic"]
        return "Viết nháp kịch bản cho chủ đề: " + t["title"] + "".join(
            f"\n- {lb}: {t[k]}" for k, lb in (("question", "Câu hỏi người xem"), ("angle", "Góc nhìn"), ("visual", "Hình ảnh"),
                                               ("insight_hint", "Gợi ý phần kinh nghiệm")) if t.get(k))
    what = "Dựng video" + (" (chỉ render bản xem nhanh)" if inp.get("preview") else "") if task == "make-video" \
        else "Rà soát hình ảnh (chế độ chỉ-xem)"
    return f"{what} cho tập `{inp['episode']}` — {inp.get('title', '')}"


def input_short(ev: dict) -> str:
    inp = ev["input"]
    if ev["task"] == "suggest-topics":
        return inp.get("hint") or "không có hướng ưu tiên"
    if ev["task"] == "draft-scripts":
        return inp["topic"]["title"]
    return inp.get("title") or inp.get("episode", "")


# ------------------------------------------------------------------ lời giao việc
def contestant_prompt(ev: dict, side: str) -> tuple[str, bool]:
    """(lời giao việc, truyền qua đối số dòng lệnh?) — đúng skill mà nút thật trong Xưởng video chạy."""
    import ideas
    task, inp = ev["task"], ev["input"]
    if task == "suggest-topics":
        return f"/suggest-topics 10 {inp.get('hint', '')}".strip(), False
    if task == "draft-scripts":
        return "/draft-scripts " + ideas.draft_prompt(inp["topic"]), False
    if task == "make-video":
        alias = alias_of(ev["models"][side])
        return (f"/make-video {inp['episode']}" + (" preview" if inp.get("preview") else "")
                + (f" review-model={alias}" if alias else "")), True
    return f"/review-video {inp['episode']} chỉ-xem", False


def new_episodes(ev: dict, side: str) -> list[str]:
    eps = side_dir(ev, side) / "episodes"
    base = set(ev.get("base_eps") or [])
    return sorted(d.name for d in eps.iterdir() if d.is_dir() and d.name not in base and (d / "script.json").exists()) \
        if eps.exists() else []


def look_at(ev: dict, side: str) -> list[str]:
    """Các file giám khảo cần mở cho một bài (đường dẫn tính từ thư mục lượt đánh giá)."""
    task, inp, s = ev["task"], ev["input"], side
    rep = f"report-{s}.md"
    if task == "suggest-topics":
        return [f"`{s}/ideas/suggestions.json` — danh sách chủ đề và điểm tự chấm", f"`{rep}` — báo cáo cuối của bài"]
    if task == "draft-scripts":
        eps = new_episodes(ev, s)
        if not eps:
            return [f"Bài này KHÔNG tạo ra kịch bản nào trong `{s}/episodes/` — xem `{rep}` để biết vì sao"]
        return [x for e in eps for x in (f"`{s}/episodes/{e}/script.json` — kịch bản", f"`{s}/episodes/{e}/notes.md` — ghi chú nguồn")] \
            + [f"`{rep}` — báo cáo cuối của bài"]
    ep = inp["episode"]
    if task == "make-video":
        b = f"{s}/episodes/{ep}"
        return [f"`{b}/build/snaps/review.md` — hồ sơ từng cảnh: lời đọc, hình dự kiến, đường dẫn ẢNH LƯỚI và cảnh báo máy đo. "
                "Mở từng ảnh lưới bằng Read", f"`{b}/build/snaps/overview_16x9.png` và `overview_9x16.png` — toàn cảnh cả tập",
                f"`{b}/scenes/` — mã HTML các cảnh (khi cần kiểm chứng)", f"`{b}/output/REVIEW.md` và `{rep}` — báo cáo cuối"]
    return [f"`{s}/episodes/{ep}/build/snaps/review-findings.md` — danh sách lỗi bài này tìm ra", f"`{rep}` — báo cáo cuối"]


def judge_prompt(ev: dict, order: list[str]) -> str:
    task = ev["task"]
    first, second = order
    crit = CRITERIA[task]
    metrics = (ev.get("metrics") or {}).get("table") or []
    lines = [
        "Bạn là GIÁM KHẢO ĐỘC LẬP cho kênh YouTube giải thích công nghệ bằng hoạt hình code (tiếng Việt).",
        f"Hai bài làm cùng một việc: **{TASKS[task]['label']}** (skill `/{task}`). Nhiệm vụ: chấm và chọn bài tốt hơn.",
        "",
        "## Đầu vào chung của hai bài", input_text(ev), "",
        "## Luật của kênh = chuẩn chấm",
        f"Đọc `{first}/CLAUDE.md` (hai bài dùng cùng một file) mục 1–3, và `{first}/.claude/skills/{task}/SKILL.md` "
        "để biết việc này phải làm gì.",
    ]
    if task in ("suggest-topics", "draft-scripts"):
        lines.append("`context/used.md` — các chủ đề đã làm/đã chọn/đã bỏ qua (không được đề xuất/viết trùng).")
    if task == "make-video":
        lines.append(f"Kịch bản đã duyệt: `{first}/episodes/{ev['input']['episode']}/script.json` (hai bài giống nhau).")
    if task == "review-video":
        ep = ev["input"]["episode"]
        lines.append(f"Ảnh đối chiếu (giống hệt ảnh hai bài đã xem): `ref/episodes/{ep}/build/snaps/review.md` — hồ sơ từng "
                     "cảnh kèm đường dẫn ảnh lưới. Hai bài rà soát CÙNG các cảnh này. Tự mở ảnh để kiểm chứng từng lỗi "
                     "được báo, và tự tìm lỗi rõ ràng mà bài nào bỏ sót.")
    lines += ["", "## Hai bài (ẩn danh)",
              "Bạn không biết model nào làm bài nào. Đừng đoán, và đừng để tên thư mục hay thứ tự ảnh hưởng.",
              "", "**Bài 1:**", *[f"- {x}" for x in look_at(ev, first)],
              "", "**Bài 2:**", *[f"- {x}" for x in look_at(ev, second)]]
    if metrics:
        lines += ["", "## Số đo tự động (máy đo — tin được, nhưng không thay cho việc tự xem)",
                  "| Chỉ số | Bài 1 | Bài 2 |", "|---|---|---|"]
        lines += [f"| {m['label']} | {m.get(first, '—')} | {m.get(second, '—')} |" for m in metrics]
    lines += ["", "## Tiêu chí (mỗi tiêu chí 1–10; 5 = tạm được, 8 = tốt, 10 = không chê được)"]
    lines += [f"- `{k}` — **{lb}** (trọng số {w}%): {hp}" for k, lb, hp, w in crit]
    lines += ["", "## Cách chấm",
              "- Tự mở file/ảnh trước khi cho điểm. Mỗi nhận xét dẫn chứng cụ thể (cảnh nào, câu nào, chủ đề nào).",
              "- Không thưởng bài dài hơn hay báo nhiều hơn chỉ vì nhiều. Bài không làm xong thì chấm theo phần đã có.",
              "- Chỉ đọc. Không sửa, không chạy lệnh, không tra web.",
              "", "## Trả lời",
              "Vài dòng nhận xét so sánh, rồi KẾT THÚC bằng đúng một khối ```json theo mẫu (thay mỗi <1–10> bằng một số nguyên):",
              "```json", json.dumps({
                  "scores": {"1": {k: "<1–10>" for k, *_ in crit}, "2": {k: "<1–10>" for k, *_ in crit}},
                  "notes": {k: "so sánh ngắn, có dẫn chứng" for k, *_ in crit},
                  "winner": "1 | 2 | hoà", "confidence": "thấp | vừa | cao",
                  "summary": "2–3 câu: vì sao bài thắng tốt hơn, điểm yếu lớn nhất của mỗi bài"}, ensure_ascii=False, indent=2),
              "```"]
    return "\n".join(lines)


def parse_verdict(text: str, task: str) -> dict:
    """Khối JSON cuối cùng trong câu trả lời của giám khảo → {scores:{"1","2"}, notes, winner: "1"|"2"|"tie", …}."""
    blocks = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text or "", re.S)
    cand = blocks[-1] if blocks else None
    if cand is None:
        i = (text or "").rfind('"scores"')
        start = (text or "").rfind("{", 0, i) if i >= 0 else -1
        cand = text[start:text.rfind("}") + 1] if start >= 0 else None
    if not cand:
        raise ValueError("Giám khảo không trả về khối JSON")
    data = json.loads(cand)
    keys = [k for k, *_ in CRITERIA[task]]
    scores = {}
    for side in ("1", "2"):
        raw = (data.get("scores") or {}).get(side) or {}
        scores[side] = {k: max(1.0, min(10.0, float(raw[k]))) for k in keys if isinstance(raw.get(k), (int, float))}
        if len(scores[side]) < len(keys):
            raise ValueError(f"Giám khảo thiếu điểm của bài {side}")
    w = str(data.get("winner") or "").strip().lower()
    winner = "1" if w.startswith("1") else "2" if w.startswith("2") else "tie"
    return {"scores": scores, "notes": {k: str(v)[:600] for k, v in (data.get("notes") or {}).items() if k in keys},
            "winner": winner, "confidence": str(data.get("confidence") or "")[:20], "summary": str(data.get("summary") or "")[:1500]}


def overall(scores: dict, task: str) -> float:
    crit = CRITERIA[task]
    return round(sum(scores.get(k, 0) * w for k, _, _, w in crit) / sum(w for *_, w in crit) * 10, 1)


def combine(ev: dict) -> dict | None:
    """Gộp các lượt chấm (đã đảo thứ tự) về bài A/B. Hai lượt chọn khác nhau → hoà, ghi rõ là giám khảo không chắc."""
    task = ev["task"]
    done = [p for p in ev["judging"] if p.get("state") == "done" and p.get("result")]
    if not done:
        return None
    per = {s: {} for s in SIDES}
    picks = []
    for p in done:
        r, order = p["result"], p["order"]
        pos = {"1": order[0], "2": order[1]}
        for k in ("1", "2"):
            for c, v in r["scores"][k].items():
                per[pos[k]].setdefault(c, []).append(v)
        picks.append(pos.get(r["winner"], "tie"))
    scores = {s: {c: round(sum(v) / len(v), 1) for c, v in per[s].items()} for s in SIDES}
    agree = len(set(picks)) == 1
    winner = picks[0] if agree else "tie"
    return {"winner": winner, "picks": picks, "agree": agree if len(picks) > 1 else None, "passes": len(done),
            "scores": scores, "overall": {s: overall(scores[s], task) for s in SIDES}}


# ------------------------------------------------------------------ đo tự động
def run_tool(ws: Path, *args: str, timeout: int = 3600) -> tuple[int, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("TELEGRAM_")}
    env["PYTHONIOENCODING"] = "utf-8"
    try:
        r = subprocess.run([sys.executable, str(ws / "tools" / args[0]), *args[1:]], cwd=str(ws), env=env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired:
        return -1, "quá thời gian"


def count_marks(text: str) -> tuple[int, int]:
    lines = (text or "").splitlines()
    return sum(1 for l in lines if l.lstrip().startswith("✗")), sum(1 for l in lines if l.lstrip().startswith("⚠"))


SENT_RE = re.compile(r"(?<=[.!?…])\s+")


def script_stats(d: Path, rate: float) -> dict:
    s = read_json(d / "script.json", {}) or {}
    scenes = s.get("scenes", [])
    sents = [x for sc in scenes for x in SENT_RE.split(re.sub(r"\[\[[\w\-]+\]\]", "", sc.get("narration", ""))) if x.strip()]
    longs = sum(1 for x in sents if len(x.split()) > 25)
    secs = sum(estimate_seconds(sc.get("narration", ""), rate) for sc in scenes)
    return {"scenes": len(scenes), "seconds": round(secs), "sources": len(s.get("sources", [])),
            "insight": sum(1 for sc in scenes if sc.get("author_insight")), "shorts": len(s.get("shorts", [])),
            "chapters": sum(1 for sc in scenes if sc.get("chapter")), "long": longs, "sentences": len(sents)}


def measure(ev: dict) -> dict:
    """Đo cả hai bài. Trả về {"table": [{label, A, B}], "A": {...}, "B": {...}} — bảng hiện cho chủ kênh và giám khảo."""
    task, inp = ev["task"], ev["input"]
    rate = float(load_channel()["voice"].get("estimate_rate", 4.2))
    raw = {}
    if task == "review-video":      # ảnh đối chiếu cho giám khảo, chụp ở bản sao trung lập
        print("▸ Chụp ảnh đối chiếu (bản sao ref)…", flush=True)
        code, out = run_tool(eval_dir(ev["id"]) / "ref", "snap.py", inp["episode"], "--review")
        print(f"  snap --review ref: mã {code}", flush=True)
    for s in SIDES:
        ws = side_dir(ev, s)
        m: dict = {}
        print(f"▸ Bài {s}", flush=True)
        if task == "suggest-topics":
            try:
                data = read_json(ws / "ideas" / "suggestions.json", {}) or {}
            except ValueError:
                data = {}
            topics = data.get("topics") or []
            m["made"] = bool(topics)
            m["topics"] = len(topics)
            totals = [t.get("total") for t in topics if isinstance(t.get("total"), (int, float))]
            m["avg_total"] = round(sum(totals) / len(totals), 1) if totals else None
            m["similar"] = sum(1 for t in topics if t.get("similar_to"))
            m["with_sources"] = sum(1 for t in topics if t.get("sources"))
        elif task == "draft-scripts":
            eps = new_episodes(ev, s)
            m["made"] = bool(eps)
            m["episodes"] = eps
            if eps:
                code, out = run_tool(ws, "check.py", eps[0])
                m["check_errors"], m["check_warnings"] = count_marks(out)
                m["check_code"] = code
                m.update(script_stats(ws / "episodes" / eps[0], rate))
        elif task == "make-video":
            d = ws / "episodes" / inp["episode"]
            s_ = read_json(d / "script.json", {}) or {}
            scenes = s_.get("scenes", [])
            m["scene_files"] = sum(1 for sc in scenes if (d / sc.get("file", f"scenes/scene_{sc['id']}.html")).exists())
            m["scenes"] = len(scenes)
            vids = list((d / "output").rglob("*.mp4")) if (d / "output").exists() else []
            m["video"] = bool(vids)
            m["made"] = m["scene_files"] > 0
            code, out = run_tool(ws, "check.py", inp["episode"])
            m["check_errors"], m["check_warnings"] = count_marks(out)
            if m["made"]:
                code, out = run_tool(ws, "snap.py", inp["episode"], "--review")
                rv = d / "build" / "snaps" / "review.md"
                m["snap_warnings"] = sum(1 for l in rv.read_text(encoding="utf-8").splitlines()
                                         if l.strip().startswith("- ⚠")) if rv.exists() else None
                run_tool(ws, "snap.py", inp["episode"], "--overview")
                run_tool(ws, "snap.py", inp["episode"], "--overview", "--portrait")
        else:
            f = ws / "episodes" / inp["episode"] / "build" / "snaps" / "review-findings.md"
            txt = f.read_text(encoding="utf-8") if f.exists() else ""
            m["made"] = bool(txt.strip())
            m["blocking"] = txt.count("[chặn]")
            m["should"] = txt.count("[nên sửa]")
            # chỉ mục "## Cảnh …" — file còn có "## Hook a — …", "## Cả tập", "## XONG"
            m["scenes_bad"] = len(re.findall(r"^##\s*Cảnh\b.*LỖI", txt, re.M))
            m["scenes_ok"] = len(re.findall(r"^##\s*Cảnh\b.*\bOK\b", txt, re.M))
        raw[s] = m
        print("  " + json.dumps(m, ensure_ascii=False), flush=True)
    return {"table": metric_table(task, raw), **raw}


def fmt_sec(v) -> str:
    return f"{int(v) // 60}:{int(v) % 60:02d}" if isinstance(v, (int, float)) else "—"


def metric_table(task: str, raw: dict) -> list[dict]:
    rows: list[tuple[str, callable]] = [("Làm ra kết quả", lambda m: "có" if m.get("made") else "KHÔNG")]
    if task == "suggest-topics":
        rows += [("Số chủ đề", lambda m: m.get("topics")), ("Điểm tự chấm trung bình /100", lambda m: m.get("avg_total")),
                 ("Chủ đề máy thấy gần trùng", lambda m: m.get("similar")), ("Chủ đề có nguồn", lambda m: m.get("with_sources"))]
    elif task == "draft-scripts":
        rows += [("check.py: lỗi / cảnh báo", lambda m: f"{m.get('check_errors', '—')} / {m.get('check_warnings', '—')}"),
                 ("Số cảnh / chương", lambda m: f"{m.get('scenes', '—')} / {m.get('chapters', '—')}"),
                 ("Thời lượng ước tính", lambda m: fmt_sec(m.get("seconds"))),
                 ("Số nguồn", lambda m: m.get("sources")), ("Cảnh góc nhìn thực tế", lambda m: m.get("insight")),
                 ("Số Short", lambda m: m.get("shorts")),
                 ("Câu > 25 từ", lambda m: f"{m.get('long', '—')} / {m.get('sentences', '—')} câu")]
    elif task == "make-video":
        rows += [("Cảnh đã viết", lambda m: f"{m.get('scene_files', '—')} / {m.get('scenes', '—')}"),
                 ("Có video render", lambda m: "có" if m.get("video") else "không"),
                 ("check.py: lỗi / cảnh báo", lambda m: f"{m.get('check_errors', '—')} / {m.get('check_warnings', '—')}"),
                 ("Cảnh báo bố cục (snap.py)", lambda m: m.get("snap_warnings"))]
    else:
        rows += [("Lỗi [chặn]", lambda m: m.get("blocking")), ("Lỗi [nên sửa]", lambda m: m.get("should")),
                 ("Cảnh ghi LỖI / OK", lambda m: f"{m.get('scenes_bad', '—')} / {m.get('scenes_ok', '—')}")]
    out = []
    for label, fn in rows:
        r = {"label": label}
        for s in SIDES:
            v = fn(raw.get(s) or {})
            r[s] = "—" if v is None else v
        out.append(r)
    return out


# ------------------------------------------------------------------ hiển thị
def file_list(ev: dict, side: str) -> list[dict]:
    """Các file đáng xem của một bài (đường dẫn tính từ thư mục lượt đánh giá) — cho trang chi tiết."""
    task, inp, ws = ev["task"], ev["input"], side_dir(ev, side)
    out = []

    def add(p: Path, label: str, kind: str) -> None:
        if p.exists():
            out.append({"path": p.relative_to(eval_dir(ev["id"])).as_posix(), "label": label, "kind": kind,
                        "mtime": p.stat().st_mtime})
    if task in ("make-video", "review-video"):
        d = ws / "episodes" / inp["episode"]
        if task == "make-video":
            add(d / "build" / "snaps" / "overview_16x9.png", "Toàn cảnh 16:9", "img")
            add(d / "build" / "snaps" / "overview_9x16.png", "Toàn cảnh 9:16", "img")
            for v in sorted((d / "output").rglob("*.mp4")) if (d / "output").exists() else []:
                add(v, "Video: " + v.relative_to(d / "output").as_posix(), "video")
            add(d / "output" / "REVIEW.md", "output/REVIEW.md", "md")
            add(d / "build" / "snaps" / "review-findings.md", "Kết quả rà soát độc lập", "md")
        else:
            add(d / "build" / "snaps" / "review-findings.md", "Danh sách lỗi tìm ra", "md")
    add(eval_dir(ev["id"]) / f"report-{side}.md", "Báo cáo cuối", "md")
    return out


def side_summary(ev: dict, side: str) -> dict:
    task, ws = ev["task"], side_dir(ev, side)
    if task == "suggest-topics":
        data = read_json(ws / "ideas" / "suggestions.json", {}) or {}
        return {"topics": [{k: t.get(k) for k in ("title", "question", "angle", "kind", "total", "scores", "score_why", "evidence", "similar_to")}
                           for t in data.get("topics") or []]}
    if task == "draft-scripts":
        eps = new_episodes(ev, side)
        if not eps:
            return {}
        d = ws / "episodes" / eps[0]
        s = read_json(d / "script.json", {}) or {}
        return {"script": {k: s.get(k) for k in ("title", "description", "audience_question", "sources", "shorts")} |
                {"scenes": [{k: sc.get(k) for k in ("id", "chapter", "narration", "visual", "author_insight")}
                            for sc in s.get("scenes", [])]},
                "notes": (d / "notes.md").read_text(encoding="utf-8")[:20000] if (d / "notes.md").exists() else ""}
    return {}


def summary(ev: dict) -> dict:
    """Bản gọn cho danh sách (không đọc file bài làm)."""
    cost = sum(float((ev["sides"][s].get("cost") or 0)) for s in SIDES) + \
        sum(float(p.get("cost") or 0) for p in ev.get("judging") or [])
    return {k: ev.get(k) for k in ("id", "task", "created", "status", "models", "judge", "verdict", "owner", "error")} | {
        "label": TASKS[ev["task"]]["label"], "input": input_short(ev), "cost": round(cost, 4),
        "sides": {s: {k: ev["sides"][s].get(k) for k in ("state", "cost", "seconds")} for s in SIDES}}


def leaderboard(evs: list[dict]) -> list[dict]:
    """Mỗi (việc, model): số lượt, thắng theo giám khảo, thắng theo chủ kênh, điểm và chi phí trung bình."""
    rows: dict[tuple, dict] = {}
    for ev in evs:
        if ev.get("status") != "done":
            continue
        v, o = ev.get("verdict") or {}, ev.get("owner") or {}
        for s in SIDES:
            m = ev["models"][s]
            r = rows.setdefault((ev["task"], m), {"task": ev["task"], "model": m, "n": 0, "judge_win": 0, "judge_tie": 0,
                                                   "owner_n": 0, "owner_win": 0, "score": [], "cost": []})
            r["n"] += 1
            if v.get("winner") == s:
                r["judge_win"] += 1
            elif v.get("winner") == "tie":
                r["judge_tie"] += 1
            if o.get("winner"):
                r["owner_n"] += 1
                r["owner_win"] += o["winner"] == s
            if (v.get("overall") or {}).get(s) is not None:
                r["score"].append(v["overall"][s])
            if ev["sides"][s].get("cost"):
                r["cost"].append(ev["sides"][s]["cost"])
    out = []
    for r in rows.values():
        r["score"] = round(sum(r["score"]) / len(r["score"]), 1) if r["score"] else None
        r["cost"] = round(sum(r["cost"]) / len(r["cost"]), 3) if r["cost"] else None
        out.append(r)
    return sorted(out, key=lambda r: (r["task"], -(r["judge_win"] + r["owner_win"]), r["model"]))


# ------------------------------------------------------------------ CLI
def main() -> None:
    ap = argparse.ArgumentParser(description="Đánh giá model — xem docstring đầu file")
    ap.add_argument("cmd", choices=["list", "metrics"])
    ap.add_argument("id", nargs="?")
    a = ap.parse_args()
    if a.cmd == "list":
        for ev in list_all():
            s = summary(ev)
            print(f"{s['id']}  {s['label']:<18} {s['status']:<9} {s['input'][:50]}")
        return
    if not a.id:
        ap.error("thiếu mã lượt đánh giá")
    ev = load(a.id)
    m = measure(ev)
    write_json(eval_dir(a.id) / "metrics.json", m)
    print("✓ Đã ghi metrics.json", flush=True)


if __name__ == "__main__":
    main()
