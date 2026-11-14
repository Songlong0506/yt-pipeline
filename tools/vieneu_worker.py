"""Tiến trình phụ cho backend `vieneu` — chạy bằng Python của bản VieNeu-TTS cài riêng
(trường "python" của hồ sơ giọng VieNeu trong channel.yaml → voice.profiles), để repo này không phải cài torch/onnx.

File này KHÔNG import gì từ tools/ — nó chạy trong môi trường Python khác.

    <python> -I tools/vieneu_worker.py --list-voices
    <python> -I tools/vieneu_worker.py          # đọc từng dòng JSON từ stdin:
        {"text": "...", "out": "x.wav", "kwargs": {...}}  →  {"ok": true, "out": "x.wav", "sec": 3.2}
"""
import argparse
import json
import sys


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="v3turbo")
    ap.add_argument("--init", default="{}", help="JSON tham số cho Vieneu(...)")
    ap.add_argument("--list-voices", action="store_true")
    args = ap.parse_args()

    # stdout dành riêng cho giao thức; mọi log của thư viện đẩy sang stderr
    proto = open(sys.stdout.fileno(), "w", encoding="utf-8", buffering=1, closefd=False)
    sys.stdout = sys.stderr
    sys.stdin.reconfigure(encoding="utf-8")
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

    def reply(obj: dict) -> None:
        proto.write(json.dumps(obj, ensure_ascii=False) + "\n")
        proto.flush()

    try:
        from vieneu import Vieneu
        tts = Vieneu(mode=args.mode, **json.loads(args.init))
    except Exception as e:  # noqa: BLE001
        reply({"ok": False, "error": f"Không tải được VieNeu-TTS: {e!r}"})
        return

    if args.list_voices:
        reply({"ok": True, "voices": [[label, vid] for label, vid in tts.list_preset_voices()]})
        return

    reply({"ok": True, "ready": True, "sample_rate": getattr(tts, "sample_rate", None)})
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            job = json.loads(line)
            audio = tts.infer(job["text"], **(job.get("kwargs") or {}))
            tts.save(audio, job["out"])
            reply({"ok": True, "out": job["out"], "sec": round(len(audio) / tts.sample_rate, 3)})
        except Exception as e:  # noqa: BLE001
            reply({"ok": False, "error": repr(e)})


if __name__ == "__main__":
    main()
