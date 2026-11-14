"""Tiện ích dùng chung cho các tool trong pipeline."""
from __future__ import annotations

import atexit
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EPISODES = ROOT / "episodes"
TEMPLATES = ROOT / "templates"
STATE = ROOT / "state"
CHANNELS = ROOT / "channels"
SAMPLE_RATE = 48000

# ------------------------------------------------------------------ nhiều kênh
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
EXPORT_CHANNEL_ENV = True      # dòng lệnh: resolve_episode ghi kênh vào biến môi trường cho tiến trình con; Xưởng video tắt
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

# Windows console: bảo đảm in được tiếng Việt
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass


# ------------------------------------------------------------------ log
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


# ------------------------------------------------------------------ cấu hình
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


# ---------------------------------------------------------------- hồ sơ giọng (channel.yaml → voice.profiles)
# Mỗi hồ sơ = một engine TTS + tham số của nó. Đổi giọng = đổi voice.backend sang tên hồ sơ khác (hoặc ⚙ Cài đặt).
VOICE_ENGINES = ("estimate", "recorded", "vieneu", "elevenlabs", "edge", "command")
VOICE_ENGINE_LABEL = {"estimate": "Ước lượng (không tiếng)", "recorded": "Tự thu âm", "vieneu": "VieNeu-TTS",
                      "elevenlabs": "ElevenLabs", "edge": "Edge TTS", "command": "Lệnh tuỳ chỉnh"}
# khoá chỉ để mô tả/định vị — không đổi giọng nên không tính vào cache (đổi chúng không phải tạo giọng lại)
VOICE_META_KEYS = ("engine", "label", "python", "pronounce", "api_key_env", "note")


def voice_profiles(channel: dict) -> dict[str, dict]:
    """Mọi hồ sơ giọng chọn được: {tên: {"engine": …, "label": …, …tham số}}.
    estimate/recorded luôn có. Mục cũ voice.vieneu / voice.edge / voice.command vẫn là hồ sơ cùng tên
    (trừ khi voice.profiles đã có tên đó)."""
    v = channel["voice"]
    out: dict[str, dict] = {"estimate": {"engine": "estimate"}, "recorded": {"engine": "recorded"}}
    for legacy in ("vieneu", "edge", "command"):
        cfg = v.get(legacy)
        if legacy == "command":
            if cfg:
                out["command"] = {"engine": "command", "command": cfg}
        elif isinstance(cfg, dict) and cfg:
            out[legacy] = {"engine": legacy, **cfg}
    for name, cfg in (v.get("profiles") or {}).items():
        if isinstance(cfg, dict):
            out[str(name)] = {"engine": cfg.get("engine") or str(name), **cfg}
    for name, cfg in out.items():
        cfg.setdefault("label", name if name not in VOICE_ENGINE_LABEL else VOICE_ENGINE_LABEL[name])
    return out


def voice_profile(channel: dict, name: str | None = None, script: dict | None = None) -> tuple[str, dict]:
    """(tên, cấu hình) của hồ sơ giọng dùng cho lần này. Ưu tiên: name truyền vào > "voice" trong script.json
    của tập (ghim giọng cho một tập) > channel.yaml → voice.backend. Không có hồ sơ đó → ValueError."""
    name = name or (script or {}).get("voice") or channel["voice"].get("backend") or "estimate"
    profs = voice_profiles(channel)
    if name not in profs:
        raise ValueError(f"Không có hồ sơ giọng '{name}'. Có: {', '.join(profs)} (channel.yaml → voice.profiles)")
    cfg = profs[name]
    if cfg["engine"] not in VOICE_ENGINES:
        raise ValueError(f"Hồ sơ giọng '{name}': engine '{cfg['engine']}' không hỗ trợ. Chọn: {', '.join(VOICE_ENGINES)}")
    return name, cfg


def vieneu_python(channel: dict) -> str:
    """Python của VieNeu-TTS: của hồ sơ đang chọn nếu là VieNeu, không thì hồ sơ VieNeu đầu tiên. '' = Python này."""
    try:
        _, cur = voice_profile(channel)
    except ValueError:
        cur = {}
    profs = [cur] + list(voice_profiles(channel).values())
    return next((str(p.get("python") or "") for p in profs if p.get("engine") == "vieneu"), "")


