"""AI chạy việc: Claude Code CLI. Chọn model, dựng dòng lệnh cho từng việc AI, đọc sự kiện stream-json thành dòng
nhật ký.
"""
from __future__ import annotations

from pathlib import Path
import re
import time

import ai_models
import common
from common import (check_channel, claude_bin, CLAUDE_MISSING, DEFAULT_CHANNEL, load_channel, read_json, STATE,
    write_json)
import ideas
import make_progress

from . import episodes, evalrun, jobs, resume


ENGINE_FILE = STATE / "studio.json"         # model cho từng việc AI (⚙ Cài đặt)


MODEL_RE = re.compile(r"^[\w.:/\-\[\]@]{1,80}$")


# Model cho từng việc AI (⚙ Cài đặt). Mỗi việc luôn chạy bằng một model cụ thể trong danh sách 🤖 AI Models
# (tools/ai_models.py) — không còn "mặc định của Claude Code" (model đó tuỳ máy/tài khoản và có thể tự đổi).
# review-video là subagent bên trong /make-video: công cụ Agent của Claude Code chỉ nhận tên dòng model (opus/sonnet/…).
MODEL_TASKS = {"suggest-topics": "Đề xuất chủ đề", "draft-scripts": "Viết kịch bản", "make-video": "Dựng video",
               "review-video": "Rà soát hình ảnh (subagent trong Dựng video)", "ask": "Yêu cầu tự do"}
# việc phải xem ảnh chụp cảnh → model phải đọc được ảnh
VISION_TASKS = ("make-video", "review-video")
# chưa chọn → tạm dùng model đầu tiên còn bật thuộc dòng này (review-video: theo model của Dựng video)
FALLBACK_FAMILY = {"suggest-topics": "opus", "draft-scripts": "opus", "make-video": "opus", "ask": "opus"}


TASK_OF = {"claude_ideas": "suggest-topics", "claude_draft": "draft-scripts", "claude_pick": "draft-scripts",
           "claude_make": "make-video", "claude_ask": "ask"}


def stored_models() -> dict:
    """Đúng những gì đã lưu trong state/studio.json (có thể trống hoặc là giá trị cũ như "opus")."""
    raw = (read_json(ENGINE_FILE, None) or {}).get("models") or {}
    return {k: str(raw.get(k) or "") for k in MODEL_TASKS}


def eligible(task: str, m: dict) -> str:
    """"" = model dùng được cho việc này; ngược lại là lý do không dùng được."""
    if not m["active"]:
        return "đang tắt"
    if task in VISION_TASKS and not m["vision"]:
        return "không đọc được ảnh"
    if task == "review-video" and not m["family"]:
        return "không thuộc dòng opus/sonnet/haiku/fable (subagent chỉ nhận tên dòng)"
    return ""


def _match(task: str, value: str, models: list[dict]) -> str:
    """Giá trị đã lưu → id một model dùng được trong danh sách ("" = không khớp). Giá trị cũ dạng tên dòng
    ("opus", "sonnet"…) khớp với model đầu tiên của dòng đó."""
    ok = [m for m in models if not eligible(task, m)]
    if any(m["id"] == value for m in ok):
        return value
    fam = value.lower() if value.lower() in ai_models.FAMILIES else ""
    return next((m["id"] for m in ok if fam and m["family"] == fam), "")


def task_models_info() -> dict:
    """{việc: {"model": id sẽ chạy, "stored": giá trị đã lưu, "note": vì sao khác (chưa chọn / model đã xoá…)}}."""
    models, raw, out = ai_models.load(), stored_models(), {}
    for k in MODEL_TASKS:
        if k == "review-video":
            continue
        out[k] = _info(k, raw[k], models, FALLBACK_FAMILY[k])
    mk = get_model(out["make-video"]["model"])
    out["review-video"] = _info("review-video", raw["review-video"], models, (mk or {}).get("family") or "sonnet")
    return {k: out[k] for k in MODEL_TASKS}


