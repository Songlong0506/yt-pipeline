"""Danh sách việc: việc nào được chạy cùng lúc, đọc sự kiện của AI, điểm tiếp tục phiên."""
import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

from support import S, Sandbox


class SandboxCase(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox().__enter__()
        self.addCleanup(self.sb.__exit__, None, None, None)


class Conflict(SandboxCase):
    def test_free_when_nothing_runs(self):
        for action, ep in (("render_full", "e1"), ("claude_make", "e1"), ("claude_ask", None), ("tiktok_due", None)):
            self.assertIsNone(S.jobs.conflict(action, ep))

    def test_one_job_per_episode(self):
        self.sb.running("claude_make", "e1")
        self.assertEqual(S.jobs.conflict("check", "e1"), S.jobs.EP_BUSY)
        self.assertEqual(S.jobs.conflict("claude_ask", "e1"), S.jobs.EP_BUSY)
        self.assertIsNone(S.jobs.conflict("check", "e2"))
        self.assertIsNone(S.jobs.conflict("claude_make", "e2"))

    def test_one_command_at_a_time_but_ai_runs_beside_it(self):
        self.sb.running("render_full", "e1")
        self.assertIn("mỗi lúc một lệnh", S.jobs.conflict("voice", "e2"))
        self.assertIsNone(S.jobs.conflict("claude_make", "e2"))

    def test_ai_parallel_limit(self):
        for i in range(3):
            self.sb.running("claude_make", f"e{i}")
        self.assertIn("đủ 3 việc", S.jobs.conflict("claude_make", "e9"))
        self.assertIsNone(S.jobs.conflict("check", "e9"))

    def test_ask_without_episode_runs_alone(self):
        self.sb.running("claude_make", "e1")
        self.assertIn("một mình", S.jobs.conflict("claude_ask", None))
        self.assertIsNone(S.jobs.conflict("claude_ask", "e2"))
        S.jobs.JOBS.clear()
        self.sb.running("claude_ask", None)
        self.assertIn("yêu cầu chung", S.jobs.conflict("claude_make", "e2"))

    def test_topic_planners_exclude_each_other_within_a_channel(self):
        self.sb.running("claude_ideas", None, channel="default")
        self.assertIsNotNone(S.jobs.conflict("claude_draft", None, "default"))
        self.assertIsNotNone(S.jobs.conflict("claude_pick", None, "default"))
        self.assertIsNone(S.jobs.conflict("claude_draft", None, "kenh-khac"))
        S.jobs.JOBS.clear()
        self.sb.running("claude_pick", None)
        self.assertIsNone(S.jobs.conflict("claude_pick", None))             # viết nháp nhiều chủ đề đã chọn song song
        self.assertIsNotNone(S.jobs.conflict("claude_draft", None))

    def test_tiktok_due_neither_blocks_nor_is_blocked(self):
        self.sb.running("render_full", "e1")
        self.assertIsNone(S.jobs.conflict("tiktok_due", None))
        self.sb.running("tiktok_due", None)
        self.assertIsNotNone(S.jobs.conflict("tiktok_due", None))
        S.jobs.JOBS.pop(1)
        self.assertIsNone(S.jobs.conflict("render_full", "e2"))

    def test_finished_jobs_do_not_count(self):
        self.sb.running("render_full", "e1").code = 0
        self.assertIsNone(S.jobs.conflict("voice", "e1"))


class Events(unittest.TestCase):
    def test_describe_claude_events(self):
        ev = {"type": "assistant", "message": {"content": [
            {"type": "text", "text": " Xin chào "}, {"type": "text", "text": "  "},
            {"type": "tool_use", "name": "Bash", "input": {"command": "python tools/check.py x"}}]}}
        self.assertEqual(S.agents.describe_event(ev), ["💬 Xin chào", "🔧 Bash: python tools/check.py x"])
        self.assertEqual(S.agents.describe_event({"type": "system", "subtype": "init", "model": "m"}),
                         ["▸ Claude bắt đầu phiên làm việc · model m"])
        self.assertEqual(S.agents.describe_event({"type": "result", "num_turns": 4}, "Cursor"), ["✓ Cursor xong · 4 lượt"])
        out = S.agents.describe_event({"type": "result", "is_error": True, "result": "hỏng", "permission_denials": [1, 2]})
        self.assertEqual(out[0], "✗ Claude dừng với lỗi: hỏng")
        self.assertIn("2 thao tác bị chặn", out[1])
        self.assertEqual(S.agents.describe_event({"type": "user"}), [])

    def test_describe_cursor_tool_calls(self):
        ev = {"type": "tool_call", "subtype": "started", "tool_call": {"shellToolCall": {"args": {"command": "ls"}}}}
        self.assertEqual(S.agents.describe_event(ev), ["🔧 shell: ls"])
        self.assertEqual(S.agents.describe_event({**ev, "subtype": "completed"}), [])
        self.assertEqual(S.agents.cursor_tool({"function": {"name": "f", "arguments": "{}"}}), "🔧 f: {}")
        self.assertEqual(S.agents.cursor_tool({}), "")

    def test_job_notes_episodes_touched_by_ai(self):
        job = S.jobs.Job(1, "x", None, "claude_draft")
        job.note_paths({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "input": {"file_path": "D:\\repo\\episodes\\2026-01-a\\script.json"}},
            {"type": "tool_use", "input": {"command": "python tools/check.py episodes/2026-01-b"}}]}})
        job.note_paths({"type": "tool_call", "tool_call": {"writeToolCall": {"args": {"path": "episodes/2026-01-c/notes.md"}}}})
        self.assertEqual(job.touched, {"2026-01-a", "2026-01-b", "2026-01-c"})