def voice_problem(cfg: dict) -> str:
    """Vì sao hồ sơ giọng này chưa dùng được ('' = dùng được). Chỉ kiểm tra nhanh, không gọi TTS."""
    import importlib.util
    eng = cfg.get("engine")
    if eng == "vieneu":
        py = str(cfg.get("python") or "")
        if py and not Path(py).exists():
            return f"Không thấy Python của VieNeu-TTS: {py}"
        if not py and importlib.util.find_spec("vieneu") is None:
            return "Chưa cài VieNeu-TTS (pip install vieneu, hoặc đặt 'python' trong hồ sơ)"
    elif eng == "elevenlabs":
        var = cfg.get("api_key_env") or "ELEVENLABS_API_KEY"
        if not (os.environ.get(var) or load_env().get(var)):
            return f"Thiếu {var} trong file .env"
        if not cfg.get("voice_id"):
            return "Chưa có voice_id (python tools/voice.py --list-voices --voice <hồ sơ>)"
    elif eng == "edge":
        if importlib.util.find_spec("edge_tts") is None:
            return "Chưa cài edge-tts (pip install edge-tts)"
    elif eng == "command":
        if "{out}" not in str(cfg.get("command") or ""):
            return "'command' phải chứa {out}"
    elif eng not in VOICE_ENGINES:
        return f"engine '{eng}' không hỗ trợ"
    return ""


# ---------------------------------------------------------------- style làm video (styles/<tên>/style.yaml)
# Một style = cả cách dựng video: giao diện (theme), mẫu cảnh/thẻ hook/thumbnail và guide.md (quy tắc hình ảnh riêng
# cho Claude). Style đang bật: channel.yaml → brand.style (⚙ Cài đặt). Mỗi tập ghim style của mình trong script.json →
# "style": ghi khi tạo tập, đổi được lúc còn nháp, khoá khi duyệt — đổi style kênh không đụng tới tập đã duyệt.
STYLES = ROOT / "styles"
LEGACY_STYLE = "so-tay"     # tập đã duyệt từ trước khi có style (không ghi "style") được làm bằng style này
THEMES = ("dark", "paper", "chalk", "flat")
STYLE_TEMPLATES = ("scene", "hook", "thumb")


def styles() -> dict[str, dict]:
    """Mọi style có trong styles/: {tên: {"label", "description", "theme", "guide": Path, "templates": {scene/hook/thumb: Path}}}.
    Đường dẫn trong style.yaml tính từ thư mục repo; thiếu thì dùng templates/<mẫu>.html và styles/<tên>/guide.md."""
    import yaml  # type: ignore
    out: dict[str, dict] = {}
    for f in sorted(STYLES.glob("*/style.yaml")) if STYLES.exists() else []:
        try:
            cfg = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as e:
            cfg = {"problem": f"style.yaml lỗi cú pháp: {e}"}
        name = f.parent.name
        tpl = cfg.get("templates") or {}
        out[name] = {
            "label": str(cfg.get("label") or name),
            "description": str(cfg.get("description") or ""),
            "theme": str(cfg.get("theme") or "paper"),
            "guide": ROOT / str(cfg.get("guide") or f"styles/{name}/guide.md"),
            "templates": {k: ROOT / str(tpl.get(k) or f"templates/{k}.html") for k in STYLE_TEMPLATES},
            "problem": cfg.get("problem") or "",
        }
        s = out[name]
        if not s["problem"]:
            if s["theme"] not in THEMES:
                s["problem"] = f"theme '{s['theme']}' không có (chọn: {', '.join(THEMES)})"
            elif not s["guide"].exists():
                s["problem"] = f"thiếu {s['guide'].relative_to(ROOT).as_posix()}"
            else:
                miss = [p for p in s["templates"].values() if not p.exists()]
                if miss:
                    s["problem"] = "thiếu mẫu " + ", ".join(p.relative_to(ROOT).as_posix() for p in miss)
    return out


