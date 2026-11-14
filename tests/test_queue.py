"""Hàng chờ chung: việc nào chạy ngay, việc nào chờ, thứ tự trong một tập, tự rời hàng."""
import time
import unittest

from support import S, Sandbox


class FakeJob:
    def __init__(self, action, ep):
        self.action, self.episode = action, ep

    def info(self, n0=0):
        return {"action": self.action, "episode": self.episode}


class QueueCase(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox().__enter__()
        self.addCleanup(self.sb.__exit__, None, None, None)
        self.started: list[tuple[str, str | None]] = []
        self.fail: str | None = None

        def start_job(action, ep, opts):
            if self.fail:
                raise ValueError(self.fail)
            self.started.append((action, ep))
            return FakeJob(action, ep)
        self.sb.patch(S.jobs, "start_job", start_job)
        self.e1 = self.sb.episode("2026-01-e1", status="approved").name
        self.e2 = self.sb.episode("2026-01-e2", status="approved").name

    def drain(self):
        with S.locks.QUEUE_LOCK:
            return S.jobqueue.drain_queue()

    def waiting(self) -> list[tuple[str, str | None, str]]:
        return [(i["action"], i["episode"], i["why"]) for i in S.jobqueue.queue_info()["items"]]


class Run(QueueCase):
    def test_runs_at_once_when_free(self):
        r = S.jobqueue.queue_run("check", self.e1, {})
        self.assertEqual(r["job"], {"action": "check", "episode": self.e1})
        self.assertEqual(self.started, [("check", self.e1)])
        self.assertEqual(self.waiting(), [])

    def test_waits_behind_running_command_then_runs(self):
        busy = self.sb.running("render_full", self.e2)
        r = S.jobqueue.queue_run("check", self.e1, {})
        self.assertIsNone(r["job"])
        self.assertEqual(self.started, [])
        self.assertIn("mỗi lúc một lệnh", self.waiting()[0][2])
        busy.code = 0
        self.assertEqual(len(self.drain()), 1)
        self.assertEqual(self.started, [("check", self.e1)])
        self.assertEqual(self.waiting(), [])

    def test_same_episode_keeps_order_without_blocking_other_episodes(self):
        self.sb.running("claude_ask", self.e1)
        S.jobqueue.queue_run("voice", self.e1, {})
        S.jobqueue.queue_run("render_full", self.e1, {})
        S.jobqueue.queue_run("check", self.e2, {})
        self.assertEqual(self.started, [("check", self.e2)])
        self.assertEqual(self.waiting(), [("voice", self.e1, S.jobs.EP_BUSY),
                                          ("render_full", self.e1, "Đợi việc xếp trước của tập này")])

    def test_blocked_lane_holds_later_items_of_that_lane(self):
        self.sb.running("render_full", "tap-khac")
        S.jobqueue.queue_run("voice", self.e1, {})
        S.jobqueue.queue_run("check", self.e2, {})
        S.jobqueue.queue_run("claude_make", self.e2, {})       # làn AI không bị làn lệnh chặn… nhưng tập e2 có việc xếp trước
        self.assertEqual(self.started, [])
        self.assertEqual([w for _, _, w in self.waiting()][1:], ["Đợi việc xếp trước", "Đợi việc xếp trước của tập này"])

    def test_refuses_unqueueable_duplicate_and_bad_input(self):
        for action in S.jobqueue.NO_QUEUE:
            with self.assertRaises(ValueError):
                S.jobqueue.queue_run(action, self.e1, {})
        self.sb.running("render_full", "tap-khac")
        S.jobqueue.queue_run("check", self.e1, {})
        with self.assertRaisesRegex(ValueError, "đã ở trong hàng chờ"):
            S.jobqueue.queue_run("check", self.e1, {})
        with self.assertRaises(ValueError):
            S.jobqueue.queue_run("check", "khong-co-tap", {})
        with self.assertRaises(ValueError):
            S.jobqueue.queue_run("claude_ask", self.e1, {"message": ""})
        self.assertEqual(len(self.waiting()), 1)

    def test_start_error_is_reported_at_once_and_not_left_in_queue(self):
        self.fail = "Chưa cài Claude"
        with self.assertRaisesRegex(ValueError, "Chưa cài Claude"):
            S.jobqueue.queue_run("check", self.e1, {})
        self.assertEqual(self.waiting(), [])


class MakeVideo(QueueCase):
    def test_only_approved_episodes_queue(self):
        d = self.sb.episode("2026-01-nhap", status="draft")
        with self.assertRaisesRegex(ValueError, "đã duyệt"):
            S.jobqueue.queue_run("claude_make", d.name, {})

    def test_leaves_queue_when_no_longer_approved_or_deleted(self):
        for i in range(3):
            self.sb.running("claude_ask", f"ban-{i}")
        S.jobqueue.queue_run("claude_make", self.e1, {})
        S.jobqueue.queue_run("claude_make", self.e2, {})
        self.assertEqual(len(self.waiting()), 2)
        S.episodes.set_status(self.sb.episodes / self.e1, "draft")
        (self.sb.episodes / self.e2 / "script.json").unlink()
        self.drain()
        self.assertEqual(self.waiting(), [])
        self.assertEqual(self.started, [])


class HoldAndRemove(QueueCase):
    def test_ai_lane_waits_for_limit_reset_but_commands_still_run(self):
        reset = time.time() + 3600
        S.resume.update_resume(lambda s: s["entries"].__setitem__(
            "k", {"session_id": "s", "limit": True, "reset_at": reset, "engine": "claude", "ended": time.time()}))
        S.jobqueue.queue_run("claude_make", self.e1, {})
        S.jobqueue.queue_run("check", self.e2, {})
        self.assertEqual(self.started, [("check", self.e2)])
        self.assertEqual(self.waiting(), [("claude_make", self.e1, "AI đang hết hạn mức")])
        self.assertGreater(S.jobqueue.queue_info()["hold_until"], reset)

    def test_remove(self):
        self.sb.running("render_full", "tap-khac")
        S.jobqueue.queue_run("check", self.e1, {})
        qid = S.jobqueue.queue_info()["items"][0]["id"]
        self.assertEqual(S.jobqueue.queue_remove(qid)["queue"]["items"], [])

    def test_broken_queue_file_is_treated_as_empty(self):
        S.jobqueue.QUEUE_FILE.write_text("{hỏng", encoding="utf-8")
        self.assertEqual(S.jobqueue.queue_items(), [])


if __name__ == "__main__":
    unittest.main()