class Resume(SandboxCase):
    NOW = datetime(2026, 11, 14, 15, 0, tzinfo=ZoneInfo("Asia/Saigon"))

    def at(self, text: str) -> datetime | None:
        ts = S.resume.limit_reset_at(text, self.NOW)
        return None if ts is None else datetime.fromtimestamp(ts, self.NOW.tzinfo)

    def test_is_limit_error(self):
        self.assertTrue(S.resume.is_limit_error("You've hit your session limit · resets 6:20pm"))
        self.assertTrue(S.resume.is_limit_error("Usage limit reached"))
        self.assertFalse(S.resume.is_limit_error("Model unavailable"))
        self.assertFalse(S.resume.is_limit_error("limit of 5 files"))

    def test_reset_later_today_tomorrow_or_on_a_date(self):
        self.assertEqual(self.at("hit your session limit · resets 6:20pm (Asia/Saigon)"), self.NOW.replace(hour=18, minute=20))
        self.assertEqual(self.at("limit reached, resets 3am"), self.NOW.replace(day=15, hour=3))
        self.assertEqual(self.at("weekly limit · resets Nov 20, 9am"), self.NOW.replace(day=20, hour=9))
        self.assertEqual(self.at("limit · resets 17:45"), self.NOW.replace(hour=17, minute=45))
        self.assertEqual(self.at("limit · resets Jan 2 at 10am").year, 2027)

    def test_reset_unknown(self):
        self.assertIsNone(self.at("Something else went wrong"))
        self.assertIsNone(self.at("limit · resets 25:00"))
        self.assertIsNone(self.at(""))

    def test_resume_key(self):
        self.assertEqual(S.resume.resume_key("e1", "claude_make"), "e1|claude_make")
        a = S.resume.resume_key(None, "claude_pick", {"topic": {"title": "A"}})
        b = S.resume.resume_key(None, "claude_pick", {"topic": {"title": "B"}})
        self.assertNotEqual(a, b)
        self.assertEqual(S.resume.resume_key(None, "claude_eval", {"eval": "x1", "side": "A"}), "|claude_eval|x1|A")
        self.assertEqual(S.resume.resume_key(None, "claude_judge", {"eval": "x1", "pass": 1}), "|claude_judge|x1|judge1")

    def test_resume_state_file(self):
        self.assertEqual(S.resume.resume_state(), {"auto": True, "entries": {}})
        S.resume.update_resume(lambda s: s["entries"].__setitem__("k", {"session_id": "s1", "label": "x"}))
        self.assertEqual(S.resume.resume_entry("k")["session_id"], "s1")
        with self.assertRaises(ValueError):
            S.resume.resume_entry("khong-co")
        S.resume.update_resume(lambda s: s["entries"].__setitem__("k2", {"label": "không có phiên"}))
        with self.assertRaises(ValueError):
            S.resume.resume_entry("k2")


if __name__ == "__main__":
    unittest.main()