def active_style(channel: dict) -> str:
    """Style đang bật cho tập mới: channel.yaml → brand.style."""
    return str(channel["brand"].get("style") or LEGACY_STYLE)


def style_name(channel: dict, script: dict) -> str:
    """Style của một tập: "style" trong script.json; chưa ghim thì nháp theo style đang bật (sẽ được ghim khi duyệt),
    còn tập đã duyệt trở đi (làm trước khi có style) là LEGACY_STYLE — đổi style kênh không làm chúng đổi theo."""
    if script.get("style"):
        return str(script["style"])
    return active_style(channel) if script.get("status", "draft") == "draft" else LEGACY_STYLE


def style_for(channel: dict, script: dict) -> tuple[str, dict]:
    """(tên, cấu hình) style của tập. Không có style đó / style hỏng → ValueError."""
    name = style_name(channel, script)
    all_ = styles()
    if name not in all_:
        raise ValueError(f"Không có style '{name}' (có: {', '.join(all_) or 'chưa có style nào'} — thư mục styles/)")
    if all_[name]["problem"]:
        raise ValueError(f"Style '{name}' chưa dùng được: {all_[name]['problem']}")
    return name, all_[name]


def theme_of(channel: dict, script: dict) -> str:
    """Giao diện của tập: "theme" trong script.json (ghim riêng, vd các tập cũ 'dark') > theme của style."""
    th = script.get("theme")
    if not th:
        try:
            th = style_for(channel, script)[1]["theme"]
        except ValueError:
            th = channel["brand"].get("theme") or "paper"
    return th if th in THEMES else "paper"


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

# ------------------------------------------------------------------ JSON
def read_json(path: Path, default=None):
    path = Path(path)
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ máy render: mỗi lúc một tập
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


# ------------------------------------------------------------------ tập (episode)
class Episode:
    def __init__(self, path: Path):
        self.path = Path(path).resolve()
        self.script_path = self.path / "script.json"
        if not self.script_path.exists():
            die(f"Không thấy {self.script_path}")
        self.script = read_json(self.script_path)
        self.slug = self.script.get("slug") or self.path.name
        self.channel = episode_channel(self.script)     # mã kênh của tập (script.json → "channel")

    # thư mục
    @property
    def build(self) -> Path:
        return self.path / "build"

    @property
    def output(self) -> Path:
        return self.path / "output"

    @property
    def audio_dir(self) -> Path:
        return self.build / "audio"

    @property
    def voice_dir(self) -> Path:
        return self.path / "voice"

    @property
    def timing_path(self) -> Path:
        return self.build / "timing.json"

    def save(self) -> None:
        write_json(self.script_path, self.script)

    # nội dung
    def scenes(self) -> list[dict]:
        return self.script.get("scenes", [])

    def scene(self, sid: str) -> dict:
        for s in self.scenes():
            if str(s["id"]) == str(sid):
                return s
        die(f"Không có cảnh '{sid}' trong script.json")

    def scene_file(self, sc: dict) -> Path:
        return self.path / sc.get("file", f"scenes/scene_{sc['id']}.html")

    def shorts(self) -> list[dict]:
        return self.script.get("shorts", [])

    def style(self, channel: dict | None = None) -> tuple[str, dict]:
        """(tên, cấu hình) style của tập — xem style_for(). Style không dùng được → dừng kèm lý do."""
        try:
            return style_for(channel or load_channel(self.channel), self.script)
        except ValueError as e:
            die(str(e))

    def template(self, kind: str) -> Path:
        """Mẫu scene/hook/thumb theo style của tập."""
        return self.style()[1]["templates"][kind]

    def hook_file(self, short: dict) -> Path:
        custom = self.path / "scenes" / f"hook_{short['id']}.html"
        return custom if custom.exists() else self.template("hook")

    def narration_items(self) -> list[tuple[str, str]]:
        """[(item_id, narration)] cho mọi cảnh + thẻ hook của Shorts."""
        items = [(str(s["id"]), s.get("narration", "")) for s in self.scenes()]
        for sh in self.shorts():
            text = sh.get("hook_narration") or strip_marks(sh.get("hook", ""))
            items.append((f"hook_{sh['id']}", text))
        return items

    def narration_hash(self) -> str:
        return sha1(json.dumps(self.narration_items(), ensure_ascii=False))


