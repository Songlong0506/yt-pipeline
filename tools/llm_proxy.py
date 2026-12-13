"""Proxy nội bộ giữa Claude Code và API của model — để ghi lại TỪNG lần gọi API với số token chốt (trang 🧾 Nhật ký AI).

Xưởng video mở proxy này trên 127.0.0.1 (cổng ngẫu nhiên) và trỏ mỗi phiên Claude Code vào một "tuyến" riêng
(ANTHROPIC_BASE_URL=http://127.0.0.1:<cổng>/r/<mã tuyến>). Theo cách chạy của model (🤖 AI Models):

    claude-code   chuyển nguyên request tới https://api.anthropic.com — giữ đăng nhập của gói Claude Code (header
                  Authorization do Claude Code tự gửi; proxy không đọc, không lưu).
    anthropic     chuyển tới endpoint tương thích Anthropic, gắn API key (key nằm trong proxy — tiến trình Claude Code
                  chỉ thấy mã tuyến).
    openai        dịch sang Chat Completions (tools/llm_openai.py), gom câu trả lời rồi trả lại đúng dạng Messages API.

Mỗi lần gọi /v1/messages ghi một dòng vào state/runs/<lượt>/calls.jsonl (tools/runlog.py): token (input, output, đọc
cache, ghi cache), thời gian, mã HTTP, lý do dừng, công cụ được gọi, lượt cuối của request và câu trả lời (đã cắt gọn).
"""
from __future__ import annotations

from datetime import datetime
import http.server
import json
import secrets
import socketserver
import threading
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

import ai_models
from core import proxy_env
import llm_openai
import runlog

ANTHROPIC_API = "https://api.anthropic.com"
HOP = {"host", "content-length", "connection", "keep-alive", "transfer-encoding", "accept-encoding", "content-encoding",
       "proxy-connection", "te", "trailer", "upgrade"}
TIMEOUT = 900       # giây chờ mỗi lần đọc từ endpoint (model nghĩ lâu vẫn chưa bị cắt)


class Route:
    """Một tuyến = một việc AI (cả các giai đoạn của nó): biết model nào, ghi vào lượt nào, báo về đâu."""

    def __init__(self, run: str, mid: str, on_call=None):
        self.token = secrets.token_hex(16)
        self.run, self.mid, self.on_call = run, mid, on_call
        m = ai_models.get(mid) if mid else None
        self.model = m or {"id": mid, "runner": "claude-code", "endpoint": "", "price_in": None, "price_cached": None,
                           "price_out": None, "reasoning": "", "no_cache": False}
        self.key = ai_models.key_of(mid) if m and m["runner"] != "claude-code" else ""
        self.n = 0
        self.lock = threading.Lock()

    @property
    def runner(self) -> str:
        return self.model["runner"]

    def next_n(self) -> int:
        with self.lock:
            self.n += 1
            return self.n


ROUTES: dict[str, Route] = {}
_SERVER: dict = {}
_START = threading.Lock()


def ensure() -> int:
    """Mở proxy (một lần cho cả Xưởng video) và trả về cổng."""
    with _START:
        if "port" not in _SERVER:
            srv = _Server(("127.0.0.1", 0), Handler)
            _SERVER.update(port=srv.server_address[1], srv=srv)
            threading.Thread(target=srv.serve_forever, daemon=True, name="llm-proxy").start()
        return _SERVER["port"]


def open_route(run: str, mid: str, on_call=None) -> tuple[str, str]:
    """(ANTHROPIC_BASE_URL cho Claude Code, mã tuyến)."""
    r = Route(run, mid, on_call)
    ROUTES[r.token] = r
    return f"http://127.0.0.1:{ensure()}/r/{r.token}", r.token


def close_route(token: str | None) -> None:
    if token:
        ROUTES.pop(token, None)