def _info(task: str, value: str, models: list[dict], fam: str) -> dict:
    got = _match(task, value, models) if value else ""
    note = ""
    if not got:
        ok = [m for m in models if not eligible(task, m)]
        got = next((m["id"] for m in ok if m["family"] == fam), "") or next((m["id"] for m in ok), "")
        note = ("chưa chọn" if not value else f"'{value}' không còn trong danh sách hoặc không dùng được")
        note += f" — đang tạm dùng {got}" if got else " — chưa có model nào dùng được, thêm ở 🤖 AI Models"
    elif got != value:
        note = f"giá trị cũ '{value}' → {got}"
    return {"model": got, "stored": value, "note": note}


def get_model(mid: str) -> dict | None:
    return ai_models.get(mid) if mid else None


def task_models() -> dict:
    """Model sẽ chạy cho từng việc — luôn là một id cụ thể (hoặc "" khi danh sách không còn model nào dùng được)."""
    return {k: v["model"] for k, v in task_models_info().items()}


def model_for(action: str) -> str:
    task = TASK_OF.get(action, "")
    if not task:
        return ""
    mid = task_models()[task]
    if not mid:
        raise ValueError(f"Chưa có model nào dùng được cho việc \"{MODEL_TASKS[task]}\" — thêm hoặc bật một model "
                         "ở 🤖 AI Models rồi chọn trong ⚙ Cài đặt")
    return mid


def review_family() -> str:
    """Dòng model cho subagent rà soát — chỉ khi Dựng video chạy bằng gói Claude Code (endpoint riêng: subagent dùng
    chính model của endpoint, xem ai_models.runner_env)."""
    return ai_models.family_of(task_models()["review-video"]) or ""


def model_choices() -> list[str]:
    """Các model đang bật trong 🤖 AI Models (ô chọn model của 🧪 Đánh giá)."""
    return [m["id"] for m in ai_models.active()]


def check_model(mid: str, what: str = "Model") -> str:
    """Model phải có trong danh sách 🤖 AI Models và đang bật."""
    mid = str(mid or "").strip()
    m = get_model(mid)
    if not m:
        raise ValueError(f"{what}: '{mid}' không có trong 🤖 AI Models — thêm model ở đó trước")
    if not m["active"]:
        raise ValueError(f"{what}: model '{mid}' đang tắt (🤖 AI Models)")
    return mid


def set_task_models(data: dict) -> dict:
    s = read_json(ENGINE_FILE, None) or {}
    cur = stored_models()
    models = ai_models.load()
    for k, v in (data or {}).items():
        if k not in MODEL_TASKS:
            continue
        v = str(v or "").strip()
        if not v:
            raise ValueError(f"{MODEL_TASKS[k]}: chọn một model")
        m = next((x for x in models if x["id"] == v), None)
        if not m:
            raise ValueError(f"{MODEL_TASKS[k]}: '{v}' không có trong 🤖 AI Models")
        why = eligible(k, m)
        if why:
            raise ValueError(f"{MODEL_TASKS[k]}: {v} {why}")
        cur[k] = v
    s["models"] = cur
    write_json(ENGINE_FILE, s)
    return cur


def models_in_use() -> dict:
    """{id model: [tên việc đang dùng nó]} — cho trang 🤖 AI Models."""
    out: dict = {}
    for k, mid in task_models().items():
        if mid:
            out.setdefault(mid, []).append(MODEL_TASKS[k].split(" (")[0])
    return out


def engine_state() -> dict:
    """Chip "AI" trên thanh đầu trang: Claude Code đã cài chưa."""
    return {"engine": "claude", "has": {"claude": bool(claude_bin())}}


