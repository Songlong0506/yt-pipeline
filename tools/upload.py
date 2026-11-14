"""Bước 3: upload lên YouTube và HẸN GIỜ đăng (video dài + Shorts), kèm thumbnail, phụ đề, chương.

    python tools/upload.py <tập> --dry-run            # xem kế hoạch, KHÔNG upload
    python tools/upload.py <tập>                      # upload thật, tự chọn khung giờ trống kế tiếp
    python tools/upload.py <tập> --at "2026-11-02 19:00"
    python tools/upload.py <tập> --private            # upload ở chế độ riêng tư, không hẹn giờ

Cần: .secrets/client_secret.json (OAuth "Desktop app" từ Google Cloud Console). Xem README.
Nhiều kênh: tập đăng lên kênh ghi trong script.json → "channel". Mỗi kênh một token (.secrets/ cho kênh gốc,
.secrets/channels/<id>/ cho kênh thêm) và một lịch hẹn riêng. Trước khi upload, lệnh hỏi YouTube token đang đăng nhập
kênh nào và từ chối nếu khác channel.youtube_id (hoặc trùng tài khoản đã gắn với kênh khác trong xưởng).
Chạy lại an toàn: phần nào đã upload (ghi trong published.json) sẽ không upload lần nữa.
"""
from __future__ import annotations

import argparse
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from common import (DEFAULT_CHANNEL, channel_ids, channel_state, client_secret_file, die, fmt_clock, info, load_channel,
                    ok, read_json, refuse_if_agent, resolve_episode, secrets_dir, step, warn, write_json)
from episode_status import SCHEDULED, UPLOADABLE, status_of

SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.force-ssl"]
DAYS = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}
ACCOUNT_FILE = "token_channel.json"     # kênh YouTube mà token.json đang đăng nhập (ghi sau mỗi lần upload)


def schedule_file(cid: str | None = None) -> Path:
    """Các khung giờ đã hẹn đăng của kênh."""
    return channel_state(cid) / "schedule.json"


# ===================================================================== lịch
def tzinfo(name: str):
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(name)
    except Exception:
        die(f"Không nạp được múi giờ {name}. Trên Windows chạy: pip install tzdata")


def parse_spec(spec: str) -> tuple[int, int, int]:
    day, hm = spec.strip().split()
    h, m = hm.split(":")
    return DAYS[day[:3].lower()], int(h), int(m)


def next_slots(specs: list[str], tz, after: datetime, count: int, taken: set[str]) -> list[datetime]:
    parsed = [parse_spec(s) for s in specs]
    out = []
    day0 = after.astimezone(tz).date()
    for d in range(0, 120):
        date = day0 + timedelta(days=d)
        for wd, h, m in sorted(parsed, key=lambda x: (x[1], x[2])):
            if date.weekday() != wd:
                continue
            cand = datetime(date.year, date.month, date.day, h, m, tzinfo=tz)
            if cand <= after or cand.isoformat() in taken or any(o == cand for o in out):
                continue
            out.append(cand)
            if len(out) >= count:
                return out
    return out


