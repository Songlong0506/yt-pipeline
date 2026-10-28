"""Bước 2: render video dài (16:9) + Shorts (9:16) từ các cảnh HTML.

    python tools/render.py <tập>                     # render tất cả (có cache: cảnh không đổi thì bỏ qua)
    python tools/render.py <tập> --preview           # bản xem nhanh 540p/15fps
    python tools/render.py <tập> --scenes 03,05      # chỉ render vài cảnh (không ghép)
    python tools/render.py <tập> --scenes 05 --portrait
    python tools/render.py <tập> --no-shorts | --shorts-only | --force

Kết quả trong episodes/<tập>/output/:
    <slug>.mp4, <slug>.srt, <slug>-short-<id>.mp4, manifest.json
    youtube/<tiêu đề>.mp4 — cùng video, đặt tên theo tiêu đề để upload tay khỏi gõ lại title
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from common import (ROOT, SAMPLE_RATE, TEMPLATES, Episode, die, ffmpeg_bin, file_url, fmt_clock, fmt_srt, info,
                    load_channel, media_duration, ok, read_json, read_wav, resolve_episode, run, sha1, sha1_file, step,
                    title_filename, warn, write_json, write_wav)

RENDER_VERSION = "3"
LANDSCAPE = (1920, 1080)
PORTRAIT = (1080, 1920)


# ===================================================================== dữ liệu cho trang
def page_data(channel: dict, ep: Episode, timing: dict, item: str, portrait: bool, global_offset: float,
              short: dict | None = None) -> dict:
    it = timing["items"][item]
    burn = channel["captions"]["burn_shorts"] if portrait else channel["captions"]["burn_long"]
    data = {
        "episode": ep.slug,
        "item": item,
        "orientation": "portrait" if portrait else "landscape",
        "duration": it["duration"],
        "voiceEnd": it["voice_end"],
        "cues": it["cues"],
        "captions": it["captions_short" if portrait else "captions_long"] if burn else [],
        "showCaptions": bool(burn),
        "globalOffset": round(global_offset, 4),
        "watermark": channel["channel"].get("watermark", ""),
        "colors": channel["brand"].get("colors") or {},
    }
    if item.startswith("hook_") and short is not None:
        data["hook"] = {"text": short.get("hook", ""), "kicker": short.get("hook_kicker") or channel["channel"].get("name", "")}
        data["fadeIn"] = 0
        data["showCaptions"] = False  # chữ hook đã nằm trên màn hình, không cần phụ đề trùng
    return data


def lib_fingerprint() -> str:
    parts = [(TEMPLATES / "lib.js").read_text(encoding="utf-8"), (TEMPLATES / "base.css").read_text(encoding="utf-8")]
    return sha1("".join(parts))


DEP_RE = re.compile(r"""(?:src|href)\s*=\s*["']([^"'#?]+)["']""", re.I)


def deps_fingerprint(html: Path) -> str:
    """Băm nội dung cảnh + mọi file cục bộ nó nạp (shared.js, ảnh, css…) để cache đúng khi file phụ thay đổi."""
    txt = html.read_text(encoding="utf-8")
    parts = [txt]
    for ref in DEP_RE.findall(txt):
        if re.match(r"^[a-z][a-z0-9+.-]*:", ref, re.I):
            continue
        p = (html.parent / ref).resolve()
        if p.is_file():
            parts.append(sha1_file(p))
    return sha1("|".join(parts))


# ===================================================================== worker
def render_segment(job: dict) -> dict:
    """Chạy trong tiến trình riêng: mở Chromium, chụp từng khung, đẩy vào ffmpeg."""
    out = Path(job["out"])
    keyf = out.with_suffix(".key")
    if not job.get("force") and out.exists() and keyf.exists() and keyf.read_text() == job["key"]:
        return {"label": job["label"], "cached": True, "warnings": [], "secs": 0}
    from playwright.sync_api import sync_playwright

    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.stem + ".part.mp4")
    w, h, fps, n = job["w"], job["h"], job["fps"], job["frames"]
    t0 = time.time()
    errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--hide-scrollbars", "--font-render-hinting=none", "--disable-lcd-text",
                                          "--force-color-profile=srgb", "--allow-file-access-from-files"])
        try:
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.on("requestfailed", lambda r: errors.append(f"không tải được {r.url}"))
            page.add_init_script("window.__RENDER = true; window.__DATA = " + json.dumps(job["data"], ensure_ascii=False) + ";")
            page.goto(file_url(Path(job["html"])), wait_until="load")
            try:
                page.wait_for_function("window.V && window.V.ready === true", timeout=30000)
            except Exception:
                raise RuntimeError(f"{job['label']}: lib.js không khởi động — kiểm tra đường dẫn ../../../templates/lib.js. {errors[:3]}")
            if errors:
                raise RuntimeError(f"{job['label']}: lỗi khi tải trang: {errors[:3]}")
            cdp = page.context.new_cdp_session(page)
            fmt = job["fmt"]
            vcodec_in = "png" if fmt == "png" else "mjpeg"
            ff = subprocess.Popen(
                [job["ffmpeg"], "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-c:v", vcodec_in,
                 "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(job["crf"]), "-pix_fmt", "yuv420p",
                 "-r", str(fps), "-movflags", "+faststart", str(tmp)],
                stdin=subprocess.PIPE, stderr=subprocess.PIPE)
            params = {"format": fmt, "optimizeForSpeed": True}
            if fmt == "jpeg":
                params["quality"] = 92
            try:
                for i in range(n):
                    t = i / fps
                    try:
                        page.evaluate("t => V.__frame(t)", t)
                    except Exception as e:  # lỗi JS trong cảnh
                        raise RuntimeError(f"{job['label']}: lỗi JavaScript ở t={t:.2f}s: {str(e).splitlines()[0]}")
                    shot = cdp.send("Page.captureScreenshot", params)
                    ff.stdin.write(base64.b64decode(shot["data"]))
            finally:
                try:
                    ff.stdin.close()
                except Exception:
                    pass
                err = ff.stderr.read().decode("utf-8", "replace")
                ff.wait()
            if ff.returncode != 0:
                raise RuntimeError(f"{job['label']}: ffmpeg lỗi: {err[-600:]}")
            warnings = page.evaluate("V.warnings") or []
            if errors:
                raise RuntimeError(f"{job['label']}: {errors[:3]}")
        finally:
            browser.close()
    tmp.replace(out)
    keyf.write_text(job["key"])
    return {"label": job["label"], "cached": False, "warnings": warnings, "secs": time.time() - t0}


# ===================================================================== lập kế hoạch render
def plan_sequence(channel, ep, timing, items, portrait, out_dir: Path, scale: float, fps: int, crf: int, fmt: str,
                  short=None, force=False, htmls=None, base_offset: float = 0.0) -> tuple[list[dict], list[Path], float]:
    """Tạo job cho một chuỗi cảnh liên tiếp. Số khung tính theo mốc tích luỹ để không lệch tiếng."""
    w, h = PORTRAIT if portrait else LANDSCAPE
    w, h = int(w * scale) // 2 * 2, int(h * scale) // 2 * 2
    libfp = lib_fingerprint()
    jobs, segs = [], []
    cum = 0.0
    for idx, item in enumerate(items):
        dur = timing["items"][item]["duration"]
        f0, f1 = round(cum * fps), round((cum + dur) * fps)
        html = Path(htmls[idx]) if htmls else ep.scene_file(ep.scene(item))
        if not html.exists():
            die(f"Thiếu file cảnh: {html.relative_to(ROOT)} — hãy viết cảnh này trước (xem templates/scene.html)")
        data = page_data(channel, ep, timing, item, portrait, base_offset + cum, short)
        key = sha1(json.dumps([RENDER_VERSION, libfp, deps_fingerprint(html), data, w, h, fps, crf, fmt, f1 - f0],
                              ensure_ascii=False, sort_keys=True))
        out = out_dir / f"{item}.mp4"
        jobs.append({"label": f"{'9:16' if portrait else '16:9'} {item}", "html": str(html), "w": w, "h": h, "fps": fps,
                     "frames": max(1, f1 - f0), "data": data, "out": str(out), "key": key, "crf": crf, "fmt": fmt,
                     "ffmpeg": ffmpeg_bin(), "force": force})
        segs.append(out)
        cum += dur
    return jobs, segs, round(cum * fps) / fps


def run_jobs(jobs: list[dict], workers: int) -> None:
    uniq = {}
    for j in jobs:
        uniq[j["out"]] = j
    jobs = list(uniq.values())
    todo = len(jobs)
    if not todo:
        return
    step(f"Render {todo} đoạn (song song {workers})")
    failed = []
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=max(1, workers)) as pool:
        futs = {pool.submit(render_segment, j): j for j in jobs}
        for f in as_completed(futs):
            j = futs[f]
            try:
                r = f.result()
                if r["cached"]:
                    info(f"{r['label']}: dùng lại cache")
                else:
                    info(f"{r['label']}: {j['frames']} khung trong {r['secs']:.1f}s")
                for wmsg in r["warnings"]:
                    warn(f"{r['label']}: {wmsg}")
            except Exception as e:  # noqa: BLE001
                failed.append(f"{j['label']}: {e}")
    if failed:
        die("Render lỗi:\n  " + "\n  ".join(failed))
    ok(f"Xong phần hình sau {time.time() - t0:.0f}s")


# ===================================================================== ghép
def concat_video(segs: list[Path], out: Path) -> None:
    lst = out.with_suffix(".concat.txt")
    lines = []
    for p in segs:
        s = Path(p).resolve().as_posix().replace("'", "'\\''")
        lines.append(f"file '{s}'\n")
    lst.write_text("".join(lines), encoding="utf-8")
    run([ffmpeg_bin(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)])
    lst.unlink(missing_ok=True)


def build_audio(channel: dict, ep: Episode, timing: dict, items: list[str], total: float, out_wav: Path, seed: int) -> bool:
    """Ghép giọng đọc theo đúng mốc từng cảnh + nhạc nền có ducking. Trả về True nếu có giọng thật."""
    import numpy as np
    from music import duck, music_for

    n = int(round(total * SAMPLE_RATE)) + 1
    voice = np.zeros(n, dtype=np.float32)
    cum = 0.0
    for item in items:
        it = timing["items"][item]
        a = read_wav(ep.path / it["audio"])
        s = int(round((cum + it["voice_offset"]) * SAMPLE_RATE))
        e = min(n, s + len(a))
        if e > s:
            voice[s:e] += a[: e - s]
        cum += it["duration"]
    has_voice = float(np.max(np.abs(voice))) > 1e-4
    mcfg = channel["music"]
    music = music_for(channel, total, seed)
    if len(music) < n:
        music = np.concatenate([music, np.zeros(n - len(music), dtype=np.float32)])
    music = music[:n]
    if has_voice:
        mix = voice + duck(music, voice, float(mcfg.get("volume_db", -20)), float(mcfg.get("duck_db", 9)))
    else:
        mix = music * (10 ** (-6 / 20))  # không có giọng: chỉ nhạc, vừa nghe
    write_wav(out_wav, mix, channels=2)
    return has_voice


def mux(video: Path, audio: Path, out: Path, loudnorm: bool) -> None:
    cmd = [ffmpeg_bin(), "-y", "-loglevel", "error", "-i", str(video), "-i", str(audio), "-map", "0:v", "-map", "1:a",
           "-c:v", "copy"]
    if loudnorm:
        cmd += ["-af", "loudnorm=I=-14:TP=-1.5:LRA=11"]
    cmd += ["-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", str(out)]
    run(cmd)


def write_srt(timing: dict, items: list[str], out: Path) -> None:
    lines, n, cum = [], 1, 0.0
    for item in items:
        it = timing["items"][item]
        for c in it["captions_long"]:
            lines += [str(n), f"{fmt_srt(cum + c['s'])} --> {fmt_srt(cum + c['e'])}", c["text"], ""]
            n += 1
        cum += it["duration"]
    out.write_text("\n".join(lines), encoding="utf-8")


def chapters_for(ep: Episode, timing: dict) -> list[dict]:
    chs, cum, last = [], 0.0, None
    for sc in ep.scenes():
        title = sc.get("chapter")
        if title and title != last:
            chs.append({"t": 0.0 if not chs else round(cum, 2), "title": title})
            last = title
        cum += timing["items"][str(sc["id"])]["duration"]
    return chs


# ===================================================================== chính
def export_titled(ep: Episode, manifest: dict) -> None:
    """output/youtube/<tiêu đề>.mp4: YouTube lấy tên file làm tiêu đề mặc định khi upload tay.
    Dùng hard link (không tốn thêm dung lượng); xoá bản cũ để không sót tên theo tiêu đề đã đổi."""
    yt = ep.output / "youtube"
    if yt.exists():
        for f in yt.glob("*.mp4"):
            f.unlink()
    yt.mkdir(parents=True, exist_ok=True)
    titles = {}
    if manifest.get("long"):
        titles[manifest["long"]["file"]] = ep.script.get("title") or ep.slug
    shorts = {str(sh["id"]): sh for sh in ep.shorts()}
    for s in manifest.get("shorts") or []:
        titles[s["file"]] = (shorts.get(str(s["id"])) or {}).get("title") or f"{ep.slug} short {s['id']}"
    used = set()
    for src, title in titles.items():
        if not (ep.output / src).exists():
            continue
        name = title_filename(title)
        if name in used:                                   # hai Short trùng tiêu đề
            name = title_filename(f"{title} ({Path(src).stem})")
        used.add(name)
        dst = yt / name
        try:
            os.link(ep.output / src, dst)
        except OSError:
            shutil.copy2(ep.output / src, dst)
        if src == manifest.get("long", {}).get("file"):
            manifest["long"]["upload_name"] = name
        else:
            next(s for s in manifest["shorts"] if s["file"] == src)["upload_name"] = name
    ok(f"Bản đặt tên theo tiêu đề (để upload tay): {yt.relative_to(ROOT)}/")


def main() -> None:
    ap = argparse.ArgumentParser(description="Render video dài + Shorts")
    ap.add_argument("episode")
    ap.add_argument("--preview", action="store_true", help="bản xem nhanh: nửa độ phân giải, 15 fps")
    ap.add_argument("--scenes", help="chỉ render các cảnh này (vd 03,05), không ghép")
    ap.add_argument("--portrait", action="store_true", help="dùng với --scenes: render bản dọc 9:16")
    ap.add_argument("--no-shorts", action="store_true")
    ap.add_argument("--shorts-only", action="store_true")
    ap.add_argument("--workers", type=int)
    ap.add_argument("--force", action="store_true", help="bỏ qua cache, render lại hết")
    args = ap.parse_args()

    channel = load_channel()
    ep = resolve_episode(args.episode)
    timing = read_json(ep.timing_path)
    if not timing:
        die("Chưa có build/timing.json — chạy trước: python tools/voice.py " + ep.path.name)
    if timing.get("script_hash") != ep.narration_hash():
        die("Lời đọc trong script.json đã đổi sau lần tạo giọng — chạy lại: python tools/voice.py " + ep.path.name)

    vcfg = channel["video"]
    fps = int(vcfg["fps"])
    scale = 1.0
    crf = int(vcfg["crf"])
    if args.preview:
        fps, scale, crf = 15, 0.5, 26
    if timing.get("fps") and int(timing["fps"]) != int(vcfg["fps"]):
        die("fps trong channel.yaml đã đổi — chạy lại voice.py")
    fmt = vcfg.get("screenshot_format", "png")
    workers = args.workers or int(vcfg.get("workers", 4))
    tag = "preview" if args.preview else "full"
    seg_root = ep.build / "seg" / tag
    out_dir = ep.output / ("preview" if args.preview else "")
    out_dir.mkdir(parents=True, exist_ok=True)
    scene_ids = [str(s["id"]) for s in ep.scenes()]

    # ---- chỉ render vài cảnh
    if args.scenes:
        want = [s.strip() for s in args.scenes.split(",") if s.strip()]
        for s in want:
            if s not in scene_ids:
                die(f"Không có cảnh {s}")
        jobs = []
        for s in want:
            # giữ globalOffset theo vị trí thật của cảnh trong video → dùng chung cache với lần render đầy đủ
            cum = sum(timing["items"][x]["duration"] for x in scene_ids[: scene_ids.index(s)])
            j, _, _ = plan_sequence(channel, ep, timing, [s], args.portrait,
                                    seg_root / ("portrait" if args.portrait else "long"), scale, fps, crf, fmt,
                                    force=args.force, base_offset=cum)
            jobs += j
        run_jobs(jobs, workers)
        for j in jobs:
            ok(f"{j['label']} → {Path(j['out']).relative_to(ROOT)}")
        return

    manifest = read_json(ep.output / "manifest.json", {}) if not args.preview else {}
    manifest.update({"slug": ep.slug, "title": ep.script.get("title", ""), "voice_backend": timing.get("backend")})
    seed = int(sha1(ep.slug)[:6], 16)
    loud = timing.get("backend") != "estimate"

    # ---- video dài
    long_plan = None
    if not args.shorts_only:
        jobs, segs, total = plan_sequence(channel, ep, timing, scene_ids, False, seg_root / "long", scale, fps, crf, fmt,
                                          force=args.force)
        long_plan = (jobs, segs, total)

    # ---- Shorts
    short_plans = []
    if not args.no_shorts:
        for sh in ep.shorts():
            items = [f"hook_{sh['id']}"] + [str(x) for x in sh.get("scenes", [])]
            htmls = [str(ep.hook_file(sh))] + [str(ep.scene_file(ep.scene(x))) for x in sh.get("scenes", [])]
            jobs, segs, total = plan_sequence(channel, ep, timing, items, True, seg_root / f"short_{sh['id']}", scale, fps,
                                              crf, fmt, short=sh, force=args.force, htmls=htmls)
            short_plans.append((sh, items, jobs, segs, total))

    all_jobs = (long_plan[0] if long_plan else []) + [j for p in short_plans for j in p[2]]
    run_jobs(all_jobs, workers)

    step("Ghép hình + tiếng")
    if long_plan:
        _, segs, total = long_plan
        silent = ep.build / f"{tag}_long_video.mp4"
        concat_video(segs, silent)
        wav = ep.build / f"{tag}_long_audio.wav"
        build_audio(channel, ep, timing, scene_ids, total, wav, seed)
        final = out_dir / f"{ep.slug}.mp4"
        mux(silent, wav, final, loudnorm=loud)
        srt = out_dir / f"{ep.slug}.srt"
        write_srt(timing, scene_ids, srt)
        chs = chapters_for(ep, timing)
        dur = media_duration(final)
        ok(f"Video dài: {final.relative_to(ROOT)}  ({fmt_clock(dur)})")
        manifest["long"] = {"file": final.name, "duration": round(dur, 2), "srt": srt.name, "chapters": chs}
        if len(chs) < 3:
            warn("Ít hơn 3 chương — YouTube cần ≥ 3 chương (mỗi chương ≥ 10s) để hiện mục lục")
        for a, b in zip(chs, chs[1:] + [{"t": dur}]):
            if b["t"] - a["t"] < 10:
                warn(f"Chương '{a['title']}' ngắn hơn 10s — YouTube sẽ không hiện mục lục")
                break

    shorts_out = []
    for sh, items, _, segs, total in short_plans:
        silent = ep.build / f"{tag}_short_{sh['id']}_video.mp4"
        concat_video(segs, silent)
        wav = ep.build / f"{tag}_short_{sh['id']}_audio.wav"
        build_audio(channel, ep, timing, items, total, wav, seed + 1)
        final = out_dir / f"{ep.slug}-short-{sh['id']}.mp4"
        mux(silent, wav, final, loudnorm=loud)
        dur = media_duration(final)
        lo, hi = channel["targets"]["short_seconds"]
        msg = f"Short {sh['id']}: {final.relative_to(ROOT)}  ({dur:.1f}s)"
        if dur > 180:
            warn(msg + " — DÀI HƠN 3 PHÚT, YouTube sẽ không coi là Shorts")
        elif dur > hi:
            warn(msg + f" — dài hơn mục tiêu {hi}s")
        else:
            ok(msg)
        shorts_out.append({"id": sh["id"], "file": final.name, "duration": round(dur, 2)})
    if short_plans:
        manifest["shorts"] = shorts_out

    if not args.preview:
        export_titled(ep, manifest)
        write_json(ep.output / "manifest.json", manifest)
    if not loud:
        warn("Bản này dùng giọng ước lượng (không có tiếng đọc) — chỉ để duyệt hình ảnh và nhịp.")
    print()
    ok(f"Kiểm tra nhanh video cuối: python tools/snap.py {ep.path.name} --video output/{'preview/' if args.preview else ''}{ep.slug}.mp4")


if __name__ == "__main__":
    main()
