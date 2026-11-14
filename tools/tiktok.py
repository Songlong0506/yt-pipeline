"""Đăng Shorts (9:16) lên TikTok — xếp lịch rồi TỰ ĐĂNG khi tới giờ (TikTok Content Posting API, Direct Post).

    python tools/tiktok.py login                          # kết nối tài khoản TikTok (một lần; token tự làm mới)
    python tools/tiktok.py <tập> --dry-run                # xem kế hoạch: Short nào, giờ nào, caption — KHÔNG đăng
    python tools/tiktok.py <tập> --privacy SELF_ONLY      # xếp lịch các Short vào khung giờ TikTok trống kế tiếp
    python tools/tiktok.py <tập> --privacy PUBLIC_TO_EVERYONE --at "2026-11-06 18:00" [--only a] [--no-comment] …
    python tools/tiktok.py <tập> --privacy … --now        # đăng ngay, không chờ khung giờ
    python tools/tiktok.py due                            # đăng mọi Short đã tới giờ (Xưởng video tự gọi mỗi phút)
    python tools/tiktok.py status [<tập>]                 # xem hàng đợi / kết quả
    python tools/tiktok.py cancel <tập> [<id short>]      # bỏ lịch (chỉ Short chưa đăng)

Khác YouTube: API của TikTok KHÔNG có hẹn giờ — gọi là video lên ngay. Vì vậy lệnh `<tập> --privacy …` chỉ XẾP LỊCH
(ghi episodes/<tập>/tiktok.json), còn việc đăng thật do `due` làm khi tới giờ. `due` cần máy đang bật và một trong hai:
Xưởng video đang mở (tự quét mỗi phút), hoặc Task Scheduler/cron chạy `python tools/tiktok.py due` mỗi 5–10 phút.
Máy tắt quá `tiktok.max_late_hours` sau giờ hẹn → Short được dời sang khung giờ trống kế tiếp thay vì đăng dồn.

Quyền riêng tư phải do chủ kênh tự chọn mỗi lần xếp lịch (quy định giao diện của TikTok: không có giá trị mặc định).
App TikTok chưa qua kiểm duyệt (audit) chỉ đăng được SELF_ONLY (riêng tư) và tài khoản phải để riêng tư.

Cần: client key/secret của app trên developers.tiktok.com (sản phẩm Login Kit + Content Posting API, bật Direct Post,
quyền user.info.basic + video.publish) — ghi vào .env: TIKTOK_CLIENT_KEY=…, TIKTOK_CLIENT_SECRET=… Xem README mục 5b.
Chạy lại an toàn: Short đã đăng / đang xử lý không bị đăng lần nữa.
"""
from __future__ import annotations

import argparse
import hashlib
import http.server
import json
import os
import secrets
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path

import upload
from common import (DEFAULT_CHANNEL, EPISODES, STATE, current_channel, die, episode_channel, fmt_clock, info, load_channel, load_env, ok,
                    read_json, refuse_if_agent, resolve_episode, secrets_dir, step, use_channel, warn, write_json)
from episode_status import HAS_VIDEO, status_of

API = os.environ.get("TIKTOK_API_BASE", "https://open.tiktokapis.com").rstrip("/")
AUTH_URL = os.environ.get("TIKTOK_AUTH_URL", "https://www.tiktok.com/v2/auth/authorize/")
SCOPES = "user.info.basic,video.publish"
LOCK_FILE = STATE / "tiktok.lock"       # một khoá cho mọi kênh: `due` đăng lần lượt Short của tất cả các kênh


def token_file(cid: str | None = None) -> Path:
    """Token TikTok của kênh (mặc định: kênh đang làm việc) — mỗi kênh YouTube một tài khoản TikTok riêng."""
    return secrets_dir(cid) / "tiktok_token.json"
PRIVACY = {"PUBLIC_TO_EVERYONE": "Công khai", "MUTUAL_FOLLOW_FRIENDS": "Bạn bè (theo dõi nhau)",
           "FOLLOWER_OF_CREATOR": "Người theo dõi", "SELF_ONLY": "Chỉ mình tôi"}
