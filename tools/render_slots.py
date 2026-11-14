"""Máy render: mỗi lúc một tập.

Khoá của hệ điều hành giữ an toàn (tự nhả khi tiến trình chết, kể cả bị taskkill). Phiếu trong state/render_slots/ chỉ
để biết thứ tự chờ và hiện lên Bảng việc của Xưởng video.
Bản sao repo của trang 🧪 Đánh giá (tools/evals.py) có thư mục state/ riêng: Xưởng video đặt YTP_RENDER_SLOTS để chúng
vẫn xếp hàng chung máy render với repo thật, và YTP_RENDER_TAG để phiếu của chúng không trùng tên tập thật.
"""
from __future__ import annotations

import atexit
import json
import os
from pathlib import Path
import threading
import time

from core import info, STATE, write_json


# Khoá của hệ điều hành giữ an toàn (tự nhả khi tiến trình chết, kể cả bị taskkill). Phiếu trong state/render_slots/ chỉ để
# biết thứ tự chờ và hiện lên Bảng việc của Xưởng video.
# Bản sao repo của trang 🧪 Đánh giá (tools/evals.py) có thư mục state/ riêng: Xưởng video đặt YTP_RENDER_SLOTS để chúng vẫn xếp
# hàng chung máy render với repo thật, và YTP_RENDER_TAG để phiếu của chúng không trùng tên tập thật.
RENDER_SLOTS = Path(os.environ["YTP_RENDER_SLOTS"]) if os.environ.get("YTP_RENDER_SLOTS") else STATE / "render_slots"


RENDER_ALIVE = 20       # giây không thấy nhịp tim thì coi tiến trình đã chết


RENDER_KEEP = 900       # giữ chỗ của lệnh vừa bị ngắt: AI hết timeout rồi chạy lại đúng lệnh thì không mất lượt


_render_lock = None     # file khoá phải mở suốt đời tiến trình


_render_slot = None     # (file phiếu, nội dung phiếu) của tiến trình này, có khi đã tới lượt render


def render_tickets() -> list[dict]:
    """Các lệnh render còn sống: lệnh đang render trước, rồi các lệnh đang chờ theo thứ tự đến trước."""
    if not RENDER_SLOTS.exists():
        return []
    out, now = [], time.time()
    for f in RENDER_SLOTS.glob("*.json"):
        try:
            age = now - f.stat().st_mtime
            if age > RENDER_KEEP:
                f.unlink()
            elif age <= RENDER_ALIVE:
                out.append(json.loads(f.read_text(encoding="utf-8")))
        except (OSError, ValueError):       # file vừa bị xoá hoặc đang ghi dở → lần sau xem lại
            pass
    return sorted(out, key=lambda t: (t.get("state") != "running", t.get("queued_at", 0)))


def _try_lock(f) -> bool:
    try:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.lockf(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def take_render_slot(episode: str, mode: str) -> None:
    """Chờ tới lượt render rồi giữ chỗ tới khi tiến trình kết thúc — nhiều phiên AI dựng video không render chồng nhau."""
    global _render_lock, _render_slot
    episode = os.environ.get("YTP_RENDER_TAG", "") + episode
    RENDER_SLOTS.mkdir(parents=True, exist_ok=True)
    path = RENDER_SLOTS / f"{episode}.json"
    queued = time.time()
    try:
        if queued - path.stat().st_mtime <= RENDER_KEEP:
            queued = json.loads(path.read_text(encoding="utf-8"))["queued_at"]
    except (OSError, ValueError, KeyError):
        pass
    ticket = {"episode": episode, "mode": mode, "pid": os.getpid(), "queued_at": queued, "state": "waiting"}
    write_json(path, ticket)

    def beat() -> None:
        while True:
            time.sleep(RENDER_ALIVE / 4)
            try:
                if path.exists():
                    os.utime(path)
                else:
                    write_json(path, ticket)
            except OSError:
                pass

    def drop() -> None:
        try:
            if json.loads(path.read_text(encoding="utf-8")).get("pid") == os.getpid():
                path.unlink()
        except (OSError, ValueError):
            pass

    atexit.register(drop)
    threading.Thread(target=beat, daemon=True).start()
    lock, told = open(RENDER_SLOTS / ".lock", "a+b", buffering=0), False
    while True:
        waiting = [t for t in render_tickets() if t.get("state") != "running"]
        if (not waiting or waiting[0].get("episode") == episode) and _try_lock(lock):
            break
        if not told:
            info("⏳ Đang chờ tới lượt render (máy chỉ render một tập một lúc) — lệnh này tự chạy khi đến lượt, đừng huỷ")
            told = True
        time.sleep(2)
    _render_lock = lock
    ticket.update(state="running", started_at=time.time())
    write_json(path, ticket)
    _render_slot = (path, ticket)


def render_progress(**fields) -> None:
    """Ghi tiến độ lên phiếu render để Bảng việc vẽ thanh tiến độ: stage (frames|finish), done, total, eta_at (giờ dự kiến xong)."""
    if _render_slot is None:
        return
    path, ticket = _render_slot
    ticket.update(fields)
    tmp = path.with_suffix(".tmp")
    try:
        tmp.write_text(json.dumps(ticket, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, path)               # thay nguyên khối: ghi liên tục mà Xưởng video không bao giờ đọc phải file dở
    except OSError:                         # Windows không cho thay file đang có người đọc → lần báo sau ghi đè
        pass
