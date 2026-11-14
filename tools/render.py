"""Bước 2: render video dài (16:9) + Shorts (9:16) từ các cảnh HTML.

    python tools/render.py <tập>                     # render tất cả (có cache: cảnh không đổi thì bỏ qua)
    python tools/render.py <tập> --preview           # bản xem nhanh 540p/15fps
    python tools/render.py <tập> --scenes 03,05      # chỉ render vài cảnh (không ghép)
    python tools/render.py <tập> --scenes 05 --portrait
    python tools/render.py <tập> --no-shorts | --shorts-only | --force
    python tools/render.py <tập> --scenes 03,05 --profile   # đo thời gian từng khâu (ghi vào build/seg/profile, không đụng cache)

Kết quả trong episodes/<tập>/output/:
    <slug>.mp4, <slug>.srt, <slug>-short-<id>.mp4, manifest.json
"""
from __future__ import annotations

import argparse
import base64
import json
import multiprocessing
import re
import subprocess
import tempfile
import time
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from pathlib import Path

from common import (ROOT, SAMPLE_RATE, TEMPLATES, THEMES, Episode, die, ffmpeg_bin, file_url, fmt_clock, fmt_srt, info,
                    load_channel, media_duration, ok, read_json, read_wav, render_progress, resolve_episode, run, sha1,
                    sha1_file, step, take_render_slot, theme_of, warn, write_json, write_wav)

RENDER_VERSION = "4"
LANDSCAPE = (1920, 1080)
PORTRAIT = (1080, 1920)
TRANSITIONS = ("zoom", "push", "wipe", "fade", "cut")
PROGRESS_EVERY = 2      # giây giữa hai lần báo tiến độ lên Bảng việc
ETA_WARMUP = 10         # giây đầu chưa ước tính: Chromium còn đang mở, tốc độ chưa phản ánh đúng
FINISH_COST = 0.1       # giây ghép hình + trộn tiếng cho mỗi giây video


def theme_for(channel: dict, ep: Episode) -> str:
    """Giao diện của tập: script.json → theme (ghim riêng), không có thì theme của style tập (styles/<tên>/style.yaml)."""
    return theme_of(channel, ep.script)


def transitions_for(ep: Episode, items: list[str], short: bool) -> list[tuple[dict | None, dict | None]]:
    """Kiểu chuyển cảnh ở mỗi chỗ nối: (vào, ra) cho từng mục trong chuỗi.
    Mặc định: sang chương mới → wipe kèm tên chương; trong chương → zoom; Shorts → zoom.
    Cảnh có "transition": "push" | "wipe" | "fade" | "cut" | "zoom" trong script.json → dùng kiểu đó cho chỗ nối VÀO cảnh."""
    scenes = {str(s["id"]): s for s in ep.scenes()}
    joins: list[dict] = []
    for i in range(1, len(items)):
        sc = scenes.get(items[i], {})
        kind = sc.get("transition")
        label = ""
        if kind not in TRANSITIONS:
            kind = "zoom"
            if not short and sc.get("chapter") and i > 0:
                kind, label = "wipe", sc["chapter"]
        if kind == "wipe" and not label and not short:
            label = sc.get("chapter", "")
        joins.append({"type": kind, "label": label, "dir": 1 if i % 2 else -1})
    out = []
    for i, item in enumerate(items):
        tin = joins[i - 1] if i > 0 else ({"type": "cut"} if item.startswith("hook_") else {"type": "fade", "dur": 0.4})
        tout = joins[i] if i < len(items) - 1 else {"type": "fade", "dur": 0.6}
        out.append((tin, tout))
    return out


# ===================================================================== dữ liệu cho trang
def page_data(channel: dict, ep: Episode, timing: dict, item: str, portrait: bool, global_offset: float,
              short: dict | None = None, trans: tuple[dict | None, dict | None] | None = None) -> dict:
    it = timing["items"][item]
    burn = channel["captions"]["burn_shorts"] if portrait else channel["captions"]["burn_long"]
    data = {
        "episode": ep.slug,
        "item": item,
        "orientation": "portrait" if portrait else "landscape",
        "duration": it["duration"],
        "voiceEnd": it["voice_end"],
        "cues": it["cues"],
        "words": [{"w": w["w"], "s": w["s"], "e": w["e"]} for w in it.get("words") or []],
        "captions": it["captions_short" if portrait else "captions_long"] if burn else [],
        "showCaptions": bool(burn),
        "globalOffset": round(global_offset, 4),
        "watermark": channel["channel"].get("watermark", ""),
        "colors": channel["brand"].get("colors") or {},
        "theme": theme_for(channel, ep),
        "sfx": "on" if channel["sfx"].get("enabled", True) else "off",
    }
    if trans is not None:
        data["transIn"], data["transOut"] = trans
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
CAPTURE_ATTEMPTS = 3
_frames = None          # bộ đếm khung đã chụp, dùng chung giữa các worker


