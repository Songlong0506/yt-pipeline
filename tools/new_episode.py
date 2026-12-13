"""Tạo khung một tập mới.

    python tools/new_episode.py rag-90s --title "RAG là gì? Giải thích trong 90 giây"

Tạo episodes/<YYYY-MM>-<slug>/ với script.json mẫu, scenes/, voice/, notes.md.
Tập mới ghim style đang bật (channel.yaml → brand.style), hoặc --style <tên>.
Tập thuộc kênh đang làm việc (--channel <id>, hoặc biến YTP_CHANNEL; mặc định kênh gốc) — ghi vào "channel".
"""
from __future__ import annotations

import argparse
import re
import unicodedata
from datetime import date

from common import EPISODES, active_style, current_channel, die, load_channel, ok, styles, write_json
from episode_status import DRAFT


def slugify(s: str) -> str:
    s = unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:48]


def episode_slug(name: str, today: date | None = None) -> str:
    """Tên thư mục tập: <YYYY-MM>-<slug>. Bỏ tiền tố tháng có sẵn trong tên (vd chép "2026-11-rag-90s" từ
    thư mục khác) để không thành "2026-11-2026-11-rag-90s"."""
    base = re.sub(r"^(?:\d{4}-\d{2}(?:-|$))+", "", slugify(name))
    if not base:
        die(f"Tên tập '{name}' không có phần chữ — vd rag-90s")
    return f"{today or date.today():%Y-%m}-{base}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("slug", help="tên ngắn, không dấu, vd rag-90s")
    ap.add_argument("--title", default="")
    ap.add_argument("--style", help="style làm video (thư mục styles/); mặc định = style đang bật (channel.yaml → brand.style)")
    a = ap.parse_args()
    cid = current_channel()
    style = a.style or active_style(load_channel(cid))
    if style not in styles():
        die(f"Không có style '{style}' (có: {', '.join(styles())}) — xem thư mục styles/")
    slug = episode_slug(a.slug)
    d = EPISODES / slug
    if (d / "script.json").exists():
        die(f"Đã có tập {d}")
    (d / "scenes").mkdir(parents=True, exist_ok=True)
    (d / "voice").mkdir(exist_ok=True)
    script = {
        "slug": slug,
        "status": DRAFT,
        "channel": cid,     # kênh của tập (channels.py list) — quyết định cấu hình, lịch và tài khoản đăng
        "style": style,     # ghim style của tập; đổi được khi còn nháp, khoá khi duyệt
        "title": a.title or "TODO: tiêu đề (≤ 70 ký tự)",
        "title_alternatives": [],
        "description": "TODO: 2–3 câu mô tả video cho người xem (chương và nguồn sẽ tự thêm khi upload).",
        "tags": [],
        "audience_question": "TODO: người xem đang thắc mắc điều gì?",
        "thumbnail": {"title": "TODO", "highlight": "", "kicker": "", "icon": "sparkle"},
        "sources": [],
        "scenes": [
            {"id": "01", "chapter": "Mở đầu", "narration": "TODO: câu hook trong 10–15 giây đầu.", "visual": "TODO"},
        ],
        "shorts": [],
    }
    write_json(d / "script.json", script)
    (d / "notes.md").write_text(f"# Ghi chú nghiên cứu — {a.title or slug}\n\n## Dữ kiện đã kiểm chứng\n\n## Nguồn\n\n",
                                encoding="utf-8")
    ok(f"Đã tạo {d}  (kênh: {load_channel(cid)['channel'].get('name') or cid})")
    print(slug)


if __name__ == "__main__":
    main()
