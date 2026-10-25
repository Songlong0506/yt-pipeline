"""Nhạc nền: tự tổng hợp (không lo bản quyền) hoặc dùng file của bạn, có tự giảm âm khi có giọng.

    python tools/music.py thu.wav 60        # nghe thử 60 giây nhạc nền tự tổng hợp
"""
from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

import numpy as np

from common import ROOT, SAMPLE_RATE, ffmpeg_bin, write_wav

SR = SAMPLE_RATE

# Vòng hợp âm (bậc trong âm giai thứ tự nhiên): i – VI – III – VII  (ví dụ Am – F – C – G)
PROGRESSIONS = [
    [(0, "m"), (8, "M"), (3, "M"), (10, "M")],
    [(0, "m"), (5, "m"), (8, "M"), (7, "m")],
    [(0, "m"), (8, "M"), (5, "m"), (10, "M")],
]
ROOTS_HZ = [110.0, 116.54, 123.47, 130.81, 138.59, 146.83]  # A2 … D3


def _chord(root_hz: float, semis: int, quality: str) -> list[float]:
    base = root_hz * 2 ** (semis / 12)
    third = 3 if quality == "m" else 4
    return [base, base * 2 ** (third / 12), base * 2 ** (7 / 12), base * 2]


def _env(n: int, att: float, rel: float) -> np.ndarray:
    e = np.ones(n, dtype=np.float32)
    a = min(n, int(att * SR))
    r = min(n - a, int(rel * SR))
    if a:
        e[:a] = np.linspace(0, 1, a, dtype=np.float32) ** 2
    if r:
        e[-r:] *= np.linspace(1, 0, r, dtype=np.float32) ** 1.5
    return e


def synth_bed(seconds: float, seed: int = 0) -> np.ndarray:
    """Pad ấm + arpeggio nhẹ + bass mềm. Tất định theo seed (mỗi tập một biến thể)."""
    rng = np.random.default_rng(seed)
    root = ROOTS_HZ[seed % len(ROOTS_HZ)]
    prog = PROGRESSIONS[(seed // 7) % len(PROGRESSIONS)]
    bpm = 84 + (seed % 5) * 3
    beat = 60.0 / bpm
    chord_len = beat * 8  # 2 ô nhịp mỗi hợp âm
    n_total = int(seconds * SR) + 1
    out = np.zeros(n_total, dtype=np.float32)

    k = 0
    t_chord = 0.0
    while t_chord < seconds:
        semis, q = prog[k % len(prog)]
        freqs = _chord(root, semis, q)
        start = int(t_chord * SR)
        seg_len = int((chord_len + 1.6) * SR)  # chồng lên hợp âm sau cho mượt
        end = min(n_total, start + seg_len)
        n = end - start
        if n <= 0:
            break
        t = np.arange(n, dtype=np.float32) / SR
        env = _env(n, 1.1, 1.8)
        pad = np.zeros(n, dtype=np.float32)
        for j, f in enumerate(freqs):
            det = 1 + (rng.random() - 0.5) * 0.004
            for h, amp in ((1, 1.0), (2, 0.35), (3, 0.12)):
                pad += amp * np.sin(2 * np.pi * f * det * h * t + j)
        pad *= (0.85 + 0.15 * np.sin(2 * np.pi * 0.21 * t + k)) * env * 0.05
        bass = 0.11 * np.sin(2 * np.pi * (freqs[0] / 2) * t) * _env(n, 0.35, 1.4)
        out[start:end] += pad + bass

        # arpeggio nốt móc đơn, vào từ hợp âm thứ 3, nghỉ mỗi 8 hợp âm một lần
        if k >= 2 and (k % 8) != 7:
            pattern = [0, 1, 2, 1, 3, 2, 1, 2]
            step = beat / 2
            for i in range(16):
                ts = t_chord + i * step
                if ts >= seconds:
                    break
                f = freqs[pattern[i % 8]] * 2
                s0 = int(ts * SR)
                ln = min(n_total - s0, int(0.9 * SR))
                if ln <= 0:
                    continue
                tt = np.arange(ln, dtype=np.float32) / SR
                pl = (np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 5.5)
                vel = 0.030 * (0.75 + 0.25 * ((i % 4) == 0))
                out[s0:s0 + ln] += vel * pl.astype(np.float32)
        t_chord += chord_len
        k += 1

    # fade đầu/cuối
    fi, fo = int(2.0 * SR), int(2.5 * SR)
    out[:fi] *= np.linspace(0, 1, min(fi, len(out)), dtype=np.float32)
    out[-fo:] *= np.linspace(1, 0, min(fo, len(out)), dtype=np.float32)
    return normalize_rms(out, -18.0)


def normalize_rms(x: np.ndarray, target_db: float) -> np.ndarray:
    rms = float(np.sqrt(np.mean(x.astype(np.float64) ** 2)) or 1e-9)
    return (x * (10 ** (target_db / 20) / rms)).astype(np.float32)


def load_music_file(path: Path, seconds: float) -> np.ndarray:
    """Đọc file nhạc bằng ffmpeg, lặp lại cho đủ dài."""
    cmd = [ffmpeg_bin(), "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.float32)
    n = int(seconds * SR) + 1
    if len(x) == 0:
        raise RuntimeError(f"Không đọc được nhạc: {path}")
    reps = math.ceil(n / len(x))
    x = np.tile(x, reps)[:n].copy()
    fo = int(2.5 * SR)
    x[-fo:] *= np.linspace(1, 0, min(fo, len(x)), dtype=np.float32)
    return normalize_rms(x, -18.0)


def duck(music: np.ndarray, voice: np.ndarray, base_db: float, duck_db: float) -> np.ndarray:
    """Giảm nhạc khi có giọng nói (attack 60 ms, release 450 ms)."""
    win = int(0.02 * SR)
    n = len(voice) // win
    if n == 0:
        return music * (10 ** (base_db / 20))
    env = np.sqrt(np.mean(voice[: n * win].reshape(n, win).astype(np.float64) ** 2, axis=1))
    active = (env > 0.008).astype(np.float64)
    a_att = 1 - math.exp(-1 / (0.06 / 0.02))
    a_rel = 1 - math.exp(-1 / (0.45 / 0.02))
    sm = np.empty(n)
    v = 0.0
    for i in range(n):
        tgt = active[i]
        v += (tgt - v) * (a_att if tgt > v else a_rel)
        sm[i] = v
    gain = 10 ** ((base_db - duck_db * sm) / 20)
    g = np.repeat(gain, win).astype(np.float32)
    if len(g) < len(music):
        g = np.concatenate([g, np.full(len(music) - len(g), g[-1] if len(g) else 1.0, dtype=np.float32)])
    return music * g[: len(music)]


def music_for(channel: dict, seconds: float, seed: int) -> np.ndarray:
    f = (channel.get("music") or {}).get("file") or ""
    if f:
        p = Path(f) if Path(f).is_absolute() else ROOT / f
        if p.exists():
            return load_music_file(p, seconds)
        print(f"  ⚠ Không thấy nhạc {p} — dùng nhạc tự tổng hợp", flush=True)
    return synth_bed(seconds, seed)


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "music_preview.wav")
    sec = float(sys.argv[2]) if len(sys.argv) > 2 else 45
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    write_wav(out, synth_bed(sec, seed) * 0.5, channels=2)
    print(f"✓ {out} ({sec:.0f}s)")
