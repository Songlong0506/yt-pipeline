"""Dữ liệu của một tập cho giao diện: tóm tắt, chi tiết, lưu kịch bản, duyệt, đánh dấu đã đăng, kế hoạch đăng.
"""
from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
import re

from common import (check_channel, episode_channel, EPISODES, estimate_seconds, load_channel, read_json, ROOT, sha1,
    strip_marks, style_for, style_name, styles, use_channel, write_json)
from episode_status import APPROVED, DRAFT, EDITABLE, HAS_VIDEO, OWNER_TRANSITIONS, PUBLISHED, RENDERED, SCHEDULED, status_of
import costs
import upload

from . import settings




# chuyển trạng thái chủ kênh được bấm trong giao diện (scheduled chỉ do upload.py đặt — nút Đăng hoặc /publish; published do /publish
# hoặc nút "Đánh dấu đã đăng" khi chủ kênh tự upload tay — xem mark_published)


YT_ID_RE = re.compile(r"(?:youtu\.be/|[?&]v=|/shorts/|/live/|/embed/)([\w-]{11})")


def ep_dir(name: str) -> Path:
    d = (EPISODES / name).resolve()
    if d.parent != EPISODES.resolve() or not (d / "script.json").exists():
        raise ValueError(f"Không có tập '{name}'")
    return d


def ep_channel(d: Path) -> str:
    """Mã kênh của tập (script.json → "channel"); kênh không còn → ValueError."""
    return check_channel(episode_channel(read_json(d / "script.json", {}) or {}))


def open_ep(name: str) -> Path:
    """ep_dir + đặt kênh làm việc của luồng này theo kênh của tập (cho các yêu cầu về một tập)."""
    d = ep_dir(name)
    use_channel(ep_channel(d))
    return d


def narration_hash(script: dict) -> str:
    # giống Episode.narration_hash() trong tools/episode.py
    items = [(str(s["id"]), s.get("narration", "")) for s in script.get("scenes", [])]
    for sh in script.get("shorts", []):
        items.append((f"hook_{sh['id']}", sh.get("hook_narration") or strip_marks(sh.get("hook", ""))))
    return sha1(json.dumps(items, ensure_ascii=False))


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def public_at(d: Path, s: dict) -> datetime | None:
    """Lúc video cuối cùng của tập (dài + mọi Short trong kịch bản) tự công khai trên YouTube, theo published.json
    do upload.py ghi. None nếu chưa upload đủ, có video riêng tư không hẹn giờ, hoặc là tập đánh dấu tay."""
    pub = read_json(d / "published.json") or {}
    if pub.get("manual"):
        return None
    items = [pub.get("long")] + [(pub.get("shorts") or {}).get(str(sh["id"])) for sh in s.get("shorts", [])]
    try:
        times = [datetime.fromisoformat(x["publishAt"]) for x in items if x and x.get("publishAt")]
    except (TypeError, ValueError):
        return None
    if len(times) != len(items) or any(t.tzinfo is None for t in times):
        return None
    return max(times)


def auto_published(d: Path, s: dict) -> dict:
    """scheduled → published khi đã qua giờ hẹn của mọi video (YouTube tự công khai đúng giờ) — chủ kênh khỏi bấm tay."""
    if s.get("status") == SCHEDULED:
        at = public_at(d, s)
        if at and at <= datetime.now(at.tzinfo):
            s["status"] = PUBLISHED
            write_json(d / "script.json", s)
    return s


def summary(d: Path, rate: float, ch: dict | None = None) -> dict:
    s = auto_published(d, read_json(d / "script.json", {}))
    ch = ch or load_channel()
    scenes = s.get("scenes", [])
    timing = read_json(d / "build" / "timing.json")
    todo = sum(1 for sc in scenes if "TODO" in sc.get("narration", ""))
    return {
        "dir": d.name, "slug": s.get("slug", d.name), "title": s.get("title", ""), "status": status_of(s),
        "channel": episode_channel(s),
        "scenes": len(scenes), "shorts": len(s.get("shorts", [])), "todo": todo,
        "style": style_name(ch, s), "style_pinned": bool(s.get("style")),
        "est": round(sum(estimate_seconds(sc.get("narration", ""), rate) for sc in scenes), 1),
        "voice": None if not timing else ("stale" if timing.get("script_hash") != narration_hash(s) else timing.get("backend")),
        "rendered": (d / "output" / "manifest.json").exists(),
        "public_at": (lambda a: a.isoformat() if a else None)(public_at(d, s)) if s.get("status") == SCHEDULED else None,
        "mtime": (d / "script.json").stat().st_mtime,
    }


