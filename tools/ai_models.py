"""Danh sách model AI của xưởng (trang 🤖 AI Models trong Xưởng video) — nguồn duy nhất cho mọi ô chọn model
(⚙ Cài đặt → model cho từng việc AI, 🧪 Đánh giá).

Mọi việc AI của xưởng là một phiên Claude Code (`claude -p --model <id>`): model phải tự chạy lệnh, sửa file, xem ảnh,
dùng skill và subagent. Vì vậy chỉ có hai cách chạy:

    claude-code   gói Claude Code đang đăng nhập trên máy (lệnh `claude`) — model Claude (opus/sonnet/haiku/fable)
    anthropic     endpoint tương thích Anthropic (Messages API): Claude Code được trỏ sang URL đó bằng
                  ANTHROPIC_BASE_URL + ANTHROPIC_AUTH_TOKEN. Endpoint chuẩn OpenAI (…/v1/chat/completions) KHÔNG chạy được.

Danh sách lưu ở state/models.json (máy này, không lên git). API key lưu riêng ở .secrets/ai_models.json — không bao giờ
trả về giao diện, chỉ báo đã có key hay chưa.
"""
from __future__ import annotations

import json
import re
from urllib.parse import urlsplit

from core import read_json, ROOT, STATE, write_json

MODELS_FILE = STATE / "models.json"
KEYS_FILE = ROOT / ".secrets" / "ai_models.json"

FAMILIES = ("opus", "sonnet", "haiku", "fable")
RUNNERS = {"claude-code": "Gói Claude Code (lệnh claude đang đăng nhập)",
           "anthropic": "Endpoint tương thích Anthropic"}
ID_RE = re.compile(r"^[\w.:/\-\[\]@]{1,80}$")

# Danh sách ban đầu khi chưa có state/models.json. Giá để trống: chủ kênh tự điền nếu muốn ước tính chi phí theo giá riêng.
DEFAULTS = [
    {"id": "claude-opus-5-5", "label": "Claude Opus 5.5", "family": "opus"},
    {"id": "claude-sonnet-5-5", "label": "Claude Sonnet 5.5", "family": "sonnet"},
    {"id": "claude-haiku-5-5", "label": "Claude Haiku 5.5", "family": "haiku"},
    {"id": "claude-fable-5-2", "label": "Claude Fable 5.2", "family": "fable"},
]


def _norm(m: dict) -> dict:
    """Một mục đủ trường, đúng kiểu (file sửa tay vẫn đọc được)."""
    def num(k):
        try:
            v = m.get(k)
            return None if v in (None, "") else float(v)
        except (TypeError, ValueError):
            return None
    runner = m.get("runner") if m.get("runner") in RUNNERS else "claude-code"
    fam = str(m.get("family") or "").lower()
    ctx = num("context")
    return {"id": str(m.get("id") or "").strip(), "label": str(m.get("label") or "").strip(),
            "family": fam if fam in FAMILIES and runner == "claude-code" else "",
            "runner": runner, "endpoint": str(m.get("endpoint") or "").strip() if runner == "anthropic" else "",
            "context": int(ctx) if ctx else None,
            "price_in": num("price_in"), "price_cached": num("price_cached"), "price_out": num("price_out"),
            "vision": bool(m.get("vision", True)), "active": bool(m.get("active", True))}


def load() -> list[dict]:
    raw = read_json(MODELS_FILE, None)
    items = raw.get("models") if isinstance(raw, dict) else None
    if items is None:
        items = DEFAULTS
    out, seen = [], set()
    for m in items:
        if isinstance(m, dict):
            e = _norm(m)
            if e["id"] and e["id"] not in seen:
                seen.add(e["id"])
                out.append(e)
    return out


def _save(models: list[dict]) -> None:
    write_json(MODELS_FILE, {"models": models})


def get(mid: str) -> dict | None:
    return next((m for m in load() if m["id"] == mid), None)


def active() -> list[dict]:
    return [m for m in load() if m["active"]]


# ------------------------------------------------------------------ API key (.secrets/, không lên giao diện)
def _keys() -> dict:
    k = read_json(KEYS_FILE, None)
    return k if isinstance(k, dict) else {}


def _write_keys(keys: dict) -> None:
    KEYS_FILE.parent.mkdir(parents=True, exist_ok=True)
    write_json(KEYS_FILE, keys)


def key_of(mid: str) -> str:
    return str(_keys().get(mid) or "")


def public(m: dict) -> dict:
    """Một mục cho giao diện: không có key, chỉ có has_key."""
    host = urlsplit(m["endpoint"]).netloc if m["endpoint"] else ""
    return {**m, "has_key": bool(key_of(m["id"])), "host": host, "runner_label": RUNNERS[m["runner"]]}


