"""Xưởng video — giao diện web chạy trên máy để thao tác cả quy trình bằng chuột.

    python tools/studio.py                # mở http://127.0.0.1:8770
    python tools/studio.py --port 8770 --no-open

Làm được: xem danh sách tập, sửa kịch bản, duyệt, chạy check/voice/render/thumb/snap, xem video + ảnh,
xem thử cảnh (như serve.py), nhờ Claude đề xuất chủ đề có chấm điểm rồi chọn một chủ đề để viết nháp,
nhờ Claude Code viết nháp / dựng video / sửa theo yêu cầu, xem chi phí của từng việc (sổ state/costs.jsonl).
KHÔNG đăng YouTube từ đây — đăng bằng /publish trong khung chat Claude (có bước xác nhận).
Chỉ nghe trên 127.0.0.1; mọi lệnh POST cần mã phiên nhúng trong trang.
"""
from __future__ import annotations

import argparse
import http.server
import json
import mimetypes
import os
import secrets
import shutil
import socketserver
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

import costs
import ideas
from common import EPISODES, ROOT, estimate_seconds, load_channel, read_json, sha1, strip_marks, write_json

TOKEN = secrets.token_hex(16)
PAGE = Path(__file__).with_name("studio.html")
PY = sys.executable
BLOCKED = (".env", ".secrets", ".git", ".venv")
EDITABLE = {"draft", "approved", "rendered"}
# chuyển trạng thái chủ kênh được bấm trong giao diện (scheduled/published chỉ do /publish đặt)
TRANSITIONS = {("draft", "approved"), ("approved", "draft"), ("rendered", "approved")}

mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("video/mp4", ".mp4")


# ------------------------------------------------------------------ dữ liệu tập
def ep_dir(name: str) -> Path:
    d = (EPISODES / name).resolve()
    if d.parent != EPISODES.resolve() or not (d / "script.json").exists():
        raise ValueError(f"Không có tập '{name}'")
    return d


def narration_hash(script: dict) -> str:
    # giống Episode.narration_hash() trong common.py
    items = [(str(s["id"]), s.get("narration", "")) for s in script.get("scenes", [])]
    for sh in script.get("shorts", []):
        items.append((f"hook_{sh['id']}", sh.get("hook_narration") or strip_marks(sh.get("hook", ""))))
    return sha1(json.dumps(items, ensure_ascii=False))


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def summary(d: Path, rate: float) -> dict:
    s = read_json(d / "script.json", {})
    scenes = s.get("scenes", [])
    timing = read_json(d / "build" / "timing.json")
    todo = sum(1 for sc in scenes if "TODO" in sc.get("narration", ""))
    return {
        "dir": d.name, "slug": s.get("slug", d.name), "title": s.get("title", ""), "status": s.get("status", "draft"),
        "scenes": len(scenes), "shorts": len(s.get("shorts", [])), "todo": todo,
        "est": round(sum(estimate_seconds(sc.get("narration", ""), rate) for sc in scenes), 1),
        "voice": None if not timing else ("stale" if timing.get("script_hash") != narration_hash(s) else timing.get("backend")),
        "rendered": (d / "output" / "manifest.json").exists(),
        "mtime": (d / "script.json").stat().st_mtime,
    }


def detail(d: Path, rate: float) -> dict:
    s = read_json(d / "script.json", {})
    out = d / "output"
    snaps = d / "build" / "snaps"
    timing = read_json(d / "build" / "timing.json") or {}
    files = lambda folder, pat: [  # noqa: E731
        {"path": rel(f), "name": f.name, "mtime": f.stat().st_mtime}
        for f in sorted(folder.glob(pat), key=lambda f: f.name)] if folder.exists() else []
    scene_files = {}
    for sc in s.get("scenes", []):
        f = d / sc.get("file", f"scenes/scene_{sc['id']}.html")
        scene_files[str(sc["id"])] = rel(f) if f.exists() else None
    return {
        "summary": summary(d, rate), "script": s,
        "durations": {k: v.get("duration") for k, v in (timing.get("items") or {}).items()},
        "videos": files(out, "*.mp4") + files(out / "preview", "*.mp4"),
        "thumbs": files(out, "*.png"),
        "snaps": sorted(files(snaps, "*.png"), key=lambda f: -f["mtime"]),
        "scene_files": scene_files,
        "manifest": read_json(out / "manifest.json"),
        "published": read_json(d / "published.json"),
        "cost": costs.episode_cost(costs.load(), d.name),
        "notes": (d / "notes.md").read_text(encoding="utf-8") if (d / "notes.md").exists() else "",
    }


