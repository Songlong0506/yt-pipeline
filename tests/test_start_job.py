"""start_job từ đầu tới cuối với tiến trình con thật: lệnh thường, việc AI (bằng tests/fake_ai.py), dựng video ba giai
đoạn, bị ngắt rồi tiếp tục phiên. Không bao giờ gọi Claude Code / Cursor thật — xem Sandbox.fake_ai()."""
import json
import sys
import unittest

import costs
from support import S, Sandbox, wait


class JobCase(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox().__enter__()
        self.addCleanup(self.sb.__exit__, None, None, None)
        self.ep = self.sb.episode("2026-01-e1", status="approved").name

    def ledger(self) -> list[dict]:
        return costs.load()

    def python(self, code: str) -> None:
        self.sb.patch(S.commands, "tool_cmd", lambda action, ep, opts: ("Lệnh thử", [sys.executable, "-c", code]))


class Command(JobCase):
    def test_runs_command_and_records_it(self):
        self.python("print('xin chào')")
        job = wait(S.jobs.start_job("check", self.ep, {}))
        self.assertEqual(job.code, 0)
        self.assertIn("xin chào", job.lines)
        self.assertTrue(job.lines[-1].startswith("— kết thúc (mã 0)"))
        self.assertIsNone(job.info()["cost"])
        (entry,) = self.ledger()
        self.assertEqual((entry["action"], entry["episodes"], entry["cost_usd"], entry["code"]), ("check", [self.ep], 0.0, 0))

    def test_failure_code_is_kept(self):
        self.python("import sys; print('hỏng'); sys.exit(3)")
        job = wait(S.jobs.start_job("check", self.ep, {}))
        self.assertEqual(job.code, 3)
        self.assertEqual(self.ledger()[0]["code"], 3)

    def test_conflict_and_stop(self):
        self.python("import time; time.sleep(60)")
        job = S.jobs.start_job("check", self.ep, {})
        with self.assertRaisesRegex(ValueError, "đang có việc chạy"):
            S.jobs.start_job("voice", self.ep, {})
        with self.assertRaises(ValueError):
            S.jobs.start_job("check", "khong-co-tap", {})
        while job.proc is None:
            pass
        S.jobs.stop_job(job)
        wait(job)
        self.assertNotEqual(job.code, 0)
        self.assertTrue(job.stopped)
        self.assertIn("— đã dừng theo yêu cầu", job.lines)

    def test_unknown_action(self):
        with self.assertRaises(ValueError):
            S.jobs.start_job("khong-co-lenh", self.ep, {})


class AiJob(JobCase):
    def test_success(self):
        self.sb.fake_ai("ok")
        job = wait(S.jobs.start_job("claude_ask", self.ep, {"message": "sửa cảnh 02"}))
        self.assertEqual((job.code, job.error, job.session_id, job.result_text), (0, None, "sess-ok", "Xong việc."))
        self.assertEqual(job.label, "Claude: sửa cảnh 02")
        for line in ("▸ Claude bắt đầu phiên làm việc · model fake-model", "💬 Đang làm việc",
                     "🔧 Bash: python tools/check.py x", "✓ Claude xong · 2 lượt"):
            self.assertIn(line, job.lines)
        self.assertTrue(any(l.startswith("💰 Chi phí:") for l in job.lines))
        self.assertEqual(job.info()["cost"]["cost_usd"], 0.5)
        (entry,) = self.ledger()
        self.assertEqual((entry["cost_usd"], entry["engine"], entry["session"], entry["turns"]), (0.5, "claude", "sess-ok", 2))
        self.assertEqual(S.resume.resume_state()["entries"], {})

    def test_draft_job_reports_created_episode(self):
        self.sb.fake_ai("write")
        job = wait(S.jobs.start_job("claude_draft", None, {"n": 1}))
        self.assertEqual(job.code, 0)
        self.assertEqual(job.created, ["2026-02-tap-moi"])
        self.assertEqual(self.ledger()[0]["episodes"], ["2026-02-tap-moi"])

    def test_limit_error_saves_resume_point_then_resume_clears_it(self):
        self.sb.fake_ai("limit")
        job = wait(S.jobs.start_job("claude_ask", self.ep, {"message": "làm tiếp"}))
        self.assertEqual(job.code, 1)
        self.assertIn("session limit", job.error)
        key = f"{self.ep}|claude_ask"
        self.assertEqual(job.rkey, key)
        e = S.resume.resume_state()["entries"][key]
        self.assertEqual((e["session_id"], e["action"], e["episode"], e["limit"], e["tries"]),
                         ("sess-limit", "claude_ask", self.ep, True, 0))
        self.assertEqual(e["resume_at"], e["reset_at"] + S.resume.RESUME_DELAY)
        self.assertTrue(any("Sẽ tự tiếp tục phiên lúc" in l for l in job.lines))

        self.sb.fake_ai("ok")
        again = wait(S.resume.start_resume(key))
        self.assertEqual((again.code, again.action, again.label), (0, "claude_ask", "↻ Tiếp tục: Claude: làm tiếp"))
        self.assertIn("--resume sess-limit", again.lines[0])
        self.assertEqual(S.resume.resume_state()["entries"], {})

    def test_missing_message_is_rejected_before_anything_runs(self):
        self.sb.fake_ai("ok")
        with self.assertRaises(ValueError):
            S.jobs.start_job("claude_ask", self.ep, {"message": " "})
        self.assertEqual(S.jobs.JOBS, {})


class MakeVideo(JobCase):
    def test_three_phases_each_in_a_new_session(self):
        self.sb.fake_ai("make")
        job = wait(S.jobs.start_job("claude_make", self.ep, {}))
        self.assertEqual((job.code, job.error), (0, None), job.lines)
        for n in (1, 2, 3):
            self.assertTrue(any(l.startswith(f"▸ Giai đoạn {n}/3") for l in job.lines), n)
        done = json.loads((self.sb.episodes / self.ep / "build" / "make_phase.json").read_text(encoding="utf-8"))["done"]
        self.assertEqual(done, ["scenes", "review", "render"])
        (entry,) = self.ledger()
        self.assertEqual([r["phase"] for r in entry["phases"]], ["scenes", "review", "render"])
        self.assertAlmostEqual(entry["cost_usd"], 1.5)
        self.assertEqual(S.resume.resume_state()["entries"], {})

    def test_phase_not_marked_done_stops_the_chain_and_can_resume(self):
        self.sb.fake_ai("make-stall")
        job = wait(S.jobs.start_job("claude_make", self.ep, {}))
        self.assertEqual(job.code, 1)
        self.assertIn("chưa đánh dấu xong giai đoạn", job.error)
        self.assertEqual(job.phase, "review")
        self.assertFalse((self.sb.episodes / self.ep / "output").exists())      # chưa tới giai đoạn render
        e = S.resume.resume_state()["entries"][f"{self.ep}|claude_make"]
        self.assertEqual((e["phase"], e["action"], e["resume_at"]), ("review", "claude_make", None))

        self.sb.fake_ai("make")
        again = wait(S.resume.start_resume(f"{self.ep}|claude_make"))
        self.assertEqual((again.code, again.error), (0, None), again.lines)
        self.assertIn("--resume", again.lines[0])                               # phiên còn ấm → tiếp tục đúng phiên cũ
        self.assertEqual(S.resume.resume_state()["entries"], {})

    def test_claude_done_without_video_is_an_error(self):
        self.sb.fake_ai("make")
        self.sb.patch(S.episodes, "unfinished_render", lambda ep: "Claude kết thúc nhưng render chưa xong — thiếu x.mp4")
        job = wait(S.jobs.start_job("claude_make", self.ep, {}))
        self.assertEqual(job.code, 1)
        self.assertIn("render chưa xong", job.error)


if __name__ == "__main__":
    unittest.main()