class CaptureError(RuntimeError):
    """Chromium không chụp được khung hình. Mở trình duyệt mới và render lại đoạn đó thường là hết."""


def init_worker(frames) -> None:
    global _frames
    _frames = frames


def count_frames(n: int) -> None:
    with _frames.get_lock():
        _frames.value += n


def is_cached(job: dict) -> bool:
    out = Path(job["out"])
    keyf, sfxf = out.with_suffix(".key"), out.with_suffix(".sfx.json")
    return (not job.get("force") and out.exists() and keyf.exists() and sfxf.exists()
            and keyf.read_text() == job["key"])


def render_segment(job: dict) -> dict:
    """Chạy trong tiến trình riêng. Chụp lỗi thì render lại cả đoạn bằng trình duyệt mới."""
    for attempt in range(1, CAPTURE_ATTEMPTS + 1):
        try:
            result = render_attempt(job)
        except CaptureError as e:
            if attempt == CAPTURE_ATTEMPTS:
                # đổi sang RuntimeError: lớp định nghĩa trong script chính không gửi về tiến trình cha được
                raise RuntimeError(f"{e} (đã thử {attempt} lần)") from None
            continue
        if attempt > 1:
            result["warnings"].append(f"Chromium chụp lỗi, render lại thành công ở lần thử {attempt}")
        return result


def render_attempt(job: dict) -> dict:
    """Mở Chromium, chụp từng khung, đẩy vào ffmpeg."""
    out = Path(job["out"])
    keyf = out.with_suffix(".key")
    sfxf = out.with_suffix(".sfx.json")
    if is_cached(job):
        return {"label": job["label"], "cached": True, "warnings": [], "secs": 0}
    from playwright.sync_api import sync_playwright

    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.stem + ".part.mp4")
    w, h, fps, n = job["w"], job["h"], job["fps"], job["frames"]
    clock = time.perf_counter
    t0 = clock()
    phases = dict.fromkeys(("setup", "js", "capture", "decode", "pipe", "flush"), 0.0)
    img_bytes = 0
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
            log_args = ["-loglevel", "info", "-nostats", "-benchmark"] if job.get("profile") else ["-loglevel", "error"]
            ff_log = tempfile.TemporaryFile()  # -loglevel info dài hơn bộ đệm pipe: ghi ra pipe mà chỉ đọc lúc cuối sẽ treo
            ff = subprocess.Popen(
                [job["ffmpeg"], "-y", *log_args, "-f", "image2pipe", "-framerate", str(fps), "-c:v", vcodec_in,
                 "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(job["crf"]), "-pix_fmt", "yuv420p",
                 "-r", str(fps), "-movflags", "+faststart", str(tmp)],
                stdin=subprocess.PIPE, stderr=ff_log)
            params = {"format": fmt, "optimizeForSpeed": True}
            if fmt == "jpeg":
                params["quality"] = 92
            phases["setup"] = clock() - t0
            try:
                for i in range(n):
                    t = i / fps
                    t1 = clock()
                    try:
                        page.evaluate("t => V.__frame(t)", t)
                    except Exception as e:  # lỗi JS trong cảnh
                        raise RuntimeError(f"{job['label']}: lỗi JavaScript ở t={t:.2f}s: {str(e).splitlines()[0]}")
                    t2 = clock()
                    try:
                        shot = cdp.send("Page.captureScreenshot", params)
                    except Exception as e:
                        count_frames(-i)    # đoạn này sẽ render lại từ đầu
                        raise CaptureError(f"không chụp được khung {i}: {str(e).splitlines()[0]}")
                    t3 = clock()
                    img = base64.b64decode(shot["data"])
                    t4 = clock()
                    ff.stdin.write(img)
                    t5 = clock()
                    phases["js"] += t2 - t1
                    phases["capture"] += t3 - t2
                    phases["decode"] += t4 - t3
                    phases["pipe"] += t5 - t4
                    img_bytes += len(img)
                    count_frames(1)
            finally:
                t6 = clock()
                try:
                    ff.stdin.close()
                except Exception:
                    pass
                ff.wait()
                phases["flush"] = clock() - t6
                ff_log.seek(0)
                err = ff_log.read().decode("utf-8", "replace")
                ff_log.close()
            if ff.returncode != 0:
                raise RuntimeError(f"{job['label']}: ffmpeg lỗi: {err[-600:]}")
            warnings = page.evaluate("V.warnings") or []
            sfx = page.evaluate("V.__sfx ? V.__sfx() : []") or []
            if errors:
                raise RuntimeError(f"{job['label']}: {errors[:3]}")
        finally:
            browser.close()
    tmp.replace(out)
    sfxf.write_text(json.dumps(sfx, ensure_ascii=False), encoding="utf-8")
    keyf.write_text(job["key"])
    bench = re.search(r"bench: utime=([\d.]+)s stime=([\d.]+)s", err)
    return {"label": job["label"], "cached": False, "warnings": warnings, "secs": clock() - t0, "frames": n, "phases": phases,
            "img_bytes": img_bytes, "ffmpeg_cpu": float(bench[1]) + float(bench[2]) if bench else None}


