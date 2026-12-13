"""⚙ Cài đặt: giọng đọc, style, số việc AI song song, tỉ giá, ngân sách — đọc và ghi vào channel.yaml.
"""
from __future__ import annotations

import common
from common import (active_style, channel_list, current_channel, DEFAULT_CHANNEL, load_channel, ROOT,
    set_channel_value, STATE, styles, VOICE_ENGINE_LABEL, voice_problem, voice_profile, voice_profiles)
import costs

from . import agents, aimodels


PARALLEL_MAX = 10      # trần an toàn cho studio.claude_parallel


def claude_parallel() -> int:
    try:
        return max(1, min(PARALLEL_MAX, int(load_channel(DEFAULT_CHANNEL)["studio"].get("claude_parallel", 3))))
    except (TypeError, ValueError):
        return 3


def call_log() -> bool:
    """Cho phiên AI đi qua proxy nội bộ để ghi từng lần gọi API (🧾 Nhật ký AI). channel.yaml → studio.call_log, mặc định bật.
    Tắt thì endpoint chuẩn OpenAI không chạy được."""
    v = load_channel(DEFAULT_CHANNEL)["studio"].get("call_log", True)
    return str(v).strip().lower() not in ("false", "0", "no", "off")


VOICE_SAMPLES = STATE / "voice_samples"     # voice.py --sample ghi file nghe thử vào đây


def voice_state() -> dict:
    """Hồ sơ giọng cho ⚙ Cài đặt: đang chọn hồ sơ nào, hồ sơ nào chưa dùng được và vì sao, đã có file nghe thử chưa."""
    ch = load_channel()
    cur = str(ch["voice"].get("backend") or "estimate")
    out = []
    for name, cfg in voice_profiles(ch).items():
        smp = VOICE_SAMPLES / f"{name}.wav"
        out.append({"name": name, "label": str(cfg.get("label") or name), "engine": cfg["engine"],
                    "engine_label": VOICE_ENGINE_LABEL.get(cfg["engine"], cfg["engine"]), "problem": voice_problem(cfg),
                    "sample": f"/state/voice_samples/{name}.wav?v={int(smp.stat().st_mtime)}" if smp.exists() else ""})
    return {"current": cur, "profiles": out}


def voice_label() -> str:
    try:
        name, cfg = voice_profile(load_channel())
        return str(cfg.get("label") or name)
    except ValueError:
        return "?"


def style_state(ch: dict | None = None) -> dict:
    """Style làm video cho ⚙ Cài đặt: style đang bật (channel.yaml → brand.style) + mọi style trong styles/."""
    cur = active_style(ch or load_channel())
    lst = [{"name": n, "label": c["label"], "description": c["description"], "theme": c["theme"], "problem": c["problem"]}
           for n, c in styles().items()]
    return {"current": cur, "label": next((x["label"] for x in lst if x["name"] == cur), cur), "styles": lst}


def channel_brief(cid: str | None = None) -> dict:
    cid = cid or current_channel()
    ch = load_channel(cid)["channel"]
    return {"id": cid, "name": str(ch.get("name") or cid), "file": common.channel_file(cid).relative_to(ROOT).as_posix()}


def settings_state() -> dict:
    c = costs.settings()
    return {"claude_parallel": claude_parallel(), "parallel_max": PARALLEL_MAX,
            "usd_to_vnd": c["usd_to_vnd"], "budget_month_usd": c["budget_month_usd"],
            "models": agents.task_models(), "model_info": agents.task_models_info(), "model_tasks": agents.MODEL_TASKS,
            "model_options": aimodels.task_options(), "ai": agents.engine_state(), "voice": voice_state(), "style": style_state(),
            "channel": channel_brief(), "channels": channel_list()}


def save_settings(data: dict) -> dict:
    """Ghi các cài đặt chỉnh được trong giao diện (⚙ Cài đặt). Giọng đọc và style là của kênh đang chọn (kênh thêm: ghi vào
    channels/<id>/channel.yaml); còn lại là cài đặt chung của xưởng (channel.yaml gốc, state/studio.json)."""
    cid = current_channel()
    own = None if cid == DEFAULT_CHANNEL else cid
    def num(k: str, lo: float, hi: float, as_int: bool = False):
        try:
            v = float(data[k])
        except (TypeError, ValueError):
            raise ValueError(f"{k}: phải là số") from None
        if not lo <= v <= hi:
            raise ValueError(f"{k}: phải trong khoảng {lo:g}–{hi:g}")
        return int(v) if as_int or v.is_integer() else v
    if "voice" in data:
        name = str(data["voice"] or "")
        if name not in voice_profiles(load_channel()):
            raise ValueError(f"Không có hồ sơ giọng '{name}' (channel.yaml → voice.profiles)")
        set_channel_value("voice", "backend", name, own)
    if "style" in data:
        name = str(data["style"] or "")
        all_ = styles()
        if name not in all_:
            raise ValueError(f"Không có style '{name}' (thư mục styles/)")
        if all_[name]["problem"]:
            raise ValueError(f"Style '{name}' chưa dùng được: {all_[name]['problem']}")
        set_channel_value("brand", "style", name, own)
    if isinstance(data.get("models"), dict):
        agents.set_task_models(data["models"])
    if "claude_parallel" in data:
        set_channel_value("studio", "claude_parallel", num("claude_parallel", 1, PARALLEL_MAX, True))
    if "usd_to_vnd" in data:
        set_channel_value("costs", "usd_to_vnd", num("usd_to_vnd", 0, 1e6))
    if "budget_month_usd" in data:
        set_channel_value("costs", "budget_month_usd", num("budget_month_usd", 0, 1e6))
    return settings_state()
