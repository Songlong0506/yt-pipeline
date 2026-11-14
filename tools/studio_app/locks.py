"""Các khoá của Xưởng video — và THỨ TỰ lấy khoá, ghi một chỗ thay vì rải trong chú thích.

Một luồng chỉ được lấy thêm khoá có bậc CAO HƠN mọi khoá nó đang giữ (bậc thấp lấy trước). Hai khoá cùng bậc không bao
giờ giữ cùng lúc. Giữ đúng luật này thì không thể khoá chéo (deadlock):

    IDEAS_LOCK → TICK_LOCK → QUEUE_LOCK → EVAL_LOCK → JOBS_LOCK | RESUME_LOCK | COST_LOCK

Đặt biến môi trường YTP_LOCK_CHECK=1 (bộ test luôn đặt) thì lấy khoá sai thứ tự sẽ báo lỗi ngay thay vì âm thầm chờ
tới ngày hai luồng khoá chéo nhau.
"""
from __future__ import annotations

import os
import threading

CHECK = os.environ.get("YTP_LOCK_CHECK") == "1"
_held = threading.local()


class OrderedLock:
    def __init__(self, name: str, rank: int):
        self.name, self.rank = name, rank
        self._lock = threading.Lock()

    def acquire(self) -> bool:
        if CHECK:
            stack = _held.__dict__.setdefault("stack", [])
            worst = max(stack, key=lambda l: l.rank, default=None)
            if worst and worst.rank >= self.rank:
                raise RuntimeError(f"Sai thứ tự khoá: đang giữ {worst.name} (bậc {worst.rank}) mà lấy {self.name} "
                                   f"(bậc {self.rank}) — xem tools/studio_app/locks.py")
            self._lock.acquire()
            stack.append(self)
            return True
        return self._lock.acquire()

    def release(self) -> None:
        if CHECK:
            _held.stack.remove(self)
        self._lock.release()

    def __enter__(self) -> "OrderedLock":
        self.acquire()
        return self

    def __exit__(self, *exc) -> None:
        self.release()


IDEAS_LOCK = OrderedLock("IDEAS_LOCK", 10)     # ideas/suggestions.json + topics.json: đọc–sửa–ghi từ nhiều luồng HTTP
TICK_LOCK = OrderedLock("TICK_LOCK", 20)       # mỗi lúc một lượt evalrun.eval_tick()
QUEUE_LOCK = OrderedLock("QUEUE_LOCK", 30)     # state/job_queue.json: đọc–sửa–ghi hàng chờ
EVAL_LOCK = OrderedLock("EVAL_LOCK", 40)       # eval.json của các lượt đánh giá
JOBS_LOCK = OrderedLock("JOBS_LOCK", 50)       # danh sách việc (jobs.JOBS): hỏi conflict() rồi thêm việc là một bước
RESUME_LOCK = OrderedLock("RESUME_LOCK", 50)   # state/claude_resume.json
COST_LOCK = OrderedLock("COST_LOCK", 50)       # state/costs.jsonl: nhiều việc xong cùng lúc
