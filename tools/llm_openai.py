"""Dịch giữa Messages API (Anthropic — thứ Claude Code nói) và Chat Completions (OpenAI và các API "tương thích OpenAI").

Claude Code chỉ gọi được Messages API, nên model chạy qua endpoint chuẩn OpenAI đi vòng qua proxy nội bộ
(tools/llm_proxy.py): proxy dịch request sang Chat Completions, gom câu trả lời (stream) rồi trả lại Claude Code đúng
dạng Messages API — kể cả token (prompt_tokens_details.cached_tokens → cache_read_input_tokens).

Không có I/O ở đây — chỉ hàm thuần, để test được.
"""
from __future__ import annotations

import json

STOP = {"stop": "end_turn", "tool_calls": "tool_use", "function_call": "tool_use", "length": "max_tokens",
        "content_filter": "refusal"}
ERROR_TYPE = {400: "invalid_request_error", 401: "authentication_error", 403: "permission_error", 404: "not_found_error",
              413: "request_too_large", 429: "rate_limit_error", 529: "overloaded_error"}
REASONING = ("minimal", "low", "medium", "high", "xhigh")


def _text_of(content) -> str:
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", "") for b in content or [] if isinstance(b, dict) and b.get("type") == "text")


def _image(b: dict) -> dict | None:
    src = b.get("source") or {}
    if src.get("type") == "base64" and src.get("data"):
        return {"type": "image_url", "image_url": {"url": f"data:{src.get('media_type') or 'image/png'};base64,{src['data']}"}}
    if src.get("type") == "url" and src.get("url"):
        return {"type": "image_url", "image_url": {"url": src["url"]}}
    return None


def _user_msg(parts: list[dict]) -> dict:
    if all(p["type"] == "text" for p in parts):
        return {"role": "user", "content": "\n\n".join(p["text"] for p in parts)}
    return {"role": "user", "content": parts}


def to_openai(req: dict, model: str, reasoning: str = "", host: str = "") -> dict:
    """Request Messages API → request Chat Completions (luôn stream, có usage ở gói cuối)."""
    msgs: list[dict] = []
    system = _text_of(req.get("system"))
    if system.strip():
        msgs.append({"role": "system", "content": system})
    for m in req.get("messages") or []:
        role, content = m.get("role"), m.get("content")
        if isinstance(content, str):
            msgs.append({"role": role, "content": content})
            continue
        if role == "assistant":
            text = _text_of(content)
            calls = [{"id": b.get("id") or f"call_{i}", "type": "function",
                      "function": {"name": b.get("name") or "", "arguments": json.dumps(b.get("input") or {}, ensure_ascii=False)}}
                     for i, b in enumerate(content or []) if isinstance(b, dict) and b.get("type") == "tool_use"]
            if not text and not calls:
                continue
            msg = {"role": "assistant", "content": text or None}
            if calls:
                msg["tool_calls"] = calls
            msgs.append(msg)
            continue
        # user: kết quả công cụ phải đứng ngay sau tin nhắn gọi công cụ → ghi trước, phần chữ/ảnh còn lại ghi sau
        parts: list[dict] = []
        for b in content or []:
            if not isinstance(b, dict):
                continue
            t = b.get("type")
            if t == "tool_result":
                inner = b.get("content")
                text = _text_of(inner)
                if isinstance(inner, list):         # ảnh trong kết quả công cụ: tin nhắn tool chỉ nhận chữ → gửi kèm sau
                    for x in inner:
                        if isinstance(x, dict) and x.get("type") == "image" and _image(x):
                            parts.append({"type": "text", "text": f"(ảnh từ kết quả công cụ {b.get('tool_use_id')})"})
                            parts.append(_image(x))
                if b.get("is_error"):
                    text = "[lỗi] " + text
                msgs.append({"role": "tool", "tool_call_id": b.get("tool_use_id") or "", "content": text or "(trống)"})
            elif t == "text" and b.get("text"):
                parts.append({"type": "text", "text": b["text"]})
            elif t == "image" and _image(b):
                parts.append(_image(b))
            elif t == "document":
                parts.append({"type": "text", "text": "[tài liệu đính kèm — endpoint OpenAI không nhận, đã bỏ]"})
        if parts:
            msgs.append(_user_msg(parts))
    out: dict = {"model": model, "messages": msgs, "stream": True, "stream_options": {"include_usage": True}}
    tools = [{"type": "function", "function": {"name": t["name"], "description": t.get("description") or "",
                                               "parameters": t.get("input_schema") or {"type": "object", "properties": {}}}}
             for t in req.get("tools") or [] if isinstance(t, dict) and t.get("name") and "input_schema" in t]
    if tools:
        out["tools"] = tools
        tc = req.get("tool_choice") or {}
        kind = tc.get("type") if isinstance(tc, dict) else ""
        if kind == "any":
            out["tool_choice"] = "required"
        elif kind == "tool" and tc.get("name"):
            out["tool_choice"] = {"type": "function", "function": {"name": tc["name"]}}
        elif kind == "none":
            out["tool_choice"] = "none"
    if req.get("max_tokens"):
        out["max_completion_tokens" if "openai.com" in host else "max_tokens"] = int(req["max_tokens"])
    if req.get("stop_sequences"):
        out["stop"] = list(req["stop_sequences"])[:4]
    if reasoning in REASONING:
        out["reasoning_effort"] = reasoning
    return out


