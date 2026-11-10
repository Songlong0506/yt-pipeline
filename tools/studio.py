"""Xưởng video — giao diện web chạy trên máy để thao tác cả quy trình bằng chuột.

    python tools/studio.py                # mở http://127.0.0.1:8770
    python tools/studio.py --port 8770 --no-open

Làm được: xem danh sách tập, sửa kịch bản, duyệt, chạy check/voice/render/thumb/snap, xem video + ảnh,
xem thử cảnh (như serve.py), nhờ Claude đề xuất chủ đề có chấm điểm rồi chọn một chủ đề để viết nháp,
nhờ Claude Code viết nháp / dựng video / sửa theo yêu cầu (hoặc chép prompt sang claude.ai rồi dán kết quả về —
xem handoff.py), xem chi phí của từng việc (sổ state/costs.jsonl).
Nhiều việc Claude chạy song song được (vd viết nháp vài chủ đề cùng lúc) — xem conflict() và
channel.yaml → studio.claude_parallel; lệnh thường (render, giọng…) vẫn chạy từng cái một.
Việc của Claude bị ngắt (hết giới hạn phiên, lỗi, bấm Dừng) được ghi vào state/claude_resume.json để bấm
"Tiếp tục phiên" (claude --resume) — hoặc tự tiếp tục vài phút sau giờ reset hạn mức.
Việc chưa chạy được ngay (hết chỗ song song, đang có lệnh khác…) vào hàng chờ chung state/job_queue.json, luồng nền
queue_loop() tự chạy khi đến lượt — xem drain_queue(). Riêng render còn có khoá toàn máy (common.take_render_slot) vì AI
tự gọi render.py trong phiên của nó, ngoài tầm của conflict(). Tab 📊 Bảng việc hiện tất cả các làn và các việc đang chờ.
Đăng YouTube: chủ kênh bấm "📤 Hẹn giờ đăng YouTube" → xem kế hoạch (cùng hàm với upload.py --dry-run) → tick xác nhận
→ chạy upload.py (riêng tư + hẹn giờ) — xem publish_plan() và action "publish". Chỉ chạy khi có cờ confirm từ hộp
thoại đó; Claude không tự gọi. Vẫn đăng được bằng /publish trong khung chat, hoặc tự upload tay trên YouTube Studio
rồi bấm "Đánh dấu đã đăng" (chọn video nào đã đăng, dán link nếu muốn) — xem mark_published().
Đăng TikTok: chủ kênh bấm "🎵 Đăng TikTok" → chọn quyền riêng tư + giờ → tick xác nhận → tiktok.py xếp lịch các Short
(action "tiktok_queue"). TikTok không có hẹn giờ nên luồng nền tiktok_loop() quét mỗi phút và chạy `tiktok.py due`
khi có Short tới giờ — nghĩa là Xưởng video phải đang mở lúc đó (hoặc chủ kênh tự đặt Task Scheduler).
Lịch đăng (📅): video đã đăng / đã hẹn giờ trên YouTube, Short TikTok, khung giờ trống và dự kiến nếu đăng lần lượt
các tập đang chờ — để biết khi nào cần làm tập mới. Chỉ đọc — xem calendar_data().
Chỉ nghe trên 127.0.0.1; mọi lệnh POST cần mã phiên nhúng trong trang.
"""
from __future__ import annotations

import argparse
import http.server
import json
import mimetypes
import os
import re
import secrets
import socketserver
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path
from datetime import datetime, timedelta
from urllib.parse import parse_qs, quote, unquote, urlparse

import costs
import export_script
import handoff
import ideas
import tiktok
import upload
from common import (AGENT_ENV, CLAUDE_MISSING, CURSOR_MISSING, EPISODES, ROOT, STATE, Episode, claude_bin, cursor_bin,
                    estimate_seconds, load_channel, proxy_env, read_json, render_tickets, set_channel_value, sha1, strip_marks,
                    write_json)
from make_progress import MakeProgress

TOKEN = secrets.token_hex(16)
PAGE = Path(__file__).with_name("studio.html")
PY = sys.executable
BLOCKED = (".env", ".secrets", ".git", ".venv")
EDITABLE = {"draft", "approved", "rendered"}
# chuyển trạng thái chủ kênh được bấm trong giao diện (scheduled chỉ do upload.py đặt — nút Đăng hoặc /publish; published do /publish
# hoặc nút "Đánh dấu đã đăng" khi chủ kênh tự upload tay — xem mark_published)
TRANSITIONS = {("draft", "approved"), ("approved", "draft"), ("rendered", "approved")}
YT_ID_RE = re.compile(r"(?:youtu\.be/|[?&]v=|/shorts/|/live/|/embed/)([\w-]{11})")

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


def public_at(d: Path, s: dict) -> datetime | None:
    """Lúc video cuối cùng của tập (dài + mọi Short trong kịch bản) tự công khai trên YouTube, theo published.json
    do upload.py ghi. None nếu chưa upload đủ, có video riêng tư không hẹn giờ, hoặc là tập đánh dấu tay."""
    pub = read_json(d / "published.json") or {}
    if pub.get("manual"):
        return None
    items = [pub.get("long")] + [(pub.get("shorts") or {}).get(str(sh["id"])) for sh in s.get("shorts", [])]
    try:
        times = [datetime.fromisoformat(x["publishAt"]) for x in items if x and x.get("publishAt")]
    except (TypeError, ValueError):
        return None
    if len(times) != len(items) or any(t.tzinfo is None for t in times):
        return None
    return max(times)


def auto_published(d: Path, s: dict) -> dict:
    """scheduled → published khi đã qua giờ hẹn của mọi video (YouTube tự công khai đúng giờ) — chủ kênh khỏi bấm tay."""
    if s.get("status") == "scheduled":
        at = public_at(d, s)
        if at and at <= datetime.now(at.tzinfo):
            s["status"] = "published"
            write_json(d / "script.json", s)
    return s


