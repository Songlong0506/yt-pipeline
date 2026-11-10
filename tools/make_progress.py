"""Tiến độ của việc AI "dựng video" (skill /make-video): suy ra từ các lệnh AI gọi, vì AI không tự báo mình đang ở đâu.

Chỉ tin lệnh shell thật và file được ghi. Tên bước xuất hiện trong lời văn hay danh sách việc của AI không tính.
"""
from __future__ import annotations

import json
import re

from common import Episode, render_tickets

# (khoá, % lúc bước bắt đầu, nhãn) — % là trung vị đo từ 9 phiên dựng thật
STAGES = [
    ("prep", 0, "Chuẩn bị"),
    ("voice", 1, "Giọng đọc, thiết kế hình"),
    ("scenes", 12, "Viết và soát cảnh"),
    ("overview", 64, "Xem tổng thể cả tập"),
    ("review", 67, "Rà soát độc lập"),
    ("render", 78, "Render"),
    ("verify", 95, "Kiểm tra bản cuối"),
    ("thumb", 97, "Thumbnail, báo cáo"),
]
RANK = {key: i for i, (key, _, _) in enumerate(STAGES)}
RENDER_FRAMES_SHARE = 0.9       # phần của bước Render dành cho chụp khung, còn lại là ghép hình + tiếng

PY_TOOL = re.compile(r"python[^;&|]*?tools[/\\](\w+)\.py([^;&|]*)")
SNAP_SCENE = re.compile(r"--scene[= ]+([\w,]+)")
SCENE_FILE = re.compile(r"scene_(\w+)\.html$")


def tool_calls(ev: dict) -> list[tuple[str, str]]:
    """Các lệnh trong một sự kiện stream-json, dạng (shell | write | agent, nội dung). Claude Code và Cursor khác khung."""
    if ev.get("type") == "tool_call":
        if ev.get("subtype") != "started":
            return []
        out = []
        for name, call in (ev.get("tool_call") or {}).items():
            args = (call or {}).get("args") or {} if isinstance(call, dict) else {}
            if name == "shellToolCall":
                out.append(("shell", str(args.get("command") or "")))
            elif name.startswith(("write", "edit")):
                out.append(("write", str(args.get("path") or "")))
        return out
    if ev.get("type") != "assistant":
        return []
    out = []
    for c in (ev.get("message") or {}).get("content") or []:
        if not isinstance(c, dict) or c.get("type") != "tool_use":
            continue
        name, inp = c.get("name"), c.get("input") or {}
        if name in ("Bash", "PowerShell"):
            out.append(("shell", str(inp.get("command") or "")))
        elif name in ("Write", "Edit", "MultiEdit"):
            out.append(("write", str(inp.get("file_path") or "")))
        elif name in ("Agent", "Task"):
            out.append(("agent", json.dumps(inp, ensure_ascii=False)))
    return out


class MakeProgress:
    """state: giá trị state() của lượt trước khi tiếp tục một phiên bị ngắt."""

    def __init__(self, ep: Episode, state: dict | None = None):
        self.episode = ep.path.name
        ids = [str(s["id"]) for s in ep.scenes()]
        missing = [str(s["id"]) for s in ep.scenes() if not ep.scene_file(s).exists()]
        state = state or {}
        self.total = len(ids)
        self.stage = int(state.get("stage", 0))
        # tập dựng dở chỉ phải làm các cảnh còn thiếu; làm lại cả tập (đủ file) thì đếm các cảnh được soát lại
        self.todo = set(state.get("todo") or missing or ids)
        self.seen = set(state.get("seen") or [])
        self.peak = float(state.get("peak", 0))

    def state(self) -> dict:
        return {"stage": self.stage, "todo": sorted(self.todo), "seen": sorted(self.seen), "peak": self.peak}

    def _reach(self, key: str) -> None:
        self.stage = max(self.stage, RANK[key])

    def _scene(self, sid: str) -> None:
        if sid in self.todo and self.stage <= RANK["scenes"]:
            self._reach("scenes")
            self.seen.add(sid)

    def _shell(self, command: str) -> None:
        for tool, args in PY_TOOL.findall(command):
            if tool in ("voice", "pronounce"):
                self._reach("voice")
            elif tool == "thumb":
                self._reach("thumb")
            elif tool == "render" and "--scenes" not in args:
                self._reach("render")
            elif tool == "snap":
                if "--review" in args:
                    self._reach("review")
                elif "--video" in args:
                    self._reach("verify")
                elif "--overview" in args:
                    self._reach("overview")
                elif m := SNAP_SCENE.search(args):
                    for sid in m[1].split(","):
                        self._scene(sid)

    def feed(self, ev: dict) -> None:
        for kind, text in tool_calls(ev):
            if kind == "shell":
                self._shell(text)
            elif kind == "write" and (m := SCENE_FILE.search(text)):
                self._scene(m[1])
            elif kind == "agent" and "review-video" in text:
                self._reach("review")

    def _render(self) -> tuple[float, str]:
        """(phần đã xong của bước Render, nhãn) theo phiếu mà render.py đang ghi."""
        t = next((x for x in render_tickets() if x.get("episode") == self.episode), None)
        if not t:
            return 0.0, "Render"
        if t.get("state") != "running":
            return 0.0, "Render · chờ tới lượt"
        done, total = t.get("done") or 0, t.get("total") or 0
        if t.get("stage") == "frames" and total:
            return RENDER_FRAMES_SHARE * done / total, f"Render · khung {done:,}/{total:,}".replace(",", ".")
        if t.get("stage") == "finish" and total:
            return (RENDER_FRAMES_SHARE + (1 - RENDER_FRAMES_SHARE) * done / total,
                    f"Render · ghép hình + tiếng {min(done + 1, total)}/{total}")
        return 0.0, "Render"

    def info(self) -> dict:
        key, start, label = STAGES[self.stage]
        end = STAGES[self.stage + 1][1] if self.stage + 1 < len(STAGES) else 100
        part = 0.0
        if key == "scenes" and self.total:
            n = min(self.total, self.total - len(self.todo) + len(self.seen))
            part, label = max(n - 1, 0) / self.total, f"{label} {n}/{self.total}"     # cảnh n vẫn đang làm dở
        elif key == "render":
            part, label = self._render()
        self.peak = max(self.peak, start + (end - start) * part)
        return {"pct": round(min(99, self.peak), 1), "label": label}
