"""Tiện ích dùng chung cho các tool trong pipeline."""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EPISODES = ROOT / "episodes"
TEMPLATES = ROOT / "templates"
STATE = ROOT / "state"
SAMPLE_RATE = 48000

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
    "channel": {"name": "", "language": "vi", "watermark": ""},
    "schedule": {"timezone": "Asia/Ho_Chi_Minh", "long": ["Mon 19:00", "Wed 19:00", "Fri 19:00"],
                 "shorts": ["Tue 12:00", "Thu 12:00", "Sat 12:00", "Sun 12:00"], "min_lead_hours": 3},
    "targets": {"long_minutes": [6, 10], "short_seconds": [30, 58], "shorts_per_long": 2},
    "video": {"fps": 30, "crf": 18, "workers": 4, "screenshot_format": "png"},
    "brand": {"colors": {}},
    "captions": {"burn_long": False, "burn_shorts": True},
    "voice": {"backend": "estimate", "estimate_rate": 4.2, "vieneu": {}, "edge": {}, "command": ""},
    "timing": {"pad_head": 0.35, "pad_tail": 0.7, "min_scene": 2.5, "hook_min": 2.6},
    "music": {"file": "", "volume_db": -20, "duck_db": 9},
    "upload": {"category_id": "28", "default_language": "vi", "made_for_kids": False,
               "contains_synthetic_media": False, "playlist_id": "", "hashtags": [], "description_footer": ""},
    "costs": {"usd_to_vnd": 0, "budget_month_usd": 0},
    "studio": {"claude_parallel": 3, "claude_bin": ""},
}


def _merge(base: dict, over: dict) -> dict:
    out = dict(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def load_channel() -> dict:
    path = ROOT / "channel.yaml"
    data = {}
    if path.exists():
        try:
            import yaml  # type: ignore
        except ImportError:
            die("Thiếu PyYAML. Chạy: pip install -r requirements.txt")
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return _merge(DEFAULTS, data)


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


# ------------------------------------------------------------------ tập (episode)
class Episode:
    def __init__(self, path: Path):
        self.path = Path(path).resolve()
        self.script_path = self.path / "script.json"
        if not self.script_path.exists():
            die(f"Không thấy {self.script_path}")
        self.script = read_json(self.script_path)
        self.slug = self.script.get("slug") or self.path.name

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

    def hook_file(self, short: dict) -> Path:
        custom = self.path / "scenes" / f"hook_{short['id']}.html"
        return custom if custom.exists() else TEMPLATES / "hook.html"

    def narration_items(self) -> list[tuple[str, str]]:
        """[(item_id, narration)] cho mọi cảnh + thẻ hook của Shorts."""
        items = [(str(s["id"]), s.get("narration", "")) for s in self.scenes()]
        for sh in self.shorts():
            text = sh.get("hook_narration") or strip_marks(sh.get("hook", ""))
            items.append((f"hook_{sh['id']}", text))
        return items

    def narration_hash(self) -> str:
        return sha1(json.dumps(self.narration_items(), ensure_ascii=False))


def resolve_episode(arg: str) -> Episode:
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


# ------------------------------------------------------------------ tên file theo tiêu đề
# YouTube lấy tên file (bỏ đuôi) làm tiêu đề mặc định khi upload tay → đặt tên file = tiêu đề.
# Ký tự Windows/macOS cấm trong tên file được thay bằng bản "full-width" trông gần giống.
_FILENAME_SUBS = str.maketrans({"?": "？", ":": "：", "*": "＊", '"': "＂", "<": "＜", ">": "＞", "|": "｜",
                                "/": "／", "\\": "＼"})


def title_filename(title: str, ext: str = ".mp4", max_bytes: int = 200) -> str:
    """Tiêu đề → tên file an toàn trên Windows/macOS/Linux, ví dụ 'RAG là gì？ Vì sao….mp4'."""
    import unicodedata
    name = unicodedata.normalize("NFC", title or "").translate(_FILENAME_SUBS)
    name = re.sub(r"[\x00-\x1f\x7f]", "", name)
    name = re.sub(r"\s+", " ", name).strip().rstrip(". ")
    while len(name.encode("utf-8")) > max_bytes:      # giới hạn 255 byte của hệ thống file
        name = name[:-1].rstrip(". ")
    return (name or "video") + ext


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
    own = str(load_channel()["studio"].get("claude_bin") or os.environ.get("CLAUDE_BIN") or "").strip().strip('"')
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
