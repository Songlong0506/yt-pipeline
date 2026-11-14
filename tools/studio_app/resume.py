"""Tiếp tục phiên AI bị ngắt (hết hạn mức, lỗi, bấm Dừng): điểm tiếp tục lưu ở state/claude_resume.json, bấm
"Tiếp tục phiên" hoặc tự tiếp tục vài phút sau giờ reset hạn mức.
"""
from __future__ import annotations

from datetime import datetime, timedelta
import re
import time

from common import read_json, sha1, STATE, write_json

from . import evalrun, jobs, locks


RESUME_FILE = STATE / "claude_resume.json"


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
    if not e or not (e.get("session_id") or e.get("phase")):
        raise ValueError("Không còn phiên nào để tiếp tục")
    return e


def update_resume(fn) -> dict:
    with locks.RESUME_LOCK:
        s = resume_state()
        fn(s)
        write_json(RESUME_FILE, s)
        return s


def resume_key(episode: str | None, action: str, opts: dict | None = None) -> str:
    key = f"{episode or ''}|{action}"       # mỗi tập × mỗi loại việc một điểm tiếp tục
    if action == "claude_pick":             # viết nháp nhiều chủ đề song song → mỗi chủ đề một điểm
        key += "|" + sha1(str(((opts or {}).get("topic") or {}).get("title", "")))[:10]
    if action in jobs.EVAL_ACTIONS:              # mỗi bài / lượt chấm của mỗi lượt đánh giá một điểm
        key += f"|{(opts or {}).get('eval')}|{evalrun.eval_role(action, opts or {})}"
    return key


def record_claude_end(job: jobs.Job, code: int) -> None:
    """Xong trọn vẹn → xoá điểm tiếp tục của việc này; bị ngắt mà có mã phiên → lưu để tiếp tục."""
    key = job.rkey
    ok = code == 0 and not job.error and not job.stopped
    if job.eval and (job.eval["role"].startswith("judge") or evalrun.eval_task(job.eval["id"], active=True) is None):
        ok = True       # lượt chấm lỗi thì chấm lại từ đầu; lượt đánh giá đã dừng/xoá thì không còn gì để tiếp tục
    if ok or not (job.session_id or job.phase):
        if ok:
            update_resume(lambda s: s["entries"].pop(key, None))
        return
    err = job.error or ("Bạn đã bấm Dừng" if job.stopped else f"{job.ai} thoát với mã {code}")
    limit = is_limit_error(err)
    reset = limit_reset_at(err) if limit else None
    tries = job.tries + 1 if job.action_resumed else 0
    entry = {"session_id": job.session_id, "label": job.base_label, "action": job.action, "episode": job.episode,
             "channel": job.channel, "engine": job.engine, "model": job.model or None, "cwd": str(job.cwd) if job.cwd else None, "eval": job.eval,
             "phase": job.phase,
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


def start_resume(key: str, auto: bool = False) -> jobs.Job:
    e = resume_entry(key)
    job = jobs.start_job("claude_resume", e.get("episode"), {"key": key})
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