def ai_task(action: str, ep: str | None, opts: dict) -> tuple[str, str | None, str, bool]:
    """Việc của một nút AI: (nhãn sau tên AI, skill hoặc None, tham số skill / lời nhắn, Claude nhận qua đối số dòng lệnh?)."""
    if action == "claude_draft":
        n = max(1, min(int(opts.get("n") or 3), 6))
        return f" viết nháp {n} kịch bản", "draft-scripts", str(n), True
    if action == "claude_ideas":
        hint = " ".join(str(opts.get("hint", "")).split())[:300]
        return " đề xuất 10 chủ đề", "suggest-topics", f"10 {hint}".strip(), False
    if action == "claude_pick":
        t = opts.get("topic") or {}
        if not t.get("title"):
            raise ValueError("Chọn chủ đề trong mục Ý tưởng")
        return " viết nháp: " + t["title"][:60], "draft-scripts", ideas.draft_prompt(t), False
    if action == "claude_make":
        if not ep:
            raise ValueError("Chưa chọn tập")
        return f" dựng video {ep}", "make-video", ep, True
    if action == "claude_ask":
        msg = str(opts.get("message", "")).strip()
        if not msg:
            raise ValueError("Nhập yêu cầu cho AI")
        where = f"Tập đang làm: episodes/{ep}/. " if ep else ""
        try:
            cid = episodes.ep_channel(episodes.ep_dir(ep)) if ep else check_channel(opts.get("channel"))
        except ValueError:
            cid = DEFAULT_CHANNEL
        if len(common.channel_ids()) > 1:
            where += (f"Kênh: {load_channel(cid)['channel'].get('name') or cid} (mã {cid}) — cấu hình và đường dẫn của "
                      f"kênh: `python tools/channels.py show --channel {cid}`. ")
        prompt = (f"{where}Yêu cầu của chủ kênh (gửi từ giao diện Xưởng video, không có người trả lời câu hỏi — "
                  f"tự chọn phương án hợp lý và nói rõ ở cuối):\n\n{msg}")
        return ": " + msg[:60], None, prompt, False           # lời nhắn qua stdin để tránh lỗi trích dẫn của cmd.exe
    raise ValueError(f"Lệnh không hỗ trợ: {action}")


def claude_base() -> list[str]:
    exe = claude_bin()
    if not exe:
        raise ValueError(CLAUDE_MISSING)
    # Ở chế độ -p, hết lượt là tiến trình thoát: việc chạy nền/hẹn giờ thức dậy sẽ bị giết giữa chừng.
    # --disallowedTools nhận nhiều giá trị nên phải đứng trước một cờ khác, không thì nuốt mất lời nhắn.
    return [exe, "--disallowedTools", "ScheduleWakeup", "-p", "--permission-mode", "acceptEdits",
            "--output-format", "stream-json", "--verbose"]


def judge_base() -> list[str]:
    """Giám khảo chỉ được đọc: không sửa file, không chạy lệnh, không tra web, không gọi subagent."""
    exe = claude_bin()
    if not exe:
        raise ValueError(CLAUDE_MISSING)
    return [exe, "--disallowedTools", "ScheduleWakeup", "Bash", "PowerShell", "Edit", "Write", "MultiEdit", "NotebookEdit",
            "WebFetch", "WebSearch", "Agent", "Task", "-p", "--output-format", "stream-json", "--verbose"]


RESUME_WARM = 50 * 60    # giây: bộ nhớ đệm lời nhắc của Claude sống 1 giờ — ngắt lâu hơn thì --resume phải nạp lại cả phiên


def make_cmd(ep: str, phase: str, model: str = "", cont: bool = False) -> list[str]:
    """Một giai đoạn của /make-video, chạy trong phiên Claude mới (cont: làm tiếp giai đoạn đang dở theo sổ tay)."""
    line = f"/make-video {ep} phase={phase}" + (" tiếp-tục" if cont else "")
    m = get_model(model)
    if (not m or m["runner"] == "claude-code") and review_family():
        line += " review-model=" + review_family()
    return claude_base() + (["--model", model] if model else []) + [line]


