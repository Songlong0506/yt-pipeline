"""Công cụ giúp /make-video bớt lượt gọi AI mà không đổi video: brief.py (hồ sơ ngắn của cảnh), ảnh --at của snap.py
không đè ảnh lưới, và lựa chọn phát âm của chủ kênh lúc duyệt (pronounce.py keep / Xưởng video)."""
import json
import unittest
from pathlib import Path
from unittest import mock

from support import S, Sandbox
import brief
import episode
import pronounce
import snap

SCENES = [{"id": "01", "chapter": "Mở đầu", "narration": "Tìm [[search]]AI agent trên mạng.", "visual": "ô tìm kiếm"},
          {"id": "02", "narration": "Rồi [[drag]]kéo thả.", "visual": "ga", "author_insight": True},
          {"id": "03", "narration": "Hết.", "visual": "cuối"}]
TIMING = {"items": {"01": {"duration": 4.5, "voice_offset": 0.35, "voice_end": 3.9, "cues": {"search": 0.8},
                           "words": [{"w": "Tìm", "s": 0.35, "e": 0.8}, {"w": "AI", "s": 0.8, "e": 1.1}]},
                    "02": {"duration": 3.0, "voice_offset": 0.35, "voice_end": 2.6, "cues": {"drag": 0.9}, "words": []}}}