def _find_episode(arg: str) -> Episode:
    p = Path(arg)
    if not p.is_absolute():
        cands = [Path.cwd() / p, ROOT / p, EPISODES / p]
        for c in cands:
            if (c / "script.json").exists():
                return Episode(c)
        matches = [d for d in EPISODES.iterdir() if d.is_dir() and arg in d.name and (d / "script.json").exists()] if EPISODES.exists() else []
        if len(matches) == 1:
            return Episode(matches[0])
        if len(matches) > 1:
            die("Nhiều tập khớp '" + arg + "': " + ", ".join(m.name for m in matches))
    elif (p / "script.json").exists():
        return Episode(p)
    die(f"Không tìm thấy tập '{arg}' (cần thư mục có script.json)")


def resolve_episode(arg: str) -> Episode:
    """Tìm tập theo đường dẫn / một phần tên thư mục, rồi lấy kênh của tập làm kênh làm việc — mọi load_channel() sau đó
    trả cấu hình của đúng kênh này (lịch, token đăng, style…)."""
    ep = _find_episode(arg)
    try:
        use_channel(ep.channel)
    except ValueError as e:
        die(f"Tập {ep.path.name} thuộc kênh '{ep.channel}': {e}")
    if EXPORT_CHANNEL_ENV:
        os.environ[CHANNEL_ENV] = ep.channel
    return ep


# ------------------------------------------------------------------ lời đọc, cue
CUE_RE = re.compile(r"\[\[([A-Za-z0-9_\-]+)\]\]")


def strip_marks(text: str) -> str:
    """Bỏ [[cue]] và *nhấn mạnh* khỏi lời đọc."""
    text = CUE_RE.sub("", text or "")
    text = text.replace("*", "")
    return re.sub(r"\s+", " ", text).strip()


def parse_narration(text: str) -> tuple[str, list[str], dict[str, int]]:
    """Trả về (lời sạch, danh sách từ, {cue: chỉ số từ đứng ngay sau cue})."""
    cues: dict[str, int] = {}
    words: list[str] = []
    pos = 0
    text = (text or "").replace("*", "")
    for m in CUE_RE.finditer(text):
        words.extend(text[pos:m.start()].split())
        cues[m.group(1)] = len(words)
        pos = m.end()
    words.extend(text[pos:].split())
    return " ".join(words), words, cues


def cue_names(text: str) -> list[str]:
    return CUE_RE.findall(text or "")


_PUNCT_PAUSE = {",": 1.0, ";": 1.2, ":": 1.1, "—": 1.0, "–": 1.0, ".": 2.0, "!": 2.0, "?": 2.0, "…": 2.2}


def word_units(word: str) -> tuple[float, float]:
    """(số đơn vị đọc, đơn vị nghỉ sau từ) — 1 đơn vị ≈ 1 âm tiết."""
    core = word.strip("\"'“”‘’()[]")
    pause = 0.0
    if core:
        last = core[-1]
        if core.endswith("..."):
            pause = 2.2
        elif last in _PUNCT_PAUSE:
            pause = _PUNCT_PAUSE[last]
    core = core.rstrip(".,;:!?…—–")
    if not core:
        return 0.3, pause
    digits = re.sub(r"\D", "", core)
    if digits and len(digits) >= len(core) - 1:
        units = 1.0 + 1.6 * max(0, len(digits) - 1)       # "2026" đọc thành nhiều âm tiết
    elif core.isupper() and 2 <= len(core) <= 5 and core.isalpha():
        units = float(len(core))                           # viết tắt đọc từng chữ: L-L-M
    elif re.search(r"[A-Za-z]{7,}", core) and not re.search(r"[À-ỹ]", core):
        units = 2.2                                        # từ tiếng Anh dài
    else:
        units = 1.0
    return units, pause


def estimate_seconds(text: str, rate: float) -> float:
    _, words, _ = parse_narration(text)
    total = sum(sum(word_units(w)) for w in words)
    return total / max(rate, 0.5)


# ------------------------------------------------------------------ băm, thời gian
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