def rfc3339(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


# ===================================================================== mô tả
def long_description(ep, channel, manifest) -> str:
    s = ep.script
    parts = [s.get("description", "").strip()]
    chs = (manifest.get("long") or {}).get("chapters") or []
    if len(chs) >= 3:
        parts.append("Mục lục:\n" + "\n".join(f"{fmt_clock(c['t'])} {c['title']}" for c in chs))
    srcs = s.get("sources") or []
    if srcs:
        parts.append("Nguồn tham khảo:\n" + "\n".join(f"- {x.get('title', '')}: {x.get('url', '')}" for x in srcs))
    footer = (channel["upload"].get("description_footer") or "").strip()
    if footer:
        parts.append(footer)
    tags = " ".join(channel["upload"].get("hashtags") or [])
    if tags:
        parts.append(tags)
    return "\n\n".join(p for p in parts if p)[:4900]


def short_description(ep, channel, sh, long_url: str | None) -> str:
    parts = [sh.get("description") or ep.script.get("description", "").split("\n")[0]]
    if long_url:
        parts.append(f"Xem bản đầy đủ: {long_url}")
    tags = " ".join((channel["upload"].get("hashtags") or []) + ["#shorts"])
    parts.append(tags)
    return "\n\n".join(p for p in parts if p)[:4900]


def body_for(title, desc, tags, channel, publish_at: datetime | None) -> dict:
    up = channel["upload"]
    lang = up.get("default_language", "vi")
    status = {"privacyStatus": "private", "selfDeclaredMadeForKids": bool(up.get("made_for_kids", False)),
              "containsSyntheticMedia": bool(up.get("contains_synthetic_media", False)), "embeddable": True,
              "license": "youtube"}
    if publish_at:
        status["publishAt"] = rfc3339(publish_at)
    return {"snippet": {"title": title[:100], "description": desc, "tags": tags, "categoryId": str(up.get("category_id", "28")),
                        "defaultLanguage": lang, "defaultAudioLanguage": lang},
            "status": status}


# ===================================================================== YouTube API
def youtube(cid: str | None = None):
    try:
        from google.auth.exceptions import RefreshError
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
    except ImportError:
        die("Thiếu thư viện Google. Chạy: pip install -r requirements.txt")
    sec = secrets_dir(cid)
    secret = client_secret_file(cid)
    token = sec / "token.json"
    creds = None
    if token.exists():
        creds = Credentials.from_authorized_user_file(str(token), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except RefreshError as e:
                # Refresh token hết hạn/bị thu hồi (app OAuth ở chế độ Testing: Google huỷ sau 7 ngày)
                print(f"⚠ Token YouTube không dùng được nữa ({e.args[0] if e.args else e}). "
                      "Xoá token cũ — trình duyệt sẽ mở để đăng nhập lại.", flush=True)
                token.unlink(missing_ok=True)
                creds = None
        if not creds or not creds.valid:
            if not secret.exists():
                die(f"Thiếu {secret}. Tạo OAuth client (Desktop app) trong Google Cloud Console rồi tải JSON về đặt vào đây.")
            name = load_channel(cid)["channel"].get("name") or cid
            print(f"▸ Trình duyệt sẽ mở để đăng nhập YouTube cho kênh “{name}”. Nếu tài khoản Google có nhiều kênh, "
                  "chọn ĐÚNG kênh này ở bước chọn kênh.", flush=True)
            (sec / ACCOUNT_FILE).unlink(missing_ok=True)       # đăng nhập mới có thể là kênh khác → xác nhận lại
            flow = InstalledAppFlow.from_client_secrets_file(str(secret), SCOPES)
            creds = flow.run_local_server(port=0, prompt="consent")
        sec.mkdir(parents=True, exist_ok=True)
        token.write_text(creds.to_json(), encoding="utf-8")
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def account_of(cid: str | None = None) -> dict | None:
    """Kênh YouTube mà token của kênh này đã đăng nhập lần gần nhất ({id, title}) — không gọi mạng."""
    return read_json(secrets_dir(cid) / ACCOUNT_FILE)


def verify_account(yt, cid: str, channel: dict) -> dict:
    """Hỏi YouTube token đang đăng nhập kênh nào (1 đơn vị hạn mức). Dừng nếu không khớp channel.youtube_id, hoặc trùng
    tài khoản YouTube đã gắn với kênh khác trong xưởng — để không bao giờ đăng nhầm kênh. Xưởng có nhiều kênh mà kênh này
    vừa đăng nhập lần đầu (chưa khai youtube_id): chỉ ghi nhận rồi dừng (mã 4), chủ kênh xem đúng kênh rồi đăng lại."""
    items = yt.channels().list(part="snippet", mine=True).execute().get("items") or []
    if not items:
        die("Tài khoản vừa đăng nhập chưa có kênh YouTube. Xoá token rồi đăng nhập lại và chọn đúng kênh: "
            f"{(secrets_dir(cid) / 'token.json').as_posix()}")
    acc = {"id": items[0]["id"], "title": items[0]["snippet"].get("title", "")}
    name = channel["channel"].get("name") or cid
    want = str(channel["channel"].get("youtube_id") or "").strip()
    relogin = f"Xoá {(secrets_dir(cid) / 'token.json').as_posix()} rồi chạy lại để đăng nhập đúng kênh."
    if want and acc["id"] != want:
        die(f"Token đang đăng nhập kênh YouTube “{acc['title']}” ({acc['id']}), nhưng kênh “{name}” khai báo "
            f"channel.youtube_id = {want}. Không upload. {relogin}")
    for other in channel_ids():
        if other != cid and (account_of(other) or {}).get("id") == acc["id"]:
            die(f"Token của kênh “{name}” đang đăng nhập cùng kênh YouTube “{acc['title']}” với kênh '{other}' trong xưởng. "
                f"Không upload để tránh đăng nhầm. {relogin}")
    first = account_of(cid) is None
    write_json(secrets_dir(cid) / ACCOUNT_FILE, acc)
    if first and not want and len(channel_ids()) > 1:
        # xưởng có nhiều kênh mà kênh này chưa từng gắn với kênh YouTube nào: lần đầu chỉ ghi nhận, chưa upload —
        # chủ kênh xem đúng kênh rồi bấm đăng lại (lần sau đi thẳng)
        die(f"Kênh “{name}” vừa được gắn với kênh YouTube “{acc['title']}” ({acc['id']}). Chưa upload gì. "
            f"Đúng kênh thì bấm đăng lại; sai thì {relogin[0].lower() + relogin[1:]}", 4)
    ok(f"Đăng lên kênh YouTube: {acc['title']} ({acc['id']})")
    if not want:
        info(f"Mẹo: ghi channel.youtube_id: \"{acc['id']}\" vào cấu hình kênh để chặn hẳn việc đăng nhầm kênh.")
    return acc


def upload_video(yt, path: Path, body: dict) -> str:
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload

    media = MediaFileUpload(str(path), chunksize=8 * 1024 * 1024, resumable=True, mimetype="video/mp4")
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp, retries = None, 0
    while resp is None:
        try:
            status, resp = req.next_chunk()
            if status:
                print(f"\r  ↑ {path.name}: {int(status.progress() * 100)}%", end="", flush=True)
        except HttpError as e:
            if e.resp.status in (500, 502, 503, 504) and retries < 6:
                retries += 1
                time.sleep(2 ** retries)
                continue
            raise
    print()
    return resp["id"]


def set_thumbnail(yt, vid: str, png: Path) -> None:
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload
    try:
        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(png), mimetype="image/png")).execute()
        ok("Đã đặt thumbnail")
    except HttpError as e:
        warn(f"Không đặt được thumbnail ({e.resp.status}). Kênh cần bật tính năng thumbnail tuỳ chỉnh (xác minh số điện thoại).")


