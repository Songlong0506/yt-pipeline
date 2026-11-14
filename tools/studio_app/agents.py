"""AI chạy việc: Claude Code hay Cursor CLI. Chọn engine và model, dựng dòng lệnh cho từng việc AI, đọc sự kiện
stream-json thành dòng nhật ký.
"""
from __future__ import annotations

from pathlib import Path
import re
import subprocess
import threading
import time

import common
from common import (check_channel, claude_bin, CLAUDE_MISSING, cursor_bin, CURSOR_MISSING, DEFAULT_CHANNEL,
    load_channel, read_json, ROOT, sha1, STATE, write_json)
import costs
import evals
import ideas
import make_progress

from . import commands, episodes, evalrun, jobs, resume


ENGINE_FILE = STATE / "studio.json"         # lựa chọn trên giao diện (công tắc "AI" trên thanh đầu trang)


AI_NAME = {"claude": "Claude", "cursor": "Cursor"}


PROMPT_DIR = STATE / "agent_prompts"        # lời giao việc cho Cursor (ghi ra file để khỏi vướng trích dẫn của cmd.exe)


MODEL_RE = re.compile(r"^[\w.:/\-\[\]]{1,80}$")


CURSOR_PREAMBLE = """# Việc giao từ Xưởng video (chạy không có người)

Bạn là Cursor Agent, được giao việc từ giao diện Xưởng video của repo này. Không có ai trả lời câu hỏi — tự chọn
phương án hợp lý nhất và nói rõ lựa chọn ở cuối.

- Luật của repo nằm trong `CLAUDE.md` — đọc và tuân thủ đầy đủ (đặc biệt: không upload/đăng, không tự chuyển
  `status` sang `approved`, không bịa dữ kiện). Lệnh đăng thật (`upload.py`, `tiktok.py` trừ `--dry-run`/`status`)
  bị chặn trong phiên này.
- Hướng dẫn nhắc tới skill `/ten-skill` → đọc file `.claude/skills/ten-skill/SKILL.md` và làm theo.
  Chỗ nào bảo giao cho subagent / công cụ Agent → tự làm phần đó ngay trong phiên này.
- Chạy lệnh ở tiền cảnh và đợi xong (render có thể mất vài chục phút). Đừng chạy nền: phiên kết thúc là lệnh nền bị dừng.
- Không đọc `.env` và `.secrets/`. Gọi Python bằng `python` (PATH đã trỏ đúng .venv).

---

"""


def engine_choice() -> dict:
    s = read_json(ENGINE_FILE, None) or {}
    return {"engine": s.get("engine") if s.get("engine") in AI_NAME else "claude",
            "cursor_model": str(s.get("cursor_model") or "")}


# Model cho từng việc AI (⚙ Cài đặt). Chỉ áp dụng khi AI là Claude Code — Cursor dùng ô model riêng trên thanh đầu trang.
# review-video là subagent bên trong /make-video: công cụ Agent của Claude Code chỉ nhận tên dòng model (opus/sonnet/…).
MODEL_TASKS = {"suggest-topics": "Đề xuất chủ đề", "draft-scripts": "Viết kịch bản", "make-video": "Dựng video",
               "review-video": "Rà soát hình ảnh (subagent trong Dựng video)"}


TASK_OF = {"claude_ideas": "suggest-topics", "claude_draft": "draft-scripts", "claude_pick": "draft-scripts",
           "claude_make": "make-video"}


KNOWN_MODELS = ["claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5", "claude-fable-5-2", "claude-opus-5",
                "claude-sonnet-5", "claude-opus-4-8", "opus", "sonnet", "haiku", "fable"]


def task_models() -> dict:
    raw = (read_json(ENGINE_FILE, None) or {}).get("models") or {}
    return {k: str(raw.get(k) or "") for k in MODEL_TASKS}


def model_for(action: str) -> str:
    return task_models().get(TASK_OF.get(action, ""), "")


def model_choices() -> list[str]:
    """Gợi ý cho ô chọn model: các model đã biết + model từng chạy trong sổ chi phí."""
    seen = list(KNOWN_MODELS)
    try:
        for e in costs.load()[-400:]:
            for m in (e.get("models") or {}):
                if m not in seen and MODEL_RE.match(m) and "haiku-4-5" not in m:
                    seen.append(m)
    except (OSError, ValueError):
        pass
    return seen


