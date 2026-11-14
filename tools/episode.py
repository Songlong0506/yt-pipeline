"""Một tập (thư mục episodes/<tập>/ có script.json): đường dẫn, cảnh, Shorts, style — và tìm tập theo tên.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from channel_config import CHANNEL_ENV, episode_channel, load_channel, use_channel
from core import die, EPISODES, read_json, ROOT, sha1, write_json
from narration import strip_marks
from style_config import style_for


EXPORT_CHANNEL_ENV = True      # dòng lệnh: resolve_episode ghi kênh vào biến môi trường cho tiến trình con; Xưởng video tắt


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