# ------------------------------------------------------------------ ffmpeg & âm thanh
def ffmpeg_bin() -> str:
    exe = shutil.which("ffmpeg")
    if not exe:
        die("Không thấy ffmpeg trong PATH. Cài ffmpeg rồi mở lại terminal (xem README).")
    return exe


def ffprobe_bin() -> str:
    exe = shutil.which("ffprobe")
    if not exe:
        die("Không thấy ffprobe trong PATH (đi kèm ffmpeg).")
    return exe


# ------------------------------------------------------------------ Claude Code CLI
def _windows_path() -> str:
    """PATH mới nhất trong registry — thấy được `claude` cài sau khi mở cửa sổ Xưởng video."""
    try:
        import winreg  # type: ignore
    except ImportError:
        return ""
    parts = []
    for hive, key in ((winreg.HKEY_CURRENT_USER, "Environment"),
                      (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment")):
        try:
            with winreg.OpenKey(hive, key) as k:
                parts.append(os.path.expandvars(winreg.QueryValueEx(k, "Path")[0]))
        except OSError:
            pass
    return os.pathsep.join(parts)


def claude_bin() -> str | None:
    """Tìm lệnh `claude`: channel.yaml → studio.claude_bin, PATH, PATH trong registry (Windows), các chỗ cài hay gặp,
    rồi bản đi kèm extension Claude Code của VS Code (extension không tự thêm vào PATH)."""
    own = str(load_channel(DEFAULT_CHANNEL)["studio"].get("claude_bin") or os.environ.get("CLAUDE_BIN") or "").strip().strip('"')
    if own:
        p = Path(os.path.expandvars(own)).expanduser()
        return str(p) if p.is_file() else None
    exe = shutil.which("claude") or (os.name == "nt" and shutil.which("claude", path=_windows_path())) or None
    if exe:
        return exe
    home = Path.home()
    names = ["claude.exe", "claude.cmd"] if os.name == "nt" else ["claude"]
    dirs = [home / ".local/bin", home / ".claude/local", home / ".npm-global/bin", home / ".bun/bin",
            Path("/usr/local/bin"), Path("/opt/homebrew/bin")]
    for var in ("APPDATA", "LOCALAPPDATA"):
        if os.environ.get(var):
            dirs.append(Path(os.environ[var]) / "npm")
    for d in dirs:
        for n in names:
            if (d / n).is_file():
                return str(d / n)
    bundled = []
    for ext in (".vscode", ".vscode-insiders", ".cursor", ".windsurf"):
        for n in names:
            bundled += (home / ext / "extensions").glob(f"anthropic.claude-code-*/resources/native-binary/{n}")
    if bundled:
        return str(max(bundled, key=lambda p: p.stat().st_mtime))
    return None


def cursor_bin() -> str | None:
    """Tìm Cursor CLI (lệnh `agent`, tên cũ `cursor-agent`): channel.yaml → studio.cursor_bin, PATH, PATH trong registry
    (Windows), rồi các chỗ trình cài hay đặt."""
    own = str(load_channel(DEFAULT_CHANNEL)["studio"].get("cursor_bin") or os.environ.get("CURSOR_AGENT_BIN") or "").strip().strip('"')
    if own:
        p = Path(os.path.expandvars(own)).expanduser()
        return str(p) if p.is_file() else None
    for n in ("cursor-agent", "agent"):
        exe = shutil.which(n) or (os.name == "nt" and shutil.which(n, path=_windows_path())) or None
        if exe:
            return exe
    home = Path.home()
    exts = [".cmd", ".exe", ".ps1", ""] if os.name == "nt" else [""]
    dirs = [home / ".local/bin", home / ".cursor/bin"]
    if os.environ.get("LOCALAPPDATA"):
        dirs += [Path(os.environ["LOCALAPPDATA"]) / "cursor-agent", Path(os.environ["LOCALAPPDATA"]) / "cursor-agent" / "bin"]
    for d in dirs:
        for n in ("cursor-agent", "agent"):
            for e in exts:
                if (d / (n + e)).is_file():
                    return str(d / (n + e))
    return None


CURSOR_MISSING = ("Không thấy Cursor CLI (lệnh `agent`). Cài bằng PowerShell: "
                  "irm 'https://cursor.com/install?win32=true' | iex — rồi chạy `agent login` một lần để đăng nhập "
                  "tài khoản Cursor, đóng và mở lại Xuong-video.bat. Đã cài ở chỗ khác thì ghi đường dẫn vào "
                  "channel.yaml → studio.cursor_bin.")

# Xưởng video đặt biến này cho tiến trình AI (Claude Code / Cursor) nó chạy. Lệnh đăng thật kiểm tra biến này để
# AI chạy không người không bao giờ upload được — chỉ chủ kênh đăng (nút trong Xưởng video, hoặc /publish trong chat).
AGENT_ENV = "YTP_AGENT_JOB"


def refuse_if_agent(what: str) -> None:
    if os.environ.get(AGENT_ENV):
        die(f"Không được {what} từ một phiên AI chạy trong Xưởng video ({os.environ[AGENT_ENV]}). "
            "Chủ kênh tự đăng bằng nút trong Xưởng video, hoặc dùng /publish trong khung chat Claude Code.")


CLAUDE_MISSING = ("Không thấy Claude Code CLI (lệnh `claude`). Cài bằng PowerShell: "
                  "irm https://claude.ai/install.ps1 | iex — rồi chạy `claude` một lần để đăng nhập, "
                  "đóng và mở lại Xuong-video.bat. Đã cài ở chỗ khác thì ghi đường dẫn vào "
                  "channel.yaml → studio.claude_bin.")


def run(cmd: list[str] | str, quiet: bool = True, **kw) -> subprocess.CompletedProcess:
    res = subprocess.run(cmd, capture_output=quiet, text=True, encoding="utf-8", errors="replace", **kw)
    if res.returncode != 0:
        shown = cmd if isinstance(cmd, str) else " ".join(str(c) for c in cmd)
        detail = (res.stderr or res.stdout or "").strip()[-2000:]
        raise RuntimeError(f"Lệnh lỗi ({res.returncode}): {shown}\n{detail}")
    return res


def media_duration(path: Path) -> float:
    res = run([ffprobe_bin(), "-v", "error", "-show_entries", "format=duration",
               "-of", "default=noprint_wrappers=1:nokey=1", str(path)])
    return float(res.stdout.strip())


def normalize_audio(src: Path, dst: Path, trim: bool = True) -> None:
    """Chuyển về WAV 48 kHz mono 16-bit, cắt khoảng lặng đầu/cuối."""
    af = []
    if trim:
        sil = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.06"
        af = [sil, "areverse", sil, "areverse"]
    cmd = [ffmpeg_bin(), "-y", "-loglevel", "error", "-i", str(src)]
    if af:
        cmd += ["-af", ",".join(af)]
    cmd += ["-ar", str(SAMPLE_RATE), "-ac", "1", "-c:a", "pcm_s16le", str(dst)]
    dst.parent.mkdir(parents=True, exist_ok=True)
    run(cmd)


def read_wav(path: Path):
    import numpy as np
    with wave.open(str(path), "rb") as w:
        if w.getsampwidth() != 2:
            raise RuntimeError(f"{path} không phải WAV 16-bit (chạy lại voice.py)")
        n = w.getnframes()
        ch = w.getnchannels()
        sr = w.getframerate()
        data = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)
    if sr != SAMPLE_RATE:
        raise RuntimeError(f"{path} có sample rate {sr}, cần {SAMPLE_RATE}")
    return data


def write_wav(path: Path, data, channels: int = 1) -> None:
    import numpy as np
    data = np.clip(data, -1.0, 1.0)
    pcm = (data * 32767).astype(np.int16)
    if channels == 2 and pcm.ndim == 1:
        pcm = np.stack([pcm, pcm], axis=1)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(pcm.tobytes())


def silent_wav(path: Path, seconds: float) -> None:
    import numpy as np
    write_wav(path, np.zeros(int(round(seconds * SAMPLE_RATE)), dtype=np.float32))


def file_url(path: Path) -> str:
    return Path(path).resolve().as_uri()