def set_task_models(data: dict) -> dict:
    s = read_json(ENGINE_FILE, None) or {}
    cur = task_models()
    for k, v in (data or {}).items():
        if k not in MODEL_TASKS:
            continue
        v = str(v or "").strip()
        if v and not MODEL_RE.match(v):
            raise ValueError(f"{MODEL_TASKS[k]}: tên model không hợp lệ (chỉ chữ, số, . - _ : / [ ])")
        if k == "review-video" and v:
            v = evals.alias_of(v) or ""
            if not v:
                raise ValueError("Rà soát hình ảnh: chọn một dòng model — opus, sonnet, haiku hoặc fable")
        cur[k] = v
    s["models"] = cur
    write_json(ENGINE_FILE, s)
    return cur


def engine_state() -> dict:
    return {**engine_choice(), "has": {"claude": bool(claude_bin()), "cursor": bool(cursor_bin())}}


def set_engine(data: dict) -> dict:
    s = {**(read_json(ENGINE_FILE, None) or {}), **engine_choice()}     # giữ cả model của từng việc
    if "engine" in data:
        if data["engine"] not in AI_NAME:
            raise ValueError("AI không hỗ trợ: " + str(data["engine"]))
        s["engine"] = data["engine"]
    if "cursor_model" in data:
        m = str(data.get("cursor_model") or "").strip()
        if m and not MODEL_RE.match(m):
            raise ValueError("Tên model không hợp lệ (chỉ chữ, số, . - _ : /)")
        s["cursor_model"] = m
    write_json(ENGINE_FILE, s)
    return engine_state()


def exe_argv(exe: str) -> list[str]:
    """Trình cài Cursor trên Windows có thể để lại .ps1 — Popen không chạy thẳng được."""
    if exe.lower().endswith(".ps1"):
        return ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", exe]
    return [exe]


_MODELS_CACHE: dict = {"at": 0.0, "models": []}


_MODELS_LOCK = threading.Lock()


def cursor_models() -> list[dict]:
    """Danh sách model của Cursor CLI, lưu tạm 10 phút (lệnh mất vài giây — tải lại trang không phải chờ lại)."""
    with _MODELS_LOCK:
        if _MODELS_CACHE["models"] and time.time() - _MODELS_CACHE["at"] < 600:
            return _MODELS_CACHE["models"]
        models = _list_cursor_models()
        if models:
            _MODELS_CACHE.update(at=time.time(), models=models)
        return models


def _list_cursor_models() -> list[dict]:
    """`agent --list-models` — gợi ý cho ô chọn model. Lỗi → danh sách rỗng."""
    exe = cursor_bin()
    if not exe:
        return []
    try:
        r = subprocess.run(exe_argv(exe) + ["--list-models"], cwd=str(ROOT), env=commands.child_env(), capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=60,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired):
        return []
    out = []
    for line in re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", r.stdout or "").splitlines():
        line = line.strip().lstrip("-*• ").strip()
        mid = line.split()[0] if line else ""
        if mid and not line.endswith(":") and MODEL_RE.match(mid) and any(c.isdigit() or c == "-" for c in mid):
            out.append({"id": mid, "label": line[:120]})
    return out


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


def cursor_cmd(prompt: str, resume: str | None = None) -> list[str]:
    """Cursor CLI ở chế độ không tương tác. --force: không có ai bấm cho phép lệnh shell — việc đăng thật đã bị chặn
    bằng biến môi trường (child_env), đọc .env/.secrets bị chặn trong .cursor/cli.json."""
    exe = cursor_bin()
    if not exe:
        raise ValueError(CURSOR_MISSING)
    PROMPT_DIR.mkdir(parents=True, exist_ok=True)
    for old in PROMPT_DIR.glob("*.md"):
        try:
            if time.time() - old.stat().st_mtime > 14 * 86400:
                old.unlink()
        except OSError:
            pass
    f = PROMPT_DIR / f"{time.strftime('%Y%m%d-%H%M%S')}-{sha1(prompt)[:8]}.md"
    f.write_text(CURSOR_PREAMBLE + prompt, encoding="utf-8")
    cmd = exe_argv(exe) + ["-p", "--output-format", "stream-json", "--force", "--trust", "--workspace", str(ROOT)]
    model = engine_choice()["cursor_model"]
    if model:
        cmd += ["--model", model]
    if resume:
        cmd += ["--resume", resume]
    # đối số chỉ có chữ ASCII, không dấu ngoặc kép — đi qua cmd.exe (.cmd) vẫn nguyên vẹn
    return cmd + [f"Read the file {f.relative_to(ROOT).as_posix()} and carry out the task it describes. "
                  "Follow the repo rules in CLAUDE.md. Reply in Vietnamese."]


