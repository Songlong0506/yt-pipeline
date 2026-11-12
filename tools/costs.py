"""Sổ chi phí — ghi lại mỗi tác vụ tốn bao nhiêu (tiền Claude, token, thời gian).

    python tools/costs.py                          # tóm tắt: tháng này, theo loại việc, theo tập
    python tools/costs.py --month 2026-10          # tóm tắt một tháng
    python tools/costs.py --all                    # toàn bộ
    python tools/costs.py import state/logs/*.json # nhập kết quả `claude -p --output-format json` (tác vụ theo lịch)

Giao diện Xưởng video tự ghi vào sổ sau mỗi việc. Sổ nằm ở state/costs.jsonl (mỗi dòng một việc).
Tiền lấy từ `total_cost_usd` mà Claude Code báo ở cuối phiên. Nếu bạn đăng nhập bằng gói Pro/Max thì đây là
chi phí *quy đổi theo giá API* — bạn không bị tính thêm, nhưng nó cho biết việc nào ngốn hạn mức nhiều.
Các lệnh chạy trên máy (giọng đọc, render…) không tốn tiền Claude — chỉ ghi thời gian chạy.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from common import EPISODES, STATE, load_channel

LEDGER = STATE / "costs.jsonl"

# loại việc → nhãn hiển thị
KINDS = {
    "ideas": "Đề xuất chủ đề",
    "script": "Viết kịch bản",
    "video": "Dựng video",
    "ask": "Sửa theo yêu cầu",
    "eval": "Đánh giá model",
    "local": "Lệnh trên máy",
}
ACTION_KIND = {"claude_ideas": "ideas", "claude_draft": "script", "claude_pick": "script",
               "claude_make": "video", "claude_ask": "ask", "claude_eval": "eval", "claude_judge": "eval"}


def kind_of(action: str) -> str:
    return ACTION_KIND.get(action, "local")


def episode_dirs() -> set[str]:
    return {d.name for d in EPISODES.iterdir() if (d / "script.json").exists()} if EPISODES.exists() else set()


# ------------------------------------------------------------------ đọc kết quả của Claude
class Meter:
    """Cộng dồn token trong lúc Claude chạy (stream-json) và lấy số chốt từ dòng `result`."""

    def __init__(self) -> None:
        self.tokens = {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0}
        self.cost: float | None = None
        self.models: dict[str, float] = {}
        self.turns = 0
        self.session = ""
        self._seen: set[str] = set()

    def feed(self, ev: dict) -> None:
        if ev.get("type") == "assistant":
            msg = ev.get("message") or {}
            mid = msg.get("id") or ""
            # mỗi khối nội dung của cùng một tin nhắn đến thành một dòng riêng, mang cùng usage
            if mid in self._seen or self.cost is not None:
                return
            self._seen.add(mid)
            self._add(msg.get("usage") or {})
        elif ev.get("type") == "result":
            self.take_result(ev)

    def take_result(self, ev: dict) -> None:
        if ev.get("total_cost_usd") is None:
            return
        self.cost = float(ev["total_cost_usd"])
        self.tokens = dict.fromkeys(self.tokens, 0)
        self._add(ev.get("usage") or {})
        self.models = {m: round(float(u.get("costUSD") or 0), 4) for m, u in (ev.get("modelUsage") or {}).items()}
        self.turns = int(ev.get("num_turns") or 0)
        self.session = ev.get("session_id") or ""

    def _add(self, u: dict) -> None:
        self.tokens["input"] += int(u.get("input_tokens") or 0)
        self.tokens["output"] += int(u.get("output_tokens") or 0)
        self.tokens["cache_read"] += int(u.get("cache_read_input_tokens") or 0)
        self.tokens["cache_write"] += int(u.get("cache_creation_input_tokens") or 0)

    def info(self) -> dict:
        return {"cost_usd": None if self.cost is None else round(self.cost, 4), "final": self.cost is not None,
                "tokens": dict(self.tokens), "total_tokens": sum(self.tokens.values()), "models": self.models}


# ------------------------------------------------------------------ sổ
def record(entry: dict) -> None:
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    entry = {"at": datetime.now().astimezone().isoformat(timespec="seconds"), **entry}
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def load() -> list[dict]:
    if not LEDGER.exists():
        return []
    out = []
    for line in LEDGER.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def settings() -> dict:
    c = load_channel().get("costs") or {}
    return {"usd_to_vnd": float(c.get("usd_to_vnd") or 0), "budget_month_usd": float(c.get("budget_month_usd") or 0)}


def summarize(entries: list[dict], month: str | None = None) -> dict:
    """Tổng hợp. month = 'YYYY-MM' để lọc, None = toàn bộ."""
    sel = [e for e in entries if not month or str(e.get("at", "")).startswith(month)]

    def bucket() -> dict:
        return {"cost_usd": 0.0, "runs": 0, "seconds": 0, "tokens": 0}

    def add(b: dict, e: dict, share: float = 1.0) -> None:
        b["cost_usd"] += float(e.get("cost_usd") or 0) * share
        b["runs"] += 1
        b["seconds"] += int(e.get("seconds") or 0) * share
        b["tokens"] += int(sum((e.get("tokens") or {}).values()) * share)

    total, kinds, eps = bucket(), {k: bucket() for k in KINDS}, {}
    for e in sel:
        add(total, e)
        add(kinds.setdefault(e.get("kind", "local"), bucket()), e)
        names = e.get("episodes") or []
        for name in names:      # việc viết nháp nhiều tập một lúc → chia đều
            b = eps.setdefault(name, {**bucket(), "by_kind": {}})
            add(b, e, 1 / len(names))
            b["by_kind"][e.get("kind", "local")] = b["by_kind"].get(e.get("kind", "local"), 0) + float(e.get("cost_usd") or 0) / len(names)
    rnd = lambda b: {**b, "cost_usd": round(b["cost_usd"], 4), "seconds": round(b["seconds"])}  # noqa: E731
    return {
        "month": month, "total": rnd(total),
        "kinds": {k: {**rnd(b), "label": KINDS.get(k, k)} for k, b in kinds.items()},
        "episodes": {n: {**rnd(b), "by_kind": {k: round(v, 4) for k, v in b["by_kind"].items()}} for n, b in eps.items()},
        "unknown": sum(1 for e in sel if e.get("kind") != "local" and e.get("cost_usd") is None),
    }


def year_summary(entries: list[dict], year: str) -> dict:
    """12 tháng của một năm ('YYYY'): tổng tiền, số việc và tiền theo loại việc của từng tháng."""
    months = [{"month": f"{year}-{m:02d}", "cost_usd": 0.0, "runs": 0, "by_kind": {}} for m in range(1, 13)]
    for e in entries:
        at = str(e.get("at", ""))
        if not at.startswith(year + "-") or e.get("kind", "local") == "local":
            continue
        try:
            b = months[int(at[5:7]) - 1]
        except (ValueError, IndexError):
            continue
        c = float(e.get("cost_usd") or 0)
        b["cost_usd"] += c
        b["runs"] += 1
        b["by_kind"][e.get("kind")] = b["by_kind"].get(e.get("kind"), 0) + c
    for b in months:
        b["cost_usd"] = round(b["cost_usd"], 4)
        b["by_kind"] = {k: round(v, 4) for k, v in b["by_kind"].items()}
    return {"year": year, "months": months, "total": round(sum(b["cost_usd"] for b in months), 4),
            "runs": sum(b["runs"] for b in months)}


def episode_cost(entries: list[dict], name: str) -> dict:
    return summarize(entries)["episodes"].get(name) or {"cost_usd": 0.0, "runs": 0, "seconds": 0, "tokens": 0, "by_kind": {}}


# ------------------------------------------------------------------ hiển thị
def money(usd: float | None, rate: float = 0) -> str:
    if usd is None:
        return "chưa rõ"
    s = f"${usd:,.2f}" if usd >= 0.995 or usd == 0 else f"${usd:.3f}"
    return s + (f" (≈ {round(usd * rate, -2):,.0f} ₫)".replace(",", ".") if rate and usd else "")


def tokens_str(n: int) -> str:
    return f"{n / 1e6:.1f} triệu token".replace(".", ",") if n >= 1e6 else f"{n / 1e3:.0f} nghìn token" if n >= 1e3 else f"{n} token"


def duration(sec: float) -> str:
    sec = int(sec or 0)
    return f"{sec // 3600} giờ {sec % 3600 // 60} phút" if sec >= 3600 else f"{sec // 60} phút {sec % 60}s" if sec >= 60 else f"{sec}s"


def print_summary(month: str | None) -> None:
    entries = load()
    cfg = settings()
    rate = cfg["usd_to_vnd"]
    s = summarize(entries, month)
    title = f"tháng {month}" if month else "toàn bộ"
    print(f"\nChi phí {title}: {money(s['total']['cost_usd'], rate)} · {s['total']['runs']} việc · "
          f"{tokens_str(s['total']['tokens'])} · {duration(s['total']['seconds'])}")
    if month and cfg["budget_month_usd"]:
        b = cfg["budget_month_usd"]
        print(f"  Ngân sách tháng: {money(b)} — đã dùng {s['total']['cost_usd'] / b * 100:.0f} phần trăm")
    print("\nTheo loại việc:")
    for k, b in s["kinds"].items():
        if b["runs"]:
            print(f"  {b['label']:<18} {'—' if k == 'local' else money(b['cost_usd'], rate):>24}  {b['runs']:>3} lần  {duration(b['seconds'])}")
    if s["episodes"]:
        print("\nTheo tập (việc viết nháp nhiều tập chia đều):")
        for n, b in sorted(s["episodes"].items(), key=lambda x: -x[1]["cost_usd"]):
            print(f"  {n:<32} {money(b['cost_usd'], rate)}")
    if s["unknown"]:
        print(f"\n  ⚠ {s['unknown']} việc Claude bị dừng giữa chừng nên không biết chi phí chính xác")
    if not entries:
        print("  (sổ trống — chạy việc trong giao diện Xưởng video hoặc nhập nhật ký bằng `import`)")


def import_logs(paths: list[str]) -> None:
    known = {e.get("session") for e in load() if e.get("session")}
    n = 0
    for p in paths:
        try:
            text = Path(p).read_text(encoding="utf-8-sig")
        except OSError as e:
            print(f"  ⚠ bỏ qua {p}: {e}")
            continue
        try:                    # --output-format json: một đối tượng (hoặc mảng)
            data = json.loads(text)
            events = data if isinstance(data, list) else [data]
        except json.JSONDecodeError:   # stream-json: mỗi dòng một sự kiện
            events = []
            for line in text.splitlines():
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
        m = Meter()
        for ev in events:
            if isinstance(ev, dict):
                m.feed(ev)
        res = next((ev for ev in events if isinstance(ev, dict) and ev.get("type") == "result"), {})
        if m.cost is None or (m.session and m.session in known):
            continue
        record({"kind": "script", "action": "schedule", "label": "Viết nháp theo lịch (" + Path(p).stem + ")",
                "episodes": [], "cost_usd": round(m.cost, 4), "tokens": m.tokens, "models": m.models,
                "turns": m.turns, "seconds": round((res.get("duration_ms") or 0) / 1000),
                "code": 1 if res.get("is_error") else 0, "source": "schedule", "session": m.session})
        known.add(m.session)
        n += 1
        print(f"  ✓ {p}: {money(m.cost)}")
    print(f"Đã nhập {n} nhật ký vào {LEDGER.relative_to(STATE.parent)}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Sổ chi phí các tác vụ")
    ap.add_argument("cmd", nargs="?", choices=["summary", "import"], default="summary")
    ap.add_argument("files", nargs="*")
    ap.add_argument("--month", help="YYYY-MM (mặc định: tháng này)")
    ap.add_argument("--all", action="store_true", help="toàn bộ, không lọc tháng")
    a = ap.parse_args()
    if a.cmd == "import":
        if not a.files:
            sys.exit("Cần đường dẫn file nhật ký, vd state/logs/*.json")
        return import_logs(a.files)
    print_summary(None if a.all else (a.month or datetime.now().strftime("%Y-%m")))


if __name__ == "__main__":
    main()
