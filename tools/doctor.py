"""Kiểm tra môi trường: python, ffmpeg, Chromium (Playwright), font, thư viện tuỳ chọn.

    python tools/doctor.py
"""
from __future__ import annotations

import importlib
import shutil
import sys
from pathlib import Path

from common import (DEFAULT_CHANNEL, ROOT, active_style, channel_episodes, channel_list, claude_bin, load_channel, load_env,
                    ok, proxy_env, secrets_dir, step, styles, voice_problem, voice_profile, warn)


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
    try:
        prof, cfg = voice_profile(ch)
    except ValueError as e:
        warn(str(e)); bad += 1
        prof, cfg = "?", {"engine": "?"}
    ok(f"giọng hiện tại: {prof} (engine {cfg['engine']}, {cfg.get('label', '')})")
    problem = voice_problem(cfg)
    if problem:
        warn(problem); bad += 1
    elif cfg["engine"] == "vieneu" and cfg.get("python"):
        ok(f"VieNeu-TTS dùng Python riêng: {cfg['python']}")
    if cfg["engine"] == "estimate":
        warn("Đang dùng giọng ước lượng (không tiếng) — chỉ để xem trước")
    print(f"  WhisperX (căn từng từ, tuỳ chọn): {'có' if has('whisperx') else 'không'}")

    step("Style làm video")
    all_styles, cur = styles(), active_style(ch)
    for name, sc in all_styles.items():
        (warn if sc["problem"] else ok)(f"{name}: {sc['label']} (giao diện {sc['theme']})"
                                        + (f" — {sc['problem']}" if sc["problem"] else "") + ("  ← đang bật" if name == cur else ""))
    if cur not in all_styles or all_styles[cur]["problem"]:
        warn(f"channel.yaml → brand.style = '{cur}' không dùng được — chọn style khác trong ⚙ Cài đặt"); bad += 1

    step("Upload & thông báo (tuỳ chọn)")
    print(f"  Google API client: {'có' if has('googleapiclient') else 'chưa cài'}")
    print(f"  .secrets/client_secret.json: {'có' if (ROOT / '.secrets/client_secret.json').exists() else 'chưa có'}")
    try:
        import trends
        c = trends.connection()
        print(f"  Số đo cho đề xuất chủ đề (trends.py): tìm video YouTube "
              f"{'có (YT_API_KEY)' if c['api_key'] else 'có (đăng nhập)' if c['login'] else 'chưa — .env YT_API_KEY hoặc trends.py login'}")
    except Exception as e:  # noqa: BLE001
        print(f"  Số đo cho đề xuất chủ đề: không kiểm tra được ({e})")
    try:
        import tiktok
        key, sec = tiktok.app_keys()
        print(f"  TikTok app: {'có' if key and sec else 'chưa có (.env TIKTOK_CLIENT_KEY/SECRET)'}")
    except Exception as e:  # noqa: BLE001
        print(f"  TikTok: không kiểm tra được ({e})")

    step("Các kênh (đăng nhập riêng từng kênh)")
    import upload
    for c in channel_list():
        cid = c["id"]
        flag = " --channel " + cid if cid != DEFAULT_CHANNEL else ""
        sec_dir = secrets_dir(cid)
        try:
            tt = tiktok.connected(cid)
            tt_s = "✓" if tt["has_token"] and not tt["refresh_expired"] else f"✗ (tiktok.py login{flag})"
        except Exception:  # noqa: BLE001
            tt_s = "?"
        acc = upload.account_of(cid)
        ok(f"{c['name']}  [mã {cid} · {c['file']} · {len(channel_episodes(cid))} tập]")
        print(f"      YouTube: {('✓ ' + acc['title']) if acc else '✓ (chưa biết kênh nào — hiện sau lần đăng đầu)' if (sec_dir / 'token.json').exists() else '✗ chưa đăng nhập (tự mở trình duyệt ở lần đăng đầu)'}"
              f" · số liệu: {'✓' if (sec_dir / 'token_insights.json').exists() else f'✗ (trends.py login{flag})'}"
              f" · TikTok: {tt_s}")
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
