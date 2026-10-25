"""Xem thử cảnh trong trình duyệt với thời lượng, cue, phụ đề và GIỌNG ĐỌC thật của tập.

    python tools/serve.py                 # rồi mở đường link in ra
    python tools/serve.py --port 8765

Mở file cảnh trực tiếp (file://) vẫn xem được, nhưng chỉ với thời lượng ước chừng.
Chạy qua máy chủ này, lib.js sẽ tự đọc build/timing.json và phát build/audio/<cảnh>.wav.
Thu nhỏ cửa sổ thành khung dọc để xem bố cục Shorts.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import socketserver
import webbrowser

from common import EPISODES, ROOT, ok


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-open", action="store_true")
    a = ap.parse_args()
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    handler.log_message = lambda *args, **kw: None  # type: ignore[attr-defined]
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", a.port), handler) as httpd:
        base = f"http://127.0.0.1:{a.port}"
        print(f"Đang phục vụ {ROOT} tại {base}  (Ctrl+C để dừng)\n")
        first = None
        for ep in sorted(EPISODES.iterdir()) if EPISODES.exists() else []:
            scenes = sorted((ep / "scenes").glob("scene_*.html"))
            if not scenes:
                continue
            print(f"  {ep.name}")
            for s in scenes:
                url = f"{base}/{s.relative_to(ROOT).as_posix()}"
                first = first or url
                print(f"    {url}")
        print()
        ok("Phím cách = chạy/dừng, ← → = từng khung. Thu nhỏ cửa sổ thành khung dọc để xem bản Shorts.")
        if first and not a.no_open:
            webbrowser.open(first)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