DONE = ("queued", "posting", "processing", "posted")       # đã có trong hàng đợi / đã đăng → không xếp lại
CHUNK = 10 * 1024 * 1024
MIN_CHUNK = 5 * 1024 * 1024
ERRORS = {   # mã lỗi hay gặp của TikTok → lời giải thích
    "unaudited_client_can_only_post_to_private_accounts":
        "App TikTok chưa qua kiểm duyệt: chỉ đăng được khi tài khoản TikTok để riêng tư và chọn SELF_ONLY. "
        "Gửi app đi kiểm duyệt trên developers.tiktok.com để đăng công khai.",
    "privacy_level_option_mismatch": "Quyền riêng tư đã chọn không còn hợp lệ với tài khoản này — xếp lịch lại.",
    "spam_risk_too_many_posts": "TikTok tạm chặn vì đăng quá nhiều trong ngày — để lịch thưa ra.",
    "spam_risk_user_banned_from_posting": "Tài khoản đang bị TikTok cấm đăng.",
    "reached_active_user_cap": "App đã chạm giới hạn số người dùng/ngày của TikTok — thử lại ngày mai.",
    "rate_limit_exceeded": "Gọi API quá nhanh — sẽ thử lại lần quét sau.",
    "access_token_invalid": "Token TikTok hết hạn — chạy: python tools/tiktok.py login",
    "scope_not_authorized": "Tài khoản chưa cấp quyền video.publish — chạy lại: python tools/tiktok.py login",
}


class TikTokError(RuntimeError):
    def __init__(self, code: str, message: str = ""):
        self.code = code
        super().__init__(ERRORS.get(code) or f"TikTok báo lỗi {code}: {message}".strip(": "))


# ===================================================================== cấu hình
def settings(channel: dict | None = None) -> dict:
    ch = channel or load_channel()
    tk = {"schedule": ["Tue 18:00", "Thu 18:00", "Sat 18:00", "Sun 18:00"], "min_lead_minutes": 10,
          "max_late_hours": 6, "hashtags": None, "caption_footer": "", "is_aigc": True, "cover_ms": 1000,
          "disable_comment": False, "disable_duet": False, "disable_stitch": False,
          "redirect_uri": "http://localhost:8771/callback/"}
    tk.update({k: v for k, v in (ch.get("tiktok") or {}).items() if v is not None})
    if tk["hashtags"] is None:
        tk["hashtags"] = list(ch["upload"].get("hashtags") or [])
    tk["timezone"] = ch["schedule"]["timezone"]
    return tk


def app_keys() -> tuple[str, str]:
    env = load_env()
    key = os.environ.get("TIKTOK_CLIENT_KEY") or env.get("TIKTOK_CLIENT_KEY", "")
    sec = os.environ.get("TIKTOK_CLIENT_SECRET") or env.get("TIKTOK_CLIENT_SECRET", "")
    return key, sec


def connected(cid: str | None = None) -> dict:
    key, sec = app_keys()
    tok = read_json(token_file(cid)) or {}
    return {"has_app": bool(key and sec), "has_token": bool(tok.get("refresh_token")),
            "refresh_expired": bool(tok) and tok.get("refresh_expires_at", 0) < time.time()}


