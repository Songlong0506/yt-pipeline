"""🤖 AI Models: danh sách model mà các ô chọn model của Xưởng video lấy ra (dữ liệu và kiểm tra: tools/ai_models.py).
"""
from __future__ import annotations

import json
import subprocess

import ai_models
from common import proxy_env, ROOT

from . import agents, commands, locks


def models_state() -> dict:
    use = agents.models_in_use()
    return {"models": [{**ai_models.public(m), "used_by": use.get(m["id"], [])} for m in ai_models.load()],
            "families": list(ai_models.FAMILIES), "runners": ai_models.RUNNERS, "file": "state/models.json",
            "keys_file": ".secrets/ai_models.json"}


def task_options() -> dict:
    """{việc: [{id, label, host, why}]} — model hiện trong ô chọn của từng việc (why ≠ "" thì hiện nhưng không chọn được)."""
    models = [m for m in ai_models.load() if m["active"]]
    return {k: [{"id": m["id"], "label": m["label"] or m["id"], "host": ai_models.public(m)["host"],
                 "why": agents.eligible(k, m)} for m in models] for k in agents.MODEL_TASKS}


def save(data: dict) -> dict:
    with locks.JOBS_LOCK:
        original = str(data.get("original") or "")
        new = dict(data.get("model") or {})
        if original and original != str(new.get("id") or "").strip() and original in agents.models_in_use():
            raise ValueError(f"'{original}' đang được dùng cho: {', '.join(agents.models_in_use()[original])} — "
                             "chọn model khác trong ⚙ Cài đặt trước khi đổi Model ID")
        ai_models.save_model(new, original, str(data.get("api_key") or ""), bool(data.get("clear_key")))
    return models_state()


def delete(mid: str) -> dict:
    with locks.JOBS_LOCK:
        stored = agents.stored_models()
        users = [agents.MODEL_TASKS[k].split(" (")[0] for k, v in stored.items() if v == mid]
        if users:
            raise ValueError(f"'{mid}' đang được chọn cho: {', '.join(users)} — chọn model khác trong ⚙ Cài đặt trước")
        ai_models.delete_model(mid)
    return models_state()


def test(data: dict) -> dict:
    """🔌 Test Connection: endpoint riêng → gửi một lời nhắn rất ngắn tới endpoint; gói Claude Code → chạy `claude -p`
    một lượt ngắn bằng model đó (tốn chút hạn mức)."""
    m = ai_models.clean(dict(data.get("model") or {}))
    if m["runner"] == "anthropic":
        key = str(data.get("api_key") or "").strip() or ai_models.key_of(str(data.get("original") or m["id"]))
        if not key:
            raise ValueError("Nhập API key để thử")
        return {"ok": True, "message": ai_models.test_endpoint(m["endpoint"], key, m["id"], proxy_env())}
    cmd = agents.claude_base()[:1] + ["-p", "--model", m["id"], "--output-format", "json", "--max-turns", "1",
                                      "Trả lời đúng một chữ: OK"]
    try:
        r = subprocess.run(cmd, cwd=str(ROOT), env=commands.child_env(), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=120,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        raise ValueError("Claude Code không trả lời sau 2 phút") from None
    try:
        out = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise ValueError("Claude Code lỗi: " + (r.stderr or r.stdout).strip()[-300:]) from None
    if out.get("is_error") or r.returncode:
        raise ValueError("Claude Code báo lỗi: " + str(out.get("result") or out.get("subtype"))[:300])
    used = ", ".join((out.get("modelUsage") or {}).keys())
    return {"ok": True, "message": f"Chạy được · trả lời: {str(out.get('result') or '').strip()[:40]}"
                                   + (f" · model thật: {used}" if used else "")}