def save_script(d: Path, new: dict) -> None:
    cur = read_json(d / "script.json", {})
    if cur.get("status", "draft") not in EDITABLE:
        raise ValueError("Tập đã hẹn đăng/đã đăng — không sửa kịch bản ở đây nữa.")
    if not isinstance(new, dict) or not isinstance(new.get("scenes"), list):
        raise ValueError("Dữ liệu kịch bản không hợp lệ")
    ids = [str(sc.get("id", "")) for sc in new["scenes"]]
    if not all(ids) or len(set(ids)) != len(ids):
        raise ValueError("Mỗi cảnh cần một id riêng, không trùng")
    new["slug"] = cur.get("slug", d.name)
    new["status"] = cur.get("status", "draft")      # đổi trạng thái chỉ qua nút Duyệt
    write_json(d / "script.json", new)


def set_status(d: Path, to: str) -> None:
    s = read_json(d / "script.json", {})
    frm = s.get("status", "draft")
    if (frm, to) not in TRANSITIONS:
        raise ValueError(f"Không chuyển được từ '{frm}' sang '{to}' trong giao diện")
    if to == "approved":
        ins = [sc for sc in s.get("scenes", []) if sc.get("author_insight")]
        if not ins:
            raise ValueError("Cần ít nhất một cảnh '★ Góc nhìn thực tế' (author_insight) trước khi duyệt — tick ô này ở cảnh "
                             "nêu sai lầm hay gặp/mẹo áp dụng, hoặc nhờ Claude viết thêm một cảnh như vậy")
        if any("TODO" in sc.get("narration", "") for sc in s.get("scenes", [])):
            raise ValueError("Còn TODO trong lời đọc — viết xong phần của bạn rồi mới duyệt")
    s["status"] = to
    write_json(d / "script.json", s)


# ------------------------------------------------------------------ chạy lệnh nền
class Job:
    def __init__(self, jid: int, label: str, episode: str | None, action: str = ""):
        self.id, self.label, self.episode, self.action = jid, label, episode, action
        self.lines: list[str] = []
        self.code: int | None = None
        self.proc: subprocess.Popen | None = None
        self.started = time.time()
        self.meter = costs.Meter() if action.startswith("claude_") else None
        self.before: set[str] = set()     # các tập có sẵn trước khi chạy — để biết việc viết nháp tạo ra tập nào

    def add(self, line: str) -> None:
        self.lines.append(line.rstrip("\r\n"))

    def info(self, n0: int = 0) -> dict:
        return {"id": self.id, "label": self.label, "episode": self.episode, "action": self.action, "code": self.code,
                "running": self.code is None, "lines": self.lines[n0:], "n": len(self.lines),
                "elapsed": round(time.time() - self.started), "cost": self.meter.info() if self.meter else None}

    def record_cost(self, code: int) -> None:
        if self.action in ("claude_draft", "claude_pick"):
            eps = sorted(costs.episode_dirs() - self.before)
        else:
            eps = [self.episode] if self.episode else []
        m = self.meter
        costs.record({"kind": costs.kind_of(self.action), "action": self.action, "label": self.label, "episodes": eps,
                      "cost_usd": (None if m.cost is None else round(m.cost, 4)) if m else 0.0,
                      "tokens": m.tokens if m else {}, "models": m.models if m else {}, "turns": m.turns if m else 0,
                      "seconds": round(time.time() - self.started), "code": code, "source": "studio",
                      "session": m.session if m else ""})


JOBS: dict[int, Job] = {}
LOCK = threading.Lock()


def running_job() -> Job | None:
    return next((j for j in JOBS.values() if j.code is None), None)


def child_env() -> dict:
    env = dict(os.environ)
    # để Claude (và mọi lệnh con) gọi `python` là đúng Python của .venv đang chạy giao diện
    env["PATH"] = str(Path(PY).parent) + os.pathsep + env.get("PATH", "")
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUNBUFFERED"] = "1"
    return env