def detail(d: Path, rate: float) -> dict:
    s = read_json(d / "script.json", {})
    out = d / "output"
    snaps = d / "build" / "snaps"
    timing = read_json(d / "build" / "timing.json") or {}
    files = lambda folder, pat: [  # noqa: E731
        {"path": rel(f), "name": f.name, "mtime": f.stat().st_mtime}
        for f in sorted(folder.glob(pat), key=lambda f: f.name)] if folder.exists() else []
    scene_files = {}
    for sc in s.get("scenes", []):
        f = d / sc.get("file", f"scenes/scene_{sc['id']}.html")
        scene_files[str(sc["id"])] = rel(f) if f.exists() else None
    return {
        "summary": summary(d, rate), "script": s, "styles": settings.style_state()["styles"],
        "durations": {k: v.get("duration") for k, v in (timing.get("items") or {}).items()},
        "videos": files(out, "*.mp4") + files(out / "preview", "*.mp4"),
        "thumbs": files(out, "*.png"),
        "snaps": sorted(files(snaps, "*.png"), key=lambda f: -f["mtime"]),
        "scene_files": scene_files,
        "manifest": read_json(out / "manifest.json"),
        "published": read_json(d / "published.json"),
        "tiktok": read_json(d / "tiktok.json"),
        "cost": costs.episode_cost(costs.load(), d.name),
        "notes": (d / "notes.md").read_text(encoding="utf-8") if (d / "notes.md").exists() else "",
    }


def save_script(d: Path, new: dict) -> None:
    cur = read_json(d / "script.json", {})
    if status_of(cur) not in EDITABLE:
        raise ValueError("Tập đã hẹn đăng/đã đăng — không sửa kịch bản ở đây nữa.")
    if not isinstance(new, dict) or not isinstance(new.get("scenes"), list):
        raise ValueError("Dữ liệu kịch bản không hợp lệ")
    ids = [str(sc.get("id", "")) for sc in new["scenes"]]
    if not all(ids) or len(set(ids)) != len(ids):
        raise ValueError("Mỗi cảnh cần một id riêng, không trùng")
    new["slug"] = cur.get("slug", d.name)
    new["status"] = status_of(cur)      # đổi trạng thái chỉ qua nút Duyệt
    if new["status"] != DRAFT:                    # style khoá từ lúc duyệt: giữ nguyên như trong file
        new.pop("style", None)
        if cur.get("style"):
            new["style"] = cur["style"]
    elif new.get("style") and new["style"] not in styles():
        raise ValueError(f"Không có style '{new['style']}' (thư mục styles/)")
    write_json(d / "script.json", new)


def set_status(d: Path, to: str) -> None:
    s = read_json(d / "script.json", {})
    frm = status_of(s)
    if (frm, to) not in OWNER_TRANSITIONS:
        raise ValueError(f"Không chuyển được từ '{frm}' sang '{to}' trong giao diện")
    if to == APPROVED:
        ins = [sc for sc in s.get("scenes", []) if sc.get("author_insight")]
        if not ins:
            raise ValueError("Cần ít nhất một cảnh '★ Góc nhìn thực tế' (author_insight) trước khi duyệt — tick ô này ở cảnh "
                             "nêu sai lầm hay gặp/mẹo áp dụng, hoặc nhờ Claude viết thêm một cảnh như vậy")
        if any("TODO" in sc.get("narration", "") for sc in s.get("scenes", [])):
            raise ValueError("Còn TODO trong lời đọc — viết xong phần của bạn rồi mới duyệt")
        # ghim style: tập chưa chọn style thì lấy style đang bật (⚙ Cài đặt); từ đây style của tập không đổi theo kênh nữa
        name, _ = style_for(load_channel(ep_channel(d)), s)     # style không có/hỏng → ValueError, không duyệt
        s["style"] = name
    s["status"] = to
    write_json(d / "script.json", s)


