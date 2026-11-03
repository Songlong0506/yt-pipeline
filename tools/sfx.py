"""Hiệu ứng âm thanh (pop, whoosh, ding…): tự tổng hợp bằng code — không lo bản quyền, tất định.

Các cảnh ghi sự kiện âm thanh qua lib.js (V.sfx, hoặc tự động khi V.show from 'pop', chuyển cảnh, camera…).
render.py lưu sự kiện của mỗi đoạn vào <đoạn>.sfx.json rồi trộn vào tiếng ở bước ghép.

    python tools/sfx.py thu.wav            # nghe thử toàn bộ bộ âm thanh, mỗi âm cách nhau 0.8s
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

from common import SAMPLE_RATE, write_wav

SR = SAMPLE_RATE
NAMES = ["pop", "click", "tick", "type", "ding", "whoosh", "swish", "thud", "pen", "boop", "rise"]


def _t(sec: float) -> np.ndarray:
    return np.arange(int(sec * SR), dtype=np.float32) / SR


def _sweep(f0: float, f1: float, sec: float, curve: float = 1.0) -> np.ndarray:
    """Sóng sin quét tần số f0 → f1 (pha tích luỹ để không bị gãy)."""
    t = _t(sec)
    x = (t / sec) ** curve
    f = f0 + (f1 - f0) * x
    return np.sin(2 * np.pi * np.cumsum(f) / SR).astype(np.float32)


def _noise(sec: float, seed: int) -> np.ndarray:
    return np.random.default_rng(seed).uniform(-1, 1, int(sec * SR)).astype(np.float32)


def _bandpass(x: np.ndarray, fc: np.ndarray | float, q: float = 1.2) -> np.ndarray:
    """Lọc dải thông (state-variable filter), tần số trung tâm có thể đổi theo thời gian."""
    fc = np.broadcast_to(np.asarray(fc, dtype=np.float64), x.shape)
    out = np.empty_like(x)
    lo = bp = 0.0
    damp = 1.0 / q
    for i in range(len(x)):
        f = 2 * math.sin(math.pi * min(fc[i], SR / 6) / SR)
        hp = x[i] - lo - damp * bp
        bp += f * hp
        lo += f * bp
        out[i] = bp
    return out


def _env(n: int, att: float, dec: float) -> np.ndarray:
    t = np.arange(n, dtype=np.float32) / SR
    a = np.clip(t / max(att, 1e-4), 0, 1)
    return (a * np.exp(-np.maximum(0, t - att) / dec)).astype(np.float32)


def _norm(x: np.ndarray, peak: float = 0.9) -> np.ndarray:
    m = float(np.max(np.abs(x))) or 1.0
    return (x * (peak / m)).astype(np.float32)


# ------------------------------------------------------------------ từng âm
def pop(seed: int = 0) -> np.ndarray:
    s = _sweep(950, 280, 0.09, 0.5) * _env(int(0.09 * SR), 0.002, 0.03)
    c = _bandpass(_noise(0.012, seed), 3000, 2) * _env(int(0.012 * SR), 0.0005, 0.003)
    s[: len(c)] += c * 0.6
    return _norm(s)


def click(seed: int = 0) -> np.ndarray:
    s = np.sin(2 * np.pi * 2400 * _t(0.03)) * _env(int(0.03 * SR), 0.0005, 0.006)
    s[: int(0.004 * SR)] += _noise(0.004, seed) * 0.5
    return _norm(s, 0.7)


def tick(seed: int = 0, dur: float = 0.0) -> np.ndarray:
    one = (np.sin(2 * np.pi * 3100 * _t(0.025)) * _env(int(0.025 * SR), 0.0005, 0.005)).astype(np.float32)
    if dur <= 0.1:
        return _norm(one, 0.6)
    n = int((dur + 0.05) * SR)
    out = np.zeros(n, dtype=np.float32)
    k = 0
    t = 0.0
    while t < dur:
        s = int(t * SR)
        g = 0.55 + 0.45 * (t / dur)
        out[s: s + len(one)] += one[: n - s] * g
        k += 1
        t += 0.045 + 0.04 * (t / dur) ** 2  # chậm dần như bộ đếm sắp dừng
    return _norm(out, 0.6)


def type_(seed: int = 0, dur: float = 0.6) -> np.ndarray:
    rng = np.random.default_rng(seed)
    dur = max(0.15, min(dur, 6.0))
    n = int((dur + 0.05) * SR)
    out = np.zeros(n, dtype=np.float32)
    t = 0.0
    while t < dur:
        ln = int(0.012 * SR)
        fc = 1800 + rng.uniform(-500, 700)
        k = _bandpass(_noise(0.012, int(rng.integers(1 << 30))), fc, 1.6) * _env(ln, 0.0005, 0.003)
        s = int(t * SR)
        out[s: s + ln] += k[: n - s] * rng.uniform(0.6, 1.0)
        t += rng.uniform(0.055, 0.11)
    return _norm(out, 0.55)


def ding(seed: int = 0) -> np.ndarray:
    t = _t(1.2)
    f = 1318.5
    s = (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.5) + 0.45 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / 0.18)
         + 0.2 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t / 0.08))
    s[: int(0.003 * SR)] *= np.linspace(0, 1, int(0.003 * SR))
    return _norm(s, 0.6)


def _air(sec: float, f0: float, fpk: float, f1: float, peak_at: float, seed: int) -> np.ndarray:
    n = int(sec * SR)
    x = np.linspace(0, 1, n)
    fc = np.where(x < peak_at, f0 + (fpk - f0) * (x / peak_at), fpk + (f1 - fpk) * ((x - peak_at) / (1 - peak_at)))
    s = _bandpass(_noise(sec, seed), fc, 0.9)
    env = np.where(x < peak_at, (x / peak_at) ** 1.6, ((1 - x) / (1 - peak_at)) ** 1.3)
    return _norm(s * env)


def whoosh(seed: int = 0) -> np.ndarray:
    return _norm(_air(0.6, 250, 2200, 500, 0.62, seed), 0.8)


def swish(seed: int = 0) -> np.ndarray:
    return _norm(_air(0.32, 600, 3600, 1400, 0.55, seed), 0.6)


def thud(seed: int = 0) -> np.ndarray:
    s = _sweep(130, 48, 0.32, 0.6) * _env(int(0.32 * SR), 0.003, 0.09)
    s += _bandpass(_noise(0.32, seed), 200, 1) * _env(int(0.32 * SR), 0.001, 0.03) * 0.8
    return _norm(s, 0.9)


def pen(seed: int = 0, dur: float = 0.5) -> np.ndarray:
    dur = max(0.15, min(dur, 1.5))
    n = int(dur * SR)
    x = np.arange(n) / SR
    am = 0.55 + 0.45 * np.sin(2 * np.pi * 23 * x + seed)
    s = _bandpass(_noise(dur, seed), 2600 + 500 * np.sin(2 * np.pi * 3 * x), 2.5) * am
    env = np.minimum(1, x / 0.03) * np.minimum(1, (dur - x) / 0.06)
    return _norm(s * env, 0.4)


def boop(seed: int = 0) -> np.ndarray:
    a = np.sin(2 * np.pi * 523 * _t(0.12)) * _env(int(0.12 * SR), 0.004, 0.06)
    b = np.sin(2 * np.pi * 392 * _t(0.2)) * _env(int(0.2 * SR), 0.004, 0.09)
    out = np.zeros(int(0.32 * SR), dtype=np.float32)
    out[: len(a)] += a
    out[int(0.1 * SR): int(0.1 * SR) + len(b)] += b
    return _norm(out, 0.6)


def rise(seed: int = 0) -> np.ndarray:
    s = _sweep(320, 980, 0.42, 1.6) * np.minimum(1, _t(0.42) / 0.3) * np.exp(-np.maximum(0, _t(0.42) - 0.32) / 0.04)
    s += 0.3 * _air(0.42, 400, 2600, 3000, 0.9, seed)
    return _norm(s, 0.6)


SYNTH = {"pop": pop, "click": click, "tick": tick, "type": type_, "ding": ding, "whoosh": whoosh, "swish": swish,
         "thud": thud, "pen": pen, "boop": boop, "rise": rise}
WITH_DUR = {"tick", "type", "pen"}
LEVEL = {"pop": 0.8, "click": 0.6, "tick": 0.5, "type": 0.5, "ding": 0.55, "whoosh": 0.75, "swish": 0.6,
         "thud": 0.9, "pen": 0.45, "boop": 0.6, "rise": 0.6}


def merge_events(events: list[dict]) -> list[dict]:
    """Gộp các âm trùng tên đứng sát nhau (< 45 ms) — ví dụ 3 thẻ cùng pop một lúc → một tiếng to hơn chút."""
    out: list[dict] = []
    for e in sorted(events, key=lambda e: e["at"]):
        if e.get("name") not in SYNTH:
            continue
        last = next((o for o in reversed(out) if o["name"] == e["name"]), None)
        if last and e["at"] - last["at"] < 0.045:
            last["gain"] = min(1.4, max(last["gain"], e["gain"]) * 1.12)
            last["dur"] = max(last.get("dur", 0), e.get("dur", 0))
            continue
        out.append(dict(e))
    return out


def render_track(events: list[dict], n: int) -> np.ndarray:
    """Dựng track hiệu ứng dài n mẫu từ danh sách {name, at (giây tuyệt đối), gain, dur}."""
    out = np.zeros(n, dtype=np.float32)
    cache: dict[tuple, np.ndarray] = {}
    for i, e in enumerate(merge_events(events)):
        name = e["name"]
        seed = int(e["at"] * 1000) % 9973
        if name in WITH_DUR:
            snd = SYNTH[name](seed, float(e.get("dur") or 0))
        else:
            key = (name, seed % 4)  # 4 biến thể mỗi âm cho đỡ lặp y hệt
            if key not in cache:
                cache[key] = SYNTH[name](key[1])
            snd = cache[key]
        s = int(round(e["at"] * SR))
        if s >= n or s < 0:
            continue
        ln = min(len(snd), n - s)
        out[s: s + ln] += snd[:ln] * float(e.get("gain", 1)) * LEVEL.get(name, 0.6)
    return out


if __name__ == "__main__":
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "sfx_preview.wav")
    evs = [{"name": nm, "at": 0.3 + i * 0.8, "gain": 1, "dur": 0.6} for i, nm in enumerate(NAMES)]
    track = render_track(evs, int((0.3 + len(NAMES) * 0.8 + 1) * SR))
    write_wav(path, track * 0.8, channels=2)
    print(f"✓ {path} — thứ tự: {', '.join(NAMES)}")
