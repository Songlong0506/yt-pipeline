"""AI giả cho test: in stream-json giống Claude Code rồi thoát.

    python fake_ai.py <kịch bản> <thư mục episodes tạm> [đối số Claude…]

Kịch bản: ok | limit | make | make-stall (dựng video nhưng không đánh dấu xong giai đoạn "review").
"""
import json
import re
import sys
from pathlib import Path


def emit(ev: dict) -> None:
    print(json.dumps(ev, ensure_ascii=False), flush=True)


def main() -> int:
    scenario, episodes, rest = sys.argv[1], Path(sys.argv[2]), sys.argv[3:]
    session = "sess-" + scenario
    emit({"type": "system", "subtype": "init", "model": "fake-model", "session_id": session})
    if scenario == "limit":
        emit({"type": "result", "is_error": True, "session_id": session,
              "result": "You've hit your session limit · resets 6:20pm (Asia/Saigon)"})
        return 1
    if scenario == "write":       # việc viết nháp: tạo một tập mới
        d = episodes / "2026-02-tap-moi"
        d.mkdir(parents=True)
        (d / "script.json").write_text(json.dumps({"slug": d.name, "status": "draft", "scenes": []}), encoding="utf-8")
        emit({"type": "assistant", "session_id": session, "message": {"id": "m0", "content": [
            {"type": "tool_use", "name": "Write", "input": {"file_path": f"episodes/{d.name}/script.json"}}]}})
    if scenario.startswith("make"):
        m = re.match(r"/make-video (\S+) phase=(\w+)", rest[-1]) if rest else None
        ep = episodes / m.group(1) if m else next(d for d in episodes.iterdir() if (d / "build").exists())
        script = json.loads((ep / "script.json").read_text(encoding="utf-8"))
        build = ep / "build"
        build.mkdir(exist_ok=True)
        done_file = build / "make_phase.json"
        done = json.loads(done_file.read_text(encoding="utf-8"))["done"] if done_file.exists() else []
        # --resume: làm tiếp giai đoạn đang dở của phiên cũ (không có dòng /make-video)
        phase = m.group(2) if m else next(p for p in ("scenes", "review", "render") if p not in done)
        if phase == "scenes":
            (build / "timing.json").write_text("{}", encoding="utf-8")
            (ep / "scenes").mkdir(exist_ok=True)
            for sc in script["scenes"]:
                (ep / "scenes" / f"scene_{sc['id']}.html").write_text("<html></html>", encoding="utf-8")
        if phase == "render":
            (ep / "output").mkdir(exist_ok=True)
            for name in [script["slug"]] + [f"{script['slug']}-short-{s['id']}" for s in script.get("shorts", [])]:
                (ep / "output" / f"{name}.mp4").write_bytes(b"")
        if not (scenario == "make-stall" and phase == "review"):
            done_file.write_text(json.dumps({"done": done + [phase]}), encoding="utf-8")
    if scenario == "proxy":       # gọi API qua proxy nội bộ như Claude Code (ANTHROPIC_BASE_URL do Xưởng video đặt)
        import os
        import urllib.request
        body = {"model": os.environ.get("ANTHROPIC_MODEL", ""), "max_tokens": 100, "stream": False,
                "tools": [{"name": "Bash", "description": "chạy lệnh", "input_schema": {"type": "object", "properties": {}}}],
                "messages": [{"role": "user", "content": "chào"}]}
        req = urllib.request.Request(os.environ["ANTHROPIC_BASE_URL"] + "/v1/messages", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json",
                                              "Authorization": "Bearer " + os.environ.get("ANTHROPIC_AUTH_TOKEN", "")})
        with urllib.request.urlopen(req, timeout=30) as r:
            msg = json.loads(r.read())
        emit({"type": "assistant", "session_id": session, "message": msg})
    emit({"type": "assistant", "session_id": session, "message": {
        "id": "m1", "usage": {"input_tokens": 100, "output_tokens": 20},
        "content": [{"type": "text", "text": "Đang làm việc"},
                    {"type": "tool_use", "name": "Bash", "input": {"command": "python tools/check.py x"}}]}})
    emit({"type": "result", "is_error": False, "session_id": session, "result": "Xong việc.", "num_turns": 2,
          "total_cost_usd": 0.5, "usage": {"input_tokens": 100, "output_tokens": 20},
          "modelUsage": {"fake-model": {"costUSD": 0.5}}})
    return 0


if __name__ == "__main__":
    sys.exit(main())