# ===================================================================== lập kế hoạch render
def plan_sequence(channel, ep, timing, items, portrait, out_dir: Path, scale: float, fps: int, crf: int, fmt: str,
                  short=None, force=False, htmls=None, base_offset: float = 0.0,
                  trans: list | None = None) -> tuple[list[dict], list[Path], float]:
    """Tạo job cho một chuỗi cảnh liên tiếp. Số khung tính theo mốc tích luỹ để không lệch tiếng."""
    w, h = PORTRAIT if portrait else LANDSCAPE
    w, h = int(w * scale) // 2 * 2, int(h * scale) // 2 * 2
    libfp = lib_fingerprint()
    trans = trans or transitions_for(ep, items, short is not None)
    jobs, segs = [], []
    cum = 0.0
    for idx, item in enumerate(items):
        dur = timing["items"][item]["duration"]
        f0, f1 = round(cum * fps), round((cum + dur) * fps)
        html = Path(htmls[idx]) if htmls else ep.scene_file(ep.scene(item))
        if not html.exists():
            die(f"Thiếu file cảnh: {html.relative_to(ROOT)} — hãy viết cảnh này trước (xem templates/scene.html)")
        data = page_data(channel, ep, timing, item, portrait, base_offset + cum, short, trans[idx])
        key = sha1(json.dumps([RENDER_VERSION, libfp, deps_fingerprint(html), data, w, h, fps, crf, fmt, f1 - f0],
                              ensure_ascii=False, sort_keys=True))
        out = out_dir / f"{item}.mp4"
        jobs.append({"label": f"{'9:16' if portrait else '16:9'} {item}", "html": str(html), "w": w, "h": h, "fps": fps,
                     "frames": max(1, f1 - f0), "data": data, "out": str(out), "key": key, "crf": crf, "fmt": fmt,
                     "ffmpeg": ffmpeg_bin(), "force": force})
        segs.append(out)
        cum += dur
    return jobs, segs, round(cum * fps) / fps


PHASE_LABELS = {
    "setup": "Mở Chromium + tải trang",
    "js": "JS dựng khung (V.__frame)",
    "capture": "Chụp ảnh (vẽ + nén ảnh + base64)",
    "decode": "Giải mã base64 trong Python",
    "pipe": "Chờ ghi vào ffmpeg",
    "flush": "Chờ ffmpeg nén nốt",
    "other": "Khác (đóng trình duyệt, ghi file)",
}


