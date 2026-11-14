"""Nhiều kênh YouTube trong một xưởng: liệt kê, xem cấu hình, tạo kênh mới.

    python tools/channels.py list                                  # các kênh (kênh gốc + channels/<id>/)
    python tools/channels.py show [--channel <id>]                 # cấu hình chính + đường dẫn của kênh đang làm việc
    python tools/channels.py new <id> --name "Tên kênh" [--niche "…"] [--audience "…"] [--persona "…"]

Kênh gốc (`default`) = channel.yaml ở thư mục repo, ideas/, state/schedule.json, .secrets/ — như trước khi có nhiều kênh.
Kênh thêm = channels/<id>/channel.yaml (chỉ ghi phần riêng: tên, ngách, lịch, nguồn ý tưởng, cấu hình đăng; phần còn lại
lấy từ channel.yaml gốc), channels/<id>/ideas/, channels/<id>/state/, token đăng nhập ở .secrets/channels/<id>/.
Mỗi tập ghi kênh của nó trong script.json → "channel" (không ghi = kênh gốc). Mọi lệnh trong tools/ nhận
`--channel <id>`; lệnh nhận tên tập thì tự lấy kênh của tập.
"""
from __future__ import annotations

import argparse
import json

from common import (CHANNEL_ID_RE, CHANNELS, DEFAULT_CHANNEL, ROOT, active_style, channel_episodes, channel_file,
                    channel_list, channel_state, client_secret_file, current_channel, die, ideas_dir, load_channel, ok,
                    secrets_dir, step, styles)


def _s(v) -> str:
    """Giá trị YAML viết tay: chuỗi/danh sách JSON cũng là YAML hợp lệ."""
    return json.dumps(v, ensure_ascii=False)


def create_channel(cid: str, name: str, niche: str = "", audience: str = "", persona: str = "") -> dict:
    """Tạo channels/<id>/channel.yaml + ideas/backlog.md. Trả mục kênh như channel_list(). Lỗi → ValueError."""
    cid = (cid or "").strip().lower()
    name = " ".join((name or "").split())
    if not CHANNEL_ID_RE.match(cid) or cid == DEFAULT_CHANNEL:
        raise ValueError("Mã kênh: chữ thường không dấu, số và dấu gạch ngang, tối đa 40 ký tự, vd thoi-su "
                         f"(không dùng '{DEFAULT_CHANNEL}')")
    if not name:
        raise ValueError("Nhập tên kênh")
    d = CHANNELS / cid
    if (d / "channel.yaml").exists():
        raise ValueError(f"Đã có kênh '{cid}'")
    root = load_channel(DEFAULT_CHANNEL)
    sch, up = root["schedule"], root["upload"]
    style = active_style(root) if active_style(root) in styles() else "so-tay"
    text = f"""# =====================================================================
#  channels/{cid}/channel.yaml — cấu hình riêng của kênh "{name}".
#  Chỉ cần các mục riêng của kênh (channel, schedule, ideas, upload, tiktok). Mục nào không ghi ở đây
#  (video, voice, timing, music, sfx, captions, targets, brand…) lấy từ channel.yaml ở thư mục repo;
#  muốn khác thì chép mục đó vào đây rồi sửa. Xem/kiểm tra: python tools/channels.py show --channel {cid}
# =====================================================================

channel:
  name: {_s(name)}
  niche: {_s(niche or "TODO: kênh nói về gì")}
  audience: {_s(audience or "TODO: ai xem kênh này")}
  language: {_s(root["channel"].get("language") or "vi")}
  voice_persona: {_s(persona or root["channel"].get("voice_persona") or "")}
  watermark: ""
  youtube_id: ""                  # ID kênh YouTube (UC…) — điền để upload.py từ chối đăng nhầm sang kênh khác

# Lịch ra video (giờ theo timezone)
schedule:
  timezone: {_s(sch["timezone"])}
  long: {_s(sch["long"])}
  shorts: {_s(sch["shorts"])}
  min_lead_hours: {_s(sch.get("min_lead_hours", 3))}

# Style + giọng của kênh (đổi trong ⚙ Cài đặt khi đang chọn kênh này)
brand:
  style: {_s(style)}
voice:
  backend: {_s(str(root["voice"].get("backend") or "estimate"))}

# Đề xuất chủ đề (skill /suggest-topics + tools/trends.py --channel {cid})
ideas:
  seeds: []                       # từ khoá gốc của ngách — trends.py suggest hỏi YouTube người xem đang gõ gì quanh chúng
  communities: []                 # nơi quét tin mới/thảo luận của ngách (mỗi dòng một nguồn)
  hot_topics: 3                   # mỗi đợt 10 chủ đề nên có khoảng bao nhiêu chủ đề "thời sự"
  language: {_s(root["ideas"].get("language") or "vi")}
  region: {_s(root["ideas"].get("region") or "VN")}
  quota_per_day: {_s(root["ideas"].get("quota_per_day", 2000))}
  channel_id: ""

# Đăng TikTok (token riêng: python tools/tiktok.py login --channel {cid})
tiktok:
  schedule: {_s((root.get("tiktok") or {}).get("schedule") or ["Tue 18:00", "Thu 18:00", "Sat 18:00", "Sun 18:00"])}
  hashtags: []
  caption_footer: ""

# Upload YouTube (đăng nhập riêng: lần đăng đầu tiên trình duyệt mở ra — chọn đúng kênh này)
upload:
  category_id: {_s(str(up.get("category_id") or "28"))}   # 28 = Science & Technology, 27 = Education, 25 = News & Politics
  default_language: {_s(up.get("default_language") or "vi")}
  made_for_kids: false
  contains_synthetic_media: false
  playlist_id: ""
  hashtags: []
  description_footer: ""
"""
    d.mkdir(parents=True, exist_ok=True)
    (d / "channel.yaml").write_text(text, encoding="utf-8")
    load_channel(cid)       # đọc lại được mới coi là xong
    (d / "ideas").mkdir(exist_ok=True)
    backlog = d / "ideas" / "backlog.md"
    if not backlog.exists():
        backlog.write_text(f"# Backlog ý tưởng — {name}\n\n", encoding="utf-8")
    return next(c for c in channel_list() if c["id"] == cid)