# ------------------------------------------------------------------ tính tiền một lần gọi
def call_cost(m: dict, tokens: dict, cache_1h: int = 0) -> float | None:
    """Theo giá khai báo trong 🤖 AI Models. Ghi cache tính theo giá input: x1,25 (cache 5 phút) hoặc x2 (cache 1 giờ) như
    Anthropic; endpoint OpenAI không tính tiền ghi cache. Thiếu giá nào thì None."""
    if not ai_models.priced(m):
        return None
    pin, pc, pout = m["price_in"], m["price_cached"], m["price_out"]
    w = int(tokens.get("cache_write") or 0)
    w1h = min(int(cache_1h or 0), w)
    write = 0.0 if m["runner"] == "openai" else ((w - w1h) * 1.25 + w1h * 2.0) * pin
    return round((tokens["input"] * pin + tokens["cache_read"] * pc + write + tokens["output"] * pout) / 1e6, 6)


# ------------------------------------------------------------------ gom câu trả lời stream của Messages API
class AnthAccum:
    def __init__(self) -> None:
        self.usage: dict = {}
        self.blocks: dict[int, dict] = {}
        self.stop = ""
        self.model = ""
        self.error = ""

    def feed(self, ev: dict) -> None:
        t = ev.get("type")
        if t == "message_start":
            msg = ev.get("message") or {}
            self.usage.update(msg.get("usage") or {})
            self.model = msg.get("model") or self.model
        elif t == "content_block_start":
            b = dict(ev.get("content_block") or {})
            if b.get("type") == "tool_use":
                b["_json"] = ""
            self.blocks[int(ev.get("index", len(self.blocks)))] = b
        elif t == "content_block_delta":
            b = self.blocks.setdefault(int(ev.get("index", 0)), {"type": "text", "text": ""})
            d = ev.get("delta") or {}
            if d.get("type") == "text_delta":
                b["text"] = b.get("text", "") + d.get("text", "")
            elif d.get("type") == "input_json_delta":
                b["_json"] = b.get("_json", "") + d.get("partial_json", "")
            elif d.get("type") == "thinking_delta":
                b["thinking"] = b.get("thinking", "") + d.get("thinking", "")
        elif t == "message_delta":
            self.usage.update({k: v for k, v in (ev.get("usage") or {}).items() if v is not None})
            self.stop = (ev.get("delta") or {}).get("stop_reason") or self.stop
        elif t == "error":
            e = ev.get("error") or {}
            self.error = f"{e.get('type', '')}: {e.get('message', '')}".strip(": ")

    def feed_message(self, msg: dict) -> None:
        """Câu trả lời không stream."""
        self.usage.update(msg.get("usage") or {})
        self.model = msg.get("model") or self.model
        self.stop = msg.get("stop_reason") or ""
        for i, b in enumerate(msg.get("content") or []):
            self.blocks[i] = b

    def content(self) -> list[dict]:
        out = []
        for i in sorted(self.blocks):
            b = dict(self.blocks[i])
            if "_json" in b:
                raw = b.pop("_json")
                try:
                    b["input"] = json.loads(raw) if raw.strip() else b.get("input") or {}
                except json.JSONDecodeError:
                    b["input"] = {"_raw": raw}
            b.pop("signature", None)
            out.append(b)
        return out

    def cache_1h(self) -> int:
        return int(((self.usage.get("cache_creation") or {}).get("ephemeral_1h_input_tokens")) or 0)


def _sse_events(lines):
    """Đọc từng sự kiện SSE: (các dòng thô của sự kiện, dữ liệu JSON hoặc None)."""
    buf: list[bytes] = []
    for line in lines:
        buf.append(line)
        if line in (b"\n", b"\r\n"):
            data = b"".join(l[5:].strip() for l in buf if l.startswith(b"data:"))
            raw, buf = b"".join(buf), []
            try:
                yield raw, json.loads(data) if data else None
            except json.JSONDecodeError:
                yield raw, None
    if buf:
        yield b"".join(buf), None