def print_profile(results: list[dict], wall: float, workers: int) -> None:
    """In bảng thời gian từng khâu của các đoạn vừa render (--profile)."""
    frames = sum(r["frames"] for r in results)
    busy = sum(r["secs"] for r in results)
    totals = {k: sum(r["phases"][k] for r in results) for k in results[0]["phases"]}
    totals["other"] = busy - sum(totals.values())
    step(f"Đo thời gian — {len(results)} đoạn, {frames} khung, song song {workers}")
    print(f"  {'Khâu':<36}{'Tổng (s)':>10}{'Tỉ lệ':>8}{'ms/khung':>10}")
    for key, label in PHASE_LABELS.items():
        print(f"  {label:<36}{totals[key]:>10.1f}{totals[key] / busy:>8.1%}{totals[key] / frames * 1000:>10.1f}")
    print(f"  {'Cộng (giây-worker)':<36}{busy:>10.1f}{1:>8.0%}{busy / frames * 1000:>10.1f}")
    print(f"  Thời gian thực: {wall:.1f}s  →  {frames / wall:.1f} khung/giây")
    print(f"  Ảnh trung bình: {sum(r['img_bytes'] for r in results) / frames / 1024:.0f} KB/khung")
    cpu = [r["ffmpeg_cpu"] for r in results if r.get("ffmpeg_cpu") is not None]
    if cpu:
        print(f"  CPU của ffmpeg (đọc ảnh + x264): {sum(cpu):.1f}s  =  {sum(cpu) / frames * 1000:.1f} ms CPU/khung")


def run_jobs(jobs: list[dict], workers: int, finish_secs: float = 0.0) -> None:
    """Render các đoạn song song. finish_secs: thời gian ước tính cho phần việc sau đó, để Bảng việc báo đúng giờ xong."""
    uniq = {}
    for j in jobs:
        uniq[j["out"]] = j
    jobs = list(uniq.values())
    todo = len(jobs)
    if not todo:
        return
    step(f"Render {todo} đoạn (song song {workers})")
    failed, done = [], []
    t0 = time.time()
    frames = multiprocessing.Value("q", 0)
    total_frames = sum(j["frames"] for j in jobs if not is_cached(j))
    render_progress(stage="frames", done=0, total=total_frames, eta_at=None)
    with ProcessPoolExecutor(max_workers=max(1, workers), initializer=init_worker, initargs=(frames,)) as pool:
        futs = {pool.submit(render_segment, j): j for j in jobs}
        pending = set(futs)
        while pending:
            finished, pending = wait(pending, timeout=PROGRESS_EVERY, return_when=FIRST_COMPLETED)
            now, shot = time.time(), max(0, frames.value)
            ready = shot > 0 and now - t0 >= ETA_WARMUP
            render_progress(done=shot, eta_at=now + (total_frames - shot) * (now - t0) / shot + finish_secs if ready else None)
            for f in finished:
                j = futs[f]
                try:
                    r = f.result()
                    if r["cached"]:
                        info(f"{r['label']}: dùng lại cache")
                    else:
                        info(f"{r['label']}: {j['frames']} khung trong {r['secs']:.1f}s")
                        done.append(r)
                    for wmsg in r["warnings"]:
                        warn(f"{r['label']}: {wmsg}")
                except Exception as e:  # noqa: BLE001
                    failed.append(f"{j['label']}: {e}")
    if failed:
        die("Render lỗi:\n  " + "\n  ".join(failed))
    wall = time.time() - t0
    ok(f"Xong phần hình sau {wall:.0f}s")
    if done and jobs[0].get("profile"):
        print_profile(done, wall, workers)


def report_finish(secs_left: list[float], count: int) -> None:
    """Báo tiến độ phần ghép. secs_left: thời lượng các video chưa ghép xong; count: tổng số video phải ghép."""
    render_progress(stage="finish", done=count - len(secs_left), total=count, eta_at=time.time() + sum(secs_left) * FINISH_COST)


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


