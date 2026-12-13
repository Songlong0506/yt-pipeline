"""Lệnh thường của Xưởng video (kiểm tra, giọng, render, thumbnail, đăng…): dựng dòng lệnh cho từng nút bấm và
môi trường của tiến trình con.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess
import sys

from common import AGENT_ENV, CHANNEL_ENV, DEFAULT_CHANNEL, load_channel, proxy_env, ROOT, STATE, voice_profiles
import ai_models
import evals
import tiktok

from . import episodes, evalrun


PY = sys.executable


def child_env(engine: str | None = None, ev: dict | None = None, cid: str | None = None, model: str = "",
              route: tuple[str, str] | None = None) -> dict:
    """Môi trường của tiến trình con. route = (URL, mã tuyến) của proxy nội bộ cho phiên AI (xem jobs._open_route)."""
    env = dict(os.environ)
    env[CHANNEL_ENV] = cid or DEFAULT_CHANNEL      # kênh làm việc của tiến trình con (lệnh, phiên AI và lệnh nó gọi)
    if engine:      # tiến trình AI: upload.py / tiktok.py từ chối đăng thật (common.refuse_if_agent)
        env[AGENT_ENV] = engine
    if ev:          # việc của lượt đánh giá: bản sao có state/ riêng nhưng vẫn xếp hàng chung máy render; không gửi Telegram
        env["YTP_RENDER_SLOTS"] = str(STATE / "render_slots")
        env["YTP_RENDER_TAG"] = evalrun.render_tag(ev)
        for k in [k for k in env if k.startswith("TELEGRAM_")]:
            env.pop(k)
    # để Claude (và mọi lệnh con) gọi `python` là đúng Python của .venv đang chạy giao diện
    env["PATH"] = str(Path(PY).parent) + os.pathsep + env.get("PATH", "")
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUNBUFFERED"] = "1"
    # Claude -p thoát khi hết lượt và giết mọi thứ chạy nền. Mặc định lệnh quá 2 phút bị tự chuyển xuống nền (dù skill
    # dặn chạy tiền cảnh) nên render chết giữa chừng → tắt hẳn, và cho lệnh tiền cảnh đủ giờ để chờ tới lượt và render xong.
    env["CLAUDE_CODE_DISABLE_BACKGROUND_TASKS"] = "1"
    env["BASH_DEFAULT_TIMEOUT_MS"] = env["BASH_MAX_TIMEOUT_MS"] = "21600000"
    env.update(proxy_env())
    # model chạy qua endpoint riêng / qua proxy nội bộ (🤖 AI Models): trỏ Claude Code sang đó (None = bỏ biến)
    if route:       # proxy nội bộ ở 127.0.0.1 — không được đi vòng qua proxy công ty
        for k in ("NO_PROXY", "no_proxy"):
            have = [x.strip() for x in env.get(k, "").split(",") if x.strip()]
            env[k] = ",".join(have + [x for x in ("127.0.0.1", "localhost") if x not in have])
    for k, v in ai_models.runner_env(model, route).items():
        if v is None:
            env.pop(k, None)
        else:
            env[k] = v
    return env


def tool_cmd(action: str, ep: str | None, opts: dict) -> tuple[str, list[str]]:
    def t(name: str, *a: str) -> list[str]:
        return [PY, str(ROOT / "tools" / name), *a]

    def need() -> str:
        if not ep:
            raise ValueError("Chưa chọn tập")
        return ep

    if action == "doctor":
        return "Kiểm tra môi trường", t("doctor.py")
    if action == "eval_metrics":
        eid = str(opts.get("eval") or "")
        return evalrun.eval_label(action, opts), t("evals.py", "metrics", evals.eval_dir(eid).name)
    if action == "check":
        return "Kiểm tra kịch bản", t("check.py", need())
    if action == "voice":
        return "Tạo giọng đọc", t("voice.py", need(), *(["--force"] if opts.get("force") else []))
    if action == "record_sheet":
        return "Tạo kịch bản thu âm", t("voice.py", need(), "--record-sheet")
    if action == "pronounce_try":
        word = clean_word(opts.get("word"))
        variants = [clean_word(v, 80) for v in (opts.get("variants") or []) if str(v or "").strip()][:4]
        return f"Nghe thử cách đọc: {word}", t("pronounce.py", "try", word, *variants)
    if action == "voice_sample":
        name = str(opts.get("voice") or "")
        if name not in voice_profiles(load_channel()):
            raise ValueError(f"Không có hồ sơ giọng '{name}'")
        return f"Nghe thử giọng: {name}", t("voice.py", "--sample", "--voice", name)
    if action == "render_preview":
        return "Render xem nhanh", t("render.py", need(), "--preview")
    if action == "render_full":
        return "Render bản cuối", t("render.py", need())
    if action == "render_scenes":
        ids = ",".join(x for x in str(opts.get("scenes", "")).replace(" ", "").split(",") if x.isalnum())
        if not ids:
            raise ValueError("Nhập id cảnh, vd 03,05")
        return f"Render cảnh {ids}", t("render.py", need(), "--scenes", ids, *(["--portrait"] if opts.get("portrait") else []))
    if action == "thumb":
        return "Tạo thumbnail", t("thumb.py", need())
    if action == "overview":
        return "Ảnh tổng quan" + (" (dọc)" if opts.get("portrait") else ""), \
            t("snap.py", need(), "--overview", *(["--portrait"] if opts.get("portrait") else []))
    if action == "snap_video":
        name = Path(str(opts.get("video", ""))).name
        sub = "preview/" if opts.get("preview") else ""
        return "Ảnh kiểm tra video", t("snap.py", need(), "--video", f"output/{sub}{name}")
    if action == "publish":
        # chỉ từ hộp thoại Đăng của chủ kênh (đã xem kế hoạch + tick xác nhận) — upload thật lên YouTube
        if opts.get("confirm") is not True:
            raise ValueError("Cần xác nhận trong hộp thoại Đăng trước khi upload")
        plan = episodes.publish_plan(episodes.ep_dir(need()), str(opts.get("at") or ""), bool(opts.get("private")))
        if plan["blockers"]:
            raise ValueError(" ".join(plan["blockers"]))
        if not plan["has_secret"]:
            raise ValueError("Chưa kết nối YouTube: thiếu .secrets/client_secret.json (xem README mục 5)")
        if plan["nothing_left"]:
            raise ValueError("Video dài và các Shorts của tập này đều đã upload")
        # luôn truyền --at: video dài đã upload thì giờ này vẫn là mốc xếp lịch Shorts — khớp kế hoạch vừa xem
        at = ["--private"] if opts.get("private") else ["--at", plan["long"]["at"]]
        return "Đăng YouTube (hẹn giờ)", t("upload.py", need(), *at)
    if action == "tiktok_queue":
        # chỉ từ hộp thoại TikTok của chủ kênh (đã chọn quyền riêng tư + tick xác nhận)
        if opts.get("confirm") is not True:
            raise ValueError("Cần xác nhận trong hộp thoại TikTok trước khi xếp lịch")
        privacy = str(opts.get("privacy") or "")
        if privacy not in tiktok.PRIVACY:
            raise ValueError("Chọn quyền riêng tư cho bài đăng TikTok")
        cid = episodes.ep_channel(episodes.ep_dir(need()))
        conn = tiktok.connected(cid)
        if not conn["has_app"] or not conn["has_token"]:
            raise ValueError("Chưa kết nối TikTok cho kênh này — xem README mục 5b (chạy python tools/tiktok.py login"
                             + ("" if cid == DEFAULT_CHANNEL else f" --channel {cid}") + " một lần)")
        args = [need(), "--privacy", privacy]
        if opts.get("now"):
            args.append("--now")
        elif opts.get("at"):
            args += ["--at", str(opts["at"])]
        only = [str(x) for x in (opts.get("only") or []) if str(x).replace("-", "").replace("_", "").isalnum()]
        if only:
            args += ["--only", ",".join(only)]
        args += [f for k, f in (("disable_comment", "--no-comment"), ("disable_duet", "--no-duet"),
                                ("disable_stitch", "--no-stitch")) if opts.get(k)]
        return "Đăng TikTok" + (" ngay" if opts.get("now") else " (xếp lịch)"), t("tiktok.py", *args)
    if action == "tiktok_due":
        return "TikTok: đăng Short tới giờ", t("tiktok.py", "due")
    raise ValueError(f"Lệnh không hỗ trợ: {action}")


# ------------------------------------------------------------------ phát âm lúc duyệt (không tốn AI)
def clean_word(v, limit: int = 60) -> str:
    """Từ / cách đọc chủ kênh gõ trong hộp thoại phát âm: một dòng, không rỗng, không ký tự lạ."""
    w = " ".join(str(v or "").split())
    if not w or len(w) > limit or re.search(r'["\\<>]', w):
        raise ValueError(f"Từ/cách đọc không hợp lệ: {w[:limit] or '(trống)'}")
    return w


def _pronounce(args: list[str], cid: str, timeout: int = 600) -> subprocess.CompletedProcess:
    try:
        return subprocess.run([PY, str(ROOT / "tools" / "pronounce.py"), *args], cwd=str(ROOT), env=child_env(cid=cid),
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        raise ValueError(f"pronounce.py {args[0]} chạy quá {timeout}s") from None


def pronounce_scan(d: Path) -> dict:
    """pronounce.py scan --json của một tập: từ tiếng Anh nào VieNeu đang đọc như tiếng Việt mà chủ kênh chưa chọn.
    Chạy lúc bấm Duyệt để hỏi luôn — /make-video khỏi phải dừng giữa chừng chờ chủ kênh."""
    r = _pronounce(["scan", d.name, "--json"], episodes.ep_channel(d))
    line = next((ln for ln in reversed(r.stdout.splitlines()) if ln.startswith("{")), "")
    if not line:
        raise ValueError("Không kiểm tra được phát âm: " + ((r.stderr or r.stdout).strip().splitlines() or ["?"])[-1])
    return json.loads(line)


def pronounce_decide(d: Path, word, spoken) -> None:
    """Chủ kênh chọn cách đọc một từ: spoken rỗng hoặc bằng chính từ đó = giữ nguyên chữ (pronounce.py keep)."""
    word = clean_word(word)
    spoken = " ".join(str(spoken or "").split())
    args = ["keep", word] if not spoken or spoken == word else ["set", word, clean_word(spoken, 80)]
    r = _pronounce(args, episodes.ep_channel(d), timeout=60)
    if r.returncode:
        raise ValueError(((r.stderr or r.stdout).strip().splitlines() or ["Không lưu được cách đọc"])[-1])