def tool_cmd(action: str, ep: str | None, opts: dict) -> tuple[str, list[str]]:
    def t(name: str, *a: str) -> list[str]:
        return [PY, str(ROOT / "tools" / name), *a]

    def need() -> str:
        if not ep:
            raise ValueError("Chưa chọn tập")
        return ep

    if action == "doctor":
        return "Kiểm tra môi trường", t("doctor.py")
    if action == "check":
        return "Kiểm tra kịch bản", t("check.py", need())
    if action == "voice":
        return "Tạo giọng đọc", t("voice.py", need(), *(["--force"] if opts.get("force") else []))
    if action == "record_sheet":
        return "Tạo kịch bản thu âm", t("voice.py", need(), "--record-sheet")
    if action == "render_preview":
        return "Render xem nhanh", t("render.py", need(), "--preview")
    if action == "render_full":
        return "Render bản cuối", t("render.py", need())
    if action == "render_scenes":
        ids = ",".join(x for x in str(opts.get("scenes", "")).replace(" ", "").split(",") if x.isalnum())
        if not ids:
            raise ValueError("Nhập id cảnh, vd 03,05")
        return f"Render cảnh {ids}", t("render.py", need(), "--scenes", ids, *(["--portrait"] if opts.get("portrait") else []))
    if action == "thumb":
        return "Tạo thumbnail", t("thumb.py", need())
    if action == "overview":
        return "Ảnh tổng quan" + (" (dọc)" if opts.get("portrait") else ""), \
            t("snap.py", need(), "--overview", *(["--portrait"] if opts.get("portrait") else []))
    if action == "snap_video":
        name = Path(str(opts.get("video", ""))).name
        sub = "preview/" if opts.get("preview") else ""
        return "Ảnh kiểm tra video", t("snap.py", need(), "--video", f"output/{sub}{name}")
    raise ValueError(f"Lệnh không hỗ trợ: {action}")


def claude_cmd(action: str, ep: str | None, opts: dict) -> tuple[str, list[str], str | None]:
    exe = shutil.which("claude")
    if not exe:
        raise ValueError("Không thấy Claude Code CLI (lệnh `claude`) trong PATH")
    base = [exe, "-p", "--permission-mode", "acceptEdits", "--output-format", "stream-json", "--verbose"]
    if action == "claude_draft":
        n = int(opts.get("n") or 3)
        return f"Claude viết nháp {n} kịch bản", base + [f"/draft-scripts {max(1, min(n, 6))}"], None
    if action == "claude_ideas":
        hint = " ".join(str(opts.get("hint", "")).split())[:300]
        return "Claude đề xuất 10 chủ đề", base, f"/suggest-topics 10 {hint}".strip()
    if action == "claude_pick":
        t = opts.get("topic") or {}
        if not t.get("title"):
            raise ValueError("Chọn chủ đề trong mục Ý tưởng")
        return "Claude viết nháp: " + t["title"][:60], base, "/draft-scripts " + ideas.draft_prompt(t)
    if action == "claude_make":
        if not ep:
            raise ValueError("Chưa chọn tập")
        return f"Claude dựng video {ep}", base + [f"/make-video {ep}"], None
    if action == "claude_ask":
        msg = str(opts.get("message", "")).strip()
        if not msg:
            raise ValueError("Nhập yêu cầu cho Claude")
        where = f"Tập đang làm: episodes/{ep}/. " if ep else ""
        prompt = (f"{where}Yêu cầu của chủ kênh (gửi từ giao diện Xưởng video, không có người trả lời câu hỏi — "
                  f"tự chọn phương án hợp lý và nói rõ ở cuối):\n\n{msg}")
        return "Claude: " + msg[:60], base, prompt          # lời nhắn qua stdin để tránh lỗi trích dẫn của cmd.exe
    raise ValueError(f"Lệnh không hỗ trợ: {action}")


def cost_line(m: costs.Meter, seconds: float) -> str:
    rate = costs.settings()["usd_to_vnd"]
    return f"💰 Chi phí: {costs.money(m.cost, rate)} · {costs.tokens_str(sum(m.tokens.values()))} · {costs.duration(seconds)}"


def describe_event(ev: dict) -> list[str]:
    """Rút gọn một dòng stream-json của Claude thành vài dòng log dễ đọc."""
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
            out.append("✗ Claude dừng với lỗi: " + str(ev.get("result") or ev.get("subtype")))
        else:
            out.append("✓ Claude xong" + (f" · {ev.get('num_turns')} lượt" if ev.get("num_turns") else ""))
        denied = ev.get("permission_denials") or []
        if denied:
            out.append(f"⚠ {len(denied)} thao tác bị chặn vì cần bạn cho phép (vd upload) — làm tiếp trong khung chat Claude")
    elif t == "system" and ev.get("subtype") == "init":
        out.append("▸ Claude bắt đầu phiên làm việc")
    return out


