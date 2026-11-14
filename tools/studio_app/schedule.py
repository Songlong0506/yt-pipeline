"""Lịch đăng (📅): video đã đăng / đã hẹn giờ, Short TikTok, khung giờ trống và dự kiến đăng. Chỉ đọc.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from common import channel_episodes, current_channel, load_channel, read_json
from episode_status import APPROVED, DRAFT, RENDERED, status_of
import tiktok
import upload

from . import episodes


CAL_ORDER = {RENDERED: 0, APPROVED: 1, DRAFT: 2}   # thứ tự xếp dự kiến: tập gần xong đi trước


def calendar_data(weeks: int = 12) -> dict:
    """Lịch đăng cho trang 📅: video đã đăng / đã hẹn (published.json), Short TikTok (tiktok.json), khung giờ YouTube
    còn trống trong `weeks` tuần tới, và DỰ KIẾN nếu đăng lần lượt các tập chưa upload (đã render → đã duyệt → nháp)
    vào các khung trống theo đúng cách upload.py chọn giờ. Chỉ đọc — không ghi gì. Của kênh đang chọn."""
    cid = current_channel()
    channel = load_channel(cid)
    sch = channel["schedule"]
    tz = upload.tzinfo(sch["timezone"])
    now = datetime.now(tz)

    def stamp(raw: str | None) -> tuple[datetime | None, str | None, str | None]:
        """→ (thời điểm, ngày YYYY-MM-DD theo giờ kênh, HH:MM hoặc None nếu chỉ có ngày — tập đánh dấu tay)."""
        if not raw:
            return None, None, None
        try:
            t = datetime.fromisoformat(raw)
        except ValueError:
            return None, None, None
        if len(raw) <= 10:   # chỉ có ngày
            t = t.replace(tzinfo=tz)
            return t, raw[:10], None
        t = t.astimezone(tz) if t.tzinfo else t.replace(tzinfo=tz)
        return t, t.strftime("%Y-%m-%d"), t.strftime("%H:%M")

    events, pipeline = [], []
    taken = set(read_json(upload.schedule_file(cid), {"taken": []}).get("taken", []))
    for d in channel_episodes(cid):
        s = episodes.auto_published(d, read_json(d / "script.json", {}))
        status = status_of(s)
        shorts = {str(sh["id"]): sh for sh in s.get("shorts", [])}
        pub = read_json(d / "published.json")
        base = {"ep": d.name, "ep_title": s.get("title") or d.name, "ep_status": status}
        if pub:
            items = [("long", None, pub.get("long"))] + [("short", k, v) for k, v in (pub.get("shorts") or {}).items()]
            for kind, sid, it in items:
                if not it:
                    continue
                t, day, hm = stamp(it.get("publishAt"))
                if not day:
                    continue
                if hm:
                    taken.add(t.isoformat())
                manual = bool(it.get("manual") or pub.get("manual"))
                title = s.get("title") if kind == "long" else (shorts.get(sid) or {}).get("title") or f"Short {sid}"
                events.append({**base, "platform": "yt", "kind": kind, "short": sid, "date": day, "time": hm,
                               "title": title or d.name, "url": it.get("url"), "manual": manual,
                               "state": "published" if manual or t <= now else "scheduled"})
        elif status in CAL_ORDER:
            pipeline.append({**base, "shorts": [[k, v.get("title") or f"Short {k}"] for k, v in shorts.items()],
                             "rendered": (d / "output" / "manifest.json").exists()})
        for sid, e in tiktok.load_state(d)["shorts"].items():
            if e.get("state") == "cancelled":
                continue
            t, day, hm = stamp(e.get("at"))
            if day:
                events.append({**base, "platform": "tt", "kind": "short", "short": sid, "date": day, "time": hm,
                               "title": (shorts.get(sid) or {}).get("title") or f"Short {sid}", "url": None,
                               "manual": False, "state": e.get("state", "queued")})

    # khung trống + dự kiến: mô phỏng upload.make_plan (dài: khung long kế tiếp; Short: các khung shorts sau video dài)
    lead = now + timedelta(hours=float(sch.get("min_lead_hours", 3)))
    horizon = now + timedelta(weeks=weeks)
    sim = set(taken)
    projected = []
    pipeline.sort(key=lambda p: (CAL_ORDER[p["ep_status"]], p["ep"]))
    for p in pipeline:
        slot = upload.next_slots(sch["long"], tz, lead, 1, sim)
        if not slot or slot[0] > horizon:
            break
        sim.add(slot[0].isoformat())
        projected.append({**p, "platform": "yt", "kind": "long", "short": None, "title": p["ep_title"],
                          "date": slot[0].strftime("%Y-%m-%d"), "time": slot[0].strftime("%H:%M"), "state": "projected"})
        for (sid, stitle), ss in zip(p["shorts"], upload.next_slots(sch["shorts"], tz, slot[0], len(p["shorts"]), sim)):
            sim.add(ss.isoformat())
            projected.append({**p, "platform": "yt", "kind": "short", "short": sid, "title": stitle,
                              "date": ss.strftime("%Y-%m-%d"), "time": ss.strftime("%H:%M"), "state": "projected"})
    free = []
    for kind in ("long", "shorts"):
        for t in upload.next_slots(sch[kind], tz, lead, 500, taken):
            if t > horizon:
                break
            free.append({"kind": "long" if kind == "long" else "short", "date": t.strftime("%Y-%m-%d"),
                         "time": t.strftime("%H:%M"), "filled": t.isoformat() in sim})

    # mỗi mức sẵn sàng lấp kín lịch video dài tới đâu (ngày khung dài trống đầu tiên)
    def first_gap(statuses: set[str]) -> str | None:
        sim2 = set(taken)
        for p in pipeline:
            if p["ep_status"] in statuses:
                sim2.update(t.isoformat() for t in upload.next_slots(sch["long"], tz, lead, 1, sim2))
        nxt = upload.next_slots(sch["long"], tz, lead, 1, sim2)
        return nxt[0].isoformat() if nxt else None

    counts = {st: sum(1 for p in pipeline if p["ep_status"] == st) for st in CAL_ORDER}
    return {
        "today": now.strftime("%Y-%m-%d"), "now": now.isoformat(), "timezone": sch["timezone"],
        "weeks": weeks, "schedule": {"long": sch["long"], "shorts": sch["shorts"],
                                     "tiktok": tiktok.settings(channel).get("schedule", [])},
        "min_lead_hours": float(sch.get("min_lead_hours", 3)),
        "events": sorted(events, key=lambda e: (e["date"], e["time"] or "")),
        "projected": projected, "free": sorted(free, key=lambda f: (f["date"], f["time"])),
        "pipeline": pipeline, "counts": counts,
        "shorts_per_long": int((channel.get("targets") or {}).get("shorts_per_long", 2)),
        "gap": {RENDERED: first_gap({RENDERED}), APPROVED: first_gap({RENDERED, APPROVED}),
                DRAFT: first_gap(set(CAL_ORDER))},
    }