def _brief_request(req: dict) -> dict:
    msgs = req.get("messages") or []
    sys = req.get("system")
    sys_chars = len(sys) if isinstance(sys, str) else sum(len(b.get("text", "")) for b in sys or [] if isinstance(b, dict))
    # phần mới của request = mọi tin nhắn sau câu trả lời gần nhất của model (kết quả công cụ, lời nhắn, ghi chú hệ thống
    # Claude Code chèn vào) — các lượt trước đã nằm trong các lần gọi trước
    last_ai = max((i for i, m in enumerate(msgs) if isinstance(m, dict) and m.get("role") == "assistant"), default=-1)
    return {"model": req.get("model"), "messages": len(msgs), "tools": len(req.get("tools") or []), "system_chars": sys_chars,
            "max_tokens": req.get("max_tokens"), "stream": bool(req.get("stream")),
            **({"thinking": req["thinking"]} if req.get("thinking") else {}),
            "new": runlog.clip(msgs[last_ai + 1:])}


def _opener():
    return urllib.request.build_opener(urllib.request.ProxyHandler(proxy_env() or {}))


# ------------------------------------------------------------------ máy chủ
class _Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address) -> None:
        pass        # Claude Code ngắt kết nối giữa chừng (bị Dừng) — không in traceback


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a) -> None:
        pass

    # ---------- tiện ích trả lời
    def _json(self, status: int, data: dict) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _start_chunks(self, status: int, headers: list[tuple[str, str]]) -> None:
        self.send_response(status)
        for k, v in headers:
            if k.lower() not in HOP:
                self.send_header(k, v)
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()

    def _chunk(self, data: bytes) -> None:
        if data:
            self.wfile.write(b"%x\r\n%s\r\n" % (len(data), data))
            self.wfile.flush()

    def _end_chunks(self) -> None:
        self.wfile.write(b"0\r\n\r\n")
        self.wfile.flush()

    # ---------- định tuyến
    def _route(self) -> tuple[Route | None, str]:
        parts = self.path.split("/", 3)          # "", "r", token, phần còn lại
        if len(parts) < 4 or parts[1] != "r" or parts[2] not in ROUTES:
            return None, ""
        return ROUTES[parts[2]], "/" + parts[3]

    def _body(self) -> bytes:
        n = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(n) if n else b""

    def do_GET(self) -> None:  # noqa: N802
        self._other("GET")

    def do_HEAD(self) -> None:  # noqa: N802
        self._other("HEAD")

    def do_POST(self) -> None:  # noqa: N802
        route, rest = self._route()
        if not route:
            return self._json(404, llm_openai.error_body(404, "Tuyến proxy không còn (việc đã kết thúc?)"))
        body = self._body()
        path = rest.split("?")[0].rstrip("/")
        if route.runner == "openai":
            if path.endswith("/messages/count_tokens"):
                try:
                    req = json.loads(body or b"{}")
                except json.JSONDecodeError:
                    req = {}
                return self._json(200, {"input_tokens": llm_openai.estimate_tokens(req)})
            if path.endswith("/messages"):
                return self._openai(route, body)
            return self._json(404, llm_openai.error_body(404, f"Endpoint OpenAI không có {path}"))
        self._forward(route, "POST", rest, body, log=path.endswith("/messages"))

    def _other(self, method: str) -> None:
        route, rest = self._route()
        if not route:
            return self._json(404, llm_openai.error_body(404, "Tuyến proxy không còn"))
        if route.runner == "openai":
            return self._json(404, llm_openai.error_body(404, "Endpoint OpenAI: không hỗ trợ"))
        self._forward(route, method, rest, None, log=False)

    # ---------- Anthropic (gói Claude Code / endpoint tương thích): chuyển tiếp, vừa chuyển vừa đọc usage
    def _forward(self, route: Route, method: str, rest: str, body: bytes | None, log: bool) -> None:
        base = ANTHROPIC_API if route.runner == "claude-code" else route.model["endpoint"]
        headers = {k: v for k, v in self.headers.items() if k.lower() not in HOP}
        if route.runner == "anthropic":     # thay mã tuyến bằng key thật
            for k in [k for k in headers if k.lower() in ("authorization", "x-api-key")]:
                headers.pop(k)
            headers["Authorization"] = f"Bearer {route.key}"
        req_json: dict = {}
        if log and body:
            try:
                req_json = json.loads(body)
            except json.JSONDecodeError:
                req_json = {}
        t0 = time.time()
        rec = self._new_record(route, t0, req_json, "anthropic") if log else {}
        req = urllib.request.Request(base.rstrip("/") + rest, data=body, method=method, headers=headers)
        try:
            resp = _opener().open(req, timeout=TIMEOUT)
            status = resp.status
        except urllib.error.HTTPError as e:
            resp, status = e, e.code
        except (urllib.error.URLError, OSError) as e:
            msg = f"Proxy không kết nối được {urlsplit(base).netloc}: {getattr(e, 'reason', e)}"
            if log:
                self._finish(route, rec, t0, 502, None, msg)
            return self._json(502, llm_openai.error_body(502, msg))
        acc = AnthAccum()
        ctype = resp.headers.get("Content-Type", "")
        rec["ttfb_ms"] = None
        done = False

        def log_now(err: str | None) -> None:
            # ghi TRƯỚC khi gửi byte cuối: Claude Code nhận xong câu trả lời là có thể thoát ngay, việc được ghi sổ
            # ngay sau đó — dòng của lần gọi này phải có sẵn trong calls.jsonl
            nonlocal done
            if log and not done:
                done = True
                self._finish(route, rec, t0, status, acc, err)
        try:
            if method == "HEAD":
                self.send_response(status)
                for k, v in resp.headers.items():
                    if k.lower() not in HOP:
                        self.send_header(k, v)
                self.send_header("Content-Length", "0")
                return self.end_headers()
            if "text/event-stream" in ctype and status < 400:
                self._start_chunks(status, list(resp.headers.items()))
                for raw, ev in _sse_events(iter(resp.readline, b"")):
                    if rec.get("ttfb_ms") is None and log:
                        rec["ttfb_ms"] = int((time.time() - t0) * 1000)
                    if isinstance(ev, dict):
                        acc.feed(ev)
                    self._chunk(raw)
                log_now(acc.error or None)
                self._end_chunks()
            else:
                data = resp.read()
                if log:
                    rec["ttfb_ms"] = int((time.time() - t0) * 1000)
                    if status < 400:
                        try:
                            acc.feed_message(json.loads(data))
                        except (json.JSONDecodeError, AttributeError):
                            pass
                log_now(data.decode("utf-8", "replace") if status >= 400 else None)
                self.send_response(status)
                for k, v in resp.headers.items():
                    if k.lower() not in HOP:
                        self.send_header(k, v)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
        except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError):
            log_now("Claude Code ngắt kết nối giữa chừng")
        finally:
            resp.close()
        log_now(acc.error or None)

    # ---------- OpenAI: dịch request, gom câu trả lời, trả lại dạng Messages API
    def _openai(self, route: Route, body: bytes) -> None:
        try:
            req = json.loads(body or b"{}")
        except json.JSONDecodeError:
            return self._json(400, llm_openai.error_body(400, "Request không phải JSON"))
        m = route.model
        t0 = time.time()
        rec = self._new_record(route, t0, req, "openai")
        out = llm_openai.to_openai(req, m["id"], m.get("reasoning") or "", urlsplit(m["endpoint"]).netloc)
        up = urllib.request.Request(m["endpoint"].rstrip("/") + "/chat/completions",
                                    data=json.dumps(out, ensure_ascii=False).encode("utf-8"), method="POST",
                                    headers={"Content-Type": "application/json", "Authorization": f"Bearer {route.key}",
                                             "Accept": "text/event-stream"})
        acc = llm_openai.Accum()
        ttfb = None
        try:
            resp = _opener().open(up, timeout=TIMEOUT)
        except urllib.error.HTTPError as e:
            text = e.read().decode("utf-8", "replace")
            e.close()
            self._finish(route, rec, t0, e.code, None, text)
            return self._json(e.code, llm_openai.error_body(e.code, text))
        except (urllib.error.URLError, OSError) as e:
            msg = f"Proxy không kết nối được {urlsplit(m['endpoint']).netloc}: {getattr(e, 'reason', e)}"
            self._finish(route, rec, t0, 502, None, msg)
            return self._json(502, llm_openai.error_body(502, msg))
        try:
            if "text/event-stream" in resp.headers.get("Content-Type", ""):
                for raw, _ in _sse_events(iter(resp.readline, b"")):
                    if ttfb is None:
                        ttfb = time.time()
                    for line in raw.splitlines():
                        if line.startswith(b"data:"):
                            data = line[5:].strip()
                            if data and data != b"[DONE]":
                                try:
                                    acc.feed(json.loads(data))
                                except json.JSONDecodeError:
                                    pass
            else:
                data = resp.read()
                ttfb = time.time()
                acc.feed_message(json.loads(data or b"{}"))
        except (json.JSONDecodeError, OSError) as e:
            self._finish(route, rec, t0, 502, None, f"Câu trả lời của endpoint đọc không được: {e}")
            return self._json(502, llm_openai.error_body(502, f"Câu trả lời của endpoint đọc không được: {e}"))
        finally:
            resp.close()
        msg = acc.message(req.get("model") or m["id"])
        if ttfb:
            rec["ttfb_ms"] = int((ttfb - t0) * 1000)
        else:
            rec["ttfb_ms"] = None
        rec["upstream_model"] = acc.model
        if acc.reasoning_chars:
            rec["reasoning_chars"] = acc.reasoning_chars
        fake = AnthAccum()
        fake.feed_message(msg)
        self._finish(route, rec, t0, 200, fake, None)      # ghi trước khi trả lời (xem _forward)
        try:
            if req.get("stream"):
                body_out = llm_openai.to_sse(msg)
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Content-Length", str(len(body_out)))
                self.end_headers()
                self.wfile.write(body_out)
            else:
                self._json(200, msg)
        except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError):
            pass

    # ---------- ghi nhật ký
    def _new_record(self, route: Route, t0: float, req: dict, fmt: str) -> dict:
        return {"n": route.next_n(), "at": datetime.fromtimestamp(t0).astimezone().isoformat(timespec="milliseconds"),
                "model": req.get("model") or route.mid, "runner": route.runner, "format": fmt,
                "side": not req.get("tools"), "request": _brief_request(req)}

    def _finish(self, route: Route, rec: dict, t0: float, status: int, acc: AnthAccum | None, err: str | None) -> None:
        tokens = runlog.usage_tokens(acc.usage if acc else {})
        content = acc.content() if acc else []
        rec.update({"ms": int((time.time() - t0) * 1000), "status": status, "ok": status < 400 and not err,
                    "stop": acc.stop if acc else "", "tokens": tokens,
                    "cache_1h": acc.cache_1h() if acc else 0,
                    "cost_usd": call_cost(route.model, tokens, acc.cache_1h() if acc else 0) if acc else None,
                    "tools": [b.get("name") for b in content if b.get("type") == "tool_use"],
                    "response": runlog.clip(content), "error": runlog.clip(err) if err else None})
        if acc and acc.model and "upstream_model" not in rec:
            rec["upstream_model"] = acc.model
        try:
            runlog.append_call(route.run, rec)
        except OSError:
            pass
        if route.on_call:
            try:
                route.on_call(rec)
            except Exception:  # noqa: BLE001 — báo về giao diện hỏng không được làm hỏng lần gọi
                pass


