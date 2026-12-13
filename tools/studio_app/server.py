"""Máy chủ HTTP của Xưởng video: trang giao diện, API /api/…, file tĩnh của repo (ảnh, video, cảnh).

Chỉ nghe trên 127.0.0.1; mọi lệnh POST cần mã phiên (TOKEN) nhúng trong trang.
"""
from __future__ import annotations

import argparse
import http.server
import json
import mimetypes
import os
from pathlib import Path
import secrets
import socketserver
import subprocess
import sys
import threading
import time
from urllib.parse import parse_qs, quote, unquote, urlparse
import webbrowser

import channels
from common import channel_episodes, channel_list, load_channel, ROOT, use_channel
import costs
import evals
import export_script
import ideas
import runlog
import tiktok
import upload

from . import agents, aimodels, commands, episodes, evalrun, jobqueue, jobs, locks, resume, runs, schedule, settings


TOKEN = secrets.token_hex(16)


PAGE = Path(__file__).with_name("web") / "index.html"


BLOCKED = (".env", ".secrets", ".git", ".venv")


mimetypes.add_type("text/javascript", ".js")


mimetypes.add_type("video/mp4", ".mp4")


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

    def send_download(self, body: bytes, name: str, ctype: str) -> None:
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(name)}")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    EVAL_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif",
                  ".mp4": "video/mp4", ".webm": "video/webm"}

    def send_eval_file(self, path: str) -> None:
        """File trong thư mục một lượt đánh giá (ảnh, video, báo cáo). Chữ (kể cả HTML do AI viết) trả về dạng văn bản
        thuần — không chạy trong trang Xưởng video."""
        _, _, _, eid, rest = path.split("/", 4)
        base = evals.eval_dir(eid).resolve()
        f = (base / rest).resolve()
        if base not in f.parents or not f.is_file():
            return self.send_json({"error": "Không có file này"}, 404)
        ctype = self.EVAL_TYPES.get(f.suffix.lower(), "text/plain; charset=utf-8")
        if ctype.startswith("video/") and self.send_range(f):
            return
        body = f.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError):
            pass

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

    def req_channel(self) -> str:
        """Kênh đang chọn trên giao diện (header X-Channel) → kênh làm việc của luồng xử lý yêu cầu này.
        Kênh không còn (đã xoá thư mục) → kênh gốc; giao diện tự chọn lại theo danh sách kênh trả về."""
        try:
            return use_channel(self.headers.get("X-Channel") or "")
        except ValueError:
            return use_channel(None)

    def do_GET(self) -> None:  # noqa: N802
        u = urlparse(self.path)
        path = unquote(u.path)
        cid = self.req_channel()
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
                ch = load_channel(cid)
                eps = [episodes.summary(d, rate, ch) for d in channel_episodes(cid)]
                return self.send_json({"episodes": sorted(eps, key=lambda e: e["dir"], reverse=True),
                                       "channel": ch["channel"].get("name", ""), "channel_id": cid,
                                       "channels": channel_list(), "voice_backend": ch["voice"]["backend"],
                                       "voice_label": settings.voice_label(), "style": settings.style_state(ch),
                                       "resume": resume.resume_state(), "jobs": jobs.jobs_info(), "parallel": settings.claude_parallel(),
                                       "engine": agents.engine_state(), "queue": jobqueue.queue_info()})
            if path == "/api/settings":
                return self.send_json(settings.settings_state())
            if path == "/api/models":
                return self.send_json(aimodels.models_state())
            if path == "/api/channels":
                return self.send_json({"channels": channel_list(), "current": cid})
            if path == "/api/evals":
                return self.send_json(evalrun.evals_state())
            if path == "/api/evals/estimate":
                q = {k: v[0] for k, v in parse_qs(u.query).items()}
                return self.send_json(evalrun.eval_estimate(q.get("task", ""), [q.get("m1", ""), q.get("m2", "")], q.get("judge", "")))
            if path.startswith("/api/evalfile/"):
                return self.send_eval_file(path)
            if path.startswith("/api/eval/"):
                return self.send_json(evalrun.eval_detail(path.split("/")[3]))
            if path == "/api/jobs":
                return self.send_json(jobs.jobs_state())
            if path == "/api/runs":
                return self.send_json(runs.runs_state())
            if path.startswith("/api/run/"):
                p = path.split("/")      # "", api, run, <lượt>[, call, <n> | download, <events|calls>]
                if len(p) == 4:
                    return self.send_json(runs.run_detail(p[3]))
                if len(p) == 6 and p[4] == "call":
                    return self.send_json(runs.call_detail(p[3], int(p[5]) if p[5].isdigit() else -1))
                if len(p) == 6 and p[4] == "download":
                    body, name = runs.download(p[3], p[5])
                    return self.send_download(body, name, "application/x-ndjson; charset=utf-8")
            if path == "/api/ideas":
                h = ideas.load_history()
                with locks.IDEAS_LOCK:        # load_suggestions có thể ghi lại file
                    sug = ideas.load_suggestions()
                return self.send_json({"suggestions": sug, "history": h,
                                       "used": len(ideas.used_topics()),
                                       "criteria": ideas.criteria_json()})
            if path == "/api/costs":
                entries = costs.load()
                q = parse_qs(u.query)
                month = q.get("month", [time.strftime("%Y-%m")])[0]
                year = q.get("year", [month[:4]])[0]
                if not (len(year) == 4 and year.isdigit()):
                    year = time.strftime("%Y")
                return self.send_json({"month": costs.summarize(entries, month), "all": costs.summarize(entries),
                                       "year": costs.year_summary(entries, year),
                                       "years": sorted({str(e.get("at", ""))[:4] for e in entries if e.get("at")} | {time.strftime("%Y")}, reverse=True),
                                       "months": sorted({str(e.get("at", ""))[:7] for e in entries if e.get("at")}, reverse=True),
                                       "settings": costs.settings(), "kinds": costs.KINDS})
            if path == "/api/calendar":
                weeks = int(parse_qs(u.query).get("weeks", ["12"])[0])
                return self.send_json(schedule.calendar_data(max(1, min(weeks, 52))))
            if path.startswith("/api/episode/") and path.endswith("/publish-plan"):
                q = {k: v[0] for k, v in parse_qs(u.query).items()}
                return self.send_json(episodes.publish_plan(episodes.open_ep(path.split("/")[3]), q.get("at", ""), q.get("private") == "1"))
            if path.startswith("/api/episode/") and path.endswith("/tiktok-plan"):
                q = {k: v[0] for k, v in parse_qs(u.query).items()}
                d = episodes.open_ep(path.split("/")[3])
                ep = upload.resolve_episode(str(d))
                plan = tiktok.make_plan(ep, load_channel(ep.channel), q.get("at") or None)
                return self.send_json(tiktok.plan_json(plan))
            if path.startswith("/api/episode/") and path.endswith("/pronounce"):
                return self.send_json(commands.pronounce_scan(episodes.open_ep(path.split("/")[3])))
            if path.startswith("/api/episode/") and path.endswith("/export"):
                fmt = parse_qs(u.query).get("fmt", ["md"])[0]
                text, name, ctype = export_script.export(episodes.open_ep(path.split("/")[3]), fmt, rate)
                return self.send_download(text.encode("utf-8"), name, ctype)
            if path.startswith("/api/episode/"):
                d = episodes.open_ep(path.split("/")[3])
                return self.send_json({**episodes.detail(d, rate), "channel": settings.channel_brief()})
            if path.startswith("/api/job/"):
                job = jobs.JOBS.get(int(path.split("/")[3]))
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
        cid = self.req_channel()
        try:
            n = int(self.headers.get("Content-Length") or 0)
            data = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
            parts = urlparse(self.path).path.strip("/").split("/")
            if parts[:2] == ["api", "episode"] and len(parts) == 4:
                d = episodes.open_ep(parts[2])
                if parts[3] == "script":
                    episodes.save_script(d, data.get("script"))
                    return self.send_json({"ok": True})
                if parts[3] == "status":
                    episodes.set_status(d, str(data.get("status")))
                    return self.send_json({"ok": True})
                if parts[3] == "pronounce":
                    commands.pronounce_decide(d, data.get("word"), data.get("spoken"))
                    return self.send_json({"ok": True})
                if parts[3] == "published":
                    episodes.mark_published(d, data)
                    return self.send_json({"ok": True})
                if parts[3] == "tiktok-cancel":
                    try:
                        done = tiktok.cancel(d, str(data["id"]) if data.get("id") else None)
                    except tiktok.TikTokError as e:
                        raise ValueError(str(e)) from None
                    return self.send_json({"ok": True, "cancelled": done})
                if parts[3] == "unpublish":
                    episodes.unmark_published(d)
                    return self.send_json({"ok": True})
            if parts == ["api", "new"]:
                slug = "".join(c for c in str(data.get("slug", "")) if c.isalnum() or c in "-_ ").strip()
                if not slug:
                    raise ValueError("Nhập tên ngắn cho tập")
                r = subprocess.run([commands.PY, str(ROOT / "tools" / "new_episode.py"), slug, "--title", str(data.get("title", ""))],
                                   cwd=str(ROOT), env=commands.child_env(cid=cid), capture_output=True, text=True, encoding="utf-8")
                if r.returncode:
                    raise ValueError((r.stderr or r.stdout).strip().splitlines()[-1])
                return self.send_json({"ok": True, "dir": r.stdout.strip().splitlines()[-1]})
            if parts == ["api", "channels", "new"]:
                c = channels.create_channel(str(data.get("id") or ""), str(data.get("name") or ""),
                                            str(data.get("niche") or ""), str(data.get("audience") or ""))
                return self.send_json({"ok": True, "channel": c, "channels": channel_list()})
            if parts[:2] == ["api", "ideas"] and len(parts) == 3:
                with locks.IDEAS_LOCK:
                    if parts[2] == "pick":
                        return self.send_json(jobqueue.pick_topics([str(i) for i in (data.get("ids") or [data.get("id")])]))
                    if parts[2] == "dismiss":
                        ideas.mark(str(data.get("id")), "dismissed")
                        return self.send_json({"ok": True})
                    if parts[2] == "restore":
                        ideas.restore(str(data.get("kind")), str(data.get("at")), data.get("title"))
                        return self.send_json({"ok": True})
            if parts in (["api", "run"], ["api", "queue", "run"]):
                ep, opts = data.get("episode") or None, dict(data.get("opts") or {})
                if not ep:      # việc không gắn tập (viết nháp, đề xuất chủ đề, yêu cầu chung…) chạy cho kênh đang chọn
                    opts.setdefault("channel", cid)
                if parts == ["api", "run"]:
                    return self.send_json(jobs.start_job(str(data.get("action")), ep, opts).info())
                return self.send_json(jobqueue.queue_run(str(data.get("action")), ep, opts))
            if parts == ["api", "queue", "remove"]:
                return self.send_json(jobqueue.queue_remove(str(data.get("id") or "")))
            if parts == ["api", "settings"]:
                with locks.JOBS_LOCK:
                    return self.send_json(settings.save_settings(data))
            if parts[:2] == ["api", "models"] and len(parts) == 3:
                if parts[2] == "save":
                    return self.send_json(aimodels.save(data))
                if parts[2] == "delete":
                    return self.send_json(aimodels.delete(str(data.get("id") or "")))
                if parts[2] == "test":
                    return self.send_json(aimodels.test(data))
                if parts[2] == "cache-test":
                    return self.send_json(aimodels.cache_test(data))
            if parts == ["api", "evals", "new"]:
                return self.send_json(evalrun.eval_new(data))
            if parts[:2] == ["api", "eval"] and len(parts) == 4:
                eid, what = parts[2], parts[3]
                evals.eval_dir(eid)     # kiểm tra mã
                if what == "stop":
                    evalrun.eval_stop(eid)
                elif what == "rejudge":
                    evalrun.eval_rejudge(eid, str(data.get("judge") or ""))
                elif what == "vote":
                    evalrun.eval_vote(eid, data)
                elif what == "delete":
                    evalrun.eval_delete(eid)
                    return self.send_json({"ok": True})
                else:
                    return self.send_json({"error": "Không rõ yêu cầu"}, 404)
                return self.send_json(evalrun.eval_detail(eid))
            if parts[:2] == ["api", "resume"] and len(parts) == 3:
                key = str(data.get("key") or "")
                if parts[2] == "start":
                    return self.send_json(resume.start_resume(key).info())
                if parts[2] == "discard":
                    resume.update_resume(lambda s: s["entries"].pop(key, None))
                    return self.send_json({"ok": True})
                if parts[2] == "auto":
                    resume.update_resume(lambda s: s.__setitem__("auto", bool(data.get("on"))))
                    return self.send_json({"ok": True})
            if parts[:2] == ["api", "job"] and len(parts) == 4 and parts[3] == "stop":
                job = jobs.JOBS.get(int(parts[2]))
                if job:
                    jobs.stop_job(job)
                return self.send_json({"ok": True})
            return self.send_json({"error": "Không rõ yêu cầu"}, 404)
        except ValueError as e:
            return self.send_json({"error": str(e)}, 400)


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"   # trên Windows cờ này cho 2 tiến trình chiếm cùng cổng

    def handle_error(self, request, client_address) -> None:
        # Trình duyệt đóng/tải lại trang giữa chừng → bỏ qua, không in traceback
        if isinstance(sys.exc_info()[1], (ConnectionResetError, BrokenPipeError, ConnectionAbortedError)):
            return
        super().handle_error(request, client_address)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8770)
    ap.add_argument("--no-open", action="store_true")
    a = ap.parse_args()
    url = f"http://127.0.0.1:{a.port}/"
    threading.Thread(target=resume.auto_resume_loop, daemon=True).start()
    try:
        runlog.prune()
    except OSError:
        pass
    threading.Thread(target=jobs.tiktok_loop, daemon=True).start()
    threading.Thread(target=jobqueue.queue_loop, daemon=True).start()
    with Server(("127.0.0.1", a.port), Handler) as httpd:
        print(f"Xưởng video đang chạy tại {url}  (Ctrl+C để dừng)", flush=True)
        if not a.no_open:
            webbrowser.open(url)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            for j in jobs.JOBS.values():
                jobs.stop_job(j)
