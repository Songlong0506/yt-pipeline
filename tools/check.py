"""Kiểm tra script.json và các file cảnh trước khi render/đăng.

    python tools/check.py <tập>                 # tự chọn mức kiểm tra theo status
    python tools/check.py <tập> --stage draft   # draft | video | publish

Thoát với mã 1 nếu có LỖI (cảnh báo thì không).
"""
from __future__ import annotations

import argparse
import re
import sys

from common import (ROOT, THEMES, active_style, cue_names, estimate_seconds, info, load_channel, ok, read_json,
                    resolve_episode, step, style_for, styles, voice_profile, warn)
from episode_status import APPROVED, DRAFT, PUBLISHED, RENDERED, SCHEDULED, STATUSES, status_of
from pronounce import unspoken
from render import TRANSITIONS

CUE_USE_RE = re.compile(r"V\.cue\(\s*['\"]([A-Za-z0-9_\-]+)['\"]")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--stage", choices=["draft", "video", "publish"])
    args = ap.parse_args()
    ep = resolve_episode(args.episode)
    channel = load_channel()        # cấu hình kênh của tập (resolve_episode đặt kênh làm việc)
    s = ep.script
    errors: list[str] = []
    warns: list[str] = []
    E = errors.append
    W = warns.append

    status = status_of(s)
    stage = args.stage or {DRAFT: "draft", APPROVED: "video", RENDERED: "publish",
                           SCHEDULED: "publish", PUBLISHED: "publish"}.get(status, "draft")
    step(f"Kiểm tra {ep.slug}  ·  status = {status}  ·  mức = {stage}")

    # ---------------- thông tin chung
    if status not in STATUSES:
        E(f"status '{status}' không hợp lệ (chọn: {', '.join(STATUSES)})")
    title = s.get("title", "")
    if not title:
        E("Thiếu title")
    elif len(title) > 100:
        E(f"title dài {len(title)} ký tự (YouTube tối đa 100)")
    elif len(title) > 70:
        W(f"title dài {len(title)} ký tự — trên điện thoại sẽ bị cắt sau ~70")
    desc = s.get("description", "")
    if len(desc) > 4000:
        E("description quá dài (chừa chỗ cho chương + nguồn; YouTube tối đa 5000)")
    tags = s.get("tags", [])
    if sum(len(t) + 1 for t in tags) > 480:
        E("Tổng độ dài tags vượt ~500 ký tự")
    if not s.get("sources"):
        (E if stage != "draft" else W)("Chưa có 'sources' (nguồn tham khảo) — bắt buộc trước khi làm video")
    if not s.get("thumbnail"):
        W("Chưa có 'thumbnail'")
    if s.get("theme") and s["theme"] not in THEMES:
        E(f"theme '{s['theme']}' không hợp lệ (chọn: {', '.join(THEMES)})")
    try:
        sname, scfg = style_for(channel, s)
        rel = lambda p: p.relative_to(ROOT).as_posix()  # noqa: E731
        pin = ("" if s.get("style") else " — chưa ghim: theo style đang bật, ghim khi duyệt" if status == DRAFT
               else " — chưa ghim: tập làm trước khi có style, dùng style gốc")
        info(f"Style: {sname} ({scfg['label']}){pin}"
             f" · quy tắc hình ảnh: {rel(scfg['guide'])} · mẫu cảnh: {rel(scfg['templates']['scene'])}")
    except ValueError as e:
        E(f"{e} — sửa \"style\" trong script.json")
    if active_style(channel) not in styles():
        W(f"channel.yaml → brand.style = '{active_style(channel)}' không có trong styles/ — tập mới sẽ không dựng được")
    for sc in s.get("scenes", []):
        if sc.get("transition") and sc["transition"] not in TRANSITIONS:
            E(f"Cảnh {sc.get('id')}: transition '{sc['transition']}' không hợp lệ (chọn: {', '.join(TRANSITIONS)})")

    # ---------------- cảnh
    scenes = s.get("scenes", [])
    if not scenes:
        E("Chưa có cảnh nào")
    ids = [str(x.get("id")) for x in scenes]
    if len(ids) != len(set(ids)):
        E("Trùng id cảnh")
    rate = float(channel["voice"].get("estimate_rate", 4.2))
    total = 0.0
    has_insight = False
    for sc in scenes:
        sid = str(sc.get("id"))
        nar = sc.get("narration", "")
        if not nar.strip():
            E(f"Cảnh {sid}: thiếu narration")
        if "[[" in nar and not re.search(r"\[\[[A-Za-z0-9_\-]+\]\]", nar):
            E(f"Cảnh {sid}: cú pháp cue sai — dùng [[ten_cue]] (chữ, số, _ hoặc -)")
        names = cue_names(nar)
        if len(names) != len(set(names)):
            E(f"Cảnh {sid}: trùng tên cue")
        if not sc.get("visual"):
            W(f"Cảnh {sid}: chưa mô tả 'visual'")
        if sc.get("author_insight"):
            has_insight = True
            if re.search(r"TODO|\?\?\?", nar) and stage != "draft":
                E(f"Cảnh {sid}: phần góc nhìn thực tế còn TODO — cần viết xong đoạn này")
        sec = estimate_seconds(nar, rate)
        total += sec
        if sec > 40:
            W(f"Cảnh {sid}: lời đọc ~{sec:.0f}s — nên tách thành 2 cảnh (mỗi cảnh ≤ 30s cho hình ảnh thay đổi đều)")
        if stage in ("video", "publish"):
            f = ep.scene_file(sc)
            if not f.exists():
                (E if stage == "publish" else W)(f"Cảnh {sid}: chưa có file {f.relative_to(ROOT)}")
            else:
                html = f.read_text(encoding="utf-8")
                used = set(CUE_USE_RE.findall(html))
                missing = used - set(names)
                if missing:
                    E(f"Cảnh {sid}: HTML dùng cue {sorted(missing)} nhưng lời đọc không có")
                if "templates/lib.js" not in html:
                    E(f"Cảnh {sid}: HTML chưa nạp templates/lib.js")
                if re.search(r"requestAnimationFrame|setTimeout|setInterval|Date\.now|Math\.random\(", html):
                    E(f"Cảnh {sid}: dùng hàm không tất định (setTimeout/rAF/Date.now/Math.random) — dùng V.t / V.rand")
                if re.search(r"@keyframes|transition\s*:", html):
                    W(f"Cảnh {sid}: có CSS animation/transition — sẽ bị vô hiệu hoá khi render")
                if re.search(r"""(?:src|href)\s*=\s*["']https?://|url\(\s*["']?https?://|@import\s+["']?https?://|fetch\(\s*["']https?://""", html):
                    W(f"Cảnh {sid}: tải tài nguyên từ internet — nên đặt file vào assets/ để render ổn định")
    if not has_insight:
        (W if stage == "draft" else E)("Chưa có cảnh author_insight (góc nhìn thực tế: sai lầm hay gặp, mẹo, trải nghiệm) — "
                                      "đây là thứ giúp kênh không bị coi là nội dung sản xuất hàng loạt")
    lo, hi = channel["targets"]["long_minutes"]
    m = total / 60
    if m < lo * 0.8 or m > hi * 1.25:
        W(f"Độ dài ước tính {m:.1f} phút — mục tiêu {lo}–{hi} phút")
    info(f"Độ dài ước tính (theo lời đọc): {int(total // 60)}:{int(total % 60):02d}")

    # ---------------- phát âm (chỉ khi giọng là TTS — giọng thu âm thật thì người đọc tự biết đọc)
    try:
        engine = voice_profile(channel, None, ep.script)[1]["engine"]
    except ValueError as e:
        E(str(e))
        engine = "estimate"
    if engine not in ("estimate", "recorded"):
        for w, where in sorted(unspoken(ep, channel).items(), key=lambda x: x[0].lower()):
            W(f"Từ tiếng Anh “{w}” có thể bị đọc sai (cảnh {', '.join(sorted(set(where)))}) — xem: "
              f'python tools/pronounce.py scan {ep.path.name} · nghe thử: pronounce.py try "{w}" "cách 1" "cách 2"')

    # ---------------- chương
    chapters = []
    for sc in scenes:
        c = sc.get("chapter")
        if c and (not chapters or chapters[-1] != c):
            chapters.append(c)
    if len(chapters) < 3:
        W("Ít hơn 3 chương — YouTube cần ≥ 3 chương để hiện mục lục (đặt 'chapter' cho cảnh đầu mỗi phần)")

    # ---------------- Shorts
    shorts = s.get("shorts", [])
    if not shorts:
        W("Chưa có Shorts nào")
    slo, shi = channel["targets"]["short_seconds"]
    for sh in shorts:
        sid = sh.get("id")
        if not sid or not re.fullmatch(r"[a-z0-9]+", str(sid)):
            E(f"Short '{sid}': id chỉ gồm chữ thường/số (vd 'a', 'b')")
        if not sh.get("hook"):
            E(f"Short {sid}: thiếu 'hook' (câu mở đầu hiện trên thẻ đầu tiên)")
        if not sh.get("title"):
            W(f"Short {sid}: thiếu 'title'")
        sec = estimate_seconds(sh.get("hook_narration") or sh.get("hook", ""), rate) + 1.0
        for x in sh.get("scenes", []):
            if str(x) not in ids:
                E(f"Short {sid}: cảnh {x} không tồn tại")
            else:
                sec += estimate_seconds(next(c for c in scenes if str(c["id"]) == str(x)).get("narration", ""), rate) + 1.0
        if sec > 180:
            E(f"Short {sid}: ước tính {sec:.0f}s — quá 3 phút, YouTube không coi là Shorts")
        elif sec > shi:
            W(f"Short {sid}: ước tính {sec:.0f}s — dài hơn mục tiêu {shi}s")

    # ---------------- sau khi render
    if stage == "publish":
        man = read_json(ep.output / "manifest.json")
        if not man or not (ep.output / man.get("long", {}).get("file", "_")).exists():
            E("Chưa có video đã render (output/manifest.json) — chạy render.py")
        elif man.get("voice_backend") == "estimate":
            E("Video đang dùng giọng ước lượng (không có tiếng) — tạo giọng thật rồi render lại trước khi đăng")
        if not list(ep.output.glob("*-thumb.png")):
            W("Chưa có thumbnail — chạy thumb.py")

    print()
    for w in warns:
        warn(w)
    for e in errors:
        print(f"  ✗ {e}")
    if errors:
        print(f"\n✗ {len(errors)} lỗi, {len(warns)} cảnh báo")
        sys.exit(1)
    ok(f"Không có lỗi ({len(warns)} cảnh báo)")


if __name__ == "__main__":
    main()
