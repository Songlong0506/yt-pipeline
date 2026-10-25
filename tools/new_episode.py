"""Tạo khung một tập mới.

    python tools/new_episode.py rag-90s --title "RAG là gì? Giải thích trong 90 giây"

Tạo episodes/<YYYY-MM>-<slug>/ với script.json mẫu, scenes/, voice/, notes.md.
"""
from __future__ import annotations

import argparse
import re
import unicodedata
from datetime import date

from common import EPISODES, die, ok, write_json


def slugify(s: str) -> str:
    s = unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:48]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("slug", help="tên ngắn, không dấu, vd rag-90s")
    ap.add_argument("--title", default="")
    a = ap.parse_args()
    slug = f"{date.today():%Y-%m}-{slugify(a.slug)}"
    d = EPISODES / slug
    if (d / "script.json").exists():
        die(f"Đã có tập {d}")
    (d / "scenes").mkdir(parents=True, exist_ok=True)
    (d / "voice").mkdir(exist_ok=True)
    script = {
        "slug": slug,
        "status": "draft",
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
    ok(f"Đã tạo {d}")
    print(slug)


if __name__ == "__main__":
    main()
