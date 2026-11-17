"""🤖 AI Models: danh sách model, key trong .secrets/, model cho từng việc AI (không còn "mặc định của Claude Code"),
endpoint riêng → biến môi trường của phiên Claude Code."""
import json
import unittest

from support import C, S, Sandbox

EP = {"id": "deepseek-v4-flash", "label": "DeepSeek", "runner": "anthropic", "endpoint": "https://api.deepseek.com/anthropic/",
      "vision": False}


class Case(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox().__enter__()
        self.addCleanup(self.sb.__exit__, None, None, None)
        self.M = C.models

    def stored(self, models: dict) -> None:
        (self.sb.state / "studio.json").write_text(json.dumps({"models": models}), encoding="utf-8")


class Registry(Case):
    def test_defaults_are_concrete_claude_models(self):
        ids = [m["id"] for m in self.M.load()]
        self.assertIn("claude-opus-5-5", ids)
        self.assertTrue(all(m["runner"] == "claude-code" and m["family"] for m in self.M.load()))

    def test_endpoint_needs_key_and_key_never_public(self):
        with self.assertRaisesRegex(ValueError, "API key"):
            self.M.save_model(EP)
        self.M.save_model(EP, api_key="sk-bi-mat")
        m = self.M.get("deepseek-v4-flash")
        self.assertEqual(m["endpoint"], "https://api.deepseek.com/anthropic")     # bỏ dấu / cuối
        self.assertEqual(m["family"], "")                                         # endpoint riêng không có dòng
        self.assertNotIn("sk-bi-mat", json.dumps(S.aimodels.models_state()))
        self.assertNotIn("sk-bi-mat", (self.sb.state / "models.json").read_text(encoding="utf-8"))
        self.assertTrue(S.aimodels.models_state()["models"][-1]["has_key"])
        # để trống = giữ key; đổi Model ID = key đi theo
        self.M.save_model({**EP, "id": "deepseek-x"}, original="deepseek-v4-flash")
        self.assertEqual(self.M.key_of("deepseek-x"), "sk-bi-mat")
        self.assertEqual(self.M.key_of("deepseek-v4-flash"), "")

    def test_rejects_openai_style_endpoint_and_duplicates(self):
        with self.assertRaisesRegex(ValueError, "OpenAI"):
            self.M.save_model({**EP, "endpoint": "https://api.openai.com/v1"}, api_key="k")
        with self.assertRaisesRegex(ValueError, "Đã có"):
            self.M.save_model({"id": "claude-opus-5-5"})

    def test_delete_refuses_model_chosen_for_a_task(self):
        self.stored({"draft-scripts": "claude-haiku-5-5"})
        with self.assertRaisesRegex(ValueError, "Viết kịch bản"):
            S.aimodels.delete("claude-haiku-5-5")
        S.aimodels.delete("claude-fable-5-2")
        self.assertIsNone(self.M.get("claude-fable-5-2"))


class TaskModels(Case):
    def test_unset_tasks_get_a_concrete_model_with_a_note(self):
        info = S.agents.task_models_info()
        self.assertEqual(info["make-video"]["model"], "claude-opus-5-5")
        self.assertIn("chưa chọn", info["make-video"]["note"])
        self.assertEqual(info["review-video"]["model"], "claude-opus-5-5")     # theo dòng của Dựng video
        self.assertTrue(all(S.agents.task_models().values()))

    def test_legacy_alias_maps_to_registry_model(self):
        self.stored({"review-video": "sonnet", "make-video": "claude-opus-5-5"})
        info = S.agents.task_models_info()
        self.assertEqual(info["review-video"]["model"], "claude-sonnet-5-5")
        self.assertEqual(info["make-video"]["note"], "")

    def test_set_validates_against_registry(self):
        self.M.save_model(EP, api_key="k")
        with self.assertRaisesRegex(ValueError, "chọn một model"):
            S.agents.set_task_models({"draft-scripts": ""})
        with self.assertRaisesRegex(ValueError, "không có trong"):
            S.agents.set_task_models({"draft-scripts": "gpt-5-nano"})
        with self.assertRaisesRegex(ValueError, "ảnh"):
            S.agents.set_task_models({"make-video": "deepseek-v4-flash"})
        self.M.save_model({**EP, "id": "ep-vision", "vision": True}, api_key="k")
        with self.assertRaisesRegex(ValueError, "dòng"):
            S.agents.set_task_models({"review-video": "ep-vision"})
        S.agents.set_task_models({"draft-scripts": "deepseek-v4-flash"})
        self.assertEqual(S.agents.model_for("claude_draft"), "deepseek-v4-flash")

    def test_free_request_runs_with_explicit_model(self):
        self.sb.patch(S.agents, "claude_base", lambda: ["claude"])
        _, cmd, _, _, extra = S.agents.agent_cmd("claude_ask", None, {"message": "chào"})
        self.assertEqual(cmd[cmd.index("--model") + 1], "claude-opus-5-5")
        self.assertEqual(extra["model"], "claude-opus-5-5")


class Endpoint(Case):
    def test_endpoint_model_sets_env_and_skips_review_alias(self):
        self.M.save_model({**EP, "vision": True}, api_key="sk-x")
        self.sb.patch(S.agents, "claude_base", lambda: ["claude"])
        self.stored({"review-video": "claude-sonnet-5-5"})
        env = S.commands.child_env("claude", model="deepseek-v4-flash")
        self.assertEqual(env["ANTHROPIC_BASE_URL"], "https://api.deepseek.com/anthropic")
        self.assertEqual(env["ANTHROPIC_AUTH_TOKEN"], "sk-x")
        self.assertEqual(env["CLAUDE_CODE_SUBAGENT_MODEL"], "deepseek-v4-flash")
        self.assertNotIn("ANTHROPIC_API_KEY", env)
        self.assertNotIn("review-model", S.agents.make_cmd("ep", "scenes", "deepseek-v4-flash")[-1])
        self.assertIn("review-model=sonnet", S.agents.make_cmd("ep", "scenes", "claude-opus-5-5")[-1])
        plain = S.commands.child_env("claude", model="claude-opus-5-5")
        self.assertNotEqual(plain.get("ANTHROPIC_BASE_URL"), "https://api.deepseek.com/anthropic")
        self.assertNotIn("CLAUDE_CODE_SUBAGENT_MODEL", plain)


if __name__ == "__main__":
    unittest.main()
