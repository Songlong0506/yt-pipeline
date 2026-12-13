"""Nhật ký từng việc AI — để xem lại sau: mỗi lần gọi API tốn bao nhiêu token, đọc cache được bao nhiêu, chạy mất bao lâu,
lỗi gì. Mỗi việc AI của Xưởng video có một thư mục state/runs/<lượt>/:

    events.jsonl   stream-json thô Claude Code in ra (ảnh base64 được thay bằng một dòng ghi chú cho file khỏi phình)
    calls.jsonl    từng lần gọi API — do proxy nội bộ (tools/llm_proxy.py) ghi: token chốt của API, thời gian, mã HTTP,
                   phần mới của request (các tin nhắn sau câu trả lời trước của model) và câu trả lời. Không có file này (việc chạy khi tắt proxy) thì các
                   lần gọi được dựng lại từ events.jsonl — khi đó token ra của từng lần chỉ là số tạm (stream-json chỉ có
                   số chốt cho cả phiên).

Chỉ giữ KEEP lượt gần nhất (prune). Sổ chi phí (state/costs.jsonl) ghi mã lượt ở trường "run".
"""
from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
import re
import secrets
import shutil
import threading

from core import STATE

RUNS = STATE / "runs"
KEEP = 300                  # số lượt giữ lại
TEXT_MAX = 4000             # mỗi đoạn chữ trong calls.jsonl cắt còn chừng này ký tự
RUN_RE = re.compile(r"^[\w-]{1,80}$")
TOKEN_KEYS = ("input", "output", "cache_read", "cache_write")

_LOCK = threading.Lock()


def new_id(jid: int) -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S") + f"-{jid}-{secrets.token_hex(2)}"


def run_dir(run: str) -> Path:
    if not RUN_RE.match(run or ""):
        raise ValueError("Mã lượt không hợp lệ")
    return RUNS / run


# ------------------------------------------------------------------ làm gọn nội dung trước khi ghi
def strip_media(x):
    """Thay dữ liệu ảnh/tài liệu base64 bằng ghi chú cỡ file — nhật ký vẫn đọc được mà không nặng hàng MB mỗi ảnh."""
    if isinstance(x, dict):
        src = x.get("source")
        if isinstance(src, dict) and src.get("type") == "base64" and isinstance(src.get("data"), str):
            kb = len(src["data"]) * 3 // 4 // 1024
            return {**x, "source": {**src, "data": f"[{x.get('type', 'tệp')} {kb} KB — không lưu]"}}
        return {k: strip_media(v) for k, v in x.items()}
    if isinstance(x, list):
        return [strip_media(v) for v in x]
    return x


def clip(x, n: int = TEXT_MAX):
    """strip_media + cắt mọi chuỗi dài còn n ký tự (giữ cho calls.jsonl nhỏ)."""
    x = strip_media(x)
    if isinstance(x, str):
        return x if len(x) <= n else x[:n] + f"… [+{len(x) - n} ký tự]"
    if isinstance(x, dict):
        return {k: clip(v, n) for k, v in x.items()}
    if isinstance(x, list):
        return [clip(v, n) for v in x]
    return x


# ------------------------------------------------------------------ ghi
def _append(run: str, name: str, line: str) -> None:
    d = run_dir(run)
    with _LOCK:
        d.mkdir(parents=True, exist_ok=True)
        with open(d / name, "a", encoding="utf-8") as f:
            f.write(line.rstrip("\n") + "\n")


def event_line(run: str, line: str) -> None:
    """Một dòng Claude Code in ra: sự kiện stream-json (bỏ ảnh base64) hoặc chữ thường (lỗi, cảnh báo)."""
    line = line.rstrip("\r\n")
    if not line.strip():
        return
    try:
        ev = json.loads(line)
        out = json.dumps(strip_media(ev), ensure_ascii=False) if isinstance(ev, dict) else line
    except json.JSONDecodeError:
        out = json.dumps({"type": "_text", "text": line}, ensure_ascii=False)
    _append(run, "events.jsonl", out)


def append_call(run: str, rec: dict) -> None:
    _append(run, "calls.jsonl", json.dumps(rec, ensure_ascii=False))


# ------------------------------------------------------------------ đọc
def _read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            v = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(v, dict):
            out.append(v)
    return out


def load_calls(run: str) -> tuple[list[dict], str]:
    """(các lần gọi, nguồn): "proxy" = số chốt từ API; "stream" = dựng lại từ stream-json; "none" = chưa có gì."""
    d = run_dir(run)
    calls = _read(d / "calls.jsonl")
    if calls:
        return calls, "proxy"
    calls = calls_from_events(_read(d / "events.jsonl"))
    return calls, "stream" if calls else "none"


