"""Phần lõi của mọi tool: đường dẫn của repo, in thông báo, JSON, .env/proxy, băm, định dạng thời gian, chạy lệnh.

Không phụ thuộc module nào khác trong tools/ — các module còn lại xếp lớp lên trên (xem common.py).
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]


EPISODES = ROOT / "episodes"


TEMPLATES = ROOT / "templates"


STATE = ROOT / "state"


CHANNELS = ROOT / "channels"


SAMPLE_RATE = 48000


# Windows console: bảo đảm in được tiếng Việt
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass


def info(msg: str) -> None:
    print(f"  {msg}", flush=True)


def step(msg: str) -> None:
    print(f"\n▸ {msg}", flush=True)


def ok(msg: str) -> None:
    print(f"  ✓ {msg}", flush=True)


def warn(msg: str) -> None:
    print(f"  ⚠ {msg}", flush=True)


def die(msg: str, code: int = 1) -> None:
    print(f"\n✗ {msg}", file=sys.stderr, flush=True)
    sys.exit(code)


def load_env() -> dict:
    """Đọc .env đơn giản (KEY=VALUE), không cần thư viện ngoài."""
    env = {}
    p = ROOT / ".env"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    env.update({k: v for k, v in os.environ.items() if k in env or k.startswith(("TELEGRAM_", "YT_"))})
    return env


PROXY_KEYS = ("HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY")


def proxy_env() -> dict:
    """Proxy cho lệnh con (Claude, edge-tts, upload) lấy từ .env: HTTPS_PROXY, HTTP_PROXY, NO_PROXY.
    Proxy công ty thường chỉ phân giải được tên trong mạng công ty → không phân giải được (ở nhà) thì bỏ qua,
    để một máy dùng được cả hai nơi mà không phải sửa .env. Trả về {} nếu không cần proxy."""
    p = ROOT / ".env"
    env = {}
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            k, _, v = line.strip().partition("=")
            if k.strip().upper() in PROXY_KEYS and v.strip():
                env[k.strip().upper()] = v.strip().strip('"').strip("'")
    url = env.get("HTTPS_PROXY") or env.get("HTTP_PROXY")
    if not url:
        return {}
    import socket
    from urllib.parse import urlsplit
    host = urlsplit(url if "://" in url else "http://" + url).hostname or ""
    try:
        socket.getaddrinfo(host, None)
    except OSError:
        return {}
    env.setdefault("HTTPS_PROXY", url)
    env.setdefault("HTTP_PROXY", url)
    env.setdefault("NO_PROXY", "localhost,127.0.0.1")
    # đặt cả chữ thường vì một số thư viện chỉ đọc https_proxy
    return {**env, **{k.lower(): v for k, v in env.items()}}


def read_json(path: Path, default=None):
    path = Path(path)
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha1(s) -> str:
    if isinstance(s, (bytes, bytearray)):
        return hashlib.sha1(s).hexdigest()
    return hashlib.sha1(str(s).encode("utf-8")).hexdigest()


def sha1_file(path: Path) -> str:
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def quantize(sec: float, fps: int) -> float:
    """Làm tròn LÊN theo khung hình để hình và tiếng luôn khớp."""
    return math.ceil(sec * fps - 1e-6) / fps


def fmt_clock(sec: float) -> str:
    sec = int(round(sec))
    h, m, s = sec // 3600, (sec % 3600) // 60, sec % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def fmt_srt(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def run(cmd: list[str] | str, quiet: bool = True, **kw) -> subprocess.CompletedProcess:
    res = subprocess.run(cmd, capture_output=quiet, text=True, encoding="utf-8", errors="replace", **kw)
    if res.returncode != 0:
        shown = cmd if isinstance(cmd, str) else " ".join(str(c) for c in cmd)
        detail = (res.stderr or res.stdout or "").strip()[-2000:]
        raise RuntimeError(f"Lệnh lỗi ({res.returncode}): {shown}\n{detail}")
    return res


def file_url(path: Path) -> str:
    return Path(path).resolve().as_uri()