# ------------------------------------------------------------------ thêm / sửa / xoá
def clean(data: dict) -> dict:
    m = _norm(data)
    if not m["id"]:
        raise ValueError("Nhập Model ID")
    if not ID_RE.match(m["id"]):
        raise ValueError("Model ID chỉ gồm chữ, số và . : / - _ [ ] @")
    if m["runner"] == "anthropic":
        ep = m["endpoint"].rstrip("/")
        u = urlsplit(ep)
        if u.scheme not in ("http", "https") or not u.netloc:
            raise ValueError("Endpoint phải là URL http(s)://…")
        if ep.endswith("/v1") or ep.endswith("/chat/completions"):
            raise ValueError("Endpoint này có vẻ là chuẩn OpenAI (…/v1). Claude Code cần URL gốc của API tương thích "
                             "Anthropic — nó tự thêm /v1/messages (vd https://api.deepseek.com/anthropic).")
        m["endpoint"] = ep
    for k in ("price_in", "price_cached", "price_out"):
        if m[k] is not None and not 0 <= m[k] <= 10000:
            raise ValueError("Giá phải trong khoảng 0–10000 USD / 1 triệu token")
    if m["context"] is not None and not 1000 <= m["context"] <= 100_000_000:
        raise ValueError("Context window không hợp lệ")
    return m


def save_model(data: dict, original: str = "", api_key: str = "", clear_key: bool = False) -> dict:
    """Thêm (original rỗng) hoặc sửa một model. api_key rỗng = giữ key hiện tại."""
    m = clean(data)
    models = load()
    idx = next((i for i, x in enumerate(models) if x["id"] == original), None) if original else None
    if original and idx is None:
        raise ValueError(f"Không còn model '{original}'")
    if any(x["id"] == m["id"] for i, x in enumerate(models) if i != idx):
        raise ValueError(f"Đã có model '{m['id']}'")
    keys = _keys()
    if original and original != m["id"] and original in keys:
        keys[m["id"]] = keys.pop(original)
    if clear_key or m["runner"] == "claude-code":
        keys.pop(m["id"], None)
    if api_key.strip() and m["runner"] == "anthropic":
        keys[m["id"]] = api_key.strip()
    if m["runner"] == "anthropic" and not keys.get(m["id"]):
        raise ValueError("Endpoint riêng cần API key")
    if idx is None:
        models.append(m)
    else:
        models[idx] = m
    _save(models)
    _write_keys(keys)
    return m


def delete_model(mid: str) -> None:
    models = load()
    if not any(m["id"] == mid for m in models):
        raise ValueError(f"Không có model '{mid}'")
    _save([m for m in models if m["id"] != mid])
    keys = _keys()
    if keys.pop(mid, None) is not None:
        _write_keys(keys)


# ------------------------------------------------------------------ dùng khi chạy
def family_of(mid: str) -> str | None:
    """Dòng model (opus/sonnet/haiku/fable) — subagent của Claude Code chỉ nhận tên dòng. Model chạy qua endpoint riêng
    không có dòng (subagent của nó dùng chính model đó, xem runner_env)."""
    m = get(mid)
    if m:
        return m["family"] or None
    low = (mid or "").lower()
    return next((a for a in FAMILIES if a in low), None)


def runner_env(mid: str) -> dict:
    """Biến môi trường cho phiên Claude Code chạy model này. Giá trị None = xoá biến đó khỏi môi trường.
    Endpoint riêng: trỏ Claude Code sang URL đó, và cho mọi subagent / việc nền dùng cùng model (endpoint không biết
    tên claude-sonnet-… của Anthropic)."""
    m = get(mid) if mid else None
    if not m or m["runner"] != "anthropic":
        return {}
    return {"ANTHROPIC_BASE_URL": m["endpoint"], "ANTHROPIC_AUTH_TOKEN": key_of(mid), "ANTHROPIC_API_KEY": None,
            "ANTHROPIC_MODEL": mid, "ANTHROPIC_DEFAULT_OPUS_MODEL": mid, "ANTHROPIC_DEFAULT_SONNET_MODEL": mid,
            "ANTHROPIC_DEFAULT_HAIKU_MODEL": mid, "ANTHROPIC_SMALL_FAST_MODEL": mid, "CLAUDE_CODE_SUBAGENT_MODEL": mid}


def test_endpoint(endpoint: str, key: str, mid: str, proxies: dict | None = None, timeout: float = 30) -> str:
    """Gửi một lời nhắn rất ngắn tới endpoint tương thích Anthropic. Trả về lời báo; lỗi → ValueError."""
    import urllib.error
    import urllib.request
    body = json.dumps({"model": mid, "max_tokens": 16, "messages": [{"role": "user", "content": "Trả lời đúng một chữ: OK"}]})
    req = urllib.request.Request(endpoint.rstrip("/") + "/v1/messages", data=body.encode("utf-8"), method="POST", headers={
        "content-type": "application/json", "anthropic-version": "2023-06-01", "x-api-key": key,
        "authorization": f"Bearer {key}"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler(proxies or {}))
    try:
        with opener.open(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8", "replace") or "{}")
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:300]
        raise ValueError(f"Endpoint trả lỗi {e.code}: {detail}") from None
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise ValueError(f"Không kết nối được: {getattr(e, 'reason', e)}") from None
    except ValueError:
        raise ValueError("Endpoint không trả JSON — có đúng là API tương thích Anthropic không?") from None
    if data.get("type") == "error" or "content" not in data:
        raise ValueError("Endpoint trả về: " + json.dumps(data, ensure_ascii=False)[:300])
    text = "".join(c.get("text", "") for c in data.get("content") or [] if isinstance(c, dict)).strip()
    return f"Kết nối được · model trả lời: {text[:60] or '(rỗng)'}"