def summary(d: Path, rate: float) -> dict:
    s = auto_published(d, read_json(d / "script.json", {}))
    scenes = s.get("scenes", [])
    timing = read_json(d / "build" / "timing.json")
    todo = sum(1 for sc in scenes if "TODO" in sc.get("narration", ""))
    return {
        "dir": d.name, "slug": s.get("slug", d.name), "title": s.get("title", ""), "status": s.get("status", "draft"),
        "scenes": len(scenes), "shorts": len(s.get("shorts", [])), "todo": todo,
        "est": round(sum(estimate_seconds(sc.get("narration", ""), rate) for sc in scenes), 1),
        "voice": None if not timing else ("stale" if timing.get("script_hash") != narration_hash(s) else timing.get("backend")),
        "rendered": (d / "output" / "manifest.json").exists(),
        "public_at": (lambda a: a.isoformat() if a else None)(public_at(d, s)) if s.get("status") == "scheduled" else None,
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
        "tiktok": read_json(d / "tiktok.json"),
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


def yt_entry(link: str, short: bool, date: str) -> dict:
    """Link/ID YouTube chủ kênh dán vào (có thể trống) → mục trong published.json (giống upload.py)."""
    link = link.strip()
    m = YT_ID_RE.search(link)
    vid = m.group(1) if m else (link if re.fullmatch(r"[\w-]{11}", link) else None)
    if link and not vid:
        raise ValueError(f"Không nhận ra link YouTube: {link}")
    url = (f"https://youtube.com/shorts/{vid}" if short else f"https://youtu.be/{vid}") if vid else None
    return {"id": vid, "url": url, "publishAt": date, "manual": True}


def mark_published(d: Path, data: dict) -> None:
    """Chủ kênh tự upload tay trên YouTube → ghi published.json + status = published.
    data = {"long": {"on": bool, "link": str}, "shorts": {id: {"on", "link"}}, "date": "YYYY-MM-DD"}."""
    s = read_json(d / "script.json", {})
    if s.get("status", "draft") not in ("rendered", "scheduled", "published"):
        raise ValueError("Chỉ đánh dấu đã đăng khi tập đã render xong")
    date = str(data.get("date") or datetime.now().strftime("%Y-%m-%d"))
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        raise ValueError("Ngày đăng không hợp lệ (YYYY-MM-DD)") from None
    pub = read_json(d / "published.json", {"long": None, "shorts": {}})
    pub.setdefault("shorts", {})
    lg = data.get("long") or {}
    if lg.get("on"):
        pub["long"] = yt_entry(str(lg.get("link") or ""), False, date)
    elif (pub.get("long") or {}).get("manual"):
        pub["long"] = None
    for sh in s.get("shorts", []):
        sid = str(sh["id"])
        x = (data.get("shorts") or {}).get(sid) or {}
        if x.get("on"):
            pub["shorts"][sid] = yt_entry(str(x.get("link") or ""), True, date)
        elif (pub["shorts"].get(sid) or {}).get("manual"):
            pub["shorts"].pop(sid)
    if not pub.get("long") and not pub["shorts"]:
        raise ValueError("Chọn ít nhất một video đã đăng")
    pub["manual"] = True
    write_json(d / "published.json", pub)
    s["status"] = "published"
    write_json(d / "script.json", s)


def unmark_published(d: Path) -> None:
    """Bỏ đánh dấu (bấm nhầm) → về rendered. Chỉ áp dụng cho tập đánh dấu tay, không đụng tập /publish đã upload."""
    s = read_json(d / "script.json", {})
    pub = read_json(d / "published.json") or {}
    if s.get("status") != "published" or not pub.get("manual"):
        raise ValueError("Chỉ bỏ được đánh dấu đã đăng làm tay trong giao diện")
    items = [pub.get("long")] + list((pub.get("shorts") or {}).values())
    if any(x and not x.get("manual") for x in items):
        raise ValueError("Tập có video upload bằng /publish — sửa published.json bằng tay nếu cần")
    (d / "published.json").unlink()
    s["status"] = "rendered"
    write_json(d / "script.json", s)


def publish_plan(d: Path, at: str = "", private: bool = False) -> dict:
    """Kế hoạch đăng (như upload.py --dry-run) cho hộp thoại Đăng — không upload gì."""
    channel = load_channel()
    try:
        plan = upload.make_plan(upload.resolve_episode(str(d)), channel, at or None, private)
    except SystemExit:
        raise ValueError("Không lập được kế hoạch đăng — xem cấu hình schedule trong channel.yaml") from None
    return upload.plan_json(plan, channel)


# ------------------------------------------------------------------ lịch đăng
CAL_ORDER = {"rendered": 0, "approved": 1, "draft": 2}   # thứ tự xếp dự kiến: tập gần xong đi trước


def calendar_data(weeks: int = 12) -> dict:
    """Lịch đăng cho trang 📅: video đã đăng / đã hẹn (published.json), Short TikTok (tiktok.json), khung giờ YouTube
    còn trống trong `weeks` tuần tới, và DỰ KIẾN nếu đăng lần lượt các tập chưa upload (đã render → đã duyệt → nháp)
    vào các khung trống theo đúng cách upload.py chọn giờ. Chỉ đọc — không ghi gì."""
    channel = load_channel()
    sch = channel["schedule"]
    tz = upload.tzinfo(sch["timezone"])
    now = datetime.now(tz)

    def stamp(raw: str | None) -> tuple[datetime | None, str | None, str | None]:
        """→ (thời điểm, ngày YYYY-MM-DD theo giờ kênh, HH:MM hoặc None nếu chỉ có ngày — tập đánh dấu tay)."""
        if not raw:
            return None, None, None
        try:
            t = datetime.fromisoformat(raw)
        except ValueError:
            return None, None, None
        if len(raw) <= 10:   # chỉ có ngày
            t = t.replace(tzinfo=tz)
            return t, raw[:10], None
        t = t.astimezone(tz) if t.tzinfo else t.replace(tzinfo=tz)
        return t, t.strftime("%Y-%m-%d"), t.strftime("%H:%M")

    events, pipeline = [], []
    taken = set(read_json(STATE / "schedule.json", {"taken": []}).get("taken", []))
    for d in sorted(EPISODES.iterdir()) if EPISODES.exists() else []:
        if not (d / "script.json").exists():
            continue
        s = auto_published(d, read_json(d / "script.json", {}))
        status = s.get("status", "draft")
        shorts = {str(sh["id"]): sh for sh in s.get("shorts", [])}
        pub = read_json(d / "published.json")
        base = {"ep": d.name, "ep_title": s.get("title") or d.name, "ep_status": status}
        if pub:
            items = [("long", None, pub.get("long"))] + [("short", k, v) for k, v in (pub.get("shorts") or {}).items()]
            for kind, sid, it in items:
                if not it:
                    continue
                t, day, hm = stamp(it.get("publishAt"))
                if not day:
                    continue
                if hm:
                    taken.add(t.isoformat())
                manual = bool(it.get("manual") or pub.get("manual"))
                title = s.get("title") if kind == "long" else (shorts.get(sid) or {}).get("title") or f"Short {sid}"
                events.append({**base, "platform": "yt", "kind": kind, "short": sid, "date": day, "time": hm,
                               "title": title or d.name, "url": it.get("url"), "manual": manual,
                               "state": "published" if manual or t <= now else "scheduled"})
        elif status in CAL_ORDER:
            pipeline.append({**base, "shorts": [[k, v.get("title") or f"Short {k}"] for k, v in shorts.items()],
                             "rendered": (d / "output" / "manifest.json").exists()})
        for sid, e in tiktok.load_state(d)["shorts"].items():
            if e.get("state") == "cancelled":
                continue
            t, day, hm = stamp(e.get("at"))
            if day:
                events.append({**base, "platform": "tt", "kind": "short", "short": sid, "date": day, "time": hm,
                               "title": (shorts.get(sid) or {}).get("title") or f"Short {sid}", "url": None,
                               "manual": False, "state": e.get("state", "queued")})

    # khung trống + dự kiến: mô phỏng upload.make_plan (dài: khung long kế tiếp; Short: các khung shorts sau video dài)
    lead = now + timedelta(hours=float(sch.get("min_lead_hours", 3)))
    horizon = now + timedelta(weeks=weeks)
    sim = set(taken)
    projected = []
    pipeline.sort(key=lambda p: (CAL_ORDER[p["ep_status"]], p["ep"]))
    for p in pipeline:
        slot = upload.next_slots(sch["long"], tz, lead, 1, sim)
        if not slot or slot[0] > horizon:
            break
        sim.add(slot[0].isoformat())
        projected.append({**p, "platform": "yt", "kind": "long", "short": None, "title": p["ep_title"],
                          "date": slot[0].strftime("%Y-%m-%d"), "time": slot[0].strftime("%H:%M"), "state": "projected"})
        for (sid, stitle), ss in zip(p["shorts"], upload.next_slots(sch["shorts"], tz, slot[0], len(p["shorts"]), sim)):
            sim.add(ss.isoformat())
            projected.append({**p, "platform": "yt", "kind": "short", "short": sid, "title": stitle,
                              "date": ss.strftime("%Y-%m-%d"), "time": ss.strftime("%H:%M"), "state": "projected"})
    free = []
    for kind in ("long", "shorts"):
        for t in upload.next_slots(sch[kind], tz, lead, 500, taken):
            if t > horizon:
                break
            free.append({"kind": "long" if kind == "long" else "short", "date": t.strftime("%Y-%m-%d"),
                         "time": t.strftime("%H:%M"), "filled": t.isoformat() in sim})

    # mỗi mức sẵn sàng lấp kín lịch video dài tới đâu (ngày khung dài trống đầu tiên)
    def first_gap(statuses: set[str]) -> str | None:
        sim2 = set(taken)
        for p in pipeline:
            if p["ep_status"] in statuses:
                sim2.update(t.isoformat() for t in upload.next_slots(sch["long"], tz, lead, 1, sim2))
        nxt = upload.next_slots(sch["long"], tz, lead, 1, sim2)
        return nxt[0].isoformat() if nxt else None

    counts = {st: sum(1 for p in pipeline if p["ep_status"] == st) for st in CAL_ORDER}
    return {
        "today": now.strftime("%Y-%m-%d"), "now": now.isoformat(), "timezone": sch["timezone"],
        "weeks": weeks, "schedule": {"long": sch["long"], "shorts": sch["shorts"],
                                     "tiktok": tiktok.settings(channel).get("schedule", [])},
        "min_lead_hours": float(sch.get("min_lead_hours", 3)),
        "events": sorted(events, key=lambda e: (e["date"], e["time"] or "")),
        "projected": projected, "free": sorted(free, key=lambda f: (f["date"], f["time"])),
        "pipeline": pipeline, "counts": counts,
        "shorts_per_long": int((channel.get("targets") or {}).get("shorts_per_long", 2)),
        "gap": {"rendered": first_gap({"rendered"}), "approved": first_gap({"rendered", "approved"}),
                "draft": first_gap(set(CAL_ORDER))},
    }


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
        self.touched: set[str] = set()    # thư mục tập Claude đã đụng tới (đọc từ lệnh/đường dẫn file trong stream-json)
        self.solo = True                  # không có việc tạo tập nào chạy chồng thời gian → mọi tập mới là của việc này
        self.created: list[str] = []      # tập mới việc này tạo ra (điền khi xong)
        self.rkey = ""                    # khoá điểm tiếp tục (resume_key)
        self.session_id: str | None = None      # phiên Claude (từ stream-json) để --resume
        self.error: str | None = None           # lời báo lỗi trong sự kiện result
        self.stopped = False
        self.tries = 0                          # số lần đã tự tiếp tục liên tiếp vì hết hạn mức
        self.base_label, self.action_resumed = label, False
        self.engine = "claude"                  # AI chạy việc này: claude (Claude Code) | cursor (Cursor CLI)
        self.make: MakeProgress | None = None   # tiến độ, chỉ việc "dựng video" mới có

    @property
    def ai(self) -> str:
        return AI_NAME.get(self.engine, "Claude")

    def add(self, line: str) -> None:
        self.lines.append(line.rstrip("\r\n"))

    def info(self, n0: int | None = 0) -> dict:
        return {"id": self.id, "label": self.label, "episode": self.episode, "action": self.action, "code": self.code,
                "running": self.code is None, "lines": [] if n0 is None else self.lines[n0:], "n": len(self.lines),
                "elapsed": round(time.time() - self.started), "cost": self.meter.info() if self.meter else None,
                "resume_key": self.rkey, "created": self.created,
                "progress": self.make.info() if self.make and self.code is None else None}

    def note_paths(self, ev: dict) -> None:
        if ev.get("type") == "tool_call":      # Cursor: {"tool_call": {"writeToolCall": {"args": {"path": …}}}}
            self.touched.update(EP_PATH_RE.findall(json.dumps(ev.get("tool_call") or {}, ensure_ascii=False)))
            return
        if ev.get("type") != "assistant":
            return
        for c in (ev.get("message") or {}).get("content", []):
            if c.get("type") == "tool_use":
                self.touched.update(EP_PATH_RE.findall(json.dumps(c.get("input") or {}, ensure_ascii=False)))

    def new_episodes(self) -> list[str]:
        new = costs.episode_dirs() - self.before
        mine = new & self.touched
        # chạy song song với việc tạo tập khác → chỉ nhận những tập chính Claude của việc này đã ghi vào
        return sorted(mine if mine or not self.solo else new)

    def record_cost(self, code: int) -> None:
        if self.action in CREATES:
            eps = self.created = self.new_episodes()
        else:
            eps = [self.episode] if self.episode else []
        m = self.meter
        costs.record({"kind": costs.kind_of(self.action), "action": self.action, "label": self.label, "episodes": eps,
                      "cost_usd": (None if m.cost is None else round(m.cost, 4)) if m else 0.0,
                      "tokens": m.tokens if m else {}, "models": m.models if m else {}, "turns": m.turns if m else 0,
                      "seconds": round(time.time() - self.started), "code": code, "source": "studio",
                      "session": m.session if m else "", **({"engine": self.engine} if m else {})})


JOBS: dict[int, Job] = {}
LOCK = threading.Lock()
IDEAS_LOCK = threading.Lock()       # ideas/suggestions.json + topics.json: đọc–sửa–ghi từ nhiều luồng HTTP
COST_LOCK = threading.Lock()        # state/costs.jsonl: nhiều việc xong cùng lúc
EP_PATH_RE = re.compile(r"episodes[/\\]+([A-Za-z0-9][\w.-]*)")
CREATES = ("claude_draft", "claude_pick")       # việc Claude tạo tập mới
PLANNERS = ("claude_draft", "claude_ideas")     # việc Claude tự chọn/đề xuất chủ đề
EP_BUSY = "Tập này đang có việc chạy — đợi xong hoặc bấm Dừng"


def running_jobs() -> list[Job]:
    return [j for j in JOBS.values() if j.code is None]


PARALLEL_MAX = 10      # trần an toàn cho studio.claude_parallel


def claude_parallel() -> int:
    try:
        return max(1, min(PARALLEL_MAX, int(load_channel()["studio"].get("claude_parallel", 3))))
    except (TypeError, ValueError):
        return 3


def settings_state() -> dict:
    c = costs.settings()
    return {"claude_parallel": claude_parallel(), "parallel_max": PARALLEL_MAX,
            "usd_to_vnd": c["usd_to_vnd"], "budget_month_usd": c["budget_month_usd"]}


def save_settings(data: dict) -> dict:
    """Ghi các cài đặt chỉnh được trong giao diện (⚙ Cài đặt) vào channel.yaml."""
    def num(k: str, lo: float, hi: float, as_int: bool = False):
        try:
            v = float(data[k])
        except (TypeError, ValueError):
            raise ValueError(f"{k}: phải là số") from None
        if not lo <= v <= hi:
            raise ValueError(f"{k}: phải trong khoảng {lo:g}–{hi:g}")
        return int(v) if as_int or v.is_integer() else v
    if "claude_parallel" in data:
        set_channel_value("studio", "claude_parallel", num("claude_parallel", 1, PARALLEL_MAX, True))
    if "usd_to_vnd" in data:
        set_channel_value("costs", "usd_to_vnd", num("usd_to_vnd", 0, 1e6))
    if "budget_month_usd" in data:
        set_channel_value("costs", "budget_month_usd", num("budget_month_usd", 0, 1e6))
    return settings_state()


def conflict(action: str, ep: str | None) -> str | None:
    """Lý do không được chạy việc này lúc này (None = chạy được). Gọi trong LOCK.

    - Mỗi tập chỉ một việc một lúc (Claude hay lệnh đều ghi vào cùng thư mục tập).
    - Lệnh thường (render, giọng, kiểm tra…) chạy từng cái một — nặng CPU/GPU.
    - Việc Claude chạy song song tối đa studio.claude_parallel, trừ khi đụng nhau:
      việc tự chọn chủ đề (viết nháp N tập, đề xuất 10 chủ đề) chạy một mình để không trùng chủ đề,
      yêu cầu chung không gắn tập có thể sửa bất cứ đâu nên chạy một mình."""
    run = running_jobs()
    if action == "tiktok_due":      # việc nền nhẹ (chỉ gửi mạng) — không chặn và không bị chặn bởi render
        return "Đang đăng TikTok" if any(j.action == "tiktok_due" for j in run) else None
    run = [j for j in run if j.action != "tiktok_due"]
    if ep and any(j.episode == ep for j in run):
        return EP_BUSY
    if not action.startswith("claude_"):
        if any(not j.action.startswith("claude_") for j in run):
            return "Đang có một lệnh (render, giọng, kiểm tra…) chạy — mỗi lúc một lệnh để máy không quá tải"
        return None
    cl = [j for j in run if j.action.startswith("claude_")]
    if any(j.action == "claude_ask" and not j.episode for j in cl):
        return "Claude đang làm một yêu cầu chung (không gắn tập) — đợi xong"
    if action == "claude_ask" and not ep and cl:
        return "Yêu cầu không gắn tập phải chạy một mình — đợi các việc Claude khác xong, hoặc mở một tập rồi gửi"
    acts = {j.action for j in cl}
    if action in PLANNERS and acts & set(PLANNERS):
        return "Claude đang chọn/đề xuất chủ đề — đợi xong để không trùng chủ đề"
    if action == "claude_draft" and "claude_pick" in acts:
        return "Claude đang viết nháp chủ đề bạn đã chọn — đợi xong để không viết trùng chủ đề"
    if action == "claude_pick" and acts & set(PLANNERS):
        return "Claude đang tự chọn/đề xuất chủ đề — đợi xong rồi hãy chọn"
    n = claude_parallel()
    if len(cl) >= n:
        return f"Đã chạy đủ {n} việc Claude song song (channel.yaml → studio.claude_parallel) — đợi một việc xong"
    return None


def jobs_info() -> list[dict]:
    """Mọi việc đang chạy + vài việc xong gần nhất (không kèm nhật ký)."""
    js = sorted(JOBS.values(), key=lambda j: -j.id)
    keep = [j for j in js if j.code is None] + [j for j in js if j.code is not None][:8]
    return [j.info(None) for j in sorted(keep, key=lambda j: j.id)]


def child_env(engine: str | None = None) -> dict:
    env = dict(os.environ)
    if engine:      # tiến trình AI: upload.py / tiktok.py từ chối đăng thật (common.refuse_if_agent)
        env[AGENT_ENV] = engine
    # để Claude (và mọi lệnh con) gọi `python` là đúng Python của .venv đang chạy giao diện
    env["PATH"] = str(Path(PY).parent) + os.pathsep + env.get("PATH", "")
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUNBUFFERED"] = "1"
    # Claude -p thoát khi hết lượt và giết mọi thứ chạy nền. Mặc định lệnh quá 2 phút bị tự chuyển xuống nền (dù skill
    # dặn chạy tiền cảnh) nên render chết giữa chừng → tắt hẳn, và cho lệnh tiền cảnh đủ giờ để chờ tới lượt và render xong.
    env["CLAUDE_CODE_DISABLE_BACKGROUND_TASKS"] = "1"
    env["BASH_DEFAULT_TIMEOUT_MS"] = env["BASH_MAX_TIMEOUT_MS"] = "21600000"
    env.update(proxy_env())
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
    if action == "publish":
        # chỉ từ hộp thoại Đăng của chủ kênh (đã xem kế hoạch + tick xác nhận) — upload thật lên YouTube
        if opts.get("confirm") is not True:
            raise ValueError("Cần xác nhận trong hộp thoại Đăng trước khi upload")
        plan = publish_plan(ep_dir(need()), str(opts.get("at") or ""), bool(opts.get("private")))
        if plan["blockers"]:
            raise ValueError(" ".join(plan["blockers"]))
        if not plan["has_secret"]:
            raise ValueError("Chưa kết nối YouTube: thiếu .secrets/client_secret.json (xem README mục 5)")
        if plan["nothing_left"]:
            raise ValueError("Video dài và các Shorts của tập này đều đã upload")
        # luôn truyền --at: video dài đã upload thì giờ này vẫn là mốc xếp lịch Shorts — khớp kế hoạch vừa xem
        at = ["--private"] if opts.get("private") else ["--at", plan["long"]["at"]]
        return "Đăng YouTube (hẹn giờ)", t("upload.py", need(), *at)
    if action == "tiktok_queue":
        # chỉ từ hộp thoại TikTok của chủ kênh (đã chọn quyền riêng tư + tick xác nhận)
        if opts.get("confirm") is not True:
            raise ValueError("Cần xác nhận trong hộp thoại TikTok trước khi xếp lịch")
        privacy = str(opts.get("privacy") or "")
        if privacy not in tiktok.PRIVACY:
            raise ValueError("Chọn quyền riêng tư cho bài đăng TikTok")
        conn = tiktok.connected()
        if not conn["has_app"] or not conn["has_token"]:
            raise ValueError("Chưa kết nối TikTok — xem README mục 5b (chạy python tools/tiktok.py login một lần)")
        args = [need(), "--privacy", privacy]
        if opts.get("now"):
            args.append("--now")
        elif opts.get("at"):
            args += ["--at", str(opts["at"])]
        only = [str(x) for x in (opts.get("only") or []) if str(x).replace("-", "").replace("_", "").isalnum()]
        if only:
            args += ["--only", ",".join(only)]
        args += [f for k, f in (("disable_comment", "--no-comment"), ("disable_duet", "--no-duet"),
                                ("disable_stitch", "--no-stitch")) if opts.get(k)]
        return "Đăng TikTok" + (" ngay" if opts.get("now") else " (xếp lịch)"), t("tiktok.py", *args)
    if action == "tiktok_due":
        return "TikTok: đăng Short tới giờ", t("tiktok.py", "due")
    raise ValueError(f"Lệnh không hỗ trợ: {action}")


# ------------------------------------------------------------------ AI chạy việc: Claude Code hay Cursor
ENGINE_FILE = STATE / "studio.json"         # lựa chọn trên giao diện (công tắc "AI" trên thanh đầu trang)
AI_NAME = {"claude": "Claude", "cursor": "Cursor"}
PROMPT_DIR = STATE / "agent_prompts"        # lời giao việc cho Cursor (ghi ra file để khỏi vướng trích dẫn của cmd.exe)
MODEL_RE = re.compile(r"^[\w.:/\-]{1,80}$")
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


def engine_state() -> dict:
    return {**engine_choice(), "has": {"claude": bool(claude_bin()), "cursor": bool(cursor_bin())}}


def set_engine(data: dict) -> dict:
    s = engine_choice()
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
        r = subprocess.run(exe_argv(exe) + ["--list-models"], cwd=str(ROOT), env=child_env(), capture_output=True,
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


def agent_cmd(action: str, ep: str | None, opts: dict) -> tuple[str, list[str], str | None, str]:
    """(nhãn, lệnh, lời nhắn qua stdin, engine) cho một việc AI — chạy bằng AI đang chọn trên giao diện."""
    if action == "claude_resume":           # tiếp tục phiên bằng đúng AI đã chạy nó (không đổi theo công tắc)
        e = resume_entry(str(opts.get("key", "")))
        engine = e.get("engine") if e.get("engine") in AI_NAME else "claude"
        why = f"hết giới hạn phiên {AI_NAME[engine]}" if e.get("limit") else "bị dừng giữa chừng"
        prompt = (f"Phiên làm việc này đã {why} trước khi xong việc. Làm tiếp đúng việc đang dở, không làm lại phần đã xong. "
                  "Trước khi đi tiếp, kiểm tra lại bước cuối cùng có thể chưa hoàn tất (vd file vừa viết nhưng chưa soát, "
                  "lệnh chưa chạy xong). Vẫn không có người trả lời câu hỏi — tự chọn phương án hợp lý và nói rõ ở cuối.")
        label = "↻ Tiếp tục: " + e["label"]
        if engine == "cursor":
            return label, cursor_cmd(prompt, e["session_id"]), None, engine
        return label, claude_base() + ["--resume", e["session_id"]], prompt, engine
    engine = engine_choice()["engine"]
    rest, skill, text, argv = ai_task(action, ep, opts)
    label = AI_NAME[engine] + rest
    if engine == "cursor":
        return label, cursor_cmd(cursor_skill_prompt(skill, text) if skill else text), None, engine
    base = claude_base()
    if not skill:
        return label, base, text, engine
    line = f"/{skill} {text}".strip()
    return (label, base + [line], None, engine) if argv else (label, base, line, engine)


def cost_line(m: costs.Meter, seconds: float) -> str:
    rate = costs.settings()["usd_to_vnd"]
    return f"💰 Chi phí: {costs.money(m.cost, rate)} · {costs.tokens_str(sum(m.tokens.values()))} · {costs.duration(seconds)}"


# ------------------------------------------------------------------ tiếp tục phiên Claude bị ngắt
RESUME_FILE = STATE / "claude_resume.json"
RESUME_LOCK = threading.Lock()
RESUME_DELAY = 180      # giây chờ thêm sau giờ reset hạn mức rồi mới tự tiếp tục
MAX_AUTO_TRIES = 3      # tự tiếp tục tối đa bấy nhiêu lần liên tiếp vẫn hết hạn mức thì dừng, chờ bạn bấm
LIMIT_RE = re.compile(r"\blimit\b.*?\bresets?\s+(?:(?P<mon>[A-Za-z]{3})[a-z]*\.?\s+(?P<day>\d{1,2}),?\s+(?:at\s+)?)?"
                      r"(?P<h>\d{1,2})(?::(?P<m>\d{2}))?\s*(?P<ap>am|pm)?(?:\s*\((?P<tz>[^)]+)\))?", re.I | re.S)
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()


def is_limit_error(text: str) -> bool:
    t = text.lower()
    return "limit" in t and ("hit your" in t or "reached" in t or "resets" in t)


def limit_reset_at(text: str, now: datetime | None = None) -> float | None:
    """'You've hit your session limit · resets 6:20pm (Asia/Saigon)' → epoch giây của lần reset kế tiếp."""
    m = LIMIT_RE.search(text or "")
    if not m:
        return None
    tz = None
    if m["tz"]:
        try:
            from zoneinfo import ZoneInfo
            tz = ZoneInfo(m["tz"].strip())
        except Exception:  # noqa: BLE001 — múi giờ lạ / thiếu tzdata → dùng giờ máy
            tz = None
    if now is None:
        now = datetime.now(tz) if tz else datetime.now().astimezone()
    hour, minute = int(m["h"]), int(m["m"] or 0)
    if m["ap"]:
        hour = hour % 12 + (12 if m["ap"].lower() == "pm" else 0)
    if hour > 23 or minute > 59:
        return None
    if m["mon"] and m["mon"][:3].lower() in MONTHS:
        try:
            at = now.replace(month=MONTHS.index(m["mon"][:3].lower()) + 1, day=int(m["day"]), hour=hour, minute=minute,
                             second=0, microsecond=0)
        except ValueError:
            return None
        if at < now - timedelta(days=1):
            at = at.replace(year=at.year + 1)
    else:
        at = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if at <= now - timedelta(minutes=1):
            at += timedelta(days=1)
    return at.timestamp()


def resume_state() -> dict:
    s = read_json(RESUME_FILE, None) or {}
    return {"auto": s.get("auto", True), "entries": s.get("entries", {})}


def resume_entry(key: str) -> dict:
    e = resume_state()["entries"].get(key)
    if not e or not e.get("session_id"):
        raise ValueError("Không còn phiên nào để tiếp tục")
    return e


def update_resume(fn) -> dict:
    with RESUME_LOCK:
        s = resume_state()
        fn(s)
        write_json(RESUME_FILE, s)
        return s


def resume_key(episode: str | None, action: str, opts: dict | None = None) -> str:
    key = f"{episode or ''}|{action}"       # mỗi tập × mỗi loại việc một điểm tiếp tục
    if action == "claude_pick":             # viết nháp nhiều chủ đề song song → mỗi chủ đề một điểm
        key += "|" + sha1(str(((opts or {}).get("topic") or {}).get("title", "")))[:10]
    return key


def record_claude_end(job: Job, code: int) -> None:
    """Xong trọn vẹn → xoá điểm tiếp tục của việc này; bị ngắt mà có mã phiên → lưu để tiếp tục."""
    key = job.rkey
    ok = code == 0 and not job.error and not job.stopped
    if ok or not job.session_id:
        if ok:
            update_resume(lambda s: s["entries"].pop(key, None))
        return
    err = job.error or ("Bạn đã bấm Dừng" if job.stopped else f"{job.ai} thoát với mã {code}")
    limit = is_limit_error(err)
    reset = limit_reset_at(err) if limit else None
    tries = job.tries + 1 if job.action_resumed else 0
    entry = {"session_id": job.session_id, "label": job.base_label, "action": job.action, "episode": job.episode,
             "engine": job.engine,
             "ended": time.time(), "error": err[:400], "limit": limit, "reset_at": reset,
             # chỉ tự tiếp tục khi biết chắc giờ reset hạn mức; lỗi khác hoặc tự bấm Dừng → chờ bạn bấm
             "resume_at": reset + RESUME_DELAY if reset and tries < MAX_AUTO_TRIES and not job.stopped else None,
             "tries": tries, "progress": job.make.state() if job.make else None}
    update_resume(lambda s: s["entries"].__setitem__(key, entry))
    if entry["resume_at"]:
        job.add("↻ Sẽ tự tiếp tục phiên lúc " + datetime.fromtimestamp(entry["resume_at"]).strftime("%H:%M")
                + " (tắt được trên giao diện)")
    else:
        job.add(f"↻ Bấm “Tiếp tục phiên” để {job.ai} làm tiếp từ chỗ dừng")


def start_resume(key: str, auto: bool = False) -> Job:
    e = resume_entry(key)
    job = start_job("claude_resume", e.get("episode"), {"key": key})
    # chỉ xoá giờ hẹn sau khi đã chạy được (vướng việc khác thì start_job báo lỗi, giữ nguyên hẹn)
    update_resume(lambda s: s["entries"].get(key, {}).update(resume_at=None))
    if auto:
        job.add("▸ Tự tiếp tục sau khi hạn mức Claude đã reset")
    return job


def auto_resume_loop() -> None:
    while True:
        time.sleep(20)
        try:
            s = resume_state()
            if not s["auto"]:
                continue
            due = [(e["resume_at"], k) for k, e in s["entries"].items() if e.get("resume_at") and e["resume_at"] <= time.time()]
            for _, k in sorted(due):
                try:
                    start_resume(k, auto=True)
                except ValueError:      # vướng việc đang chạy → lần quét sau thử lại
                    pass
        except Exception as e:  # noqa: BLE001 — luồng nền không được chết
            print("auto-resume:", e, flush=True)


def tiktok_loop() -> None:
    """TikTok không có hẹn giờ → quét mỗi phút, có Short tới giờ thì chạy `tiktok.py due` (hiện trong danh sách việc)."""
    while True:
        time.sleep(60)
        try:
            if tiktok.has_due():
                start_job("tiktok_due", None, {})
        except ValueError:          # đang có lượt đăng chạy → phút sau
            pass
        except Exception as e:  # noqa: BLE001 — luồng nền không được chết
            print("tiktok:", e, flush=True)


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


def unfinished_render(ep: str) -> str | None:
    """Lý do bản render cuối của tập chưa hoàn tất (None = đủ file). Dựa vào file trên đĩa, không dựa vào lời báo của Claude."""
    d = ep_dir(ep)
    script = read_json(d / "script.json", {})
    slug = script.get("slug") or ep
    want = [f"{slug}.mp4"] + [f"{slug}-short-{s['id']}.mp4" for s in script.get("shorts", [])]
    missing = [n for n in want if not (d / "output" / n).exists()]
    if missing:
        return "Claude kết thúc nhưng render chưa xong — thiếu " + ", ".join(missing)
    parts = list((d / "build" / "seg" / "full").rglob("*.part.mp4"))
    if parts:
        return f"Claude kết thúc nhưng render chưa xong — còn {len(parts)} đoạn dở ({parts[0].name})"
    return None


def start_job(action: str, ep: str | None, opts: dict) -> Job:
    if ep:
        ep_dir(ep)
    is_claude = action.startswith("claude_")       # mọi việc AI (Claude Code hoặc Cursor) — tên action giữ nguyên
    engine = None
    if is_claude:
        label, cmd, stdin_text, engine = agent_cmd(action, ep, opts)
    else:
        (label, cmd), stdin_text = tool_cmd(action, ep, opts), None
    resumed = resume_entry(str(opts.get("key", ""))) if action == "claude_resume" else None
    real = resumed["action"] if resumed else action     # giữ action gốc để giao diện xử lý kết quả như lần chạy đầu
    with LOCK:
        why = conflict(real, ep)
        if why:
            raise ValueError(why)
        job = Job(max(JOBS, default=0) + 1, label, ep, real)
        job.before = costs.episode_dirs()
        job.rkey = str(opts.get("key")) if resumed else resume_key(ep, action, opts)
        if real in CREATES:
            for j in running_jobs():
                if j.action in CREATES:
                    j.solo = job.solo = False
        JOBS[job.id] = job
    job.action_resumed = bool(resumed)
    job.engine = engine or "claude"
    if real == "claude_make":
        job.make = MakeProgress(Episode(ep_dir(ep)), resumed.get("progress") if resumed else None)
    if resumed:
        job.base_label, job.tries = resumed["label"], resumed.get("tries", 0)
    job.add("$ " + " ".join(Path(c).name if i < 2 else c for i, c in enumerate(cmd)))

    def work() -> None:
        code = -1
        try:
            job.proc = subprocess.Popen(
                cmd, cwd=str(ROOT), env=child_env(engine), text=True, encoding="utf-8", errors="replace",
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
                        job.note_paths(ev)
                        if job.make:
                            job.make.feed(ev)
                        job.session_id = ev.get("session_id") or job.session_id
                        if ev.get("type") == "result" and ev.get("is_error"):
                            job.error = str(ev.get("result") or ev.get("subtype"))
                        for l in describe_event(ev, job.ai):
                            job.add(l)
                        if ev.get("type") == "result" and job.meter.cost is not None:
                            job.add(cost_line(job.meter, time.time() - job.started))
                        elif ev.get("type") == "result" and job.engine == "cursor":
                            job.add(f"💰 Cursor không báo token/chi phí — xem Settings → Plan & Usage trong Cursor · "
                                    f"{costs.duration(time.time() - job.started)}")
                        continue
                    except (json.JSONDecodeError, AttributeError):
                        pass
                job.add(line)
            code = job.proc.wait()
        except Exception as e:  # noqa: BLE001
            job.add(f"✗ {e}")
            code = -1
        if job.action == "claude_make" and code == 0 and not job.error and not job.stopped:
            why = unfinished_render(ep)
            if why:     # Claude báo xong không có nghĩa là có video — tin vào file, và cho bấm Tiếp tục phiên
                job.error = why
                job.add("✗ " + why)
                code = 1
        if job.meter and job.meter.cost is None and sum(job.meter.tokens.values()):
            job.add(f"⚠ {job.ai} dừng giữa chừng — chưa có số chốt, đã dùng khoảng {costs.tokens_str(sum(job.meter.tokens.values()))}")
        try:
            with COST_LOCK:
                job.record_cost(code)
        except OSError as e:
            job.add(f"⚠ Không ghi được sổ chi phí: {e}")
        if is_claude:
            try:
                record_claude_end(job, code)
            except Exception as e:  # noqa: BLE001
                job.add(f"⚠ Không lưu được điểm tiếp tục: {e}")
        job.add(f"— kết thúc (mã {code}) sau {round(time.time() - job.started)}s")
        job.code = code     # đặt sau cùng: giao diện thấy xong thì sổ chi phí và điểm tiếp tục đã ghi xong

    threading.Thread(target=work, daemon=True).start()
    return job


def pick_topics(ids: list[str]) -> dict:
    """Viết nháp các chủ đề đã chọn, mỗi chủ đề một phiên AI; hết chỗ song song thì vào hàng chờ. Gọi trong IDEAS_LOCK."""
    topics = [ideas._take(i)[1] for i in dict.fromkeys(ids)]
    if not topics:
        raise ValueError("Chưa chọn chủ đề nào")
    jobs, queued, errors = [], 0, []
    for t in topics:
        try:
            r = queue_run("claude_pick", None, {"topic": t})     # báo lỗi → chưa ghi lịch sử
        except ValueError as e:
            errors.append(f"{t['title']}: {e}")
            continue
        ideas.mark(t["id"], "chosen")
        if r["job"]:
            jobs.append(r["job"])
        else:
            queued += 1
    if not jobs and not queued:
        raise ValueError("; ".join(errors))
    return {"jobs": jobs, "queued": queued, "errors": errors, "queue": queue_info()}


def stop_job(job: Job) -> None:
    if job.proc and job.code is None:
        job.stopped = True      # đặt trước khi giết tiến trình: luồng đọc log dựa vào cờ này khi ghi điểm tiếp tục
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(job.proc.pid), "/T", "/F"], capture_output=True)
        else:
            job.proc.kill()
        job.add("— đã dừng theo yêu cầu")


# ------------------------------------------------------------------ hàng chờ chung
QUEUE_FILE = STATE / "job_queue.json"
QUEUE_LOCK = threading.Lock()       # đọc–sửa–ghi hàng chờ; thứ tự khoá: IDEAS_LOCK → QUEUE_LOCK → LOCK / RESUME_LOCK
QUEUE_SCAN = 5          # giây giữa hai lần xem có việc nào đến lượt
LIMIT_WAIT = 1800       # hết hạn mức mà không rõ giờ reset → hoãn việc AI trong hàng chờ bấy nhiêu giây
QUEUE_WHY: dict[str, str] = {}      # id việc → lý do đang chờ, tính lại mỗi lần quét nên không cần lưu
# Không xếp hàng: xác nhận đăng của chủ kênh chỉ có giá trị lúc bấm, không được tự chạy khi vắng mặt;
# tiktok_due là việc nền, claude_resume đã có đường tự tiếp tục riêng.
NO_QUEUE = ("publish", "tiktok_queue", "tiktok_due", "claude_resume")


def queue_items() -> list[dict]:
    try:
        return (read_json(QUEUE_FILE, None) or {}).get("items", [])
    except ValueError:      # file hỏng (tắt máy giữa lúc ghi) — đừng làm hỏng cả giao diện
        return []


def queue_hold() -> float | None:
    """Lúc việc AI trong hàng được chạy lại nếu AI đang chọn vừa hết hạn mức (None = không hoãn). Không hoãn thì mọi việc
    trong hàng sẽ lần lượt chạy và thất bại ngay. Hoãn quá giờ tự tiếp tục một chút để các phiên bị ngắt được làm tiếp trước."""
    engine = engine_choice()["engine"]
    with RESUME_LOCK:
        entries = resume_state()["entries"].values()
    until = [e["reset_at"] + RESUME_DELAY + 60 if e.get("reset_at") else e.get("ended", 0) + LIMIT_WAIT
             for e in entries if e.get("limit") and e.get("engine", "claude") == engine]
    return max((u for u in until if u > time.time()), default=None)


def queue_info() -> dict:
    with QUEUE_LOCK:
        items = [{**{k: v for k, v in i.items() if k != "opts"}, "why": QUEUE_WHY.get(i["id"], "")} for i in queue_items()]
        return {"items": items, "hold_until": queue_hold()}


def drain_queue() -> dict[str, Job]:
    """Chạy các việc đến lượt theo thứ tự xếp hàng; trả về {id trong hàng: việc vừa chạy}. Gọi trong QUEUE_LOCK.

    Việc của cùng một tập luôn chạy đúng thứ tự (vd tạo giọng rồi mới render). Việc bị chặn vì hết chỗ hoặc cần chạy một
    mình thì giữ cả làn của nó, để việc xếp sau không chen lên mãi; còn chờ riêng một tập bận thì không cản các tập khác.
    Tập dựng video không còn Đã duyệt (trả về nháp, đã dựng bằng cách khác) hoặc tập bị xoá thì việc tự rời hàng chờ.
    Việc đã chạy cũng rời hàng: nếu bị ngắt thì đi theo đường "Tiếp tục phiên", không tự làm lại từ đầu."""
    items, left, started = queue_items(), [], {}
    hold = queue_hold()
    eps, stuck, why_now = set(), set(), {}
    for it in items:
        action, ep = it["action"], it.get("episode")
        if ep:
            try:
                d = ep_dir(ep)
            except ValueError:
                continue
            if action == "claude_make":
                try:
                    if read_json(d / "script.json", {}).get("status") != "approved":
                        continue
                except (ValueError, OSError):       # script.json đang được ghi dở → lần quét sau xem lại
                    left.append(it)
                    continue
        it = {k: v for k, v in it.items() if k != "error"}
        lane = "ai" if action.startswith("claude_") else "cmd"
        hard = True     # True = giữ cả làn
        if hold and lane == "ai":
            why = "AI đang hết hạn mức"
        elif ep in eps:
            why, hard = "Đợi việc xếp trước của tập này", False
        elif lane in stuck:
            why = "Đợi việc xếp trước"
        else:
            with LOCK:      # hỏi trước: start_job còn dựng lệnh (Cursor ghi file lời nhắn), không gọi nó mỗi lần quét
                why = conflict(action, ep)
            if why == EP_BUSY:
                hard = False
            if not why:
                try:
                    started[it["id"]] = start_job(action, ep, it.get("opts") or {})
                    continue
                except ValueError as e:     # vd chưa cài Claude — giữ chỗ trong hàng và báo lên giao diện
                    it["error"] = why = str(e)
                    hard = False
        why_now[it["id"]] = why
        if ep:
            eps.add(ep)
        if hard:
            stuck.add(lane)
        left.append(it)
    QUEUE_WHY.clear()
    QUEUE_WHY.update(why_now)
    if left != items:
        write_json(QUEUE_FILE, {"items": left})
    return started


def queue_run(action: str, ep: str | None, opts: dict) -> dict:
    """Xếp việc vào cuối hàng; có chỗ thì chạy luôn (cùng một đường với lúc đến lượt, nên không thể chen hàng)."""
    if action in NO_QUEUE:
        raise ValueError("Việc này không xếp hàng được")
    if ep:
        d = ep_dir(ep)
        if action == "claude_make" and read_json(d / "script.json", {}).get("status") != "approved":
            raise ValueError("Chỉ xếp hàng được tập đã duyệt")
    if action.startswith("claude_"):        # kiểm tra đầu vào ngay, đừng để tới lượt mới báo lỗi
        label = AI_NAME[engine_choice()["engine"]] + ai_task(action, ep, opts)[0]
    else:
        label = tool_cmd(action, ep, opts)[0]
    item = {"id": secrets.token_hex(4), "action": action, "episode": ep, "opts": opts, "label": label, "queued_at": time.time()}
    with QUEUE_LOCK:
        items = queue_items()
        if any(i["action"] == action and i.get("episode") == ep and i.get("opts") == opts for i in items):
            raise ValueError("Việc này đã ở trong hàng chờ")
        with LOCK:
            if action == "claude_make" and any(j.episode == ep and j.action == action for j in running_jobs()):
                raise ValueError("Tập này đang được dựng")
        write_json(QUEUE_FILE, {"items": items + [item]})
        job = drain_queue().get(item["id"])
        rest = queue_items()
        failed = next((i.get("error") for i in rest if i["id"] == item["id"] and i.get("error")), None)
        if failed:      # vừa bấm đã lỗi → báo ngay, đừng để lại trong hàng
            write_json(QUEUE_FILE, {"items": [i for i in rest if i["id"] != item["id"]]})
            raise ValueError(failed)
    return {"job": job.info() if job else None, "queue": queue_info()}


def queue_remove(qid: str) -> dict:
    with QUEUE_LOCK:
        items = queue_items()
        gone = next((i for i in items if i["id"] == qid), None)
        write_json(QUEUE_FILE, {"items": [i for i in items if i["id"] != qid]})
    if gone and gone["action"] == "claude_pick":        # chủ đề chưa kịp viết → cho chọn lại được
        title = gone["opts"]["topic"]["title"]
        with IDEAS_LOCK:
            rec = next((t for t in reversed(ideas.load_history()["chosen"]) if t.get("title") == title), None)
            if rec:
                ideas.restore("chosen", rec["at"], title)
    return {"queue": queue_info()}


def queue_loop() -> None:
    while True:
        time.sleep(QUEUE_SCAN)
        try:
            with QUEUE_LOCK:
                drain_queue()
        except Exception as e:  # noqa: BLE001 — luồng nền không được chết
            print("hàng chờ:", e, flush=True)


def tiktok_waiting() -> list[dict]:
    """Các Short đang chờ giờ đăng hoặc đang đăng dở — để hiện trên Bảng việc."""
    out = []
    try:
        for d, st in tiktok.all_states():
            for sid, e in st["shorts"].items():
                if e.get("state") in ("queued", "posting", "processing"):
                    out.append({"episode": d.name, "short": sid, "state": e["state"],
                                "at": datetime.fromisoformat(e["at"]).timestamp() if e.get("at") else None})
    except (ValueError, OSError, KeyError):     # tiktok.json đang được ghi dở → lần hỏi sau
        return []
    return sorted(out, key=lambda x: x["at"] or 0)


def jobs_state() -> dict:
    return {"jobs": jobs_info(), "resume": resume_state(), "parallel": claude_parallel(), "queue": queue_info(),
            "render": render_tickets(), "tiktok": tiktok_waiting()}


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

    def send_download(self, body: bytes, name: str, ctype: str) -> None:
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(name)}")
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
                                       "resume": resume_state(), "jobs": jobs_info(), "parallel": claude_parallel(),
                                       "engine": engine_state(), "queue": queue_info()})
            if path == "/api/settings":
                return self.send_json(settings_state())
            if path == "/api/engine/models":
                return self.send_json({"models": cursor_models()})
            if path == "/api/jobs":
                return self.send_json(jobs_state())
            if path == "/api/ideas":
                h = ideas.load_history()
                with IDEAS_LOCK:        # load_suggestions có thể ghi lại file
                    sug = ideas.load_suggestions()
                return self.send_json({"suggestions": sug, "history": h,
                                       "used": len(ideas.used_topics()),
                                       "criteria": {k: {"weight": w, "label": lb, "help": hp}
                                                    for k, (w, lb, hp) in ideas.CRITERIA.items()}})
            if path == "/api/handoff/prompt":
                q = {k: v[0] for k, v in parse_qs(u.query).items()}
                hint = " ".join(q.get("hint", "").split())[:300]
                text = handoff.ideas_prompt(int(q.get("n") or 10), hint) if q.get("kind") == "ideas" \
                    else handoff.script_prompt(q.get("topic", ""), hint)
                return self.send_json({"prompt": text})
            if path == "/api/costs":
                entries = costs.load()
                month = parse_qs(u.query).get("month", [time.strftime("%Y-%m")])[0]
                return self.send_json({"month": costs.summarize(entries, month), "all": costs.summarize(entries),
                                       "months": sorted({str(e.get("at", ""))[:7] for e in entries if e.get("at")}, reverse=True),
                                       "recent": entries[-40:][::-1], "settings": costs.settings(), "kinds": costs.KINDS})
            if path == "/api/calendar":
                weeks = int(parse_qs(u.query).get("weeks", ["12"])[0])
                return self.send_json(calendar_data(max(1, min(weeks, 52))))
            if path.startswith("/api/episode/") and path.endswith("/publish-plan"):
                q = {k: v[0] for k, v in parse_qs(u.query).items()}
                return self.send_json(publish_plan(ep_dir(path.split("/")[3]), q.get("at", ""), q.get("private") == "1"))
            if path.startswith("/api/episode/") and path.endswith("/tiktok-plan"):
                q = {k: v[0] for k, v in parse_qs(u.query).items()}
                d = ep_dir(path.split("/")[3])
                plan = tiktok.make_plan(upload.resolve_episode(str(d)), load_channel(), q.get("at") or None)
                return self.send_json(tiktok.plan_json(plan))
            if path.startswith("/api/episode/") and path.endswith("/export"):
                fmt = parse_qs(u.query).get("fmt", ["md"])[0]
                text, name, ctype = export_script.export(ep_dir(path.split("/")[3]), fmt, rate)
                return self.send_download(text.encode("utf-8"), name, ctype)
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
                if parts[3] == "published":
                    mark_published(d, data)
                    return self.send_json({"ok": True})
                if parts[3] == "tiktok-cancel":
                    try:
                        done = tiktok.cancel(d, str(data["id"]) if data.get("id") else None)
                    except tiktok.TikTokError as e:
                        raise ValueError(str(e)) from None
                    return self.send_json({"ok": True, "cancelled": done})
                if parts[3] == "unpublish":
                    unmark_published(d)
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
                with IDEAS_LOCK:
                    if parts[2] == "pick":
                        return self.send_json(pick_topics([str(i) for i in (data.get("ids") or [data.get("id")])]))
                    if parts[2] == "dismiss":
                        ideas.mark(str(data.get("id")), "dismissed")
                        return self.send_json({"ok": True})
                    if parts[2] == "restore":
                        ideas.restore(str(data.get("kind")), str(data.get("at")), data.get("title"))
                        return self.send_json({"ok": True})
            if parts[:2] == ["api", "handoff"] and len(parts) == 3 and parts[2] == "import":
                if any(j.action.startswith("claude_") for j in running_jobs()):
                    raise ValueError("Claude đang chạy việc — đợi xong rồi hãy nhập")
                if data.get("kind") == "ideas":
                    return self.send_json(handoff.import_ideas(str(data.get("text", ""))))
                return self.send_json(handoff.import_script(str(data.get("text", "")), str(data.get("topic") or "")))
            if parts == ["api", "run"]:
                job = start_job(str(data.get("action")), data.get("episode") or None, data.get("opts") or {})
                return self.send_json(job.info())
            if parts == ["api", "queue", "run"]:
                return self.send_json(queue_run(str(data.get("action")), data.get("episode") or None, data.get("opts") or {}))
            if parts == ["api", "queue", "remove"]:
                return self.send_json(queue_remove(str(data.get("id") or "")))
            if parts == ["api", "settings"]:
                with LOCK:
                    return self.send_json(save_settings(data))
            if parts == ["api", "engine"]:
                return self.send_json(set_engine(data))
            if parts[:2] == ["api", "resume"] and len(parts) == 3:
                key = str(data.get("key") or "")
                if parts[2] == "start":
                    return self.send_json(start_resume(key).info())
                if parts[2] == "discard":
                    update_resume(lambda s: s["entries"].pop(key, None))
                    return self.send_json({"ok": True})
                if parts[2] == "auto":
                    update_resume(lambda s: s.__setitem__("auto", bool(data.get("on"))))
                    return self.send_json({"ok": True})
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
    threading.Thread(target=auto_resume_loop, daemon=True).start()
    threading.Thread(target=tiktok_loop, daemon=True).start()
    threading.Thread(target=queue_loop, daemon=True).start()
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
