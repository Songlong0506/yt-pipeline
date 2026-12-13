"""Kiểm tra nhanh bằng ảnh: chụp vài khung của một cảnh (hoặc của video đã render) thành 1 tấm ảnh lưới,
kèm kiểm tra tự động lỗi bố cục (chữ tràn khung, chồng chữ, ra ngoài vùng an toàn Shorts).

    python tools/snap.py <tập> --scene 05                 # 16:9, tự chọn mốc (đầu, các cue, giữa, cuối)
    python tools/snap.py <tập> --scene 05 --portrait      # 9:16
    python tools/snap.py <tập> --scene 05 --at 0.5,2,3.2      # khung chọn tay → 05_16x9_at.png (không đè ảnh lưới)
    python tools/snap.py <tập> --all [--portrait]         # mọi cảnh, mỗi cảnh một tấm
    python tools/snap.py <tập> --hook a                   # thẻ hook của Short 'a'
    python tools/snap.py <tập> --video output/<slug>.mp4 --n 12
    python tools/snap.py <tập> --review                   # hồ sơ rà soát cả tập → build/snaps/review.md
    python tools/snap.py <tập> --review --scenes 07,08    # chỉ vài cảnh → build/snaps/review-part.md

Ảnh lưu ở build/snaps/. Mở ảnh đó ra xem (Claude dùng Read để xem ảnh).
Thoát với mã 2 nếu phát hiện lỗi bố cục.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from common import ROOT, die, ffmpeg_bin, file_url, load_channel, media_duration, ok, read_json, resolve_episode, step, styles, warn
from render import LANDSCAPE, PORTRAIT, THEMES, page_data

TILE_W = 640
COVERAGE_MIN = 0.3


def sheet(images: list[tuple[bytes, str]], out: Path, cols: int, title: str) -> None:
    import io

    from PIL import Image, ImageDraw, ImageFont

    tiles = []
    for data, label in images:
        im = Image.open(io.BytesIO(data)).convert("RGB")
        ratio = TILE_W / im.width
        im = im.resize((TILE_W, int(im.height * ratio)))
        tiles.append((im, label))
    tw, th = tiles[0][0].size
    rows = (len(tiles) + cols - 1) // cols
    head = 44
    lab = 30
    canvas = Image.new("RGB", (cols * tw + (cols + 1) * 8, head + rows * (th + lab + 8) + 8), (24, 24, 28))
    d = ImageDraw.Draw(canvas)
    font = None
    for cand in [ROOT / "assets/fonts/BeVietnamPro-SemiBold.ttf"]:
        try:
            font = ImageFont.truetype(str(cand), 20)
            big = ImageFont.truetype(str(cand), 24)
        except Exception:
            pass
    if font is None:
        font = big = ImageFont.load_default()
    d.text((10, 10), title, fill=(240, 240, 240), font=big)
    for i, (im, label) in enumerate(tiles):
        r, c = divmod(i, cols)
        x = 8 + c * (tw + 8)
        y = head + r * (th + lab + 8)
        canvas.paste(im, (x, y))
        d.text((x + 4, y + th + 4), label, fill=(255, 170, 90), font=font)
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out)


def default_times(dur: float, cues: dict, n: int) -> list[float]:
    ts = {0.5, dur * 0.5, max(0.1, dur - 0.45)}
    for v in cues.values():
        ts.add(min(dur - 0.1, v + 0.55))  # ngay sau khi phần tử theo cue xuất hiện
    ts = sorted(t for t in ts if 0 <= t < dur)
    if len(ts) > n:  # rút bớt, giữ đều
        step_ = len(ts) / n
        ts = [ts[int(i * step_)] for i in range(n)]
    return [round(t, 2) for t in ts]


def capture(ep, channel, timing, item: str, html: Path, portrait: bool, times: list[float] | None, n: int,
            short=None, theme: str | None = None) -> tuple[list[tuple[bytes, str]], list[str], dict]:
    """Mở cảnh trong Chromium, chụp các mốc thời gian, chạy kiểm tra bố cục."""
    from playwright.sync_api import sync_playwright

    w, h = PORTRAIT if portrait else LANDSCAPE
    scene_ids = [str(s["id"]) for s in ep.scenes()]
    offset = 0.0
    if item in scene_ids:
        offset = sum(timing["items"][x]["duration"] for x in scene_ids[: scene_ids.index(item)])
    data = page_data(channel, ep, timing, item, portrait, offset, short)
    if theme:
        data["theme"] = theme
    dur = data["duration"]
    times = times or default_times(dur, data["cues"], n)
    times = [max(0.0, min(dur - 0.05, t if t >= 0 else dur + t)) for t in times]  # số âm = tính từ cuối cảnh
    shots, issues, errors = [], [], []
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--hide-scrollbars", "--font-render-hinting=none", "--allow-file-access-from-files"])
        page = b.new_page(viewport={"width": w, "height": h})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.add_init_script("window.__RENDER = true; window.__DATA = " + json.dumps(data, ensure_ascii=False) + ";")
        page.goto(file_url(html), wait_until="load")
        try:
            page.wait_for_function("window.V && window.V.ready === true", timeout=30000)
        except Exception:
            die(f"{html.name}: lib.js không khởi động. Lỗi: {errors[:3]}")
        for t in times:
            try:
                page.evaluate("t => V.__frame(t)", t)
            except Exception as e:
                issues.append(f"t={t:.2f}s LỖI JAVASCRIPT: {str(e).splitlines()[0]}")
                continue
            for msg in page.evaluate("V.__lint()"):
                issues.append(f"t={t:.2f}s {msg}")
            shots.append((page.screenshot(type="png"), f"{item} @ {t:.2f}s"))
        # hình chính có đủ lớn không — đo ở khung cuối (bố cục đã hiện đủ)
        if times and times[-1] >= dur * 0.6 and not item.startswith("hook_"):
            cov = page.evaluate("V.__coverage ? V.__coverage() : 1")
            if cov < COVERAGE_MIN:
                issues.append(f"HÌNH NHỎ: nội dung chỉ chiếm {cov * 100:.0f}% vùng an toàn (nên ≥ {COVERAGE_MIN * 100:.0f}%)"
                              " — phóng to hình chính, bỏ bớt khoảng trống, hoặc dùng V.camera đẩy cận")
        for wmsg in page.evaluate("V.warnings") or []:
            issues.append(wmsg)
        b.close()
    issues += [f"LỖI TRANG: {e}" for e in errors]
    return shots, dedupe(issues), data


def snap_html(ep, channel, timing, item: str, html: Path, portrait: bool, times: list[float] | None, n: int,
              short=None, theme: str | None = None) -> tuple[Path, list[str]]:
    shots, issues, data = capture(ep, channel, timing, item, html, portrait, times, n, short, theme)
    orient = "9x16" if portrait else "16x9"
    # khung chọn tay (--at) ghi file riêng: ảnh lưới theo cue là thứ review.md và người soát sau trỏ tới, không được bị đè
    out = ep.build / "snaps" / f"{item}_{orient}{'_' + theme if theme else ''}{'_at' if times else ''}.png"
    if shots:
        sheet(shots, out, 3 if not portrait else 4, f"{ep.slug} · {item} · {orient} · {data['theme']} · dài {data['duration']:.2f}s · cue: " +
              ", ".join(f"{k}@{v:.2f}" for k, v in data["cues"].items()))
    return out, issues


def dedupe(issues: list[str]) -> list[str]:
    seen, out = set(), []
    for i in issues:
        key = i.split(" ", 1)[1] if i.startswith("t=") else i
        if key in seen:
            continue
        seen.add(key)
        out.append(i)
    return out


def review_pack(ep, channel, timing, only: set[str] | None = None) -> tuple[Path, int]:
    """Chụp mọi cảnh (16:9, thêm 9:16 nếu cảnh nằm trong Short) + thẻ hook, ghi build/snaps/review.md:
    lời đọc, mô tả hình, đường dẫn ảnh và cảnh báo tự động của từng cảnh — đầu vào cho skill /review-video.
    only = chỉ các cảnh này (id cảnh, hoặc 'hook_a' cho thẻ hook) — rà lại cảnh đã sửa / làm tiếp vòng rà soát dở."""
    in_shorts = {str(x) for sh in ep.shorts() for x in sh.get("scenes", [])}
    lines = [f"# Hồ sơ rà soát · {ep.slug}", "",
             "Mỗi ảnh lưới là các khung ngay sau từng cue + đầu/giữa/cuối cảnh. Đối chiếu ảnh với lời đọc.", ""]
    total = 0
    for sc in ep.scenes():
        sid = str(sc["id"])
        if only is not None and sid not in only:
            continue
        html = ep.scene_file(sc)
        lines += [f"## Cảnh {sid}" + (f" · chương “{sc['chapter']}”" if sc.get("chapter") else "")
                  + (" · nằm trong Short" if sid in in_shorts else ""), "",
                  f"- Lời đọc: {sc.get('narration', '')}", f"- Hình dự kiến: {sc.get('visual', '')}",
                  f"- File: `{html.relative_to(ROOT).as_posix()}`"]
        if not html.exists():
            lines += ["- ⚠ CHƯA CÓ FILE CẢNH", ""]
            total += 1
            continue
        for portrait in ([False, True] if sid in in_shorts else [False]):
            out, issues = snap_html(ep, channel, timing, sid, html, portrait, None, 6)
            total += len(issues)
            lines.append(f"- Ảnh {'9:16' if portrait else '16:9'}: `{out}`")
            lines += [f"  - ⚠ {i}" for i in issues] or ["  - tự động: không phát hiện lỗi"]
            step(f"{sid} {'9:16' if portrait else '16:9'} → {out}" + (f"  ({len(issues)} cảnh báo)" if issues else ""))
        lines.append("")
    for sh in ep.shorts():
        if only is not None and f"hook_{sh['id']}" not in only:
            continue
        html = ep.hook_file(sh)
        lines += [f"## Thẻ hook Short {sh['id']}", "", f"- Hook: {sh.get('hook', '')}"]
        if html.exists():
            out, issues = snap_html(ep, channel, timing, f"hook_{sh['id']}", html, True, None, 6, sh)
            total += len(issues)
            lines.append(f"- Ảnh 9:16: `{out}`")
            lines += [f"  - ⚠ {i}" for i in issues] or ["  - tự động: không phát hiện lỗi"]
        lines.append("")
    # hồ sơ một phần ghi file riêng: review.md (cả tập) là thứ lượt đánh giá và các vòng sau trỏ tới
    out = ep.build / "snaps" / ("review.md" if only is None else "review-part.md")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    return out, total


def snap_video(ep, video: Path, n: int) -> Path:
    import tempfile

    dur = media_duration(video)
    shots = []
    with tempfile.TemporaryDirectory() as td:
        for i in range(n):
            t = dur * (i + 0.5) / n
            f = Path(td) / f"{i}.png"
            subprocess.run([ffmpeg_bin(), "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1", str(f)],
                           check=True)
            shots.append((f.read_bytes(), f"{t:.1f}s"))
    out = ep.build / "snaps" / f"video_{video.stem}.png"
    portrait = False
    try:
        from PIL import Image
        import io
        im = Image.open(io.BytesIO(shots[0][0]))
        portrait = im.height > im.width
    except Exception:
        pass
    sheet(shots, out, 6 if portrait else 4, f"{video.name} · {dur:.1f}s")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="Chụp ảnh kiểm tra cảnh/video")
    ap.add_argument("episode")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--scene")
    g.add_argument("--all", action="store_true")
    g.add_argument("--hook", help="id của Short (thẻ hook)")
    g.add_argument("--video")
    g.add_argument("--overview", action="store_true", help="mỗi cảnh 1 khung (trạng thái cuối) trong 1 tấm ảnh")
    g.add_argument("--review", action="store_true", help="hồ sơ rà soát cả tập (ảnh + lời đọc + cảnh báo) → build/snaps/review.md")
    ap.add_argument("--portrait", action="store_true")
    ap.add_argument("--at", help="các mốc thời gian, vd 0.5,2,3.2 (ảnh ghi ra <cảnh>_<khung>_at.png)")
    ap.add_argument("--scenes", help="dùng với --review: chỉ các cảnh này, vd 07,08,hook_a")
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--theme", choices=THEMES, help="xem thử với giao diện khác (không sửa script.json)")
    ap.add_argument("--style", help="xem thử với giao diện của một style khác trong styles/ (không sửa script.json)")
    args = ap.parse_args()

    ep = resolve_episode(args.episode)
    channel = load_channel()        # cấu hình kênh của tập
    if args.style and not args.theme:
        all_styles = styles()
        if args.style not in all_styles:
            die(f"Không có style '{args.style}' (có: {', '.join(all_styles)})")
        args.theme = all_styles[args.style]["theme"]

    if args.video:
        v = Path(args.video)
        v = v if v.is_absolute() else (ep.path / v if (ep.path / v).exists() else ROOT / v)
        if not v.exists():
            die(f"Không thấy video {v}")
        out = snap_video(ep, v, args.n if args.n != 6 else 12)
        ok(f"Ảnh lưới: {out}")
        return

    timing = read_json(ep.timing_path)
    if not timing:
        die("Chưa có build/timing.json — chạy: python tools/voice.py " + ep.path.name)
    if timing.get("script_hash") != ep.narration_hash():
        warn("Lời đọc đã đổi sau lần chạy voice.py — mốc thời gian có thể lệch. Nên chạy lại voice.py.")
    times = [float(x) for x in args.at.split(",")] if args.at else None

    if args.review:
        only = {x.strip() for x in args.scenes.split(",") if x.strip()} if args.scenes else None
        if only:
            known = {str(s["id"]) for s in ep.scenes()} | {f"hook_{sh['id']}" for sh in ep.shorts()}
            if only - known:
                die("Không có cảnh: " + ", ".join(sorted(only - known)))
        out, n_issues = review_pack(ep, channel, timing, only)
        ok(f"Hồ sơ rà soát: {out}")
        if n_issues:
            warn(f"{n_issues} cảnh báo tự động — xem trong hồ sơ")
        sys.exit(2 if n_issues else 0)

    if args.overview:
        shots_all, issues_all = [], []
        for sc in ep.scenes():
            html = ep.scene_file(sc)
            if not html.exists():
                warn(f"{sc['id']}: chưa có file cảnh")
                continue
            shots, issues, _ = capture(ep, channel, timing, str(sc["id"]), html, args.portrait, times or [-0.6], 1,
                                       theme=args.theme)
            shots_all += shots
            issues_all += [f"{sc['id']}: {i}" for i in issues]
        orient = "9x16" if args.portrait else "16x9"
        out = ep.build / "snaps" / f"overview_{orient}{'_' + args.theme if args.theme else ''}.png"
        sheet(shots_all, out, 3 if not args.portrait else 5, f"{ep.slug} · tổng quan {orient}")
        step(f"Tổng quan → {out}")
        for i in issues_all:
            warn(i)
        sys.exit(2 if issues_all else 0)

    targets = []
    if args.hook:
        sh = next((s for s in ep.shorts() if str(s["id"]) == args.hook), None)
        if not sh:
            die(f"Không có Short '{args.hook}'")
        targets.append((f"hook_{sh['id']}", ep.hook_file(sh), True, sh))
    elif args.all:
        for sc in ep.scenes():
            targets.append((str(sc["id"]), ep.scene_file(sc), args.portrait, None))
    else:
        sc = ep.scene(args.scene)
        targets.append((str(sc["id"]), ep.scene_file(sc), args.portrait, None))

    total_issues = 0
    for item, html, portrait, short in targets:
        if not html.exists():
            warn(f"{item}: chưa có file {html.relative_to(ROOT)}")
            total_issues += 1
            continue
        out, issues = snap_html(ep, channel, timing, item, html, portrait, times, args.n, short, args.theme)
        step(f"{item} → {out}")
        if issues:
            for i in issues:
                warn(i)
            total_issues += len(issues)
        else:
            ok("Không phát hiện lỗi bố cục")
    if total_issues:
        sys.exit(2)


if __name__ == "__main__":
    main()