def agent_cmd(action: str, ep: str | None, opts: dict) -> tuple[str, list[str], str | None, str, dict]:
    """(nhãn, lệnh, lời nhắn qua stdin, engine, thêm) cho một việc AI — chạy bằng Claude Code.
    thêm = {"cwd": thư mục chạy (mặc định repo), "model": model đã chọn, "eval": việc này thuộc lượt đánh giá nào}."""
    if action == "claude_resume":           # tiếp tục phiên bằng đúng model và thư mục đã chạy nó
        e = resume.resume_entry(str(opts.get("key", "")))
        if e.get("engine", "claude") != "claude":
            raise ValueError("Phiên này chạy bằng AI khác (Cursor) — Xưởng video chỉ còn chạy Claude Code. Bấm Bỏ qua.")
        engine = "claude"
        why = "hết giới hạn phiên Claude" if e.get("limit") else "bị dừng giữa chừng"
        prompt = (f"Phiên làm việc này đã {why} trước khi xong việc. Làm tiếp đúng việc đang dở, không làm lại phần đã xong. "
                  "Trước khi đi tiếp, kiểm tra lại bước cuối cùng có thể chưa hoàn tất (vd file vừa viết nhưng chưa soát, "
                  "lệnh chưa chạy xong). Vẫn không có người trả lời câu hỏi — tự chọn phương án hợp lý và nói rõ ở cuối.")
        label = "↻ Tiếp tục: " + e["label"]
        extra = {"cwd": Path(e["cwd"]) if e.get("cwd") else None, "model": e.get("model") or "", "eval": e.get("eval"),
                 "phase": e.get("phase")}
        if (e.get("phase") and e.get("action") == "claude_make" and e.get("episode")
                and (not e.get("session_id") or time.time() - float(e.get("ended") or 0) > RESUME_WARM)):
            # Phiên dựng video đã nguội (thường là chờ hạn mức reset): --resume sẽ ghi lại toàn bộ ngữ cảnh với giá đắt.
            # Mở phiên mới cho đúng giai đoạn đang dở — skill đọc build/PROGRESS.md và bỏ qua phần đã xong.
            return label, make_cmd(e["episode"], e["phase"], extra["model"], cont=True), None, engine, {**extra, "fresh": True}
        if not e.get("session_id"):
            raise ValueError("Không còn phiên nào để tiếp tục")
        if extra["eval"] and evalrun.eval_task(extra["eval"]["id"], active=True) is None:
            raise ValueError("Lượt đánh giá của phiên này đã dừng hoặc đã xong")
        if extra["cwd"] and not extra["cwd"].is_dir():
            raise ValueError("Thư mục của phiên này không còn (lượt đánh giá đã bị xoá?)")
        model = ["--model", extra["model"]] if extra["model"] else []
        return label, claude_base() + model + ["--resume", e["session_id"]], prompt, engine, extra
    if action in jobs.EVAL_ACTIONS:
        return evalrun.eval_cmd(action, opts)
    engine = "claude"
    rest, skill, text, argv = ai_task(action, ep, opts)
    label = "Claude" + rest
    model = model_for(action)
    base = claude_base() + (["--model", model] if model else [])
    extra = {"model": model}
    if not skill:
        return label, base, text, engine, extra
    if action == "claude_make":     # dựng video: ba giai đoạn, mỗi giai đoạn một phiên mới (start_job chạy nối tiếp)
        return label, make_cmd(text, make_progress.PHASES[0], model), None, engine, {**extra, "phase": make_progress.PHASES[0]}
    line = f"/{skill} {text}".strip()
    return (label, base + [line], None, engine, extra) if argv else (label, base, line, engine, extra)


def describe_event(ev: dict, ai: str = "Claude") -> list[str]:
    """Rút gọn một dòng stream-json của Claude Code thành vài dòng log dễ đọc."""
    t = ev.get("type")
    out = []
    if t == "assistant":
        for c in (ev.get("message") or {}).get("content", []):
            if c.get("type") == "text" and c.get("text", "").strip():
                out.append("💬 " + c["text"].strip())
            elif c.get("type") == "tool_use":
                inp = c.get("input") or {}
                arg = inp.get("command") or inp.get("file_path") or inp.get("pattern") or inp.get("url") or inp.get("query") or ""
                out.append(f"🔧 {c.get('name')}: {str(arg)[:200]}")
    elif t == "result":
        if ev.get("is_error"):
            out.append(f"✗ {ai} dừng với lỗi: " + str(ev.get("result") or ev.get("subtype")))
        else:
            out.append(f"✓ {ai} xong" + (f" · {ev.get('num_turns')} lượt" if ev.get("num_turns") else ""))
        denied = ev.get("permission_denials") or []
        if denied:
            out.append(f"⚠ {len(denied)} thao tác bị chặn vì cần bạn cho phép (vd upload) — làm tiếp trong khung chat Claude")
    elif t == "system" and ev.get("subtype") == "init":
        out.append(f"▸ {ai} bắt đầu phiên làm việc" + (f" · model {ev['model']}" if ev.get("model") else ""))
    return out
