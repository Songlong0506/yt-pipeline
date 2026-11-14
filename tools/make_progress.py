"""Tiến độ của việc AI "dựng video" (skill /make-video): suy ra từ các lệnh AI gọi, vì AI không tự báo mình đang ở đâu.

Chỉ tin lệnh shell thật và file được ghi. Tên bước xuất hiện trong lời văn hay danh sách việc của AI không tính.

Xưởng video chạy /make-video thành ba GIAI ĐOẠN, mỗi giai đoạn một phiên AI mới (ngữ cảnh nhỏ → ít tốn hạn mức):
scenes (giọng đọc + viết cảnh) → review (rà soát độc lập + sửa) → render (render + thumbnail). Cuối mỗi giai đoạn skill
đánh dấu bằng lệnh dưới đây; Xưởng video chỉ chạy giai đoạn kế khi thấy dấu đó.

    python tools/make_progress.py <tập> done scenes|review|render
    python tools/make_progress.py <tập> status
"""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

from common import Episode, read_json, render_tickets, write_json

PHASES = ("scenes", "review", "render")
PHASE_LABEL = {"scenes": "giọng đọc + viết cảnh", "review": "rà soát độc lập + sửa", "render": "render + thumbnail"}
PHASE_FILE = "make_phase.json"      # build/make_phase.json: {"done": [giai đoạn đã xong]}
NOTES_FILE = "PROGRESS.md"          # build/PROGRESS.md: sổ tay của AI (kế hoạch hình ảnh, cảnh đã soát) để phiên sau đọc


def phases_done(ep_dir: Path) -> list[str]:
    done = (read_json(ep_dir / "build" / PHASE_FILE, None) or {}).get("done") or []
    return [p for p in PHASES if p in done]


def mark_phase(ep_dir: Path, phase: str) -> list[str]:
    done = phases_done(ep_dir)
    if phase not in done:
        done.append(phase)
    (ep_dir / "build").mkdir(parents=True, exist_ok=True)
    write_json(ep_dir / "build" / PHASE_FILE, {"done": done})
    return done


def reset_phases(ep_dir: Path) -> None:
    """Bắt đầu một lượt dựng mới. Lượt trước đã xong trọn (đây là dựng lại) → bỏ cả sổ tay cũ; lượt trước dở dang → giữ sổ
    tay để phiên mới không làm lại cảnh đã soát."""
    finished = "render" in phases_done(ep_dir)
    for name in (PHASE_FILE, *([NOTES_FILE] if finished else [])):
        try:
            (ep_dir / "build" / name).unlink()
        except OSError:
            pass


def phase_unfinished(ep: Episode, phase: str) -> str | None:
    """Lý do giai đoạn chưa xong (None = xong) — dựa vào file trên đĩa, không dựa vào lời báo của AI."""
    if phase == "scenes":
        if not (ep.path / "build" / "timing.json").exists():
            return "AI kết thúc nhưng chưa có giọng đọc (build/timing.json) — xem lời nhắn của AI ở trên"
        missing = [str(s["id"]) for s in ep.scenes() if not ep.scene_file(s).exists()]
        if missing:
            return "AI kết thúc nhưng chưa viết xong cảnh " + ", ".join(missing[:8]) + ("…" if len(missing) > 8 else "")
    if phase != "render" and phase not in phases_done(ep.path):
        return (f"AI kết thúc nhưng chưa đánh dấu xong giai đoạn “{PHASE_LABEL[phase]}” — xem lời nhắn của AI ở trên "
                "(vd đang chờ bạn chọn cách phát âm), xong thì bấm Tiếp tục phiên")
    return None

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
        self._ep, self._t0 = ep, time.time()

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

    def _disk(self) -> None:
        """Cảnh do subagent viết không hiện trong luồng lệnh của phiên chính → xem file cảnh nào vừa được ghi."""
        for s in self._ep.scenes():
            sid = str(s["id"])
            if sid in self.todo and sid not in self.seen:
                try:
                    if self._ep.scene_file(s).stat().st_mtime >= self._t0:
                        self._scene(sid)
                except OSError:
                    pass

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
        if RANK["voice"] <= self.stage <= RANK["scenes"]:
            self._disk()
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


def main() -> None:
    from common import resolve_episode
    args = sys.argv[1:]
    if len(args) < 2 or args[1] not in ("done", "status") or (args[1] == "done" and (len(args) < 3 or args[2] not in PHASES)):
        sys.exit("Cách dùng: python tools/make_progress.py <tập> done scenes|review|render   |   <tập> status")
    ep = resolve_episode(args[0])
    if args[1] == "done":
        missing = [str(s["id"]) for s in ep.scenes() if not ep.scene_file(s).exists()]
        if args[2] == "scenes" and missing:
            sys.exit("✗ Chưa đánh dấu được: còn thiếu file cảnh " + ", ".join(missing))
        mark_phase(ep.path, args[2])
    done = phases_done(ep.path)
    for p in PHASES:
        print(("✓" if p in done else "·"), p, "—", PHASE_LABEL[p])
    notes = ep.path / "build" / NOTES_FILE
    print("Sổ tay:", notes if notes.exists() else f"(chưa có) {notes}")


if __name__ == "__main__":
    main()
