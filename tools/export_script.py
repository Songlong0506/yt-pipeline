"""Xuất kịch bản một tập ra file để dùng với công cụ khác (dựng video AI, CapCut, thu âm, dịch…).

    python tools/export_script.py <tập> --format md     # Markdown đầy đủ: thông tin, từng cảnh (lời + hình), Shorts, nguồn
    python tools/export_script.py <tập> --format txt    # chỉ lời đọc, mỗi cảnh một đoạn
    python tools/export_script.py <tập> --format csv    # bảng: cảnh, chương, bắt đầu, thời lượng, lời đọc, mô tả hình
    python tools/export_script.py <tập> --format json   # script.json nguyên bản
    python tools/export_script.py <tập> --format md -o kich_ban.md

Lời đọc và mô tả hình đã bỏ dấu [[cue]] / *nhấn* (riêng json giữ nguyên). Thời lượng lấy từ build/timing.json
nếu đã tạo giọng, không thì ước lượng theo tốc độ đọc trong channel.yaml. Chỉ đọc, không sửa gì trong tập.
Xưởng video dùng hàm export() này cho nút "⬇ Tải kịch bản".
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path

from common import estimate_seconds, fmt_clock, load_channel, ok, read_json, resolve_episode, strip_marks

FORMATS = {  # định dạng: (đuôi file, Content-Type)
    "md": ("md", "text/markdown; charset=utf-8"),
    "txt": ("txt", "text/plain; charset=utf-8"),
    "csv": ("csv", "text/csv; charset=utf-8"),
    "json": ("json", "application/json; charset=utf-8"),
}


def _rows(d: Path, script: dict, rate: float) -> tuple[list[dict], bool]:
    """Mỗi cảnh: id, chương, bắt đầu, thời lượng, lời sạch, mô tả hình sạch. Trả kèm cờ 'thời lượng thật'."""
    items = (read_json(d / "build" / "timing.json") or {}).get("items") or {}
    real = bool(items)
    rows, t = [], 0.0
    for sc in script.get("scenes", []):
        sid = str(sc.get("id", ""))
        dur = (items.get(sid) or {}).get("duration")
        if not dur:
            real = False
            dur = estimate_seconds(sc.get("narration", ""), rate)
        dur = max(float(dur), float(sc.get("min_duration") or 0))
        rows.append({"id": sid, "chapter": sc.get("chapter", ""), "start": t, "duration": dur,
                     "narration": strip_marks(sc.get("narration", "")),
                     "visual": strip_marks(sc.get("visual", "")),
                     "insight": bool(sc.get("author_insight"))})
        t += dur
    return rows, real


def _md(script: dict, rows: list[dict], real: bool, slug: str) -> str:
    total = sum(r["duration"] for r in rows)
    L = [f"# {script.get('title', slug)}", "",
         f"- Mã tập: `{slug}` · {len(rows)} cảnh · lời đọc {'≈ ' if not real else ''}{fmt_clock(total)}"
         + ("" if real else " (ước lượng — chưa tạo giọng)")]
    if script.get("audience_question"):
        L.append(f"- Câu hỏi của người xem: {script['audience_question']}")
    if script.get("title_alternatives"):
        L.append("- Tiêu đề khác: " + " · ".join(script["title_alternatives"]))
    if script.get("tags"):
        L.append("- Thẻ: " + ", ".join(script["tags"]))
    if script.get("description"):
        L += ["", "## Mô tả", "", script["description"]]
    th = script.get("thumbnail") or {}
    if th:
        L += ["", "## Thumbnail", "",
              " · ".join(f"{k}: {v}" for k, v in (("Chữ to", th.get("title")), ("Dòng nhấn", th.get("highlight")),
                                                   ("Chữ nhỏ", th.get("kicker"))) if v)]

    L += ["", "## Kịch bản theo cảnh", ""]
    for r in rows:
        head = f"### Cảnh {r['id']}" + (f" — {r['chapter']}" if r["chapter"] else "")
        L += [head, "", f"*{fmt_clock(r['start'])} → {fmt_clock(r['start'] + r['duration'])} "
                        f"({r['duration']:.1f}s)*" + (" · ★ Góc nhìn thực tế" if r["insight"] else ""), "",
              f"**Lời đọc:** {r['narration']}", ""]
        if r["visual"]:
            L += [f"**Hình ảnh:** {r['visual']}", ""]

    by_id = {r["id"]: r for r in rows}
    if script.get("shorts"):
        L += ["## Shorts (dọc 9:16)", ""]
        for sh in script["shorts"]:
            ids = [str(x) for x in sh.get("scenes", [])]
            L += [f"### Short {sh.get('id', '')}" + (f" — {sh['title']}" if sh.get("title") else ""), ""]
            if sh.get("hook"):
                L.append(f"- Chữ mở đầu: {strip_marks(sh['hook'])}")
            if sh.get("hook_narration"):
                L.append(f"- Lời mở đầu: {strip_marks(sh['hook_narration'])}")
            L.append("- Dùng các cảnh: " + ", ".join(ids))
            if sh.get("description"):
                L.append(f"- Mô tả: {sh['description']}")
            L += ["", "**Lời đọc:** " + " ".join(by_id[i]["narration"] for i in ids if i in by_id), ""]

    if script.get("sources"):
        L += ["## Nguồn", ""]
        L += [f"- {s.get('title', '')}" + (f" — {s['url']}" if s.get("url") else "") for s in script["sources"]]
        L.append("")
    return "\n".join(L).rstrip() + "\n"


def _txt(script: dict, rows: list[dict]) -> str:
    return "\n\n".join([script.get("title", "")] + [r["narration"] for r in rows if r["narration"]]).strip() + "\n"


def _csv(rows: list[dict]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["canh", "chuong", "bat_dau", "thoi_luong_giay", "loi_doc", "hinh_anh"])
    for r in rows:
        w.writerow([r["id"], r["chapter"], fmt_clock(r["start"]), f"{r['duration']:.1f}", r["narration"], r["visual"]])
    return "﻿" + buf.getvalue()   # BOM để Excel đọc đúng tiếng Việt


def export(d: Path, fmt: str, rate: float | None = None) -> tuple[str, str, str]:
    """Trả (nội dung, tên file gợi ý, Content-Type)."""
    if fmt not in FORMATS:
        raise ValueError(f"Định dạng không hỗ trợ: {fmt} (chọn {', '.join(FORMATS)})")
    script = read_json(d / "script.json", {})
    slug = script.get("slug") or d.name
    ext, ctype = FORMATS[fmt]
    if fmt == "json":
        return json.dumps(script, ensure_ascii=False, indent=2) + "\n", f"{slug}.json", ctype
    if rate is None:
        rate = float(load_channel()["voice"].get("estimate_rate", 4.2))
    rows, real = _rows(d, script, rate)
    text = {"md": lambda: _md(script, rows, real, slug), "txt": lambda: _txt(script, rows),
            "csv": lambda: _csv(rows)}[fmt]()
    return text, f"{slug}-kich-ban.{ext}", ctype


def main() -> None:
    ap = argparse.ArgumentParser(description="Xuất kịch bản ra file cho công cụ khác")
    ap.add_argument("episode")
    ap.add_argument("--format", "-f", choices=list(FORMATS), default="md")
    ap.add_argument("-o", "--out", help="file đích (mặc định: in ra màn hình)")
    args = ap.parse_args()
    ep = resolve_episode(args.episode)
    text, name, _ = export(ep.path, args.format)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        ok(f"Đã xuất {args.out}")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