def cursor_skill_prompt(skill: str, args: str) -> str:
    first = args.split()[0] if args.split() else ""
    return (f"Việc cần làm: chạy skill `/{skill}` với tham số: {args}\n\n"
            f"Đọc toàn bộ `.claude/skills/{skill}/SKILL.md` rồi làm theo từng bước. Trong file đó `$ARGUMENTS` là "
            f"phần tham số ở trên, `$0` là `{first}`.\n")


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
    if task_models()["review-video"]:
        line += " review-model=" + task_models()["review-video"]
    return claude_base() + (["--model", model] if model else []) + [line]


def agent_cmd(action: str, ep: str | None, opts: dict) -> tuple[str, list[str], str | None, str, dict]:
    """(nhãn, lệnh, lời nhắn qua stdin, engine, thêm) cho một việc AI — chạy bằng AI đang chọn trên giao diện.
    thêm = {"cwd": thư mục chạy (mặc định repo), "model": model đã chọn, "eval": việc này thuộc lượt đánh giá nào}."""
    if action == "claude_resume":           # tiếp tục phiên bằng đúng AI, model và thư mục đã chạy nó (không đổi theo công tắc)
        e = resume.resume_entry(str(opts.get("key", "")))
        engine = e.get("engine") if e.get("engine") in AI_NAME else "claude"
        why = f"hết giới hạn phiên {AI_NAME[engine]}" if e.get("limit") else "bị dừng giữa chừng"
        prompt = (f"Phiên làm việc này đã {why} trước khi xong việc. Làm tiếp đúng việc đang dở, không làm lại phần đã xong. "
                  "Trước khi đi tiếp, kiểm tra lại bước cuối cùng có thể chưa hoàn tất (vd file vừa viết nhưng chưa soát, "
                  "lệnh chưa chạy xong). Vẫn không có người trả lời câu hỏi — tự chọn phương án hợp lý và nói rõ ở cuối.")
        label = "↻ Tiếp tục: " + e["label"]
        extra = {"cwd": Path(e["cwd"]) if e.get("cwd") else None, "model": e.get("model") or "", "eval": e.get("eval"),
                 "phase": e.get("phase")}
        if (e.get("phase") and engine == "claude" and e.get("action") == "claude_make" and e.get("episode")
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
        if engine == "cursor":
            return label, cursor_cmd(prompt, e["session_id"]), None, engine, extra
        model = ["--model", extra["model"]] if extra["model"] else []
        return label, claude_base() + model + ["--resume", e["session_id"]], prompt, engine, extra
    if action in jobs.EVAL_ACTIONS:
        return evalrun.eval_cmd(action, opts)
    engine = engine_choice()["engine"]
    rest, skill, text, argv = ai_task(action, ep, opts)
    label = AI_NAME[engine] + rest
    if engine == "cursor":
        return label, cursor_cmd(cursor_skill_prompt(skill, text) if skill else text), None, engine, {}
    model = model_for(action)
    base = claude_base() + (["--model", model] if model else [])
    extra = {"model": model}
    if not skill:
        return label, base, text, engine, extra
    if action == "claude_make":     # dựng video: ba giai đoạn, mỗi giai đoạn một phiên mới (start_job chạy nối tiếp)
        return label, make_cmd(text, make_progress.PHASES[0], model), None, engine, {**extra, "phase": make_progress.PHASES[0]}
    line = f"/{skill} {text}".strip()
    return (label, base + [line], None, engine, extra) if argv else (label, base, line, engine, extra)


def cursor_tool(tc: dict) -> str:
    """Cursor: {"shellToolCall": {"args": {"command": …}}} / {"readToolCall": {"args": {"path": …}}} / {"function": {…}}."""
    for k, v in (tc or {}).items():
        if not isinstance(v, dict):
            continue
        if k == "function":
            return f"🔧 {v.get('name')}: {str(v.get('arguments') or '')[:200]}"
        a = v.get("args") or {}
        arg = a.get("command") or a.get("path") or a.get("pattern") or a.get("globPattern") or a.get("url") \
            or a.get("query") or a.get("searchTerm") or ""
        return f"🔧 {k.removesuffix('ToolCall')}: {str(arg)[:200]}"
    return ""


def describe_event(ev: dict, ai: str = "Claude") -> list[str]:
    """Rút gọn một dòng stream-json (Claude Code hoặc Cursor — cùng khung sự kiện) thành vài dòng log dễ đọc."""
    t = ev.get("type")
    out = []
    if t == "tool_call":
        if ev.get("subtype") == "started" and (line := cursor_tool(ev.get("tool_call"))):
            out.append(line)
    elif t == "assistant":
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
