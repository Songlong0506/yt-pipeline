"""Lời đọc, cue, ước lượng thời gian, định dạng — phần thuần tính toán."""
import unittest

from support import C


class Narration(unittest.TestCase):
    def test_parse_narration_places_cue_before_next_word(self):
        clean, words, cues = C.text.parse_narration("Bước một: [[split]]cắt tài liệu. [[size]]Mỗi đoạn *nhỏ*.")
        self.assertEqual(clean, "Bước một: cắt tài liệu. Mỗi đoạn nhỏ.")
        self.assertEqual(words[cues["split"]], "cắt")
        self.assertEqual(words[cues["size"]], "Mỗi")

    def test_cue_at_end_points_past_last_word(self):
        _, words, cues = C.text.parse_narration("Hết rồi [[end]]")
        self.assertEqual(cues["end"], len(words))

    def test_strip_marks_and_cue_names(self):
        self.assertEqual(C.text.strip_marks("RAG trong  *45 giây* [[x]]nhé"), "RAG trong 45 giây nhé")
        self.assertEqual(C.text.cue_names("[[a]]một [[b-2]]hai [[c_3]]"), ["a", "b-2", "c_3"])
        self.assertEqual(C.text.cue_names(None), [])

    def test_word_units(self):
        self.assertEqual(C.text.word_units("mèo"), (1.0, 0.0))
        self.assertEqual(C.text.word_units("mèo."), (1.0, 2.0))
        self.assertEqual(C.text.word_units("LLM"), (3.0, 0.0))            # viết tắt đọc từng chữ
        self.assertEqual(C.text.word_units("2026")[0], 1.0 + 1.6 * 3)     # số dài đọc thành nhiều âm tiết
        self.assertEqual(C.text.word_units("embedding")[0], 2.2)          # từ tiếng Anh dài
        self.assertEqual(C.text.word_units("—"), (0.3, 1.0))

    def test_estimate_seconds(self):
        self.assertAlmostEqual(C.text.estimate_seconds("một hai ba bốn", 4.0), 1.0)
        self.assertEqual(C.text.estimate_seconds("[[a]]một", 4.0), C.text.estimate_seconds("một", 4.0))
        self.assertAlmostEqual(C.text.estimate_seconds("một", 0.0), 2.0)   # tốc độ không bao giờ dưới 0,5


class Formatting(unittest.TestCase):
    def test_clock_and_srt(self):
        self.assertEqual(C.core.fmt_clock(65.4), "1:05")
        self.assertEqual(C.core.fmt_clock(3725), "1:02:05")
        self.assertEqual(C.core.fmt_srt(3661.5), "01:01:01,500")

    def test_quantize_rounds_up_to_frame(self):
        self.assertAlmostEqual(C.core.quantize(1.0, 30), 1.0)
        self.assertAlmostEqual(C.core.quantize(1.01, 30), 31 / 30)

    def test_sha1_accepts_text_and_bytes(self):
        self.assertEqual(C.core.sha1("abc"), C.core.sha1(b"abc"))


if __name__ == "__main__":
    unittest.main()