# ===================================================================== HTTP
def http(method: str, url: str, *, json_body=None, form=None, data: bytes | None = None,
         headers: dict | None = None, timeout: int = 60) -> tuple[int, dict]:
    hdr = dict(headers or {})
    if json_body is not None:
        data = json.dumps(json_body).encode("utf-8")
        hdr["Content-Type"] = "application/json; charset=UTF-8"
    elif form is not None:
        data = urllib.parse.urlencode(form).encode("utf-8")
        hdr["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=data, method=method, headers=hdr)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw, code = r.read(), r.status
    except urllib.error.HTTPError as e:
        raw, code = e.read(), e.code
    try:
        return code, json.loads(raw.decode("utf-8") or "{}")
    except (UnicodeDecodeError, json.JSONDecodeError):
        return code, {"raw": raw[:300].decode("utf-8", "replace")}


def api(path: str, body: dict | None = None) -> dict:
    """POST tới Open API kèm token; trả về data, lỗi → TikTokError."""
    code, res = http("POST", API + path, json_body=body or {}, headers={"Authorization": "Bearer " + access_token()})
    err = res.get("error") or {}
    if err.get("code", "ok") != "ok" or code >= 400:
        raise TikTokError(err.get("code") or f"http_{code}", err.get("message") or str(res.get("raw", "")))
    return res.get("data") or {}


# ===================================================================== đăng nhập (OAuth + PKCE)
def save_token(res: dict) -> dict:
    if "access_token" not in res:
        raise TikTokError(res.get("error") or "token_error", res.get("error_description") or json.dumps(res)[:200])
    now = time.time()
    tok = {"access_token": res["access_token"], "refresh_token": res.get("refresh_token"),
           "expires_at": now + float(res.get("expires_in", 86400)) - 120,
           "refresh_expires_at": now + float(res.get("refresh_expires_in", 365 * 86400)) - 3600,
           "open_id": res.get("open_id"), "scope": res.get("scope", "")}
    write_json(token_file(), tok)
    return tok


def login_hint() -> str:
    cid = current_channel()
    return "python tools/tiktok.py login" + ("" if cid == DEFAULT_CHANNEL else f" --channel {cid}")


def access_token() -> str:
    tok = read_json(token_file())
    if not tok or not tok.get("refresh_token"):
        raise TikTokError("not_logged_in", "Chưa kết nối TikTok cho kênh này — chạy: " + login_hint())
    if tok.get("expires_at", 0) > time.time():
        return tok["access_token"]
    if tok.get("refresh_expires_at", 0) < time.time():
        raise TikTokError("access_token_invalid")
    key, sec = app_keys()
    _, res = http("POST", API + "/v2/oauth/token/", form={"client_key": key, "client_secret": sec,
                                                          "grant_type": "refresh_token", "refresh_token": tok["refresh_token"]})
    return save_token(res)["access_token"]


def login() -> None:
    key, sec = app_keys()
    if not key or not sec:
        die("Thiếu TIKTOK_CLIENT_KEY / TIKTOK_CLIENT_SECRET trong .env — tạo app trên developers.tiktok.com (README mục 5b).")
    redirect = settings()["redirect_uri"]
    verifier = secrets.token_urlsafe(48)[:64]
    state = secrets.token_urlsafe(16)
    # Login Kit cho ứng dụng desktop của TikTok: code_challenge = SHA256(code_verifier) dạng HEX (không phải base64url).
    challenge = hashlib.sha256(verifier.encode()).hexdigest()
    url = AUTH_URL + "?" + urllib.parse.urlencode({
        "client_key": key, "scope": SCOPES, "response_type": "code", "redirect_uri": redirect, "state": state,
        "code_challenge": challenge, "code_challenge_method": "S256"})
    u = urllib.parse.urlsplit(redirect)
    got: dict = {}
    if u.hostname in ("localhost", "127.0.0.1") and u.port:
        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                got.update({k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).items()})
                body = "Đã nhận — quay lại cửa sổ dòng lệnh. Có thể đóng tab này.".encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass

        srv = http.server.HTTPServer(("127.0.0.1", u.port), H)
        threading.Thread(target=srv.handle_request, daemon=True).start()
        step(f"Mở trình duyệt để đăng nhập TikTok cho kênh “{load_channel()['channel'].get('name')}” "
             "— đăng nhập đúng tài khoản TikTok của kênh này…")
        print(url)
        webbrowser.open(url)
        for _ in range(600):
            if got:
                break
            time.sleep(0.5)
        srv.server_close()
    else:
        step("Mở link này, đăng nhập TikTok rồi dán lại toàn bộ địa chỉ trang được chuyển tới:")
        print(url)
        webbrowser.open(url)
        back = input("Địa chỉ sau khi cho phép: ").strip()
        got = {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlsplit(back).query).items()}
    if not got.get("code"):
        die(f"Không nhận được mã đăng nhập ({got.get('error') or 'hết thời gian'} {got.get('error_description', '')})")
    if got.get("state") != state:
        die("Sai state — thử lại")
    _, res = http("POST", API + "/v2/oauth/token/", form={
        "client_key": key, "client_secret": sec, "code": got["code"], "grant_type": "authorization_code",
        "redirect_uri": redirect, "code_verifier": verifier})
    tok = save_token(res)
    if "video.publish" not in tok.get("scope", ""):
        warn("Token chưa có quyền video.publish — kiểm tra app đã bật Direct Post và bạn đã tick cho phép.")
    ci = creator_info()
    ok(f"Đã kết nối TikTok: @{ci.get('creator_username')} ({ci.get('creator_nickname')})")


def creator_info() -> dict:
    return api("/v2/post/publish/creator_info/query/")