def build_audio(channel: dict, ep: Episode, timing: dict, items: list[str], total: float, out_wav: Path, seed: int,
                segs: list[Path] | None = None) -> bool:
    """Ghép giọng đọc theo đúng mốc từng cảnh + nhạc nền có ducking + hiệu ứng âm thanh của các cảnh
    (đọc từ <đoạn>.sfx.json do render_segment ghi). Trả về True nếu có giọng thật."""
    import numpy as np
    from music import duck, music_for
    from sfx import render_track

    n = int(round(total * SAMPLE_RATE)) + 1
    voice = np.zeros(n, dtype=np.float32)
    events: list[dict] = []
    cum = 0.0
    for idx, item in enumerate(items):
        it = timing["items"][item]
        a = read_wav(ep.path / it["audio"])
        s = int(round((cum + it["voice_offset"]) * SAMPLE_RATE))
        e = min(n, s + len(a))
        if e > s:
            voice[s:e] += a[: e - s]
        if segs:
            for ev in read_json(Path(segs[idx]).with_suffix(".sfx.json"), []) or []:
                events.append(dict(ev, at=cum + float(ev["at"])))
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
    scfg = channel["sfx"]
    if events and scfg.get("enabled", True):
        fx = render_track(events, n)
        mix = mix + duck(fx, voice, float(scfg.get("volume_db", -15)), float(scfg.get("duck_db", 4)))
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
    ap.add_argument("--profile", action="store_true",
                    help="dùng với --scenes: đo thời gian từng khâu, ghi vào build/seg/profile (không đụng cache)")
    args = ap.parse_args()
    if args.profile and not args.scenes:
        die("--profile cần đi kèm --scenes, ví dụ: --scenes 03,05 --profile")

    ep = resolve_episode(args.episode)
    channel = load_channel()        # cấu hình kênh của tập
    style_name, _ = ep.style(channel)       # style hỏng/không có → dừng ngay, trước khi xếp lượt render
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
    seg_root = ep.build / "seg" / ("profile" if args.profile else tag)
    out_dir = ep.output / ("preview" if args.preview else "")
    out_dir.mkdir(parents=True, exist_ok=True)
    scene_ids = [str(s["id"]) for s in ep.scenes()]
    info(f"Style: {style_name} · giao diện {theme_for(channel, ep)}")
    take_render_slot(ep.path.name, tag)

    # ---- chỉ render vài cảnh
    if args.scenes:
        want = [s.strip() for s in args.scenes.split(",") if s.strip()]
        for s in want:
            if s not in scene_ids:
                die(f"Không có cảnh {s}")
        jobs = []
        long_trans = transitions_for(ep, scene_ids, False)
        for s in want:
            # giữ globalOffset + chuyển cảnh theo vị trí thật của cảnh trong video → dùng chung cache với lần render đầy đủ
            i = scene_ids.index(s)
            cum = sum(timing["items"][x]["duration"] for x in scene_ids[:i])
            j, _, _ = plan_sequence(channel, ep, timing, [s], args.portrait,
                                    seg_root / ("portrait" if args.portrait else "long"), scale, fps, crf, fmt,
                                    force=args.force or args.profile, base_offset=cum,
                                    trans=None if args.portrait else [long_trans[i]])
            jobs += j
        for j in jobs:
            j["profile"] = args.profile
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
    secs_left = ([long_plan[2]] if long_plan else []) + [p[4] for p in short_plans]
    to_finish = len(secs_left)
    run_jobs(all_jobs, workers, sum(secs_left) * FINISH_COST)

    step("Ghép hình + tiếng")
    report_finish(secs_left, to_finish)
    if long_plan:
        _, segs, total = long_plan
        silent = ep.build / f"{tag}_long_video.mp4"
        concat_video(segs, silent)
        wav = ep.build / f"{tag}_long_audio.wav"
        build_audio(channel, ep, timing, scene_ids, total, wav, seed, segs)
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
        secs_left.pop(0)
        report_finish(secs_left, to_finish)

    shorts_out = []
    for sh, items, _, segs, total in short_plans:
        silent = ep.build / f"{tag}_short_{sh['id']}_video.mp4"
        concat_video(segs, silent)
        wav = ep.build / f"{tag}_short_{sh['id']}_audio.wav"
        build_audio(channel, ep, timing, items, total, wav, seed + 1, segs)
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
        secs_left.pop(0)
        report_finish(secs_left, to_finish)
    if short_plans:
        manifest["shorts"] = shorts_out

    if not args.preview:
        write_json(ep.output / "manifest.json", manifest)
    if not loud:
        warn("Bản này dùng giọng ước lượng (không có tiếng đọc) — chỉ để duyệt hình ảnh và nhịp.")
    print()
    ok(f"Kiểm tra nhanh video cuối: python tools/snap.py {ep.path.name} --video output/{'preview/' if args.preview else ''}{ep.slug}.mp4")


if __name__ == "__main__":
    main()
