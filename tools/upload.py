"""Bước 3: upload lên YouTube và HẸN GIỜ đăng (video dài + Shorts), kèm thumbnail, phụ đề, chương.

    python tools/upload.py <tập> --dry-run            # xem kế hoạch, KHÔNG upload
    python tools/upload.py <tập>                      # upload thật, tự chọn khung giờ trống kế tiếp
    python tools/upload.py <tập> --at "2026-11-02 19:00"
    python tools/upload.py <tập> --private            # upload ở chế độ riêng tư, không hẹn giờ

Cần: .secrets/client_secret.json (OAuth "Desktop app" từ Google Cloud Console). Xem README.
Chạy lại an toàn: phần nào đã upload (ghi trong published.json) sẽ không upload lần nữa.
"""
from __future__ import annotations

import argparse
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from common import ROOT, STATE, die, fmt_clock, info, load_channel, ok, read_json, resolve_episode, step, warn, write_json

SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.force-ssl"]
SECRETS = ROOT / ".secrets"
DAYS = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}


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
def youtube():
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
    except ImportError:
        die("Thiếu thư viện Google. Chạy: pip install -r requirements.txt")
    secret = SECRETS / "client_secret.json"
    token = SECRETS / "token.json"
    creds = None
    if token.exists():
        creds = Credentials.from_authorized_user_file(str(token), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not secret.exists():
                die(f"Thiếu {secret}. Tạo OAuth client (Desktop app) trong Google Cloud Console rồi tải JSON về đặt vào đây.")
            flow = InstalledAppFlow.from_client_secrets_file(str(secret), SCOPES)
            creds = flow.run_local_server(port=0, prompt="consent")
        SECRETS.mkdir(exist_ok=True)
        token.write_text(creds.to_json(), encoding="utf-8")
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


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


# ===================================================================== chính
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--at", help='giờ đăng video dài, vd "2026-11-02 19:00" (giờ theo channel.yaml)')
    ap.add_argument("--private", action="store_true", help="upload riêng tư, không hẹn giờ")
    ap.add_argument("--no-shorts", action="store_true")
    args = ap.parse_args()

    channel = load_channel()
    ep = resolve_episode(args.episode)
    man = read_json(ep.output / "manifest.json")
    if not man or "long" not in man:
        die("Chưa có output/manifest.json — chạy render.py trước")
    blockers = []
    if man.get("voice_backend") == "estimate":
        blockers.append("Video đang dùng giọng ước lượng (không có tiếng đọc). Tạo giọng thật và render lại trước khi đăng.")
    status = ep.script.get("status", "draft")
    if status not in ("rendered", "scheduled"):
        blockers.append(f"status hiện tại là '{status}'. Chỉ đăng khi status = 'rendered' (đã render và bạn đã xem lại).")
    if blockers and not args.dry_run:
        die("\n".join(blockers))
    for b in blockers:
        warn(b + "  [dry-run: vẫn hiển thị kế hoạch]")

    tz = tzinfo(channel["schedule"]["timezone"])
    state_p = STATE / "schedule.json"
    state = read_json(state_p, {"taken": []})
    taken = set(state["taken"])
    pub_p = ep.path / "published.json"
    pub = read_json(pub_p, {"long": None, "shorts": {}})
    now = datetime.now(tz)
    lead = now + timedelta(hours=float(channel["schedule"].get("min_lead_hours", 3)))

    # ---- kế hoạch
    long_file = ep.output / man["long"]["file"]
    if args.private:
        long_at = None
    elif args.at:
        long_at = datetime.strptime(args.at, "%Y-%m-%d %H:%M").replace(tzinfo=tz)
        if long_at <= now:
            die("Giờ đăng phải ở tương lai")
    else:
        long_at = next_slots(channel["schedule"]["long"], tz, lead, 1, taken)[0]
    shorts = [] if args.no_shorts else ep.shorts()
    short_slots = []
    if shorts and not args.private:
        base = long_at or lead
        short_slots = next_slots(channel["schedule"]["shorts"], tz, base, len(shorts), taken)
    lang = channel["upload"].get("default_language", "vi")

    step("Kế hoạch đăng")
    info(f"Video dài : {ep.script['title']}")
    info(f"            file {long_file.name} ({fmt_clock(man['long']['duration'])})  →  "
         f"{long_at.strftime('%a %d/%m/%Y %H:%M') if long_at else 'riêng tư, chưa hẹn giờ'}"
         + ("   [ĐÃ UPLOAD: " + (pub["long"].get("id") or "đăng tay") + "]" if pub.get("long") else ""))
    for sh, slot in zip(shorts, short_slots or [None] * len(shorts)):
        done = pub["shorts"].get(sh["id"])
        info(f"Short {sh['id']}  : {sh.get('title', '')}  →  {slot.strftime('%a %d/%m/%Y %H:%M') if slot else 'riêng tư'}"
             + (f"   [ĐÃ UPLOAD: {done.get('id') or 'đăng tay'}]" if done else ""))
    info(f"Riêng tư đến giờ đăng · made_for_kids={channel['upload'].get('made_for_kids')} · "
         f"containsSyntheticMedia={channel['upload'].get('contains_synthetic_media')}")
    if args.dry_run:
        print("\n--- Mô tả video dài ---\n" + long_description(ep, channel, man) + "\n-----------------------")
        ok("Dry-run: chưa upload gì.")
        return

    yt = youtube()

    # ---- video dài
    long_url = None
    if pub.get("long"):
        long_url = pub["long"]["url"]
        info(f"Bỏ qua video dài (đã upload: {long_url})")
    else:
        step("Upload video dài")
        body = body_for(ep.script["title"], long_description(ep, channel, man), ep.script.get("tags", []), channel, long_at)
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
    files = {x["id"]: x["file"] for x in man.get("shorts", [])}
    for sh, slot in zip(shorts, short_slots or [None] * len(shorts)):
        if pub["shorts"].get(sh["id"]):
            continue
        f = ep.output / files.get(sh["id"], "_missing")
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
    ep.script["status"] = "scheduled"
    ep.save()
    step("Xong")
    ok("Tất cả ở chế độ riêng tư và sẽ tự công khai đúng giờ đã hẹn. Kiểm tra lại trong YouTube Studio.")


if __name__ == "__main__":
    main()
