"""Kiểm tra môi trường: python, ffmpeg, Chromium (Playwright), font, thư viện tuỳ chọn.

    python tools/doctor.py
"""
from __future__ import annotations

import importlib
import shutil
import sys
from pathlib import Path

from common import ROOT, claude_bin, load_channel, load_env, ok, proxy_env, step, warn


def has(mod: str) -> bool:
    try:
        importlib.import_module(mod)
        return True
    except Exception:
        return False


def main() -> None:
    bad = 0
    step("Bắt buộc")
    if sys.version_info >= (3, 10):
        ok(f"Python {sys.version.split()[0]}")
    else:
        warn(f"Python {sys.version.split()[0]} — cần ≥ 3.10"); bad += 1
    for exe in ("ffmpeg", "ffprobe"):
        if shutil.which(exe):
            ok(f"{exe}: {shutil.which(exe)}")
        else:
            warn(f"Thiếu {exe} — cài ffmpeg và thêm vào PATH"); bad += 1
    for mod, pkg in (("yaml", "pyyaml"), ("numpy", "numpy"), ("PIL", "pillow"), ("playwright", "playwright")):
        if has(mod):
            ok(f"{pkg}")
        else:
            warn(f"Thiếu {pkg} — pip install -r requirements.txt"); bad += 1
    if has("playwright"):
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                b = p.chromium.launch()
                ok(f"Chromium {b.version}")
                b.close()
        except Exception as e:  # noqa: BLE001
            warn(f"Chưa có Chromium cho Playwright — chạy: python -m playwright install chromium ({str(e).splitlines()[0][:80]})"); bad += 1
    fonts = list((ROOT / "assets/fonts").glob("*.ttf"))
    if len(fonts) >= 6:
        ok(f"{len(fonts)} font trong assets/fonts")
    else:
        warn("Thiếu font trong assets/fonts"); bad += 1
    if has("zoneinfo"):
        try:
            from zoneinfo import ZoneInfo
            ZoneInfo("Asia/Ho_Chi_Minh")
            ok("Múi giờ Asia/Ho_Chi_Minh")
        except Exception:
            warn("Không nạp được múi giờ — pip install tzdata (bắt buộc trên Windows)"); bad += 1

    step("Giọng đọc")
    ch = load_channel()
    be = ch["voice"]["backend"]
    ok(f"backend hiện tại: {be}")
    vpy = (ch["voice"].get("vieneu") or {}).get("python")
    if be == "vieneu" and vpy:
        if Path(vpy).exists():
            ok(f"VieNeu-TTS dùng Python riêng: {vpy}")
        else:
            warn(f"Không thấy Python của VieNeu-TTS: {vpy} (voice.vieneu.python)"); bad += 1
    elif be == "vieneu" and not has("vieneu"):
        warn("Chưa cài VieNeu-TTS — pip install vieneu, hoặc đặt voice.vieneu.python"); bad += 1
    if be == "edge" and not has("edge_tts"):
        warn("Chưa cài edge-tts — pip install edge-tts"); bad += 1
    if be == "estimate":
        warn("Đang dùng giọng ước lượng (không tiếng) — chỉ để xem trước")
    print(f"  WhisperX (căn từng từ, tuỳ chọn): {'có' if has('whisperx') else 'không'}")

    step("Upload & thông báo (tuỳ chọn)")
    print(f"  Google API client: {'có' if has('googleapiclient') else 'chưa cài'}")
    print(f"  .secrets/client_secret.json: {'có' if (ROOT / '.secrets/client_secret.json').exists() else 'chưa có'}")
    try:
        import tiktok
        c = tiktok.connected()
        print(f"  TikTok: app {'có' if c['has_app'] else 'chưa có (.env TIKTOK_CLIENT_KEY/SECRET)'} · "
              f"{'đã đăng nhập' if c['has_token'] and not c['refresh_expired'] else 'chưa đăng nhập (tiktok.py login)'}")
    except Exception as e:  # noqa: BLE001
        print(f"  TikTok: không kiểm tra được ({e})")
    env = load_env()
    print(f"  Telegram: {'đã cấu hình' if env.get('TELEGRAM_BOT_TOKEN') and env.get('TELEGRAM_CHAT_ID') else 'chưa cấu hình'}")
    px = proxy_env().get("HTTPS_PROXY")
    print(f"  Proxy (.env → HTTPS_PROXY): {px or 'không dùng'}")
    claude = claude_bin()
    print(f"  Claude Code CLI: {claude or 'không thấy (cần cho nút Claude trong Xưởng video và chạy theo lịch)'}")

    print()
    if bad:
        warn(f"{bad} vấn đề cần xử lý")
        sys.exit(1)
    ok("Môi trường sẵn sàng")


if __name__ == "__main__":
    main()
