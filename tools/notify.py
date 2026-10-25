"""Gửi thông báo qua Telegram (tuỳ chọn). Chưa cấu hình thì chỉ in ra màn hình.

    python tools/notify.py "Đã có 3 kịch bản mới chờ duyệt"
    python tools/notify.py "Video sẵn sàng" --file episodes/x/build/snaps/video_x.png

Cấu hình trong .env:
    TELEGRAM_BOT_TOKEN=123456:ABC...     (tạo bot bằng @BotFather)
    TELEGRAM_CHAT_ID=123456789           (nhắn cho bot 1 tin, rồi mở https://api.telegram.org/bot<TOKEN>/getUpdates để xem chat id)
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import urllib.request
import uuid
from pathlib import Path

from common import load_env, ok, warn


def send(text: str, file: str | None = None) -> bool:
    env = load_env()
    token, chat = env.get("TELEGRAM_BOT_TOKEN"), env.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        print(f"[thông báo] {text}")
        warn("Chưa cấu hình Telegram (.env) — chỉ in ra màn hình")
        return False
    base = f"https://api.telegram.org/bot{token}"
    try:
        if file and Path(file).exists():
            p = Path(file)
            method = "sendPhoto" if p.suffix.lower() in (".png", ".jpg", ".jpeg") else "sendDocument"
            field = "photo" if method == "sendPhoto" else "document"
            boundary = uuid.uuid4().hex
            ctype = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
            body = b""
            for k, v in (("chat_id", chat), ("caption", text[:1000])):
                body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
            body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{field}\"; filename=\"{p.name}\"\r\n"
                     f"Content-Type: {ctype}\r\n\r\n").encode() + p.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
            req = urllib.request.Request(f"{base}/{method}", data=body,
                                         headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        else:
            data = json.dumps({"chat_id": chat, "text": text[:4000], "disable_web_page_preview": True}).encode()
            req = urllib.request.Request(f"{base}/sendMessage", data=data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            r.read()
        ok("Đã gửi Telegram")
        return True
    except Exception as e:  # noqa: BLE001
        warn(f"Gửi Telegram lỗi: {e}")
        print(f"[thông báo] {text}")
        return False


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("text")
    ap.add_argument("--file")
    a = ap.parse_args()
    send(a.text, a.file)