def show(cid: str) -> None:
    ch = load_channel(cid)
    c = ch["channel"]
    rel = lambda p: p.relative_to(ROOT).as_posix()  # noqa: E731
    step(f"Kênh: {c.get('name')}  (mã: {cid})")
    print(f"  Ngách       : {c.get('niche', '')}")
    print(f"  Khán giả    : {c.get('audience', '')}")
    print(f"  Giọng văn   : {c.get('voice_persona', '')}")
    print(f"  Style       : {ch['brand'].get('style')} · giọng đọc: {ch['voice'].get('backend')}")
    print(f"  Lịch đăng   : dài {', '.join(ch['schedule']['long'])} · Shorts {', '.join(ch['schedule']['shorts'])} "
          f"({ch['schedule']['timezone']})")
    print(f"  Từ khoá gốc : {', '.join(ch['ideas'].get('seeds') or []) or '(chưa khai báo)'}")
    step("Đường dẫn")
    print(f"  cấu hình    : {rel(channel_file(cid))}" + ("" if cid == DEFAULT_CHANNEL else "  (+ phần chung trong channel.yaml)"))
    print(f"  ý tưởng     : {rel(ideas_dir(cid))}/  (backlog.md, suggestions.json, topics.json)")
    print(f"  lịch đã hẹn : {rel(channel_state(cid) / 'schedule.json')}")
    print(f"  tập         : episodes/<tập>/ có script.json → \"channel\": \"{cid}\"" + (" (hoặc không ghi)" if cid == DEFAULT_CHANNEL else ""))
    sec = secrets_dir(cid)
    print(f"  đăng nhập   : YouTube {'✓' if (sec / 'token.json').exists() else '✗ chưa'} · "
          f"số liệu {'✓' if (sec / 'token_insights.json').exists() else '✗ chưa'} · "
          f"TikTok {'✓' if (sec / 'tiktok_token.json').exists() else '✗ chưa'} · "
          f"OAuth client {'riêng' if client_secret_file(cid).parent == sec and cid != DEFAULT_CHANNEL else 'dùng chung'}")
    print(f"  số tập      : {len(channel_episodes(cid))}")
    if cid != DEFAULT_CHANNEL:
        print(f"\n  Lệnh cho kênh này: thêm --channel {cid} (lệnh nhận tên tập thì tự biết kênh).")


def main() -> None:
    ap = argparse.ArgumentParser(description="Quản lý nhiều kênh YouTube")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    sub.add_parser("show")
    p = sub.add_parser("new")
    p.add_argument("id", help="mã kênh: chữ thường không dấu + gạch ngang, vd thoi-su")
    p.add_argument("--name", required=True)
    p.add_argument("--niche", default="")
    p.add_argument("--audience", default="")
    p.add_argument("--persona", default="", help="giọng văn (mặc định chép của kênh gốc)")
    a = ap.parse_args()
    if a.cmd == "list":
        cur = current_channel()
        for c in channel_list():
            n = len(channel_episodes(c["id"]))
            print(f"  {'●' if c['id'] == cur else ' '} {c['id']:<16} {c['name']}  · {n} tập · {c['file']}")
        return
    if a.cmd == "show":
        return show(current_channel())
    try:
        c = create_channel(a.id, a.name, a.niche, a.audience, a.persona)
    except ValueError as e:
        die(str(e))
    ok(f"Đã tạo kênh '{c['id']}' — sửa {c['file']} (ngách, từ khoá, lịch, mô tả) rồi chạy: "
       f"python tools/channels.py show --channel {c['id']}")


if __name__ == "__main__":
    main()
