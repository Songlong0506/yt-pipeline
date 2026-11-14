"""Cấu hình kênh (channel.yaml) và nhiều kênh.

Kênh gốc ("default") = channel.yaml ở thư mục repo + ideas/, state/, .secrets/ như trước nay. Kênh thêm = thư mục
channels/<id>/ (channel.yaml, ideas/, state/) + .secrets/channels/<id>/ (token đăng nhập riêng). Mọi tập vẫn ở
episodes/, thuộc kênh ghi trong script.json → "channel" (không ghi = kênh gốc). Kênh đang làm việc: tập đang mở
quyết định (episode.resolve_episode), không có tập thì theo --channel <id> trên dòng lệnh / biến YTP_CHANNEL / kênh gốc.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import sys
import threading

from core import CHANNELS, die, EPISODES, ROOT, STATE


# Kênh gốc ("default") = channel.yaml ở thư mục repo + ideas/, state/, .secrets/ như trước nay. Kênh thêm = thư mục
# channels/<id>/ (channel.yaml, ideas/, state/) + .secrets/channels/<id>/ (token đăng nhập riêng). Mọi tập vẫn ở episodes/,
# thuộc kênh ghi trong script.json → "channel" (không ghi = kênh gốc). Kênh đang làm việc: tập đang mở quyết định
# (resolve_episode), không có tập thì theo --channel <id> trên dòng lệnh / biến YTP_CHANNEL / kênh gốc.
DEFAULT_CHANNEL = "default"


CHANNEL_ENV = "YTP_CHANNEL"


CHANNEL_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")


# Mục riêng của từng kênh: kênh thêm KHÔNG thừa hưởng các mục này từ channel.yaml gốc (tên kênh, lịch, nguồn ý tưởng,
# cấu hình đăng…). Các mục khác (video, voice, timing, music, sfx, costs, studio…) lấy từ channel.yaml gốc, kênh nào
# muốn khác thì ghi đè trong channels/<id>/channel.yaml.
CHANNEL_SECTIONS = ("channel", "schedule", "ideas", "upload", "tiktok")


_tl = threading.local()


def _take_channel_arg() -> None:
    """Mọi lệnh trong tools/ nhận `--channel <id>` (hoặc --channel=<id>): bóc khỏi sys.argv trước khi argparse của lệnh
    đọc, ghi vào biến môi trường để cả tiến trình con dùng cùng kênh."""
    argv = sys.argv
    for i, a in enumerate(argv[1:], 1):
        if a == "--channel" and i + 1 < len(argv):
            os.environ[CHANNEL_ENV] = argv[i + 1]
            del argv[i:i + 2]
            return
        if a.startswith("--channel="):
            os.environ[CHANNEL_ENV] = a.split("=", 1)[1]
            del argv[i]
            return


_take_channel_arg()


DEFAULTS = {
    "channel": {"name": "", "language": "vi", "watermark": "", "youtube_id": ""},
    "schedule": {"timezone": "Asia/Ho_Chi_Minh", "long": ["Mon 19:00", "Wed 19:00", "Fri 19:00"],
                 "shorts": ["Tue 12:00", "Thu 12:00", "Sat 12:00", "Sun 12:00"], "min_lead_hours": 3},
    "targets": {"long_minutes": [6, 10], "short_seconds": [30, 58], "shorts_per_long": 2},
    "video": {"fps": 30, "crf": 18, "workers": 4, "screenshot_format": "png"},
    "brand": {"colors": {}, "style": "so-tay", "theme": ""},
    "captions": {"burn_long": False, "burn_shorts": True},
    "voice": {"backend": "estimate", "estimate_rate": 4.2, "profiles": {}, "vieneu": {}, "edge": {}, "command": ""},
    "timing": {"pad_head": 0.35, "pad_tail": 0.7, "min_scene": 2.5, "hook_min": 2.6},
    "music": {"file": "", "volume_db": -20, "duck_db": 9},
    "sfx": {"enabled": True, "volume_db": -15, "duck_db": 4},
    "upload": {"category_id": "28", "default_language": "vi", "made_for_kids": False,
               "contains_synthetic_media": False, "playlist_id": "", "hashtags": [], "description_footer": ""},
    "costs": {"usd_to_vnd": 0, "budget_month_usd": 0},
    "studio": {"claude_parallel": 3, "claude_bin": "", "cursor_bin": "", "eval_dir": ""},
    "ideas": {"seeds": [], "communities": [], "language": "vi", "region": "VN", "hot_topics": 3,
              "quota_per_day": 2000, "channel_id": ""},
}


def _merge(base: dict, over: dict) -> dict:
    out = dict(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def _read_yaml(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        import yaml  # type: ignore
    except ImportError:
        die("Thiếu PyYAML. Chạy: pip install -r requirements.txt")
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return data if isinstance(data, dict) else {}


def channel_ids() -> list[str]:
    """Kênh gốc trước, rồi các kênh trong channels/ (thư mục có channel.yaml) theo tên."""
    extra = sorted(d.name for d in CHANNELS.iterdir() if CHANNEL_ID_RE.match(d.name) and d.name != DEFAULT_CHANNEL
                   and (d / "channel.yaml").is_file()) if CHANNELS.is_dir() else []
    return [DEFAULT_CHANNEL] + extra


def check_channel(cid: str | None) -> str:
    """Mã kênh hợp lệ và có thật ('' / None = kênh gốc). Sai → ValueError."""
    cid = (cid or "").strip() or DEFAULT_CHANNEL
    if cid == DEFAULT_CHANNEL:
        return cid
    if not CHANNEL_ID_RE.match(cid) or not (CHANNELS / cid / "channel.yaml").is_file():
        raise ValueError(f"Không có kênh '{cid}' (cần channels/{cid}/channel.yaml). Có: {', '.join(channel_ids())}")
    return cid


def current_channel() -> str:
    """Kênh đang làm việc của luồng này: use_channel() > biến YTP_CHANNEL (--channel) > kênh gốc."""
    cid = getattr(_tl, "cid", None) or os.environ.get(CHANNEL_ENV) or DEFAULT_CHANNEL
    try:
        return check_channel(cid)
    except ValueError as e:
        die(str(e))


def use_channel(cid: str | None) -> str:
    """Đặt kênh làm việc cho luồng hiện tại (Xưởng video: mỗi yêu cầu một kênh). Trả về mã kênh đã kiểm tra."""
    _tl.cid = check_channel(cid)
    return _tl.cid


def channel_root(cid: str | None = None) -> Path:
    cid = check_channel(cid) if cid else current_channel()
    return ROOT if cid == DEFAULT_CHANNEL else CHANNELS / cid


def channel_file(cid: str | None = None) -> Path:
    return channel_root(cid) / "channel.yaml"


def ideas_dir(cid: str | None = None) -> Path:
    """ideas/ của kênh: backlog.md, suggestions.json, topics.json."""
    return channel_root(cid) / "ideas"


def channel_state(cid: str | None = None) -> Path:
    """Trạng thái riêng của kênh (schedule.json — các khung giờ đã hẹn đăng). Kênh gốc: state/."""
    cid = check_channel(cid) if cid else current_channel()
    return STATE if cid == DEFAULT_CHANNEL else CHANNELS / cid / "state"


def secrets_dir(cid: str | None = None) -> Path:
    """Token đăng nhập của kênh (YouTube, số liệu, TikTok). Kênh gốc: .secrets/; kênh thêm: .secrets/channels/<id>/."""
    cid = check_channel(cid) if cid else current_channel()
    return ROOT / ".secrets" if cid == DEFAULT_CHANNEL else ROOT / ".secrets" / "channels" / cid


def client_secret_file(cid: str | None = None) -> Path:
    """OAuth client của Google: của riêng kênh nếu có (.secrets/channels/<id>/client_secret.json), không thì dùng chung."""
    own = secrets_dir(cid) / "client_secret.json"
    return own if own.exists() else ROOT / ".secrets" / "client_secret.json"


def episode_channel(script: dict) -> str:
    return str((script or {}).get("channel") or DEFAULT_CHANNEL)


def channel_episodes(cid: str | None = None) -> list[Path]:
    """Thư mục các tập thuộc kênh (đọc "channel" trong script.json)."""
    cid = check_channel(cid) if cid else current_channel()
    out = []
    for d in sorted(EPISODES.iterdir()) if EPISODES.exists() else []:
        f = d / "script.json"
        if not f.exists():
            continue
        try:
            s = json.loads(f.read_text(encoding="utf-8"))
        except (ValueError, OSError):       # đang ghi dở → lượt này tạm tính vào kênh gốc
            s = {}
        if episode_channel(s) == cid:
            out.append(d)
    return out


def load_channel(cid: str | None = None) -> dict:
    """Cấu hình của kênh (mặc định: kênh đang làm việc). Kênh thêm = channel.yaml gốc bỏ các CHANNEL_SECTIONS, rồi đè
    channels/<id>/channel.yaml lên. Kết quả có channel.id = mã kênh."""
    cid = check_channel(cid) if cid else current_channel()
    data = _read_yaml(ROOT / "channel.yaml")
    if cid != DEFAULT_CHANNEL:
        data = _merge({k: v for k, v in data.items() if k not in CHANNEL_SECTIONS}, _read_yaml(channel_file(cid)))
    out = _merge(DEFAULTS, data)
    out["channel"] = {**out["channel"], "id": cid}
    if not out["channel"].get("name") and cid != DEFAULT_CHANNEL:
        out["channel"]["name"] = cid
    return out


def channel_list() -> list[dict]:
    """Cho giao diện / channels.py: [{id, name, niche, file}]."""
    out = []
    for cid in channel_ids():
        try:
            ch = load_channel(cid)["channel"]
        except Exception as e:  # noqa: BLE001 — một file YAML hỏng không được làm mất cả danh sách
            ch = {"name": f"{cid} (channel.yaml lỗi: {e})"}
        out.append({"id": cid, "name": str(ch.get("name") or cid), "niche": str(ch.get("niche") or ""),
                    "file": channel_file(cid).relative_to(ROOT).as_posix()})
    return out


def set_channel_value(section: str, key: str, value, cid: str | None = None) -> None:
    """Ghi một giá trị đơn (số/chữ/bool) ở `section.key` (cấp 2) trong channel.yaml, giữ nguyên chú thích và định dạng.
    cid = None: channel.yaml gốc (cài đặt chung); mã kênh: channel.yaml của kênh đó (channels/<id>/channel.yaml).
    Thiếu khoá/mục thì thêm vào. Ghi xong đọc lại để chắc file vẫn hợp lệ — sai thì trả file cũ và báo lỗi."""
    import yaml  # type: ignore
    path = channel_file(cid) if cid else ROOT / "channel.yaml"
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    lines = old.splitlines(keepends=True)
    eol = "\r\n" if lines and lines[0].endswith("\r\n") else "\n"
    if isinstance(value, bool):
        txt = "true" if value else "false"
    elif isinstance(value, (int, float)):
        txt = repr(value)
    else:
        txt = json.dumps(str(value), ensure_ascii=False)       # chuỗi JSON cũng là chuỗi YAML hợp lệ
    sec = next((i for i, ln in enumerate(lines) if re.match(rf"^{re.escape(section)}:\s*(#.*)?$", ln.rstrip("\r\n"))), None)
    if sec is None:
        if lines and not lines[-1].endswith("\n"):
            lines[-1] += eol
        lines += [eol, f"{section}:{eol}", f"  {key}: {txt}{eol}"]
    else:
        end = next((i for i in range(sec + 1, len(lines)) if re.match(r"^\S", lines[i]) and not lines[i].startswith("#")),
                   len(lines))
        pat = re.compile(rf"^(  {re.escape(key)}:[ \t]*)(\"(?:[^\"\\]|\\.)*\"|'[^']*'|[^#\r\n]*?)([ \t]*#.*)?(\r?\n)?$")
        for i in range(sec + 1, end):
            m = pat.match(lines[i])
            if m:
                pre, comment = m.group(1), m.group(3) or ""
                if comment:   # giữ cột chú thích thẳng hàng như cũ
                    width = len(pre) + len(m.group(2)) + len(comment) - len(comment.lstrip())
                    comment = " " * max(1, width - len(pre) - len(txt)) + comment.lstrip()
                lines[i] = pre + txt + comment + (m.group(4) or "")
                break
        else:
            lines.insert(sec + 1, f"  {key}: {txt}{eol}")
    new = "".join(lines)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(new)
    try:
        got = ((yaml.safe_load(new) or {}).get(section) or {}).get(key)
    except yaml.YAMLError:
        got = object()
    if got != value:
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(old)
        raise ValueError(f"Không ghi được {section}.{key} vào {path.relative_to(ROOT).as_posix()} — sửa tay trong file")