# ------------------------------------------------------------------ gọi thẳng (🔌 Test Connection, ⚡ Test Prompt Caching)
FILLER = " ".join(f"Đoạn {i}: đây là văn bản dài dùng để kiểm tra bộ nhớ đệm lời nhắc (prompt caching) của Xưởng video."
                  for i in range(450))


def _post(url: str, headers: dict, payload: dict, timeout: float = 60) -> dict:
    req = urllib.request.Request(url, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json", **headers})
    try:
        with _opener().open(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", "replace") or "{}")
    except urllib.error.HTTPError as e:
        raise ValueError(f"Endpoint trả lỗi {e.code}: {e.read().decode('utf-8', 'replace')[:300]}") from None
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise ValueError(f"Không kết nối được: {getattr(e, 'reason', e)}") from None
    except ValueError:
        raise ValueError("Endpoint không trả JSON — kiểm tra lại URL và định dạng API") from None


def test_openai(endpoint: str, key: str, mid: str, reasoning: str = "") -> str:
    payload = {"model": mid, "messages": [{"role": "user", "content": "Trả lời đúng một chữ: OK"}]}
    host = urlsplit(endpoint).netloc
    payload["max_completion_tokens" if "openai.com" in host else "max_tokens"] = 400 if reasoning else 16
    if reasoning:
        payload["reasoning_effort"] = reasoning
    data = _post(endpoint.rstrip("/") + "/chat/completions", {"Authorization": f"Bearer {key}"}, payload)
    acc = llm_openai.Accum()
    acc.feed_message(data)
    if not data.get("choices"):
        raise ValueError("Endpoint trả về: " + json.dumps(data, ensure_ascii=False)[:300])
    return f"Kết nối được · model trả lời: {''.join(acc.text).strip()[:60] or '(rỗng)'}" + (f" · model thật: {acc.model}" if acc.model else "")


def cache_test(m: dict, key: str) -> str:
    """Gửi hai lần cùng một lời nhắn dài (~7 nghìn token) — lần hai phải đọc được cache. Tốn rất ít token."""
    fmt = lambda t: f"{t:,}".replace(",", ".")  # noqa: E731
    if m["runner"] == "openai":
        host = urlsplit(m["endpoint"]).netloc
        payload = {"model": m["id"], "messages": [{"role": "system", "content": FILLER},
                                                  {"role": "user", "content": "Trả lời đúng một chữ: OK"}]}
        payload["max_completion_tokens" if "openai.com" in host else "max_tokens"] = 400 if m.get("reasoning") else 16
        if m.get("reasoning"):
            payload["reasoning_effort"] = m["reasoning"]
        res = []
        for _ in range(2):
            acc = llm_openai.Accum()
            acc.feed_message(_post(m["endpoint"].rstrip("/") + "/chat/completions", {"Authorization": f"Bearer {key}"}, payload))
            res.append(acc.tokens())
        a, b = res
        total = b["input"] + b["cache_read"]
        if b["cache_read"]:
            return f"Cache hoạt động · lần 2 đọc cache {fmt(b['cache_read'])}/{fmt(total)} token ({b['cache_read'] / total * 100:.0f}%)"
        raise ValueError(f"Lần 2 không đọc được cache (đầu vào {fmt(total)} token, cached 0) — endpoint này có thể không hỗ trợ "
                         "prompt caching hoặc không báo prompt_tokens_details.cached_tokens")
    payload = {"model": m["id"], "max_tokens": 16,
               "system": [{"type": "text", "text": FILLER, "cache_control": {"type": "ephemeral"}}],
               "messages": [{"role": "user", "content": "Trả lời đúng một chữ: OK"}]}
    res = []
    for _ in range(2):
        d = _post(m["endpoint"].rstrip("/") + "/v1/messages",
                  {"anthropic-version": "2023-06-01", "x-api-key": key, "authorization": f"Bearer {key}"}, payload)
        if d.get("type") == "error":
            raise ValueError("Endpoint trả về: " + json.dumps(d, ensure_ascii=False)[:300])
        res.append(runlog.usage_tokens(d.get("usage")))
    a, b = res
    if b["cache_read"]:
        return (f"Cache hoạt động · lần 1 ghi cache {fmt(a['cache_write'])} token, lần 2 đọc cache {fmt(b['cache_read'])} token")
    raise ValueError(f"Lần 2 không đọc được cache (lần 1 ghi {fmt(a['cache_write'])}, lần 2 đọc 0) — endpoint không hỗ trợ "
                     "cache_control hoặc không báo cache_read_input_tokens")
