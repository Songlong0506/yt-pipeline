"""Những luật về cấu trúc: thứ tự khoá, tên trạng thái của tập, cửa chung `common`."""
import importlib
import inspect
import threading
import unittest

import common
import episode_status as st
from support import S

LAYERS = ["core", "channel_config", "voice_config", "episode_status", "style_config", "render_slots", "narration", "episode",
          "media", "ai_cli"]


class Locks(unittest.TestCase):
    def test_documented_order_is_allowed(self):
        with S.locks.IDEAS_LOCK, S.locks.TICK_LOCK, S.locks.QUEUE_LOCK, S.locks.EVAL_LOCK, S.locks.JOBS_LOCK:
            pass
        with S.locks.QUEUE_LOCK, S.locks.RESUME_LOCK:
            pass

    def test_wrong_order_and_reentry_raise_instead_of_deadlocking(self):
        for first, then in ((S.locks.JOBS_LOCK, S.locks.QUEUE_LOCK), (S.locks.QUEUE_LOCK, S.locks.IDEAS_LOCK),
                            (S.locks.JOBS_LOCK, S.locks.RESUME_LOCK), (S.locks.EVAL_LOCK, S.locks.EVAL_LOCK)):
            with first:
                with self.assertRaisesRegex(RuntimeError, "Sai thứ tự khoá"):
                    then.acquire()
        with S.locks.QUEUE_LOCK:        # lỗi ở trên không để lại khoá nào bị giữ
            pass

    def test_order_is_tracked_per_thread(self):
        seen = []

        def other():
            with S.locks.IDEAS_LOCK:
                seen.append("ok")
        with S.locks.JOBS_LOCK:
            t = threading.Thread(target=other)
            t.start()
            t.join(5)
        self.assertEqual(seen, ["ok"])


class Status(unittest.TestCase):
    def test_names_and_order(self):
        self.assertEqual(st.STATUSES, ("draft", "approved", "rendered", "scheduled", "published"))
        self.assertEqual((st.DRAFT, st.PUBLISHED), ("draft", "published"))

    def test_status_of_defaults_to_draft(self):
        self.assertEqual(st.status_of({}), "draft")
        self.assertEqual(st.status_of(None), "draft")
        self.assertEqual(st.status_of({"status": "rendered"}), "rendered")

    def test_owner_can_only_approve_or_send_back(self):
        self.assertEqual(st.OWNER_TRANSITIONS, {("draft", "approved"), ("approved", "draft"), ("rendered", "approved")})
        self.assertFalse(any(to in ("scheduled", "published", "rendered") for _, to in st.OWNER_TRANSITIONS))
        self.assertEqual(st.EDITABLE, {"draft", "approved", "rendered"})


class Facade(unittest.TestCase):
    def test_common_reexports_every_public_name_of_the_layered_modules(self):
        skip = {"EXPORT_CHANNEL_ENV"}       # biến đổi được lúc chạy: chỉ dùng qua episode.EXPORT_CHANNEL_ENV
        missing = []
        for name in LAYERS:
            mod = importlib.import_module(name)
            for attr, value in vars(mod).items():
                if attr.startswith("_") or attr in skip or inspect.ismodule(value):
                    continue
                own = getattr(value, "__module__", name) == name if callable(value) else attr.isupper()
                if own and not hasattr(common, attr):
                    missing.append(f"{name}.{attr}")
        self.assertEqual(missing, [])

    def test_layers_only_depend_on_earlier_layers(self):
        for i, name in enumerate(LAYERS):
            src = inspect.getsource(importlib.import_module(name))
            for later in LAYERS[i + 1:]:
                self.assertNotRegex(src, rf"(?m)^(from|import) {later}\b", f"{name} không được import {later}")


if __name__ == "__main__":
    unittest.main()