def upload_captions(yt, vid: str, srt: Path, lang: str) -> None:
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload
    try:
        yt.captions().insert(part="snippet", body={"snippet": {"videoId": vid, "language": lang, "name": "Tiếng Việt", "isDraft": False}},
                             media_body=MediaFileUpload(str(srt), mimetype="application/octet-stream")).execute()
        ok("Đã upload phụ đề")
    except HttpError as e:
        warn(f"Không upload được phụ đề ({e.resp.status}) — có thể tải file .srt lên tay trong YouTube Studio")


def add_to_playlist(yt, vid: str, playlist: str) -> None:
    from googleapiclient.errors import HttpError
    try:
        yt.playlistItems().insert(part="snippet", body={"snippet": {"playlistId": playlist,
                                                                    "resourceId": {"kind": "youtube#video", "videoId": vid}}}).execute()
        ok("Đã thêm vào playlist")
    except HttpError as e:
        warn(f"Không thêm được vào playlist ({e.resp.status})")


# ===================================================================== kế hoạch
def parse_at(text: str, tz) -> datetime:
    """'2026-11-06 19:00' hoặc '2026-11-06T19:00' (ô chọn giờ của trình duyệt) → giờ theo múi giờ kênh."""
    try:
        return datetime.strptime(text.strip().replace("T", " ")[:16], "%Y-%m-%d %H:%M").replace(tzinfo=tz)
    except ValueError:
        raise ValueError(f'Giờ đăng không hợp lệ: "{text}" — dạng đúng: "2026-11-06 19:00"') from None


