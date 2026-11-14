"""Luật trạng thái của một tập trong Xưởng video: duyệt, sửa kịch bản, đánh dấu đã đăng, tự chuyển published."""
import json
import unittest
from datetime import datetime, timedelta, timezone

from support import S, Sandbox


class SandboxCase(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox().__enter__()
        self.addCleanup(self.sb.__exit__, None, None, None)


class SetStatus(SandboxCase):
    def test_approve_pins_style(self):
        d = self.sb.episode(status="draft")
        S.episodes.set_status(d, "approved")
        s = self.sb.script(d.name)
        self.assertEqual(s["status"], "approved")
        self.assertTrue(s["style"])

    def test_approve_needs_author_insight(self):
        d = self.sb.episode(scenes=[{"id": "01", "narration": "Chỉ có một cảnh."}])
        with self.assertRaisesRegex(ValueError, "author_insight"):
            S.episodes.set_status(d, "approved")
        self.assertEqual(self.sb.script(d.name)["status"], "draft")

    def test_approve_refuses_todo(self):
        d = self.sb.episode(scenes=[{"id": "01", "narration": "TODO viết sau", "author_insight": True}])
        with self.assertRaisesRegex(ValueError, "TODO"):
            S.episodes.set_status(d, "approved")

    def test_approve_refuses_unknown_style(self):
        d = self.sb.episode(style="khong-co-style-nay")
        with self.assertRaises(ValueError):
            S.episodes.set_status(d, "approved")

    def test_allowed_and_forbidden_transitions(self):
        d = self.sb.episode(status="approved")
        S.episodes.set_status(d, "draft")
        self.assertEqual(self.sb.script(d.name)["status"], "draft")
        r = self.sb.episode("2026-01-r", status="rendered")
        S.episodes.set_status(r, "approved")
        for frm, to in (("draft", "rendered"), ("draft", "published"), ("approved", "scheduled"),
                        ("scheduled", "draft"), ("published", "rendered")):
            e = self.sb.episode(f"2026-01-{frm}-{to}", status=frm)
            with self.assertRaises(ValueError, msg=f"{frm} → {to}"):
                S.episodes.set_status(e, to)


class SaveScript(SandboxCase):
    def test_keeps_slug_and_status(self):
        d = self.sb.episode(status="draft")
        new = {**self.sb.script(d.name), "slug": "khac", "status": "approved", "title": "Mới"}
        S.episodes.save_script(d, new)
        s = self.sb.script(d.name)
        self.assertEqual((s["slug"], s["status"], s["title"]), (d.name, "draft", "Mới"))

    def test_style_changeable_only_while_draft(self):
        d = self.sb.episode(status="draft")
        S.episodes.save_script(d, {**self.sb.script(d.name), "style": "phang"})
        self.assertEqual(self.sb.script(d.name)["style"], "phang")
        with self.assertRaises(ValueError):
            S.episodes.save_script(d, {**self.sb.script(d.name), "style": "khong-co"})
        a = self.sb.episode("2026-01-a", status="approved", style="so-tay")
        S.episodes.save_script(a, {**self.sb.script(a.name), "style": "phang"})
        self.assertEqual(self.sb.script(a.name)["style"], "so-tay")

    def test_rejects_bad_scene_ids_and_locked_episodes(self):
        d = self.sb.episode()
        with self.assertRaises(ValueError):
            S.episodes.save_script(d, {"scenes": [{"id": "01"}, {"id": "01"}]})
        with self.assertRaises(ValueError):
            S.episodes.save_script(d, {"scenes": [{"id": ""}]})
        with self.assertRaises(ValueError):
            S.episodes.save_script(d, {"scenes": "x"})
        for st in ("scheduled", "published"):
            e = self.sb.episode(f"2026-01-{st}", status=st)
            with self.assertRaises(ValueError):
                S.episodes.save_script(e, self.sb.script(e.name))


class Published(SandboxCase):
    def test_yt_entry(self):
        e = S.episodes.yt_entry("https://youtu.be/abcdefghijk?t=3", False, "2026-01-02")
        self.assertEqual((e["id"], e["url"], e["manual"]), ("abcdefghijk", "https://youtu.be/abcdefghijk", True))
        self.assertEqual(S.episodes.yt_entry("abcdefghijk", True, "2026-01-02")["url"], "https://youtube.com/shorts/abcdefghijk")
        self.assertIsNone(S.episodes.yt_entry("", False, "2026-01-02")["id"])
        with self.assertRaises(ValueError):
            S.episodes.yt_entry("khong phai link", False, "2026-01-02")

    def test_mark_and_unmark(self):
        d = self.sb.episode(status="rendered")
        S.episodes.mark_published(d, {"long": {"on": True, "link": "https://www.youtube.com/watch?v=abcdefghijk"},
                                      "shorts": {"a": {"on": True, "link": ""}}, "date": "2026-01-05"})
        pub = json.loads((d / "published.json").read_text(encoding="utf-8"))
        self.assertEqual(self.sb.script(d.name)["status"], "published")
        self.assertEqual(pub["long"]["id"], "abcdefghijk")
        self.assertTrue(pub["manual"] and pub["shorts"]["a"]["manual"])
        S.episodes.unmark_published(d)
        self.assertEqual(self.sb.script(d.name)["status"], "rendered")
        self.assertFalse((d / "published.json").exists())

    def test_mark_needs_rendered_episode_a_video_and_a_valid_date(self):
        d = self.sb.episode(status="approved")
        with self.assertRaises(ValueError):
            S.episodes.mark_published(d, {"long": {"on": True}})
        r = self.sb.episode("2026-01-r", status="rendered")
        with self.assertRaises(ValueError):
            S.episodes.mark_published(r, {"long": {"on": False}})
        with self.assertRaises(ValueError):
            S.episodes.mark_published(r, {"long": {"on": True}, "date": "05/01/2026"})
        self.assertEqual(self.sb.script(r.name)["status"], "rendered")

    def test_unmark_refuses_uploaded_episodes(self):
        d = self.sb.episode(status="published")
        (d / "published.json").write_text(json.dumps({"long": {"id": "x", "publishAt": "2026-01-01T19:00:00+07:00"},
                                                      "shorts": {}}), encoding="utf-8")
        with self.assertRaises(ValueError):
            S.episodes.unmark_published(d)

    def _scheduled(self, name: str, when: datetime, shorts_done: bool = True):
        d = self.sb.episode(name, status="scheduled")
        at = when.isoformat()
        pub = {"long": {"id": "L", "publishAt": at}, "shorts": {"a": {"id": "S", "publishAt": at}} if shorts_done else {}}
        (d / "published.json").write_text(json.dumps(pub), encoding="utf-8")
        return d

    def test_scheduled_becomes_published_after_last_video_goes_public(self):
        now = datetime.now(timezone.utc)
        past = self._scheduled("2026-01-past", now - timedelta(hours=1))
        future = self._scheduled("2026-01-future", now + timedelta(hours=1))
        partial = self._scheduled("2026-01-partial", now - timedelta(hours=1), shorts_done=False)
        self.assertEqual(S.episodes.summary(past, 4.2)["status"], "published")
        self.assertEqual(self.sb.script(past.name)["status"], "published")
        self.assertEqual(S.episodes.summary(future, 4.2)["status"], "scheduled")
        self.assertIsNotNone(S.episodes.summary(future, 4.2)["public_at"])
        self.assertEqual(S.episodes.summary(partial, 4.2)["status"], "scheduled")      # còn Short chưa upload
        self.assertIsNone(S.episodes.public_at(partial, self.sb.script(partial.name)))


class Lookup(SandboxCase):
    def test_ep_dir_rejects_unknown_and_outside_paths(self):
        d = self.sb.episode()
        self.assertEqual(S.episodes.ep_dir(d.name), d.resolve())
        for bad in ("khong-co", "..", "../state", f"{d.name}/build"):
            with self.assertRaises(ValueError, msg=bad):
                S.episodes.ep_dir(bad)

    def test_summary_reports_voice_state(self):
        d = self.sb.episode()
        self.assertIsNone(S.episodes.summary(d, 4.2)["voice"])
        (d / "build").mkdir()
        h = S.episodes.narration_hash(self.sb.script(d.name))
        (d / "build" / "timing.json").write_text(json.dumps({"script_hash": h, "backend": "vieneu"}), encoding="utf-8")
        self.assertEqual(S.episodes.summary(d, 4.2)["voice"], "vieneu")
        s = self.sb.script(d.name)
        s["scenes"][0]["narration"] = "Đã sửa lời."
        (d / "script.json").write_text(json.dumps(s), encoding="utf-8")
        self.assertEqual(S.episodes.summary(d, 4.2)["voice"], "stale")

    def test_unfinished_render(self):
        d = self.sb.episode(status="approved")
        self.assertIn("thiếu", S.episodes.unfinished_render(d.name))
        (d / "output").mkdir()
        for n in (f"{d.name}.mp4", f"{d.name}-short-a.mp4"):
            (d / "output" / n).write_bytes(b"")
        self.assertIsNone(S.episodes.unfinished_render(d.name))
        part = d / "build" / "seg" / "full" / "x"
        part.mkdir(parents=True)
        (part / "01.part.mp4").write_bytes(b"")
        self.assertIn("đoạn dở", S.episodes.unfinished_render(d.name))


if __name__ == "__main__":
    unittest.main()
