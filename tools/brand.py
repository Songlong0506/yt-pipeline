"""Tạo ảnh nhận diện kênh: avatar 800×800 và ảnh bìa 2560×1440 từ templates/brand.html.

    python tools/brand.py                       # dùng channel.name trong channel.yaml
    python tools/brand.py --name "Nhìn *Là Hiểu*" --tagline "…" --out assets/brand

`*chữ*` trong tên được tô màu nhấn. Kết quả: <out>/avatar.png, <out>/banner.png, <out>/logo.png (nền trong suốt).
Upload: YouTube Studio → Tuỳ chỉnh → Xây dựng thương hiệu (avatar ≥ 98×98, banner ≥ 2048×1152, ≤ 6 MB).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from common import ROOT, TEMPLATES, file_url, load_channel, ok, warn

SIZES = {"avatar": (800, 800), "banner": (2560, 1440), "logo": (1024, 1024)}


def main() -> None:
    channel = load_channel()
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default=channel["channel"]["name"], help="tên kênh; *chữ* = tô màu nhấn")
    ap.add_argument("--tagline", default="AI & lập trình, giải thích bằng hoạt hình")
    ap.add_argument("--schedule", default="Video mới T2 · T4 · T6|19:00", help="các nhãn lịch, cách nhau bằng |; '' = ẩn")
    ap.add_argument("--logo", default="box", choices=["box", "eye"], help="box = hộp đen mở nắp, eye = con mắt + ngoặc code")
    ap.add_argument("--out", default=str(ROOT / "assets" / "brand"))
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        b = p.chromium.launch(args=["--hide-scrollbars", "--font-render-hinting=none", "--allow-file-access-from-files"])
        for mode, (w, h) in SIZES.items():
            errors = []
            page = b.new_page(viewport={"width": w, "height": h})
            page.on("pageerror", lambda e: errors.append(str(e)))
            data = {"mode": mode, "name": args.name, "tagline": args.tagline, "logo": args.logo,
                    "schedule": [s for s in args.schedule.split("|") if s.strip()],
                    "colors": channel["brand"].get("colors") or {}}
            page.add_init_script("window.__BRAND = " + json.dumps(data, ensure_ascii=False) + ";")
            page.goto(file_url(TEMPLATES / "brand.html"), wait_until="load")
            page.wait_for_function("window.__BRAND_READY === true", timeout=30000)
            dest = out / f"{mode}.png"
            page.screenshot(path=str(dest), type="png", omit_background=(mode == "logo"))
            page.close()
            if errors:
                warn(f"Lỗi trong brand.html: {errors[:2]}")
            ok(f"{mode} → {dest}")


if __name__ == "__main__":
    main()
