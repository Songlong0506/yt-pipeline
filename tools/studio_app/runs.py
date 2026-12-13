"""🧾 Nhật ký AI: danh sách các việc AI đã chạy (từ sổ chi phí + việc đang chạy) và từng lần gọi API của một việc
(dữ liệu: tools/runlog.py, do proxy nội bộ tools/llm_proxy.py ghi).
"""
from __future__ import annotations

import costs
import runlog

from . import jobs

BRIEF_DROP = ("request", "response")


def runs_state() -> dict:
    """Mọi việc AI trong sổ chi phí (mới nhất trước) + việc AI đang chạy. Giao diện tự lọc/sắp xếp/phân trang."""
    out = []
    live = {j.run: j for j in jobs.JOBS.values() if j.run}
    for j in live.values():
        if j.code is None:
            c = j.calls.info()
            m = j.meter.info() if j.meter else {}
            out.append({"run": j.run, "at": "", "started": j.started, "running": True, "label": j.label, "kind": costs.kind_of(j.action),
                        "action": j.action, "episodes": [j.episode] if j.episode else [], "model": j.model or "",
                        "channel": j.channel, "code": None, "seconds": None, "cost_usd": None,
                        "tokens": c["tokens"] if c["n"] else m.get("tokens") or {}, "calls": c if c["n"] else None})
    for e in reversed(costs.load()):
        if e.get("kind", "local") == "local":
            continue
        out.append({"run": e.get("run") or "", "at": e.get("at", ""), "running": False, "label": e.get("label", ""),
                    "kind": e.get("kind", ""), "action": e.get("action", ""), "episodes": e.get("episodes") or [],
                    "model": costs.model_of(e), "channel": e.get("channel") or "default", "code": e.get("code"),
                    "seconds": e.get("seconds"), "cost_usd": e.get("cost_usd"), "unpriced": bool(e.get("unpriced")),
                    "tokens": e.get("tokens") or {}, "calls": e.get("calls"), "turns": e.get("turns"),
                    "phases": e.get("phases"), "eval": e.get("eval")})
    return {"runs": out, "kinds": costs.KINDS}


def run_detail(run: str) -> dict:
    """Các lần gọi của một việc (không kèm nội dung request/response — lấy riêng từng lần bằng call_detail)."""
    calls, source = runlog.load_calls(run)
    brief = []
    for c in calls:
        b = {k: v for k, v in c.items() if k not in BRIEF_DROP}
        if isinstance(b.get("error"), str):
            b["error"] = b["error"][:300]
        brief.append(b)
    s = runlog.summarize(calls)
    return {"run": run, "source": source, "calls": brief, "summary": {**s, "cache_pct": runlog.cache_pct(s["tokens"])},
            "files": runlog.files(run)}


def call_detail(run: str, n: int) -> dict:
    calls, source = runlog.load_calls(run)
    c = next((c for c in calls if int(c.get("n") or 0) == n), None)
    if c is None:
        raise ValueError("Không có lần gọi này")
    return {**c, "source": source}


def download(run: str, what: str) -> tuple[bytes, str]:
    if what not in ("events", "calls"):
        raise ValueError("Chỉ tải được events hoặc calls")
    f = runlog.run_dir(run) / f"{what}.jsonl"
    if not f.exists():
        raise ValueError("Lượt này không có file " + f.name)
    return f.read_bytes(), f"{run}-{what}.jsonl"