class Brief(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox().__enter__()
        self.addCleanup(self.sb.__exit__, None, None, None)
        d = self.sb.episode(scenes=SCENES, shorts=[{"id": "a", "scenes": ["02", "03"]}])
        self.ep = episode.Episode(d)

    def test_ids_ranges_and_lists_keep_script_order(self):
        self.assertEqual(brief.scene_ids(self.ep, ["03,01"]), ["03", "01"])
        self.assertEqual(brief.scene_ids(self.ep, ["01-03"]), ["01", "02", "03"])
        self.assertEqual(brief.scene_ids(self.ep, ["02", "01-02"]), ["02", "01"])
        with self.assertRaises(SystemExit):
            brief.scene_ids(self.ep, ["09"])

    def test_cues_get_their_seconds(self):
        self.assertEqual(brief.narration_with_cues("a [[x]]b [[y]]c", {"x": 1.234}), "a [[x@1.23]]b [[y@?]]c")

    def test_notebook_lines_match_plan_and_status_rows_only(self):
        nb = "- 01 Mở đầu — ô tìm kiếm\n- 01★ — dọc\n- [x] 01 — đã soát\n- 010 khác\n- [ ] 02 — chưa soát\n  - 01 lồng"
        self.assertEqual(brief.notebook_lines(nb, "01"), ["- 01 Mở đầu — ô tìm kiếm", "- 01★ — dọc", "- [x] 01 — đã soát", "  - 01 lồng"])

    def test_brief_has_everything_a_scene_writer_needs(self):
        out = "\n".join(brief.brief(self.ep, TIMING, "01", True, "- [x] 01 — đã soát"))
        for part in ("chương “Mở đầu”", "dài 4.50s", "giọng 0.35→3.90s", "[[search@0.80]]AI agent", "ô tìm kiếm",
                     "Cue: search 0.80", "Tìm·0.35 AI·0.80", "Sổ tay: [x] 01 — đã soát"):
            self.assertIn(part, out)
        self.assertNotIn("Short", out)
        two = "\n".join(brief.brief(self.ep, TIMING, "02", False, ""))
        self.assertIn("★ nằm trong Short a", two)
        self.assertIn("author_insight", two)
        self.assertNotIn("Từng từ", two)
        self.assertIn("chưa có trong timing.json", "\n".join(brief.brief(self.ep, TIMING, "03", True, "")))


class SnapNames(unittest.TestCase):
    def test_at_frames_do_not_overwrite_the_cue_grid(self):
        ep = mock.Mock(build=Path("B"))
        with mock.patch.object(snap, "capture", return_value=([(b"", "x")], [], {"theme": "paper", "duration": 1, "cues": {}})), \
                mock.patch.object(snap, "sheet"):
            grid, _ = snap.snap_html(ep, {}, {}, "05", Path("s.html"), False, None, 6)
            at, _ = snap.snap_html(ep, {}, {}, "05", Path("s.html"), False, [1.5], 6)
            tall, _ = snap.snap_html(ep, {}, {}, "05", Path("s.html"), True, [1.5], 6)
        self.assertEqual(grid.name, "05_16x9.png")
        self.assertEqual(at.name, "05_16x9_at.png")
        self.assertEqual(tall.name, "05_9x16_at.png")


class Pronunciation(unittest.TestCase):
    def test_keep_entry_counts_as_decided(self):
        lex = {"n8n": "n8n", "AI agent": "ây-ai ây-giừn", "RAG": "rác"}
        self.assertTrue(pronounce.decided("n8n", lex))
        self.assertTrue(pronounce.decided("RAG", lex))
        self.assertFalse(pronounce.decided("rag", lex))        # khoá viết hoa chỉ khớp đúng chữ hoa
        self.assertFalse(pronounce.decided("workflow", lex))

    def test_scan_never_flags_words_the_owner_already_chose(self):
        with Sandbox() as sb:
            d = sb.episode(scenes=[{"id": "01", "narration": "Dùng n8n và Zapier để chạy workflow."}],
                           pronounce={"n8n": "n8n"})
            ep = episode.Episode(d)
            with mock.patch.object(pronounce, "voice_engine", return_value="edge"):
                res = pronounce.scan_words(ep, {"voice": {"pronounce": {"workflow": "uốc phlâu"}}})
        got = {w["word"]: w for w in res["words"]}
        self.assertTrue(res["checked"])
        self.assertFalse(got["n8n"]["flagged"])
        self.assertTrue(got["n8n"]["kept"])
        self.assertFalse(got["workflow"]["flagged"])
        self.assertEqual(got["workflow"]["spoken"], "uốc phlâu")
        self.assertTrue(got["Zapier"]["flagged"])

    def test_studio_keep_or_set(self):
        calls = []
        done = mock.Mock(returncode=0, stdout="", stderr="")
        with Sandbox() as sb, mock.patch.object(S.commands, "_pronounce", side_effect=lambda a, *k, **kw: calls.append(a) or done):
            d = sb.episode()
            S.commands.pronounce_decide(d, "n8n", "")
            S.commands.pronounce_decide(d, " n8n ", "n8n")
            S.commands.pronounce_decide(d, "n8n", "en  eight en")
            for bad in ("", 'a"b', "x" * 61):
                with self.assertRaises(ValueError):
                    S.commands.pronounce_decide(d, bad, "")
        self.assertEqual(calls, [["keep", "n8n"], ["keep", "n8n"], ["set", "n8n", "en eight en"]])

    def test_studio_scan_reads_the_json_line(self):
        res = {"engine": "vieneu", "checked": True, "words": []}
        out = mock.Mock(returncode=0, stdout="▸ nạp model…\n" + json.dumps(res) + "\n", stderr="")
        with Sandbox() as sb, mock.patch.object(S.commands, "_pronounce", return_value=out):
            self.assertEqual(S.commands.pronounce_scan(sb.episode()), res)
        with Sandbox() as sb, mock.patch.object(S.commands, "_pronounce", return_value=mock.Mock(stdout="", stderr="lỗi X")):
            with self.assertRaisesRegex(ValueError, "lỗi X"):
                S.commands.pronounce_scan(sb.episode())

    def test_try_action_builds_command(self):
        with Sandbox() as sb:
            sb.episode()
            label, cmd = S.commands.tool_cmd("pronounce_try", "2026-01-thu", {"word": "n8n", "variants": ["en eight en", ""]})
        self.assertIn("n8n", label)
        self.assertTrue(cmd[cmd.index("try") - 1].endswith("pronounce.py"))
        self.assertEqual(cmd[cmd.index("try"):], ["try", "n8n", "en eight en"])


if __name__ == "__main__":
    unittest.main()