def start_job(action: str, ep: str | None, opts: dict) -> Job:
    if ep:
        ep_dir(ep)
    is_claude = action.startswith("claude_")
    if is_claude:
        label, cmd, stdin_text = claude_cmd(action, ep, opts)
    else:
        (label, cmd), stdin_text = tool_cmd(action, ep, opts), None
    with LOCK:
        if running_job():
            raise ValueError("Đang có việc chạy — đợi xong hoặc bấm Dừng")
        job = Job(max(JOBS, default=0) + 1, label, ep, action)
        job.before = costs.episode_dirs()
        JOBS[job.id] = job
    job.add("$ " + " ".join(Path(c).name if i < 2 else c for i, c in enumerate(cmd)))

    def work() -> None:
        code = -1
        try:
            job.proc = subprocess.Popen(
                cmd, cwd=str(ROOT), env=child_env(), text=True, encoding="utf-8", errors="replace",
                stdin=subprocess.PIPE if stdin_text else subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=1,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if stdin_text:
                job.proc.stdin.write(stdin_text)
                job.proc.stdin.close()
            for line in job.proc.stdout:
                if is_claude and line.lstrip().startswith("{"):
                    try:
                        ev = json.loads(line)
                        job.meter.feed(ev)
                        for l in describe_event(ev):
                            job.add(l)
                        if ev.get("type") == "result" and job.meter.cost is not None:
                            job.add(cost_line(job.meter, time.time() - job.started))
                        continue
                    except json.JSONDecodeError:
                        pass
                job.add(line)
            code = job.proc.wait()
        except Exception as e:  # noqa: BLE001
            job.add(f"✗ {e}")
        if job.meter and job.meter.cost is None and sum(job.meter.tokens.values()):
            job.add(f"⚠ Claude dừng giữa chừng — chưa có số chốt, đã dùng khoảng {costs.tokens_str(sum(job.meter.tokens.values()))}")
        try:
            job.record_cost(code)
        except OSError as e:
            job.add(f"⚠ Không ghi được sổ chi phí: {e}")
        job.add(f"— kết thúc (mã {code}) sau {round(time.time() - job.started)}s")
        job.code = code                   # đặt sau cùng: giao diện thấy xong thì sổ chi phí đã có dòng mới

    threading.Thread(target=work, daemon=True).start()
    return job


def stop_job(job: Job) -> None:
    if job.proc and job.code is None:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(job.proc.pid), "/T", "/F"], capture_output=True)
        else:
            job.proc.kill()
        job.add("— đã dừng theo yêu cầu")