# ===================================================================== lưu trữ + khoá
@contextmanager
def locked(timeout: float = 120):
    """Khoá liên tiến trình cho mọi thao tác đọc–sửa–ghi tiktok.json (Xưởng video + `due` + dòng lệnh)."""
    STATE.mkdir(exist_ok=True)
    t0 = time.time()
    while True:
        try:
            fd = os.open(str(LOCK_FILE), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            break
        except FileExistsError:
            try:
                if time.time() - LOCK_FILE.stat().st_mtime > 900:      # khoá mồ côi (tiến trình chết)
                    LOCK_FILE.unlink()
                    continue
            except FileNotFoundError:
                continue
            if time.time() - t0 > timeout:
                raise TikTokError("busy", "Đang có tiến trình TikTok khác chạy — thử lại sau") from None
            time.sleep(0.5)
    try:
        yield
    finally:
        try:
            LOCK_FILE.unlink()
        except FileNotFoundError:
            pass


def state_path(d: Path) -> Path:
    return d / "tiktok.json"


def load_state(d: Path) -> dict:
    s = read_json(state_path(d), {}) or {}
    s.setdefault("shorts", {})
    return s


def all_states() -> list[tuple[Path, dict]]:
    """Hàng đợi TikTok của mọi tập, mọi kênh."""
    if not EPISODES.exists():
        return []
    return [(d, load_state(d)) for d in sorted(EPISODES.iterdir()) if state_path(d).exists()]


def channel_of(d: Path) -> str:
    return episode_channel(read_json(d / "script.json", {}) or {})


def taken_slots(cid: str | None = None) -> set[str]:
    """Khung giờ TikTok đã có Short của kênh (mỗi kênh một tài khoản TikTok, lịch riêng)."""
    cid = cid or current_channel()
    return {e["at"] for d, s in all_states() if channel_of(d) == cid
            for e in s["shorts"].values() if e.get("state") in DONE and e.get("at")}


# ===================================================================== kế hoạch
def utf16_len(s: str) -> int:
    return len(s.encode("utf-16-le")) // 2


def caption_for(ep, sh: dict, tk: dict) -> str:
    title = (sh.get("title") or ep.script.get("title", "")).strip()
    desc = (sh.get("description") or "").strip()
    parts = [title, desc if desc and desc != title else "", (tk.get("caption_footer") or "").strip(),
             " ".join(tk.get("hashtags") or [])]
    text = "\n\n".join(p for p in parts if p)
    while utf16_len(text) > 2200:
        text = text[:-1]
    return text


def parse_at(text: str, tz) -> datetime:
    return upload.parse_at(text, tz)


def make_plan(ep, channel, at: str | None = None, only: list[str] | None = None) -> dict:
    """Kế hoạch đăng TikTok — dùng chung cho dòng lệnh (--dry-run / xếp lịch) và hộp thoại của Xưởng video.
    Lỗi không lập được → ValueError; lý do chưa được đăng → plan["blockers"]."""
    tk = settings(channel)
    man = read_json(ep.output / "manifest.json")
    if not man:
        raise ValueError("Chưa có output/manifest.json — chạy render.py trước")
    blockers = []
    if man.get("voice_backend") == "estimate":
        blockers.append("Video đang dùng giọng ước lượng (không có tiếng đọc). Tạo giọng thật và render lại trước khi đăng.")
    status = status_of(ep.script)
    if status not in HAS_VIDEO:
        blockers.append(f"status hiện tại là '{status}'. Chỉ đăng khi tập đã render và bạn đã xem lại.")
    tz = upload.tzinfo(tk["timezone"])
    now = datetime.now(tz)
    st = load_state(ep.path)
    files = {str(x["id"]): x for x in man.get("shorts", [])}
    shorts = [sh for sh in ep.shorts() if not only or str(sh["id"]) in only]
    if not shorts:
        blockers.append("Tập này không có Short nào để đăng TikTok")
    todo = [sh for sh in shorts if (st["shorts"].get(str(sh["id"])) or {}).get("state") not in DONE]
    taken = taken_slots(ep.channel)
    if at:
        first = parse_at(at, tz)
        if first <= now:
            blockers.append("Giờ đăng phải ở tương lai")
        slots = [first] + (upload.next_slots(tk["schedule"], tz, first, len(todo) - 1, taken | {first.isoformat()})
                           if len(todo) > 1 else [])
    else:
        lead = now + timedelta(minutes=float(tk["min_lead_minutes"]))
        slots = upload.next_slots(tk["schedule"], tz, lead, len(todo), taken) if todo else []
    slots += [None] * (len(todo) - len(slots))
    when = {str(sh["id"]): s for sh, s in zip(todo, slots)}
    items = []
    for sh in shorts:
        sid = str(sh["id"])
        mf = files.get(sid) or {}
        f = ep.output / mf["file"] if mf.get("file") else ep.output / "_missing"
        items.append({"id": sid, "title": sh.get("title", ""), "file": f, "duration": mf.get("duration"),
                      "at": when.get(sid), "entry": st["shorts"].get(sid), "caption": caption_for(ep, sh, tk),
                      "missing": not f.exists()})
    if any(it["missing"] and it["id"] in when for it in items):
        blockers.append("Thiếu file Short — chạy lại render.py")
    return {"ep": ep, "tk": tk, "tz": tz, "items": items, "blockers": blockers, "todo": list(when)}


def plan_json(plan: dict, with_creator: bool = True) -> dict:
    """Bản JSON cho hộp thoại TikTok của Xưởng video (kèm thông tin tài khoản nếu đã kết nối)."""
    t = lambda d: d.strftime("%Y-%m-%d %H:%M") if d else None  # noqa: E731
    cid = plan["ep"].channel
    tk, conn = plan["tk"], connected(cid)
    creator, creator_err = None, None
    if with_creator and conn["has_token"]:
        try:
            use_channel(cid)
            creator = creator_info()
        except (TikTokError, OSError, ValueError) as e:
            creator_err = str(e)
    return {"timezone": tk["timezone"], "blockers": plan["blockers"], "todo": plan["todo"],
            "items": [{"id": it["id"], "title": it["title"], "duration": it["duration"], "at": t(it["at"]),
                       "entry": it["entry"], "caption": it["caption"], "missing": it["missing"]} for it in plan["items"]],
            "defaults": {k: tk[k] for k in ("disable_comment", "disable_duet", "disable_stitch", "is_aigc")},
            "schedule": tk["schedule"], "max_late_hours": tk["max_late_hours"],
            "connected": conn, "creator": creator, "creator_error": creator_err, "privacy_labels": PRIVACY,
            "channel": {"id": cid, "name": load_channel(cid)["channel"].get("name") or cid},
            "login_cmd": "python tools/tiktok.py login" + ("" if cid == DEFAULT_CHANNEL else f" --channel {cid}")}


# ===================================================================== xếp lịch
def queue(ep, channel, privacy: str, at: str | None = None, only: list[str] | None = None, now_: bool = False,
          disable_comment: bool | None = None, disable_duet: bool | None = None, disable_stitch: bool | None = None) -> list[str]:
    """Ghi các Short vào hàng đợi (state=queued). Kiểm tra với tài khoản TikTok trước khi ghi."""
    if privacy not in PRIVACY:
        raise ValueError(f"Quyền riêng tư không hợp lệ: {privacy} — chọn một trong {', '.join(PRIVACY)}")
    use_channel(ep.channel)         # token TikTok của đúng kênh của tập
    plan = make_plan(ep, channel, None if now_ else at, only)
    if plan["blockers"]:
        raise ValueError("\n".join(plan["blockers"]))
    if not plan["todo"]:
        raise ValueError("Các Short của tập này đã nằm trong hàng đợi hoặc đã đăng TikTok")
    tk = plan["tk"]
    ci = creator_info()
    opts = ci.get("privacy_level_options") or []
    if opts and privacy not in opts:
        raise ValueError(f"Tài khoản @{ci.get('creator_username')} chỉ cho chọn: {', '.join(opts)}"
                         + (" (app chưa kiểm duyệt → chỉ SELF_ONLY)" if opts == ["SELF_ONLY"] else ""))
    max_d = ci.get("max_video_post_duration_sec")
    for it in plan["items"]:
        if it["id"] in plan["todo"] and max_d and (it["duration"] or 0) > max_d:
            raise ValueError(f"Short {it['id']} dài {it['duration']:.0f}s, tài khoản chỉ cho tối đa {max_d}s")
    pick = lambda v, k, creator_off: True if ci.get(creator_off) else (tk[k] if v is None else bool(v))  # noqa: E731
    now = datetime.now(plan["tz"])
    with locked():
        st = load_state(ep.path)
        done = []
        for it in plan["items"]:
            if it["id"] not in plan["todo"]:
                continue
            at_dt = now if now_ else it["at"]
            if at_dt is None:
                raise ValueError("Không tìm được khung giờ trống — xem tiktok.schedule trong channel.yaml")
            st["shorts"][it["id"]] = {
                "state": "queued", "at": at_dt.isoformat(), "privacy": privacy, "caption": it["caption"],
                "disable_comment": pick(disable_comment, "disable_comment", "comment_disabled"),
                "disable_duet": pick(disable_duet, "disable_duet", "duet_disabled"),
                "disable_stitch": pick(disable_stitch, "disable_stitch", "stitch_disabled"),
                "is_aigc": bool(tk["is_aigc"]), "cover_ms": int(tk["cover_ms"]),
                "file": it["file"].name, "account": ci.get("creator_username"), "queued_at": now.isoformat()}
            done.append(it["id"])
        write_json(state_path(ep.path), st)
    return done


def cancel(d: Path, sid: str | None = None) -> list[str]:
    with locked():
        st = load_state(d)
        out = []
        for k, e in st["shorts"].items():
            if (sid is None or k == sid) and e.get("state") in ("queued", "failed"):
                e["state"] = "cancelled"
                out.append(k)
        write_json(state_path(d), st)
    return out


# ===================================================================== đăng thật
def upload_file(url: str, path: Path) -> None:
    size = path.stat().st_size
    with path.open("rb") as f:
        n = max(1, size // CHUNK) if size >= MIN_CHUNK else 1
        chunk = size if n == 1 else CHUNK
        for i in range(n):
            start = i * chunk
            end = size - 1 if i == n - 1 else start + chunk - 1
            f.seek(start)
            data = f.read(end - start + 1)
            for attempt in range(5):
                code, res = http("PUT", url, data=data, timeout=300, headers={
                    "Content-Type": "video/mp4", "Content-Length": str(len(data)),
                    "Content-Range": f"bytes {start}-{end}/{size}"})
                if code in (200, 201, 206):
                    break
                if code >= 500 and attempt < 4:
                    time.sleep(2 ** (attempt + 1))
                    continue
                raise TikTokError(f"upload_http_{code}", str(res)[:200])
            print(f"\r  ↑ {path.name}: {int((end + 1) * 100 / size)}%", end="", flush=True)
    print()


def init_post(e: dict, path: Path) -> tuple[str, str]:
    size = path.stat().st_size
    n = max(1, size // CHUNK) if size >= MIN_CHUNK else 1
    data = api("/v2/post/publish/video/init/", {
        "post_info": {"title": e["caption"], "privacy_level": e["privacy"],
                      "disable_comment": e["disable_comment"], "disable_duet": e["disable_duet"],
                      "disable_stitch": e["disable_stitch"], "video_cover_timestamp_ms": e.get("cover_ms", 1000),
                      "brand_content_toggle": False, "brand_organic_toggle": False, "is_aigc": e.get("is_aigc", True)},
        "source_info": {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": size if n == 1 else CHUNK,
                        "total_chunk_count": n}})
    return data["publish_id"], data["upload_url"]


def check_status(e: dict) -> None:
    """Hỏi TikTok trạng thái của bài đã gửi; cập nhật e tại chỗ."""
    data = api("/v2/post/publish/status/fetch/", {"publish_id": e["publish_id"]})
    s = data.get("status")
    e["checked_at"] = time.time()
    if s == "PUBLISH_COMPLETE":
        ids = data.get("publicaly_available_post_id") or data.get("publicly_available_post_id") or []
        e["state"] = "posted"
        e["posted_at"] = datetime.now().astimezone().isoformat()
        if ids:
            e["post_id"] = str(ids[0])
            e["url"] = f"https://www.tiktok.com/@{e.get('account') or ''}/video/{ids[0]}"
    elif s == "FAILED":
        e["state"] = "failed"
        e["error"] = ERRORS.get(data.get("fail_reason", "")) or f"TikTok báo lỗi: {data.get('fail_reason')}"
    else:
        e["state"] = "processing"
        e["tiktok_status"] = s


def post_one(d: Path, sid: str, e: dict) -> None:
    """Đăng một Short. Ghi trạng thái sau từng bước để lần chạy sau biết đang ở đâu (không đăng trùng)."""
    path = d / "output" / e["file"]
    if not path.exists():
        raise TikTokError("missing_file", f"Không thấy {path}")
    ci = creator_info()
    opts = ci.get("privacy_level_options") or []
    if opts and e["privacy"] not in opts:
        raise TikTokError("privacy_level_option_mismatch")

    def save():
        st = load_state(d)
        st["shorts"][sid] = e
        write_json(state_path(d), st)

    e["state"] = "posting"
    e["started_at"] = time.time()
    save()
    publish_id, url = init_post(e, path)
    e["publish_id"] = publish_id
    save()
    upload_file(url, path)
    e["state"] = "processing"
    save()
    for _ in range(36):              # chờ TikTok xử lý tối đa ~3 phút; lâu hơn → lần quét sau hỏi tiếp
        time.sleep(5)
        check_status(e)
        if e["state"] != "processing":
            break
    save()


def has_due() -> bool:
    """Có việc cho `due` không (không gọi mạng) — Xưởng video dùng để quyết định có chạy `due` hay không."""
    now = time.time()
    for _, st in all_states():
        for e in st["shorts"].values():
            if e.get("state") == "queued" and datetime.fromisoformat(e["at"]).timestamp() <= now:
                return True
            if e.get("state") == "processing" and now - e.get("checked_at", 0) > 300:
                return True
    return False


def notify(text: str) -> None:
    try:
        import notify as nt
        nt.send(text)
    except Exception as ex:  # noqa: BLE001 — thông báo hỏng không được làm hỏng việc đăng
        warn(f"Không gửi được thông báo: {ex}")


def run_due() -> int:
    """Đăng mọi Short đã tới giờ, của mọi kênh (mỗi tập dùng token TikTok + lịch của kênh nó thuộc). Trả về số lỗi."""
    errors = 0
    with locked(timeout=5):
        for d, st in all_states():
            if not any(e.get("state") in ("queued", "posting", "processing") for e in st["shorts"].values()):
                continue
            try:
                cid = use_channel(channel_of(d))
            except ValueError as ex:
                errors += 1
                warn(f"{d.name}: {ex}")
                continue
            tk = settings(load_channel(cid))
            tz = upload.tzinfo(tk["timezone"])
            for sid, e in list(st["shorts"].items()):
                state = e.get("state")
                try:
                    if state == "processing" and e.get("publish_id"):
                        check_status(e)
                        st["shorts"][sid] = e
                        write_json(state_path(d), st)
                        if e["state"] == "posted":
                            ok(f"{d.name} · Short {sid}: đã lên TikTok {e.get('url', '')}")
                            notify(f"TikTok: đã đăng Short {sid} của {d.name} {e.get('url', '')}")
                        continue
                    if state == "posting":
                        if e.get("publish_id"):              # bị ngắt khi đang tải lên → hỏi TikTok xem ra sao
                            check_status(e)
                            if e["state"] == "processing" and time.time() - e.get("started_at", 0) > 3600:
                                e.update(state="failed", error="Tải lên bị ngắt giữa chừng — kiểm tra trên TikTok rồi xếp lịch lại")
                        elif time.time() - e.get("started_at", 0) > 900:
                            e.update(state="failed", error="Bị ngắt trước khi TikTok nhận bài — kiểm tra trên TikTok rồi xếp lịch lại")
                        st["shorts"][sid] = e
                        write_json(state_path(d), st)
                        continue
                    if state != "queued":
                        continue
                    at = datetime.fromisoformat(e["at"])
                    now = datetime.now(tz)
                    if at > now:
                        continue
                    if now - at > timedelta(hours=float(tk["max_late_hours"])):
                        new = upload.next_slots(tk["schedule"], tz, now + timedelta(minutes=float(tk["min_lead_minutes"])),
                                                1, taken_slots())
                        if new:
                            e["at"] = new[0].isoformat()
                            write_json(state_path(d), st)
                            warn(f"{d.name} · Short {sid}: trễ quá {tk['max_late_hours']} giờ (máy tắt?) → dời sang {new[0]:%d/%m %H:%M}")
                            notify(f"TikTok: Short {sid} của {d.name} bị lỡ giờ, đã dời sang {new[0]:%d/%m %H:%M}")
                            continue
                    step(f"Đăng TikTok: {d.name} · Short {sid} ({PRIVACY.get(e['privacy'], e['privacy'])})")
                    post_one(d, sid, e)
                    st = load_state(d)
                    e = st["shorts"][sid]
                    if e["state"] == "posted":
                        ok(f"Đã đăng: {e.get('url') or '(riêng tư — xem trong app TikTok)'}")
                        notify(f"TikTok: đã đăng Short {sid} của {d.name} {e.get('url', '')}")
                    elif e["state"] == "processing":
                        info("TikTok vẫn đang xử lý — lần quét sau sẽ hỏi lại")
                    else:
                        raise TikTokError("failed", e.get("error", ""))
                except (TikTokError, OSError, KeyError, ValueError) as ex:
                    if isinstance(ex, TikTokError) and ex.code in ("rate_limit_exceeded", "busy"):
                        warn(str(ex))
                        continue
                    errors += 1
                    st = load_state(d)
                    cur = st["shorts"].get(sid) or e
                    if cur.get("state") in ("queued", "posting") and not cur.get("publish_id"):
                        cur.update(state="failed", error=str(ex))
                    else:
                        cur["error"] = str(ex)
                    st["shorts"][sid] = cur
                    write_json(state_path(d), st)
                    warn(f"{d.name} · Short {sid}: {ex}")
                    notify(f"TikTok: KHÔNG đăng được Short {sid} của {d.name} — {ex}")
    return errors


# ===================================================================== dòng lệnh
def print_state(d: Path) -> None:
    st = load_state(d)
    if not st["shorts"]:
        return
    info(d.name)
    for sid, e in st["shorts"].items():
        at = (e.get("at") or "")[:16].replace("T", " ")
        extra = e.get("url") or e.get("error") or ""
        print(f"     Short {sid}: {e.get('state'):<10} {at}  {PRIVACY.get(e.get('privacy'), '')}  {extra}")


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] in ("login", "due", "cancel"):
        refuse_if_agent(f"chạy tiktok.py {sys.argv[1]}")
    if len(sys.argv) > 1 and sys.argv[1] == "login":
        try:
            login()
        except TikTokError as e:
            die(str(e))
        return
    if len(sys.argv) > 1 and sys.argv[1] == "due":
        try:
            n = run_due()
        except TikTokError as e:
            warn(str(e))
            return
        sys.exit(1 if n else 0)
    if len(sys.argv) > 1 and sys.argv[1] == "status":
        for d, _ in all_states():
            if len(sys.argv) < 3 or sys.argv[2] in d.name:
                print_state(d)
        return
    if len(sys.argv) > 1 and sys.argv[1] == "cancel":
        if len(sys.argv) < 3:
            die("Dùng: tiktok.py cancel <tập> [<id short>]")
        ep = resolve_episode(sys.argv[2])
        done = cancel(ep.path, sys.argv[3] if len(sys.argv) > 3 else None)
        ok(f"Đã bỏ lịch: {', '.join(done) or 'không có Short nào đang chờ'}")
        return

    ap = argparse.ArgumentParser(description="Xếp lịch đăng Shorts lên TikTok")
    ap.add_argument("episode")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--privacy", choices=list(PRIVACY), help="bắt buộc khi xếp lịch — chủ kênh tự chọn")
    ap.add_argument("--at", help='giờ đăng Short đầu tiên, vd "2026-11-06 18:00"; các Short sau vào khung giờ kế tiếp')
    ap.add_argument("--now", action="store_true", help="đăng ngay bây giờ")
    ap.add_argument("--only", help="chỉ các Short này, vd a,b")
    ap.add_argument("--no-comment", action="store_true")
    ap.add_argument("--no-duet", action="store_true")
    ap.add_argument("--no-stitch", action="store_true")
    a = ap.parse_args()

    ep = resolve_episode(a.episode)
    channel = load_channel(ep.channel)
    only =[x.strip() for x in a.only.split(",")] if a.only else None
    try:
        plan = make_plan(ep, channel, a.at, only)
    except ValueError as e:
        die(str(e))
    step("Kế hoạch đăng TikTok")
    for it in plan["items"]:
        ent = it["entry"] or {}
        when = "ngay bây giờ" if a.now and it["id"] in plan["todo"] else \
            (it["at"].strftime("%a %d/%m/%Y %H:%M") if it["at"] else "—")
        tag = f"   [{ent.get('state')}{' ' + ent.get('url', '') if ent.get('url') else ''}]" if ent.get("state") in DONE else ""
        dur = f" ({fmt_clock(it['duration'])})" if it["duration"] else ""
        info(f"Short {it['id']}: {it['title']}{dur}  →  {when}{tag}")
    tk = plan["tk"]
    info(f"is_aigc={tk['is_aigc']} · tắt bình luận={tk['disable_comment']} · tắt duet={tk['disable_duet']} · tắt stitch={tk['disable_stitch']}")
    for b in plan["blockers"]:
        warn(b)
    if a.dry_run:
        for it in plan["items"]:
            if it["id"] in plan["todo"]:
                print(f"\n--- Caption Short {it['id']} ---\n{it['caption']}")
        conn = connected()
        if not conn["has_app"]:
            warn("Chưa có TIKTOK_CLIENT_KEY / TIKTOK_CLIENT_SECRET trong .env (README mục 5b)")
        elif not conn["has_token"]:
            warn("Chưa đăng nhập TikTok cho kênh này — chạy: " + login_hint())
        ok("Dry-run: chưa xếp lịch / đăng gì.")
        return
    refuse_if_agent("xếp lịch / đăng TikTok")
    if not a.privacy:
        die("Chọn quyền riêng tư: --privacy " + " | ".join(PRIVACY))
    try:
        ids = queue(ep, channel, a.privacy, a.at, only, a.now,
                    True if a.no_comment else None, True if a.no_duet else None, True if a.no_stitch else None)
    except (ValueError, TikTokError) as e:
        die(str(e))
    ok(f"Đã xếp lịch TikTok: Short {', '.join(ids)}")
    if a.now:
        sys.exit(1 if run_due() else 0)
    info("Tới giờ sẽ tự đăng khi Xưởng video đang mở (hoặc Task Scheduler chạy `python tools/tiktok.py due`).")


if __name__ == "__main__":
    main()
