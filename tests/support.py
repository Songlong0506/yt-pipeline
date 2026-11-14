"""Đồ dùng chung cho test: nạp tools/ vào sys.path và dựng một "xưởng" tạm để test không đụng tập, sổ chi phí,
hàng chờ hay AI thật.

    python -m unittest discover -s tests

Test truy cập code qua hai bảng tên bên dưới (S = Xưởng video, C = phần lõi) chứ không import thẳng từng module —
đổi chỗ một hàm thì chỉ sửa ở đây.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from contextlib import ExitStack
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
os.environ["YTP_LOCK_CHECK"] = "1"      # lấy khoá sai thứ tự → lỗi ngay (tools/studio_app/locks.py)

import channel_config  # noqa: E402
import core  # noqa: E402
import costs  # noqa: E402
import episode  # noqa: E402
import narration  # noqa: E402
import style_config  # noqa: E402
import voice_config  # noqa: E402
import studio_app  # noqa: E402
from studio_app import (agents, commands, episodes, evalrun, jobqueue, jobs, locks, resume, schedule, server,  # noqa: E402
                        settings)

FAKE_AI = Path(__file__).with_name("fake_ai.py")


class S:
    """Các phần của Xưởng video."""
    agents, commands, episodes, evalrun, jobqueue, jobs = agents, commands, episodes, evalrun, jobqueue, jobs
    locks, resume, schedule, server, settings = locks, resume, schedule, server, settings


class C:
    """Phần lõi dùng chung của các tool."""
    core, channels, episode, text = core, channel_config, episode, narration
    voice, styles = voice_config, style_config


def _path_patches(tmp: Path) -> list[tuple[object, str, object]]:
    """(module, tên, giá trị thay) — mọi đường dẫn ghi được trỏ vào thư mục tạm."""
    eps, state = tmp / "episodes", tmp / "state"
    return [
        (channel_config, "EPISODES", eps), (episode, "EPISODES", eps), (S.episodes, "EPISODES", eps), (costs, "EPISODES", eps),
        (costs, "LEDGER", state / "costs.jsonl"),
        (S.resume, "RESUME_FILE", state / "claude_resume.json"),
        (S.jobqueue, "QUEUE_FILE", state / "job_queue.json"),
        (S.agents, "ENGINE_FILE", state / "studio.json"),
        (S.agents, "PROMPT_DIR", state / "agent_prompts"),
        (S.commands, "proxy_env", lambda: {}),
        (S.settings, "claude_parallel", lambda: 3),
    ]


class Sandbox:
    """with Sandbox() as sb: … — thư mục tạm có episodes/ và state/, không còn việc nào trong danh sách việc."""

    def __enter__(self) -> "Sandbox":
        self._stack = ExitStack()
        self.tmp = Path(self._stack.enter_context(tempfile.TemporaryDirectory(ignore_cleanup_errors=True)))
        self.episodes, self.state = self.tmp / "episodes", self.tmp / "state"
        self.episodes.mkdir()
        self.state.mkdir()
        for mod, name, value in _path_patches(self.tmp):
            self._stack.enter_context(mock.patch.object(mod, name, value))
        self._stack.enter_context(mock.patch.dict(S.jobs.JOBS, clear=True))
        self._stack.enter_context(mock.patch.dict(S.jobqueue.QUEUE_WHY, clear=True))
        return self

    def __exit__(self, *exc) -> None:
        for j in list(S.jobs.JOBS.values()):       # không để tiến trình con nào sống sót qua test
            S.jobs.stop_job(j)
        self._stack.close()

    def patch(self, mod, name: str, value):
        return self._stack.enter_context(mock.patch.object(mod, name, value))

    def episode(self, name: str = "2026-01-thu", status: str = "draft", scenes: list[dict] | None = None, **extra) -> Path:
        d = self.episodes / name
        d.mkdir(parents=True)
        script = {"slug": name, "status": status, "title": "Tập thử",
                  "scenes": scenes if scenes is not None else [
                      {"id": "01", "narration": "Xin chào. [[a]]Đây là cảnh một."},
                      {"id": "02", "narration": "Mẹo áp dụng.", "author_insight": True}],
                  "shorts": [{"id": "a", "title": "Short a", "hook": "Một *ý*", "scenes": ["01"]}], **extra}
        (d / "script.json").write_text(json.dumps(script, ensure_ascii=False), encoding="utf-8")
        return d

    def script(self, name: str) -> dict:
        return json.loads((self.episodes / name / "script.json").read_text(encoding="utf-8"))

    def fake_ai(self, scenario: str) -> None:
        """Mọi việc AI chạy bằng tests/fake_ai.py (in stream-json như Claude Code) — không bao giờ gọi CLI thật."""
        self.patch(S.agents, "engine_choice", lambda: {"engine": "claude", "cursor_model": ""})
        self.patch(S.agents, "claude_base", lambda: [sys.executable, str(FAKE_AI), scenario, str(self.episodes)])

        def no_cursor(*a, **kw):
            raise AssertionError("test không được gọi Cursor CLI")
        self.patch(S.agents, "cursor_cmd", no_cursor)

    def running(self, action: str, episode: str | None = None, channel: str = "default"):
        """Đặt một việc 'đang chạy' giả vào danh sách việc."""
        job = S.jobs.Job(max(S.jobs.JOBS, default=0) + 1, action, episode, action)
        job.channel = channel
        S.jobs.JOBS[job.id] = job
        return job


def wait(job, seconds: float = 60):
    end = time.time() + seconds
    while job.code is None and time.time() < end:
        time.sleep(0.05)
    if job.code is None:
        raise AssertionError("việc không kết thúc: " + "\n".join(job.lines[-20:]))
    return job
