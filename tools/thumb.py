"""Tạo thumbnail 1280×720 từ script.json → thumbnail (và thumbnail_variants nếu có).

    python tools/thumb.py <tập>

Dùng episodes/<tập>/thumb.html nếu có, không thì mẫu thumbnail của style tập (mặc định templates/thumb.html).
Kết quả: output/<slug>-thumb.png (+ -thumb-2.png, -thumb-3.png cho các biến thể để A/B test trong YouTube Studio).
"""
from __future__ import annotations

import argparse
import json

from common import die, file_url, load_channel, ok, resolve_episode, warn
from render import theme_for


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    args = ap.parse_args()
    ep = resolve_episode(args.episode)
    channel = load_channel()        # cấu hình kênh của tập
    base =ep.script.get("thumbnail")
    if not base:
        die("script.json chưa có mục 'thumbnail'")
    variants = [base] + list(ep.script.get("thumbnail_variants") or [])
    html = ep.path / "thumb.html"
    if not html.exists():
        html = ep.template("thumb")          # mẫu thumbnail của style tập
    from playwright.sync_api import sync_playwright

    ep.output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--hide-scrollbars", "--font-render-hinting=none", "--allow-file-access-from-files"])
        for i, v in enumerate(variants):
            errors = []
            page = b.new_page(viewport={"width": 1280, "height": 720})
            page.on("pageerror", lambda e: errors.append(str(e)))
            data = {"thumb": v, "colors": channel["brand"].get("colors") or {}, "watermark": "", "duration": 1,
                    "theme": theme_for(channel, ep)}  # cùng giao diện với video
            page.add_init_script("window.__RENDER = true; window.__DATA = " + json.dumps(data, ensure_ascii=False) + ";")
            page.goto(file_url(html), wait_until="load")
            page.wait_for_function("window.V && window.V.ready === true", timeout=30000)
            page.evaluate("V.__frame(0.9)")
            out = ep.output / (f"{ep.slug}-thumb.png" if i == 0 else f"{ep.slug}-thumb-{i + 1}.png")
            page.screenshot(path=str(out), type="png")
            page.close()
            if errors:
                warn(f"Lỗi trong thumb.html: {errors[:2]}")
            ok(f"Thumbnail → {out}")


if __name__ == "__main__":
    main()
