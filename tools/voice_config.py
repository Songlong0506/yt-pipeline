"""Hồ sơ giọng đọc (channel.yaml → voice.profiles): mỗi hồ sơ = một engine TTS + tham số của nó.

Đổi giọng = đổi voice.backend sang tên hồ sơ khác (hoặc ⚙ Cài đặt). Tạo giọng: tools/voice.py.
"""
from __future__ import annotations

import os
from pathlib import Path

from core import load_env


# Mỗi hồ sơ = một engine TTS + tham số của nó. Đổi giọng = đổi voice.backend sang tên hồ sơ khác (hoặc ⚙ Cài đặt).
VOICE_ENGINES = ("estimate", "recorded", "vieneu", "elevenlabs", "edge", "command")


VOICE_ENGINE_LABEL = {"estimate": "Ước lượng (không tiếng)", "recorded": "Tự thu âm", "vieneu": "VieNeu-TTS",
                      "elevenlabs": "ElevenLabs", "edge": "Edge TTS", "command": "Lệnh tuỳ chỉnh"}


# khoá chỉ để mô tả/định vị — không đổi giọng nên không tính vào cache (đổi chúng không phải tạo giọng lại)
VOICE_META_KEYS = ("engine", "label", "python", "pronounce", "api_key_env", "note")


def voice_profiles(channel: dict) -> dict[str, dict]:
    """Mọi hồ sơ giọng chọn được: {tên: {"engine": …, "label": …, …tham số}}.
    estimate/recorded luôn có. Mục cũ voice.vieneu / voice.edge / voice.command vẫn là hồ sơ cùng tên
    (trừ khi voice.profiles đã có tên đó)."""
    v = channel["voice"]
    out: dict[str, dict] = {"estimate": {"engine": "estimate"}, "recorded": {"engine": "recorded"}}
    for legacy in ("vieneu", "edge", "command"):
        cfg = v.get(legacy)
        if legacy == "command":
            if cfg:
                out["command"] = {"engine": "command", "command": cfg}
        elif isinstance(cfg, dict) and cfg:
            out[legacy] = {"engine": legacy, **cfg}
    for name, cfg in (v.get("profiles") or {}).items():
        if isinstance(cfg, dict):
            out[str(name)] = {"engine": cfg.get("engine") or str(name), **cfg}
    for name, cfg in out.items():
        cfg.setdefault("label", name if name not in VOICE_ENGINE_LABEL else VOICE_ENGINE_LABEL[name])
    return out


def voice_profile(channel: dict, name: str | None = None, script: dict | None = None) -> tuple[str, dict]:
    """(tên, cấu hình) của hồ sơ giọng dùng cho lần này. Ưu tiên: name truyền vào > "voice" trong script.json
    của tập (ghim giọng cho một tập) > channel.yaml → voice.backend. Không có hồ sơ đó → ValueError."""
    name = name or (script or {}).get("voice") or channel["voice"].get("backend") or "estimate"
    profs = voice_profiles(channel)
    if name not in profs:
        raise ValueError(f"Không có hồ sơ giọng '{name}'. Có: {', '.join(profs)} (channel.yaml → voice.profiles)")
    cfg = profs[name]
    if cfg["engine"] not in VOICE_ENGINES:
        raise ValueError(f"Hồ sơ giọng '{name}': engine '{cfg['engine']}' không hỗ trợ. Chọn: {', '.join(VOICE_ENGINES)}")
    return name, cfg


def vieneu_python(channel: dict) -> str:
    """Python của VieNeu-TTS: của hồ sơ đang chọn nếu là VieNeu, không thì hồ sơ VieNeu đầu tiên. '' = Python này."""
    try:
        _, cur = voice_profile(channel)
    except ValueError:
        cur = {}
    profs = [cur] + list(voice_profiles(channel).values())
    return next((str(p.get("python") or "") for p in profs if p.get("engine") == "vieneu"), "")


def voice_problem(cfg: dict) -> str:
    """Vì sao hồ sơ giọng này chưa dùng được ('' = dùng được). Chỉ kiểm tra nhanh, không gọi TTS."""
    import importlib.util
    eng = cfg.get("engine")
    if eng == "vieneu":
        py = str(cfg.get("python") or "")
        if py and not Path(py).exists():
            return f"Không thấy Python của VieNeu-TTS: {py}"
        if not py and importlib.util.find_spec("vieneu") is None:
            return "Chưa cài VieNeu-TTS (pip install vieneu, hoặc đặt 'python' trong hồ sơ)"
    elif eng == "elevenlabs":
        var = cfg.get("api_key_env") or "ELEVENLABS_API_KEY"
        if not (os.environ.get(var) or load_env().get(var)):
            return f"Thiếu {var} trong file .env"
        if not cfg.get("voice_id"):
            return "Chưa có voice_id (python tools/voice.py --list-voices --voice <hồ sơ>)"
    elif eng == "edge":
        if importlib.util.find_spec("edge_tts") is None:
            return "Chưa cài edge-tts (pip install edge-tts)"
    elif eng == "command":
        if "{out}" not in str(cfg.get("command") or ""):
            return "'command' phải chứa {out}"
    elif eng not in VOICE_ENGINES:
        return f"engine '{eng}' không hỗ trợ"
    return ""