def yt_entry(link: str, short: bool, date: str) -> dict:
    """Link/ID YouTube chủ kênh dán vào (có thể trống) → mục trong published.json (giống upload.py)."""
    link = link.strip()
    m = YT_ID_RE.search(link)
    vid = m.group(1) if m else (link if re.fullmatch(r"[\w-]{11}", link) else None)
    if link and not vid:
        raise ValueError(f"Không nhận ra link YouTube: {link}")
    url = (f"https://youtube.com/shorts/{vid}" if short else f"https://youtu.be/{vid}") if vid else None
    return {"id": vid, "url": url, "publishAt": date, "manual": True}


def mark_published(d: Path, data: dict) -> None:
    """Chủ kênh tự upload tay trên YouTube → ghi published.json + status = published.
    data = {"long": {"on": bool, "link": str}, "shorts": {id: {"on", "link"}}, "date": "YYYY-MM-DD"}."""
    s = read_json(d / "script.json", {})
    if status_of(s) not in HAS_VIDEO:
        raise ValueError("Chỉ đánh dấu đã đăng khi tập đã render xong")
    date = str(data.get("date") or datetime.now().strftime("%Y-%m-%d"))
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        raise ValueError("Ngày đăng không hợp lệ (YYYY-MM-DD)") from None
    pub = read_json(d / "published.json", {"long": None, "shorts": {}})
    pub.setdefault("shorts", {})
    lg = data.get("long") or {}
    if lg.get("on"):
        pub["long"] = yt_entry(str(lg.get("link") or ""), False, date)
    elif (pub.get("long") or {}).get("manual"):
        pub["long"] = None
    for sh in s.get("shorts", []):
        sid = str(sh["id"])
        x = (data.get("shorts") or {}).get(sid) or {}
        if x.get("on"):
            pub["shorts"][sid] = yt_entry(str(x.get("link") or ""), True, date)
        elif (pub["shorts"].get(sid) or {}).get("manual"):
            pub["shorts"].pop(sid)
    if not pub.get("long") and not pub["shorts"]:
        raise ValueError("Chọn ít nhất một video đã đăng")
    pub["manual"] = True
    write_json(d / "published.json", pub)
    s["status"] = PUBLISHED
    write_json(d / "script.json", s)


def unmark_published(d: Path) -> None:
    """Bỏ đánh dấu (bấm nhầm) → về rendered. Chỉ áp dụng cho tập đánh dấu tay, không đụng tập /publish đã upload."""
    s = read_json(d / "script.json", {})
    pub = read_json(d / "published.json") or {}
    if s.get("status") != PUBLISHED or not pub.get("manual"):
        raise ValueError("Chỉ bỏ được đánh dấu đã đăng làm tay trong giao diện")
    items = [pub.get("long")] + list((pub.get("shorts") or {}).values())
    if any(x and not x.get("manual") for x in items):
        raise ValueError("Tập có video upload bằng /publish — sửa published.json bằng tay nếu cần")
    (d / "published.json").unlink()
    s["status"] = RENDERED
    write_json(d / "script.json", s)


def publish_plan(d: Path, at: str = "", private: bool = False) -> dict:
    """Kế hoạch đăng (như upload.py --dry-run) cho hộp thoại Đăng — không upload gì. Theo kênh của tập."""
    try:
        ep = upload.resolve_episode(str(d))
        channel = load_channel(ep.channel)
        plan = upload.make_plan(ep, channel, at or None, private)
    except SystemExit:
        raise ValueError("Không lập được kế hoạch đăng — xem cấu hình schedule của kênh (channel.yaml)") from None
    return upload.plan_json(plan, channel)


def unfinished_render(ep: str) -> str | None:
    """Lý do bản render cuối của tập chưa hoàn tất (None = đủ file). Dựa vào file trên đĩa, không dựa vào lời báo của Claude."""
    d = ep_dir(ep)
    script = read_json(d / "script.json", {})
    slug = script.get("slug") or ep
    want = [f"{slug}.mp4"] + [f"{slug}-short-{s['id']}.mp4" for s in script.get("shorts", [])]
    missing = [n for n in want if not (d / "output" / n).exists()]
    if missing:
        return "Claude kết thúc nhưng render chưa xong — thiếu " + ", ".join(missing)
    parts = list((d / "build" / "seg" / "full").rglob("*.part.mp4"))
    if parts:
        return f"Claude kết thúc nhưng render chưa xong — còn {len(parts)} đoạn dở ({parts[0].name})"
    return None
