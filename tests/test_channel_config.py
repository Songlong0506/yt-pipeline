"""Cấu hình nhiều kênh, hồ sơ giọng, style của tập, ghi channel.yaml."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from support import C

BASE = """# cấu hình gốc
channel:
  name: "Kênh gốc"
  niche: "AI"
schedule:
  long: ["Mon 19:00"]
video:
  fps: 30      # khung hình
voice:
  backend: "estimate"
"""
EXTRA = """channel:
  name: "Kênh hai"
video:
  fps: 60
"""


class ChannelCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "channel.yaml").write_text(BASE, encoding="utf-8")
        (self.root / "channels" / "hai").mkdir(parents=True)
        (self.root / "channels" / "hai" / "channel.yaml").write_text(EXTRA, encoding="utf-8")
        for name, value in (("ROOT", self.root), ("CHANNELS", self.root / "channels")):
            p = mock.patch.object(C.channels, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(C.channels.use_channel, None)


class LoadChannel(ChannelCase):
    def test_default_channel_merges_defaults(self):
        ch = C.channels.load_channel("default")
        self.assertEqual(ch["channel"]["name"], "Kênh gốc")
        self.assertEqual(ch["channel"]["id"], "default")
        self.assertEqual(ch["schedule"]["long"], ["Mon 19:00"])
        self.assertEqual(ch["schedule"]["min_lead_hours"], 3)          # từ DEFAULTS
        self.assertEqual(ch["video"]["crf"], 18)

    def test_extra_channel_inherits_shared_sections_only(self):
        ch = C.channels.load_channel("hai")
        self.assertEqual(ch["channel"]["name"], "Kênh hai")
        self.assertNotIn("niche", ch["channel"])                       # mục riêng của kênh gốc không lọt sang
        self.assertEqual(ch["schedule"]["long"], C.channels.DEFAULTS["schedule"]["long"])
        self.assertEqual(ch["video"]["fps"], 60)                       # ghi đè
        self.assertEqual(ch["voice"]["backend"], "estimate")           # thừa hưởng

    def test_channel_ids_and_check(self):
        self.assertEqual(C.channels.channel_ids(), ["default", "hai"])
        self.assertEqual(C.channels.check_channel(""), "default")
        self.assertEqual(C.channels.check_channel("hai"), "hai")
        with self.assertRaises(ValueError):
            C.channels.check_channel("khong-co")
        with self.assertRaises(ValueError):
            C.channels.check_channel("../hai")

    def test_use_channel_sets_working_channel_and_paths(self):
        self.assertEqual(C.channels.current_channel(), "default")
        C.channels.use_channel("hai")
        self.assertEqual(C.channels.current_channel(), "hai")
        self.assertEqual(C.channels.ideas_dir(), self.root / "channels" / "hai" / "ideas")
        self.assertEqual(C.channels.secrets_dir(), self.root / ".secrets" / "channels" / "hai")
        self.assertEqual(C.channels.ideas_dir("default"), self.root / "ideas")


class SetChannelValue(ChannelCase):
    def test_replaces_value_and_keeps_comments(self):
        C.channels.set_channel_value("video", "fps", 24)
        text = (self.root / "channel.yaml").read_text(encoding="utf-8")
        self.assertIn("# cấu hình gốc", text)
        self.assertRegex(text, r"  fps: 24\s+# khung hình")
        self.assertEqual(C.channels.load_channel("default")["video"]["fps"], 24)

    def test_adds_missing_key_and_section(self):
        C.channels.set_channel_value("voice", "estimate_rate", 4.5)
        C.channels.set_channel_value("studio", "claude_parallel", 5)
        ch = C.channels.load_channel("default")
        self.assertEqual(ch["voice"]["estimate_rate"], 4.5)
        self.assertEqual(ch["voice"]["backend"], "estimate")
        self.assertEqual(ch["studio"]["claude_parallel"], 5)

    def test_writes_to_extra_channel_file(self):
        C.channels.set_channel_value("brand", "style", "phang", "hai")
        self.assertEqual(C.channels.load_channel("hai")["brand"]["style"], "phang")
        self.assertEqual(C.channels.load_channel("default")["brand"]["style"], "so-tay")


class VoiceAndStyle(unittest.TestCase):
    def test_voice_profiles_include_builtin_legacy_and_named(self):
        ch = {"voice": {"backend": "giong-a", "vieneu": {"ref": "x.wav"}, "edge": {}, "command": "",
                        "profiles": {"giong-a": {"engine": "vieneu", "label": "Giọng A"}, "elevenlabs": {"voice_id": "v"}}}}
        profs = C.voice.voice_profiles(ch)
        self.assertEqual(set(profs), {"estimate", "recorded", "vieneu", "giong-a", "elevenlabs"})
        self.assertEqual(profs["elevenlabs"]["engine"], "elevenlabs")   # không ghi engine → lấy theo tên
        self.assertEqual(C.voice.voice_profile(ch)[0], "giong-a")
        self.assertEqual(C.voice.voice_profile(ch, script={"voice": "recorded"})[0], "recorded")
        with self.assertRaises(ValueError):
            C.voice.voice_profile(ch, "khong-co")

    def test_style_name_pins_legacy_for_approved_episodes(self):
        ch = {"brand": {"style": "bang-phan"}}
        self.assertEqual(C.styles.style_name(ch, {"status": "draft"}), "bang-phan")
        self.assertEqual(C.styles.style_name(ch, {}), "bang-phan")
        self.assertEqual(C.styles.style_name(ch, {"status": "approved"}), "so-tay")
        self.assertEqual(C.styles.style_name(ch, {"status": "rendered", "style": "phang"}), "phang")

    def test_merge_is_deep_and_does_not_mutate(self):
        base = {"a": {"x": 1, "y": 2}, "b": 1}
        out = C.channels._merge(base, {"a": {"y": 3}, "c": 4})
        self.assertEqual(out, {"a": {"x": 1, "y": 3}, "b": 1, "c": 4})
        self.assertEqual(base, {"a": {"x": 1, "y": 2}, "b": 1})


if __name__ == "__main__":
    unittest.main()
