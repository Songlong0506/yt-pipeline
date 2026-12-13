"""Tên thư mục của tập mới: luôn đúng một tiền tố tháng."""
import unittest
from datetime import date

import support  # noqa: F401 — nạp tools/ vào sys.path
import new_episode

D = date(2026, 12, 13)


class EpisodeSlug(unittest.TestCase):
    def test_adds_month(self):
        self.assertEqual(new_episode.episode_slug("rag-90s", D), "2026-12-rag-90s")

    def test_strips_existing_month(self):
        self.assertEqual(new_episode.episode_slug("2026-11-chung-cat-model", D), "2026-12-chung-cat-model")
        self.assertEqual(new_episode.episode_slug("2026-11-2026-11-x", D), "2026-12-x")

    def test_slugifies_vietnamese(self):
        self.assertEqual(new_episode.episode_slug("Chưng cất Model", D), "2026-12-chung-cat-model")

    def test_keeps_leading_year_without_month(self):
        self.assertEqual(new_episode.episode_slug("2026-xu-huong", D), "2026-12-2026-xu-huong")

    def test_month_only_is_rejected(self):
        with self.assertRaises(SystemExit):
            new_episode.episode_slug("2026-11", D)


if __name__ == "__main__":
    unittest.main()