class Accum:
    """Gom các gói stream của Chat Completions thành một câu trả lời."""

    def __init__(self) -> None:
        self.text: list[str] = []
        self.reasoning_chars = 0
        self.calls: dict[int, dict] = {}
        self.finish = ""
        self.usage: dict = {}
        self.model = ""
        self.id = ""

    def feed(self, chunk: dict) -> None:
        self.model = chunk.get("model") or self.model
        self.id = chunk.get("id") or self.id
        if chunk.get("usage"):
            self.usage = chunk["usage"]
        for ch in chunk.get("choices") or []:
            d = ch.get("delta") or ch.get("message") or {}
            if d.get("content"):
                self.text.append(d["content"])
            r = d.get("reasoning_content") or d.get("reasoning")
            if isinstance(r, str):
                self.reasoning_chars += len(r)
            for tc in d.get("tool_calls") or []:
                i = int(tc.get("index", len(self.calls)))
                c = self.calls.setdefault(i, {"id": "", "name": "", "args": ""})
                c["id"] = tc.get("id") or c["id"]
                fn = tc.get("function") or {}
                c["name"] = fn.get("name") or c["name"]
                c["args"] += fn.get("arguments") or ""
            if ch.get("finish_reason"):
                self.finish = ch["finish_reason"]

    def feed_message(self, data: dict) -> None:
        """Câu trả lời không stream (một JSON)."""
        self.feed(data)

    def tokens(self) -> dict:
        u = self.usage or {}
        cached = int(((u.get("prompt_tokens_details") or {}).get("cached_tokens")) or 0)
        prompt = int(u.get("prompt_tokens") or 0)
        return {"input": max(0, prompt - cached), "output": int(u.get("completion_tokens") or 0),
                "cache_read": cached, "cache_write": 0}

    def message(self, requested_model: str) -> dict:
        """Câu trả lời dạng Messages API."""
        content: list[dict] = []
        text = "".join(self.text)
        if text:
            content.append({"type": "text", "text": text})
        for i in sorted(self.calls):
            c = self.calls[i]
            try:
                args = json.loads(c["args"]) if c["args"].strip() else {}
            except json.JSONDecodeError:
                args = {"_raw": c["args"]}
            if not isinstance(args, dict):
                args = {"value": args}
            content.append({"type": "tool_use", "id": c["id"] or f"toolu_{i}", "name": c["name"], "input": args})
        if not content:
            content.append({"type": "text", "text": ""})
        stop = "tool_use" if self.calls else STOP.get(self.finish, "end_turn")
        t = self.tokens()
        return {"id": "msg_" + (self.id or "openai").replace("chatcmpl-", "")[:40], "type": "message", "role": "assistant",
                "model": requested_model, "content": content, "stop_reason": stop, "stop_sequence": None,
                "usage": {"input_tokens": t["input"], "output_tokens": t["output"], "cache_read_input_tokens": t["cache_read"],
                          "cache_creation_input_tokens": 0}}


def sse(event: str, data: dict) -> bytes:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n".encode("utf-8")


def to_sse(msg: dict) -> bytes:
    """Một câu trả lời trọn vẹn → chuỗi sự kiện stream của Messages API (Claude Code gọi với stream: true)."""
    u = msg["usage"]
    out = [sse("message_start", {"type": "message_start", "message": {**msg, "content": [], "stop_reason": None,
                                                                       "usage": {**u, "output_tokens": 0}}})]
    for i, b in enumerate(msg["content"]):
        if b["type"] == "text":
            out.append(sse("content_block_start", {"type": "content_block_start", "index": i, "content_block": {"type": "text", "text": ""}}))
            if b["text"]:
                out.append(sse("content_block_delta", {"type": "content_block_delta", "index": i,
                                                       "delta": {"type": "text_delta", "text": b["text"]}}))
        else:
            out.append(sse("content_block_start", {"type": "content_block_start", "index": i,
                                                   "content_block": {"type": "tool_use", "id": b["id"], "name": b["name"], "input": {}}}))
            out.append(sse("content_block_delta", {"type": "content_block_delta", "index": i,
                                                   "delta": {"type": "input_json_delta",
                                                             "partial_json": json.dumps(b["input"], ensure_ascii=False)}}))
        out.append(sse("content_block_stop", {"type": "content_block_stop", "index": i}))
    out.append(sse("message_delta", {"type": "message_delta", "delta": {"stop_reason": msg["stop_reason"], "stop_sequence": None},
                                     "usage": u}))
    out.append(sse("message_stop", {"type": "message_stop"}))
    return b"".join(out)


def error_body(status: int, text: str) -> dict:
    """Lỗi của endpoint → dạng lỗi của Messages API (Claude Code tự thử lại khi 429/5xx)."""
    msg = text
    try:
        j = json.loads(text)
        e = j.get("error") if isinstance(j, dict) else None
        msg = (e.get("message") if isinstance(e, dict) else e) or text
    except (json.JSONDecodeError, AttributeError):
        pass
    kind = ERROR_TYPE.get(status, "api_error" if status >= 500 else "invalid_request_error")
    return {"type": "error", "error": {"type": kind, "message": str(msg)[:2000]}}


def estimate_tokens(req: dict) -> int:
    """count_tokens cho endpoint OpenAI (không có API đếm): ước lượng ~4 ký tự một token."""
    return max(1, len(json.dumps(req, ensure_ascii=False)) // 4)