def files(run: str) -> dict:
    d = run_dir(run)
    return {n: (d / f"{n}.jsonl").exists() for n in ("events", "calls")}


def usage_tokens(u: dict | None) -> dict:
    """usage của Messages API → {input, output, cache_read, cache_write}."""
    u = u or {}
    return {"input": int(u.get("input_tokens") or 0), "output": int(u.get("output_tokens") or 0),
            "cache_read": int(u.get("cache_read_input_tokens") or 0),
            "cache_write": int(u.get("cache_creation_input_tokens") or 0)}


def _ts(s: str) -> float | None:
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def calls_from_events(events: list[dict]) -> list[dict]:
    """Dựng các lần gọi từ stream-json (việc chạy không qua proxy). Mỗi tin nhắn assistant = một lần gọi; input/cache
    là số thật, token ra là số tạm (stream-json ghi usage lúc bắt đầu trả lời); thời gian = từ sự kiện trước tới khối
    cuối của tin nhắn. Các lần gọi ngầm của Claude Code (đặt tên phiên…) không có trong stream-json."""
    calls: dict[str, dict] = {}
    order: list[str] = []
    last_t = None
    for ev in events:
        t = _ts(ev.get("timestamp", "")) if ev.get("timestamp") else None
        if ev.get("type") == "assistant":
            msg = ev.get("message") or {}
            mid = msg.get("id") or f"_{len(order)}"
            c = calls.get(mid)
            if c is None:
                c = calls[mid] = {"n": len(order) + 1, "at": ev.get("timestamp") or "", "model": msg.get("model") or "",
                                  "tokens": usage_tokens(msg.get("usage")), "status": 200, "ok": True, "approx": True,
                                  "stop": msg.get("stop_reason") or "", "tools": [], "response": [],
                                  "sub": bool(ev.get("parent_tool_use_id")), "_t0": last_t}
                order.append(mid)
            else:
                u = usage_tokens(msg.get("usage"))
                c["tokens"] = {k: max(c["tokens"][k], u[k]) for k in TOKEN_KEYS}
            for b in msg.get("content") or []:
                if isinstance(b, dict):
                    if b.get("type") == "tool_use":
                        c["tools"].append(b.get("name") or "")
                    c["response"].append(clip(b))
            if t and c.get("_t0"):
                c["ms"] = int((t - c["_t0"]) * 1000)
        if t:
            last_t = t
    out = []
    for mid in order:
        c = calls[mid]
        c.pop("_t0", None)
        out.append(c)
    return out


def summarize(calls: list[dict]) -> dict:
    tokens = {k: 0 for k in TOKEN_KEYS}
    for c in calls:
        for k in TOKEN_KEYS:
            tokens[k] += int((c.get("tokens") or {}).get(k) or 0)
    costs = [c.get("cost_usd") for c in calls]
    return {"n": len(calls), "errors": sum(1 for c in calls if not c.get("ok", True)),
            "ms": sum(int(c.get("ms") or 0) for c in calls), "tokens": tokens,
            "cost_usd": round(sum(costs), 6) if calls and all(v is not None for v in costs) else None}


def cache_pct(tokens: dict) -> float:
    """Phần trăm token đầu vào đọc từ cache (cache_read / (input + cache_read + cache_write))."""
    t = tokens or {}
    inp = sum(int(t.get(k) or 0) for k in ("input", "cache_read", "cache_write"))
    return round(int(t.get("cache_read") or 0) / inp * 100, 1) if inp else 0.0


class Stats:
    """Cộng dồn các lần gọi của một việc đang chạy (proxy báo về từng lần) — để hiện ngay trên giao diện và ghi sổ."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.calls: list[dict] = []

    def add(self, rec: dict) -> None:
        with self._lock:
            self.calls.append({k: rec.get(k) for k in ("ok", "ms", "tokens", "cost_usd")})

    def info(self) -> dict:
        with self._lock:
            s = summarize(self.calls)
        return {**s, "cache_pct": cache_pct(s["tokens"])}


# ------------------------------------------------------------------ dọn
def prune(keep: int = KEEP) -> int:
    """Xoá các lượt cũ, giữ keep lượt mới nhất (tên thư mục bắt đầu bằng thời điểm nên sắp theo tên là đúng thứ tự)."""
    if not RUNS.exists():
        return 0
    dirs = sorted((d for d in RUNS.iterdir() if d.is_dir()), key=lambda d: d.name)
    old = dirs[:-keep] if keep > 0 else dirs
    for d in old:
        shutil.rmtree(d, ignore_errors=True)
    return len(old)
