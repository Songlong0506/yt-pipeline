"""🧾 Nhật ký AI: proxy nội bộ (chuyển tiếp Anthropic, dịch OpenAI), ghi từng lần gọi, tính tiền theo giá khai báo,
model chạy bằng endpoint OpenAI, sổ chi phí theo model/loại token. Không gọi API thật — endpoint là máy chủ giả trên 127.0.0.1."""
import http.server
import json
import socketserver
import threading
import unittest
import urllib.request

from support import C, S, Sandbox, wait  # nạp trước: thêm tools/ vào sys.path

import costs  # noqa: E402
import llm_openai  # noqa: E402
import llm_proxy  # noqa: E402
import runlog  # noqa: E402


class _Srv(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


def fake_upstream(handler) -> tuple[str, list]:
    """Máy chủ giả: handler(path, headers, req) → (mã, content-type, body bytes). Trả về (URL gốc, các request đã nhận)."""
    seen = []

    class H(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def do_POST(self):  # noqa: N802
            req = json.loads(self.rfile.read(int(self.headers["Content-Length"])) or b"{}")
            seen.append({"path": self.path, "auth": self.headers.get("Authorization"), "req": req})
            code, ctype, body = handler(self.path, self.headers, req)
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv = _Srv(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_address[1]}", seen


def openai_stream(tool: bool = False, text: str = "chào bạn") -> bytes:
    chunks = ([{"choices": [{"index": 0, "delta": {"tool_calls": [{"index": 0, "id": "call_9", "function": {"name": "Bash", "arguments": '{"command":'}}]}}]},
               {"choices": [{"index": 0, "delta": {"tool_calls": [{"index": 0, "function": {"arguments": ' "ls"}'}}]}, "finish_reason": "tool_calls"}]}]
              if tool else [{"choices": [{"index": 0, "delta": {"content": text}, "finish_reason": "stop"}]}])
    chunks.append({"choices": [], "usage": {"prompt_tokens": 3000, "completion_tokens": 50, "prompt_tokens_details": {"cached_tokens": 2048}}})
    return b"".join(b"data: " + json.dumps({"id": "chatcmpl-1", "model": "gpt-up", **c}).encode() + b"\n\n" for c in chunks) + b"data: [DONE]\n\n"


def post(url: str, body: dict, token: str = "route") -> tuple[int, bytes, str]:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer " + token})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.read(), r.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        with e:
            return e.code, e.read(), e.headers.get("Content-Type", "")


OA = {"id": "gpt-x", "runner": "openai", "endpoint": "https://api.openai.com/v1/chat/completions", "price_in": 1.0,
      "price_cached": 0.1, "price_out": 4.0, "reasoning": "high", "vision": True}


class Case(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox().__enter__()
        self.addCleanup(self.sb.__exit__, None, None, None)


class Translate(unittest.TestCase):
    def test_messages_to_chat_completions(self):
        req = {"system": [{"type": "text", "text": "Bạn là trợ lý."}], "max_tokens": 1000, "tool_choice": {"type": "any"},
               "tools": [{"name": "Bash", "description": "d", "input_schema": {"type": "object"}},
                         {"type": "web_search_20250305", "name": "web_search"}],
               "messages": [{"role": "user", "content": "chạy ls"},
                            {"role": "assistant", "content": [{"type": "text", "text": "Được"},
                                                              {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "ls"}}]},
                            {"role": "user", "content": [
                                {"type": "tool_result", "tool_use_id": "t1", "content": [
                                    {"type": "text", "text": "a.png"},
                                    {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": "QUJD"}}]},
                                {"type": "text", "text": "tiếp đi"}]}]}
        out = llm_openai.to_openai(req, "gpt-x", "low", "api.openai.com")
        roles = [m["role"] for m in out["messages"]]
        self.assertEqual(roles, ["system", "user", "assistant", "tool", "user"])
        self.assertEqual(out["messages"][2]["tool_calls"][0]["function"], {"name": "Bash", "arguments": '{"command": "ls"}'})
        self.assertEqual(out["messages"][3], {"role": "tool", "tool_call_id": "t1", "content": "a.png"})
        parts = out["messages"][4]["content"]           # ảnh của kết quả công cụ đi kèm tin nhắn user sau đó
        self.assertEqual(parts[1]["image_url"]["url"], "data:image/png;base64,QUJD")
        self.assertEqual(parts[-1], {"type": "text", "text": "tiếp đi"})
        self.assertEqual([t["function"]["name"] for t in out["tools"]], ["Bash"])     # công cụ máy chủ (web_search) bỏ
        self.assertEqual((out["tool_choice"], out["max_completion_tokens"], out["reasoning_effort"]), ("required", 1000, "low"))
        self.assertTrue(out["stream"] and out["stream_options"]["include_usage"])
        self.assertIn("max_tokens", llm_openai.to_openai(req, "m", "", "openrouter.ai"))

    def test_stream_back_to_messages_and_sse(self):
        acc = llm_openai.Accum()
        for line in openai_stream(tool=True).split(b"\n\n"):
            if line.startswith(b"data: {"):
                acc.feed(json.loads(line[6:]))
        msg = acc.message("gpt-x")
        self.assertEqual(msg["stop_reason"], "tool_use")
        self.assertEqual(msg["content"], [{"type": "tool_use", "id": "call_9", "name": "Bash", "input": {"command": "ls"}}])
        self.assertEqual(msg["usage"], {"input_tokens": 952, "output_tokens": 50, "cache_read_input_tokens": 2048,
                                        "cache_creation_input_tokens": 0})
        acc2 = llm_proxy.AnthAccum()
        for _, ev in llm_proxy._sse_events(iter(llm_openai.to_sse(msg).splitlines(keepends=True))):
            if ev:
                acc2.feed(ev)
        self.assertEqual(acc2.content(), msg["content"])        # Claude Code đọc lại đúng câu trả lời
        self.assertEqual(runlog.usage_tokens(acc2.usage)["cache_read"], 2048)

    def test_error_body_keeps_message(self):
        e = llm_openai.error_body(429, json.dumps({"error": {"message": "Rate limit"}}))
        self.assertEqual(e["error"], {"type": "rate_limit_error", "message": "Rate limit"})


class Models(Case):
    def test_openai_endpoint_and_subscription_string(self):
        with self.assertRaisesRegex(ValueError, "API key"):
            C.models.save_model(OA)
        C.models.save_model(OA, api_key="sk-that")
        m = C.models.get("gpt-x")
        self.assertEqual((m["runner"], m["endpoint"], m["reasoning"]), ("openai", "https://api.openai.com/v1", "high"))
        with self.assertRaisesRegex(ValueError, "proxy"):
            C.models.runner_env("gpt-x")                            # endpoint OpenAI chỉ chạy được qua proxy
        env = C.models.runner_env("gpt-x", ("http://127.0.0.1:9/r/abc", "abc"))
        self.assertEqual((env["ANTHROPIC_BASE_URL"], env["ANTHROPIC_AUTH_TOKEN"]), ("http://127.0.0.1:9/r/abc", "abc"))
        self.assertNotIn("sk-that", json.dumps(env))                # key thật chỉ nằm trong proxy
        sub = C.models.save_model({"id": "claude-x", "endpoint": "claude-code://subscription", "no_cache": True})
        self.assertEqual((sub["runner"], sub["endpoint"]), ("claude-code", ""))
        self.assertEqual(C.models.runner_env("claude-x", ("http://127.0.0.1:9/r/z", "z")),
                         {"DISABLE_PROMPT_CACHING": "1", "ANTHROPIC_BASE_URL": "http://127.0.0.1:9/r/z"})
        self.assertEqual(C.models.public(sub)["endpoint_shown"], "claude-code://subscription")

    def test_child_env_keeps_proxy_local(self):
        env = S.commands.child_env("claude", model="claude-opus-5-5", route=("http://127.0.0.1:9/r/z", "z"))
        self.assertEqual(env["ANTHROPIC_BASE_URL"], "http://127.0.0.1:9/r/z")
        self.assertIn("127.0.0.1", env["NO_PROXY"])


class Proxy(Case):
    def test_openai_route_translates_and_logs_with_cost(self):
        base, seen = fake_upstream(lambda path, hd, req: (200, "text/event-stream", openai_stream(tool=bool(req.get("tools")))))
        C.models.save_model({**OA, "endpoint": base + "/v1"}, api_key="sk-that")
        got = []
        url, token = llm_proxy.open_route("r-oa", "gpt-x", got.append)
        code, body, ctype = post(url + "/v1/messages?beta=true", {"model": "gpt-x", "max_tokens": 50, "stream": True,
                                                                   "tools": [{"name": "Bash", "input_schema": {"type": "object"}}],
                                                                   "messages": [{"role": "user", "content": "ls"}]}, token)
        self.assertEqual((code, ctype), (200, "text/event-stream"))
        self.assertIn(b'"partial_json"', body)
        self.assertEqual(seen[0]["path"], "/v1/chat/completions")
        self.assertEqual(seen[0]["auth"], "Bearer sk-that")
        self.assertEqual(seen[0]["req"]["reasoning_effort"], "high")
        code, body, _ = post(url + "/v1/messages/count_tokens", {"messages": [{"role": "user", "content": "x" * 400}]}, token)
        self.assertGreater(json.loads(body)["input_tokens"], 50)
        calls, src = runlog.load_calls("r-oa")
        self.assertEqual((src, len(calls), len(got)), ("proxy", 1, 1))       # count_tokens không tính là một lần gọi
        c = calls[0]
        self.assertEqual(c["tokens"], {"input": 952, "output": 50, "cache_read": 2048, "cache_write": 0})
        self.assertEqual((c["tools"], c["stop"], c["upstream_model"], c["ok"]), (["Bash"], "tool_use", "gpt-up", True))
        self.assertAlmostEqual(c["cost_usd"], (952 * 1.0 + 2048 * 0.1 + 50 * 4.0) / 1e6, places=6)
        llm_proxy.close_route(token)
        self.assertEqual(post(url + "/v1/messages", {}, token)[0], 404)

    def test_openai_error_is_logged_and_returned_as_anthropic_error(self):
        base, _ = fake_upstream(lambda path, hd, req: (429, "application/json", b'{"error": {"message": "Rate limit reached"}}'))
        C.models.save_model({**OA, "endpoint": base + "/v1"}, api_key="k")
        url, token = llm_proxy.open_route("r-err", "gpt-x")
        code, body, _ = post(url + "/v1/messages", {"model": "gpt-x", "max_tokens": 5, "messages": [{"role": "user", "content": "x"}]}, token)
        self.assertEqual(code, 429)
        self.assertEqual(json.loads(body)["error"]["type"], "rate_limit_error")
        c = runlog.load_calls("r-err")[0][0]
        self.assertEqual((c["ok"], c["status"]), (False, 429))
        self.assertIn("Rate limit reached", c["error"])

    def test_anthropic_route_streams_through_with_key_and_usage(self):
        sse = b"".join(llm_openai.sse(e, d) for e, d in [
            ("message_start", {"type": "message_start", "message": {"model": "ds-up", "usage": {
                "input_tokens": 10, "cache_read_input_tokens": 500, "cache_creation_input_tokens": 200,
                "cache_creation": {"ephemeral_1h_input_tokens": 200}, "output_tokens": 1}}}),
            ("content_block_start", {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}}),
            ("content_block_delta", {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": "OK"}}),
            ("message_delta", {"type": "message_delta", "delta": {"stop_reason": "end_turn"}, "usage": {"output_tokens": 7}}),
            ("message_stop", {"type": "message_stop"})])
        base, seen = fake_upstream(lambda path, hd, req: (200, "text/event-stream", sse))
        C.models.save_model({"id": "ds", "runner": "anthropic", "endpoint": base + "/anthropic", "price_in": 2.0,
                             "price_cached": 0.2, "price_out": 8.0}, api_key="sk-ds")
        url, token = llm_proxy.open_route("r-an", "ds")
        code, body, _ = post(url + "/v1/messages?beta=true", {"model": "ds", "stream": True, "messages": [{"role": "user", "content": "hi"}]}, token)
        self.assertEqual(code, 200)
        self.assertEqual(body, sse)                                     # chuyển nguyên từng byte
        self.assertEqual((seen[0]["path"], seen[0]["auth"]), ("/anthropic/v1/messages?beta=true", "Bearer sk-ds"))
        c = runlog.load_calls("r-an")[0][0]
        self.assertEqual(c["tokens"], {"input": 10, "output": 7, "cache_read": 500, "cache_write": 200})
        self.assertEqual((c["response"], c["side"], c["cache_1h"]), ([{"type": "text", "text": "OK"}], True, 200))
        self.assertAlmostEqual(c["cost_usd"], (10 * 2 + 500 * 0.2 + 200 * 2 * 2 + 7 * 8) / 1e6, places=6)    # ghi cache 1 giờ = x2 giá input

    def test_subscription_without_prices_has_no_cost(self):
        self.assertIsNone(llm_proxy.call_cost(C.models.get("claude-opus-5-5"), {"input": 1, "output": 1, "cache_read": 0, "cache_write": 0}))


class RunLog(Case):
    def test_strip_media_calls_from_events_and_prune(self):
        ev = {"type": "user", "message": {"content": [{"type": "image", "source": {"type": "base64", "data": "A" * 4096}}]}}
        runlog.event_line("r1", json.dumps(ev))
        runlog.event_line("r1", "Lỗi gì đó không phải JSON")
        for mid, t in (("m1", "2026-12-13T06:00:01Z"), ("m1", "2026-12-13T06:00:02Z"), ("m2", "2026-12-13T06:00:05Z")):
            runlog.event_line("r1", json.dumps({"type": "assistant", "timestamp": t, "message": {
                "id": mid, "model": "claude", "usage": {"input_tokens": 2, "cache_read_input_tokens": 100, "output_tokens": 3},
                "content": [{"type": "tool_use", "name": "Read", "input": {}}] if mid == "m1" else [{"type": "text", "text": "xong"}]}}))
        text = (runlog.run_dir("r1") / "events.jsonl").read_text(encoding="utf-8")
        self.assertNotIn("AAAA", text)
        self.assertIn("không lưu", text)
        calls, src = runlog.load_calls("r1")
        self.assertEqual((src, len(calls)), ("stream", 2))
        self.assertTrue(calls[0]["approx"])
        self.assertEqual((calls[0]["tools"], calls[1]["ms"]), (["Read", "Read"], 3000))
        self.assertAlmostEqual(runlog.cache_pct(runlog.summarize(calls)["tokens"]), 100 / 102 * 100, places=1)
        for i in range(5):
            runlog.event_line(f"r{i + 2}", "{}")
        self.assertEqual(runlog.prune(keep=2), 4)
        self.assertEqual(sorted(d.name for d in runlog.RUNS.iterdir()), ["r5", "r6"])
        with self.assertRaises(ValueError):
            runlog.run_dir("../x")


class Jobs(Case):
    def test_ai_job_through_proxy_records_calls_and_priced_cost(self):
        base, seen = fake_upstream(lambda path, hd, req: (200, "text/event-stream", openai_stream()))
        C.models.save_model({**OA, "endpoint": base + "/v1"}, api_key="sk-that")
        self.sb.fake_ai("proxy")
        S.agents.set_task_models({"ask": "gpt-x"})
        job = wait(S.jobs.start_job("claude_ask", None, {"message": "chào"}))
        self.assertEqual(job.code, 0, "\n".join(job.lines))
        self.assertEqual(seen[0]["auth"], "Bearer sk-that")
        e = costs.load()[-1]
        self.assertEqual((e["run"], e["calls"]["n"], e["cost_by"]), (job.run, 1, "prices"))
        self.assertEqual(e["tokens"], {"input": 952, "output": 50, "cache_read": 2048, "cache_write": 0})
        self.assertAlmostEqual(e["cost_usd"], round((952 + 204.8 + 200) / 1e6, 4))
        self.assertTrue(runlog.files(job.run)["events"])
        self.assertTrue(any("1 lần gọi API" in l for l in job.lines))
        self.assertEqual(S.runs.run_detail(job.run)["summary"]["n"], 1)
        state = S.runs.runs_state()["runs"]
        self.assertEqual((state[0]["run"], state[0]["model"]), (job.run, "gpt-x"))
        s = costs.summarize(costs.load())
        self.assertEqual(s["models"]["gpt-x"]["tok"]["cache_read"], 2048)

    def test_proxy_can_be_turned_off(self):
        self.sb.fake_ai("ok")
        self.sb.patch(S.settings, "call_log", lambda: False)
        job = wait(S.jobs.start_job("claude_ask", None, {"message": "chào"}))
        self.assertIsNone(job.route)
        e = costs.load()[-1]
        self.assertEqual((e["cost_usd"], e["run"]), (0.5, job.run))      # tiền theo Claude Code báo, như trước
        self.assertNotIn("calls", e)
        self.assertEqual(S.runs.run_detail(job.run)["source"], "stream")


if __name__ == "__main__":
    unittest.main()