def make_plan(ep, channel, at: str | None = None, private: bool = False, no_shorts: bool = False) -> dict:
    """Kế hoạch đăng một tập — dùng chung cho dòng lệnh (--dry-run / upload thật) và nút Đăng của Xưởng video.
    Lỗi không lập được kế hoạch → ValueError; lý do chưa được đăng → plan["blockers"]."""
    man = read_json(ep.output / "manifest.json")
    if not man or "long" not in man:
        raise ValueError("Chưa có output/manifest.json — chạy render.py trước")
    blockers = []
    if man.get("voice_backend") == "estimate":
        blockers.append("Video đang dùng giọng ước lượng (không có tiếng đọc). Tạo giọng thật và render lại trước khi đăng.")
    status = status_of(ep.script)
    if status not in UPLOADABLE:
        blockers.append(f"status hiện tại là '{status}'. Chỉ đăng khi status = 'rendered' (đã render và bạn đã xem lại).")

    tz = tzinfo(channel["schedule"]["timezone"])
    taken = set(read_json(schedule_file(ep.channel), {"taken": []})["taken"])
    pub = read_json(ep.path / "published.json", {"long": None, "shorts": {}})
    pub.setdefault("shorts", {})
    now = datetime.now(tz)
    lead = now + timedelta(hours=float(channel["schedule"].get("min_lead_hours", 3)))

    if private:
        long_at = None
    elif at:
        long_at = parse_at(at, tz)
        if long_at <= now:
            blockers.append("Giờ đăng phải ở tương lai")
    else:
        long_at = next_slots(channel["schedule"]["long"], tz, lead, 1, taken)[0]
    shorts = [] if no_shorts else ep.shorts()
    short_slots: list = [None] * len(shorts)
    if shorts and not private:
        short_slots = next_slots(channel["schedule"]["shorts"], tz, long_at or lead, len(shorts), taken)
        short_slots += [None] * (len(shorts) - len(short_slots))
    files = {x["id"]: x["file"] for x in man.get("shorts", [])}
    return {"ep": ep, "man": man, "tz": tz, "taken": taken, "pub": pub, "blockers": blockers,
            "long": {"title": ep.script["title"], "file": ep.output / man["long"]["file"],
                     "duration": man["long"]["duration"], "at": long_at, "done": pub.get("long")},
            "shorts": [{"sh": sh, "id": sh["id"], "title": sh.get("title", ""), "at": slot,
                        "file": ep.output / files.get(sh["id"], "_missing"), "done": pub["shorts"].get(sh["id"])}
                       for sh, slot in zip(shorts, short_slots)],
            "description": long_description(ep, channel, man)}


def plan_json(plan: dict, channel) -> dict:
    """Bản JSON của kế hoạch cho giao diện (giờ theo múi giờ kênh, dạng 'YYYY-MM-DD HH:MM')."""
    t = lambda d: d.strftime("%Y-%m-%d %H:%M") if d else None  # noqa: E731
    up = channel["upload"]
    lg = plan["long"]
    return {
        "timezone": channel["schedule"]["timezone"], "blockers": plan["blockers"],
        "long": {"title": lg["title"], "file": lg["file"].name, "duration": lg["duration"], "at": t(lg["at"]),
                 "done": lg["done"]},
        "shorts": [{"id": s["id"], "title": s["title"], "at": t(s["at"]), "done": s["done"],
                    "missing": not s["file"].exists()} for s in plan["shorts"]],
        "description": plan["description"],
        "flags": {"made_for_kids": bool(up.get("made_for_kids", False)),
                  "contains_synthetic_media": bool(up.get("contains_synthetic_media", False)),
                  "playlist_id": up.get("playlist_id") or ""},
        "thumbnail": any(plan["ep"].output.glob(f"{plan['ep'].slug}-thumb.png")),
        "has_secret": client_secret_file(plan["ep"].channel).exists(),
        "has_token": (secrets_dir(plan["ep"].channel) / "token.json").exists(),
        "channel": {"id": plan["ep"].channel, "name": channel["channel"].get("name") or plan["ep"].channel,
                    "youtube_id": channel["channel"].get("youtube_id") or "", "account": account_of(plan["ep"].channel),
                    "multi": len(channel_ids()) > 1},
        "nothing_left": bool(lg["done"]) and all(s["done"] for s in plan["shorts"]),
    }