# ------------------------------------------------------------------ máy chủ
class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(ROOT), **kw)

    def log_message(self, *args) -> None:  # yên lặng
        pass

    def send_json(self, data, code: int = 200) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self) -> None:
        if not self.path.startswith("/api/"):
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Accept-Ranges", "bytes")
        super().end_headers()

    def send_range(self, f: Path) -> bool:
        """Trả một đoạn file theo header Range — cần để tua video trong trình duyệt."""
        rng = self.headers.get("Range", "")
        if not rng.startswith("bytes=") or not f.is_file():
            return False
        size = f.stat().st_size
        a, _, b = rng[6:].split(",")[0].strip().partition("-")
        try:
            start = int(a) if a else max(0, size - int(b))
            end = min(int(b), size - 1) if a and b else size - 1
        except ValueError:
            return False
        if start > end:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{size}")
            self.end_headers()
            return True
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(str(f)))
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        try:
            with open(f, "rb") as fh:
                fh.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = fh.read(min(1 << 20, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError):
            pass
        return True

    def do_GET(self) -> None:  # noqa: N802
        u = urlparse(self.path)
        path = unquote(u.path)
        rate = float(load_channel()["voice"].get("estimate_rate", 4.2))
        try:
            if path in ("/", "/studio"):
                html = PAGE.read_text(encoding="utf-8").replace("__TOKEN__", TOKEN)
                body = html.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if path == "/api/episodes":
                eps = [summary(d, rate) for d in EPISODES.iterdir() if (d / "script.json").exists()] if EPISODES.exists() else []
                ch = load_channel()
                return self.send_json({"episodes": sorted(eps, key=lambda e: e["dir"], reverse=True),
                                       "channel": ch["channel"].get("name", ""), "voice_backend": ch["voice"]["backend"],
                                       "job": (running_job() or max(JOBS.values(), key=lambda j: j.id, default=None)).info()
                                       if JOBS else None})
            if path == "/api/ideas":
                h = ideas.load_history()
                return self.send_json({"suggestions": ideas.load_suggestions(), "history": h,
                                       "used": len(ideas.used_topics()),
                                       "criteria": {k: {"weight": w, "label": lb, "help": hp}
                                                    for k, (w, lb, hp) in ideas.CRITERIA.items()}})
            if path == "/api/costs":
                entries = costs.load()
                month = parse_qs(u.query).get("month", [time.strftime("%Y-%m")])[0]
                return self.send_json({"month": costs.summarize(entries, month), "all": costs.summarize(entries),
                                       "months": sorted({str(e.get("at", ""))[:7] for e in entries if e.get("at")}, reverse=True),
                                       "recent": entries[-40:][::-1], "settings": costs.settings(), "kinds": costs.KINDS})
            if path.startswith("/api/episode/"):
                return self.send_json(detail(ep_dir(path.split("/")[3]), rate))
            if path.startswith("/api/job/"):
                job = JOBS.get(int(path.split("/")[3]))
                if not job:
                    return self.send_json({"error": "Không có việc này"}, 404)
                since = int(parse_qs(u.query).get("since", ["0"])[0])
                return self.send_json(job.info(since))
        except ValueError as e:
            return self.send_json({"error": str(e)}, 400)
        parts = Path(path.lstrip("/")).parts
        if any(p in BLOCKED or p == ".." for p in parts):
            self.send_error(403)
            return
        if self.send_range(Path(self.translate_path(self.path))):
            return
        try:
            super().do_GET()
        except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError):
            pass

    def do_POST(self) -> None:  # noqa: N802
        if self.headers.get("X-Token") != TOKEN:
            return self.send_json({"error": "Sai mã phiên — tải lại trang"}, 403)
        try:
            n = int(self.headers.get("Content-Length") or 0)
            data = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
            parts = urlparse(self.path).path.strip("/").split("/")
            if parts[:2] == ["api", "episode"] and len(parts) == 4:
                d = ep_dir(parts[2])
                if parts[3] == "script":
                    save_script(d, data.get("script"))
                    return self.send_json({"ok": True})
                if parts[3] == "status":
                    set_status(d, str(data.get("status")))
                    return self.send_json({"ok": True})
            if parts == ["api", "new"]:
                slug = "".join(c for c in str(data.get("slug", "")) if c.isalnum() or c in "-_ ").strip()
                if not slug:
                    raise ValueError("Nhập tên ngắn cho tập")
                r = subprocess.run([PY, str(ROOT / "tools" / "new_episode.py"), slug, "--title", str(data.get("title", ""))],
                                   cwd=str(ROOT), env=child_env(), capture_output=True, text=True, encoding="utf-8")
                if r.returncode:
                    raise ValueError((r.stderr or r.stdout).strip().splitlines()[-1])
                return self.send_json({"ok": True, "dir": r.stdout.strip().splitlines()[-1]})
            if parts[:2] == ["api", "ideas"] and len(parts) == 3:
                if parts[2] == "pick":
                    _, t = ideas._take(str(data.get("id")))
                    job = start_job("claude_pick", None, {"topic": t})   # báo lỗi nếu đang bận → chưa ghi lịch sử
                    ideas.mark(t["id"], "chosen")
                    return self.send_json(job.info())
                if parts[2] == "dismiss":
                    ideas.mark(str(data.get("id")), "dismissed")
                    return self.send_json({"ok": True})
                if parts[2] == "restore":
                    ideas.restore(str(data.get("kind")), str(data.get("at")))
                    return self.send_json({"ok": True})
            if parts == ["api", "run"]:
                job = start_job(str(data.get("action")), data.get("episode") or None, data.get("opts") or {})
                return self.send_json(job.info())
            if parts[:2] == ["api", "job"] and len(parts) == 4 and parts[3] == "stop":
                job = JOBS.get(int(parts[2]))
                if job:
                    stop_job(job)
                return self.send_json({"ok": True})
            return self.send_json({"error": "Không rõ yêu cầu"}, 404)
        except ValueError as e:
            return self.send_json({"error": str(e)}, 400)


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"   # trên Windows cờ này cho 2 tiến trình chiếm cùng cổng


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8770)
    ap.add_argument("--no-open", action="store_true")
    a = ap.parse_args()
    url = f"http://127.0.0.1:{a.port}/"
    with Server(("127.0.0.1", a.port), Handler) as httpd:
        print(f"Xưởng video đang chạy tại {url}  (Ctrl+C để dừng)", flush=True)
        if not a.no_open:
            webbrowser.open(url)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            for j in JOBS.values():
                stop_job(j)


if __name__ == "__main__":
    main()