# ===================================================================== chính
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--at", help='giờ đăng video dài, vd "2026-11-02 19:00" (giờ theo channel.yaml)')
    ap.add_argument("--private", action="store_true", help="upload riêng tư, không hẹn giờ")
    ap.add_argument("--no-shorts", action="store_true")
    args = ap.parse_args()

    ep = resolve_episode(args.episode)
    channel = load_channel(ep.channel)
    try:
        plan = make_plan(ep, channel, args.at, args.private, args.no_shorts)
    except ValueError as e:
        die(str(e))
    if plan["blockers"] and not args.dry_run:
        die("\n".join(plan["blockers"]))
    for b in plan["blockers"]:
        warn(b + "  [dry-run: vẫn hiển thị kế hoạch]")
    man, taken, pub = plan["man"], plan["taken"], plan["pub"]
    state_p = schedule_file(ep.channel)
    state = read_json(state_p, {"taken": []})
    pub_p = ep.path / "published.json"
    long_file, long_at = plan["long"]["file"], plan["long"]["at"]
    lang = channel["upload"].get("default_language", "vi")

    step("Kế hoạch đăng")
    acc = account_of(ep.channel)
    info(f"Kênh      : {channel['channel'].get('name') or ep.channel}" + (f" (mã {ep.channel})" if ep.channel != DEFAULT_CHANNEL else "")
         + (f" → YouTube “{acc['title']}”" if acc else " → YouTube: chưa biết (kiểm tra khi đăng)"))
    info(f"Video dài : {ep.script['title']}")
    info(f"            file {long_file.name} ({fmt_clock(man['long']['duration'])})  →  "
         f"{long_at.strftime('%a %d/%m/%Y %H:%M') if long_at else 'riêng tư, chưa hẹn giờ'}"
         + ("   [ĐÃ UPLOAD: " + (pub["long"].get("id") or "đăng tay") + "]" if pub.get("long") else ""))
    for s in plan["shorts"]:
        done, slot = s["done"], s["at"]
        info(f"Short {s['id']}  : {s['title']}  →  {slot.strftime('%a %d/%m/%Y %H:%M') if slot else 'riêng tư'}"
             + (f"   [ĐÃ UPLOAD: {done.get('id') or 'đăng tay'}]" if done else ""))
    info(f"Riêng tư đến giờ đăng · made_for_kids={channel['upload'].get('made_for_kids')} · "
         f"containsSyntheticMedia={channel['upload'].get('contains_synthetic_media')}")
    if args.dry_run:
        print("\n--- Mô tả video dài ---\n" + plan["description"] + "\n-----------------------")
        ok("Dry-run: chưa upload gì.")
        return

    refuse_if_agent("upload lên YouTube")
    yt = youtube(ep.channel)
    verify_account(yt, ep.channel, channel)

    # ---- video dài
    long_url = None
    if pub.get("long"):
        long_url = pub["long"]["url"]
        info(f"Bỏ qua video dài (đã upload: {long_url})")
    else:
        step("Upload video dài")
        body = body_for(ep.script["title"], plan["description"], ep.script.get("tags", []), channel, long_at)
        vid = upload_video(yt, long_file, body)
        long_url = f"https://youtu.be/{vid}"
        pub["long"] = {"id": vid, "url": long_url, "publishAt": long_at.isoformat() if long_at else None}
        write_json(pub_p, pub)
        if long_at:
            taken.add(long_at.isoformat())
        ok(f"Đã upload: {long_url}")
        thumbs = sorted(ep.output.glob(f"{ep.slug}-thumb.png"))
        if thumbs:
            set_thumbnail(yt, vid, thumbs[0])
        srt = ep.output / (man["long"].get("srt") or "")
        if srt.is_file():
            upload_captions(yt, vid, srt, lang)
        if channel["upload"].get("playlist_id"):
            add_to_playlist(yt, vid, channel["upload"]["playlist_id"])

    # ---- Shorts
    for s in plan["shorts"]:
        sh, slot, f = s["sh"], s["at"], s["file"]
        if pub["shorts"].get(sh["id"]):
            continue
        if not f.exists():
            warn(f"Thiếu file Short {sh['id']} — bỏ qua")
            continue
        step(f"Upload Short {sh['id']}")
        body = body_for(sh.get("title") or ep.script["title"], short_description(ep, channel, sh, long_url),
                        ep.script.get("tags", []), channel, slot)
        vid = upload_video(yt, f, body)
        pub["shorts"][sh["id"]] = {"id": vid, "url": f"https://youtube.com/shorts/{vid}", "publishAt": slot.isoformat() if slot else None}
        write_json(pub_p, pub)
        if slot:
            taken.add(slot.isoformat())
        ok(f"Đã upload Short {sh['id']}: https://youtube.com/shorts/{vid}")

    state["taken"] = sorted(taken)
    write_json(state_p, state)
    ep.script["status"] = SCHEDULED
    ep.save()
    step("Xong")
    ok("Tất cả ở chế độ riêng tư và sẽ tự công khai đúng giờ đã hẹn. Kiểm tra lại trong YouTube Studio.")


if __name__ == "__main__":
    main()
