"""ffmpeg/ffprobe và file âm thanh WAV (48 kHz, 16-bit).
"""
from __future__ import annotations

from pathlib import Path
import shutil
import wave

from core import die, run, SAMPLE_RATE


def ffmpeg_bin() -> str:
    exe = shutil.which("ffmpeg")
    if not exe:
        die("Không thấy ffmpeg trong PATH. Cài ffmpeg rồi mở lại terminal (xem README).")
    return exe


def ffprobe_bin() -> str:
    exe = shutil.which("ffprobe")
    if not exe:
        die("Không thấy ffprobe trong PATH (đi kèm ffmpeg).")
    return exe


def media_duration(path: Path) -> float:
    res = run([ffprobe_bin(), "-v", "error", "-show_entries", "format=duration",
               "-of", "default=noprint_wrappers=1:nokey=1", str(path)])
    return float(res.stdout.strip())


def normalize_audio(src: Path, dst: Path, trim: bool = True) -> None:
    """Chuyển về WAV 48 kHz mono 16-bit, cắt khoảng lặng đầu/cuối."""
    af = []
    if trim:
        sil = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.06"
        af = [sil, "areverse", sil, "areverse"]
    cmd = [ffmpeg_bin(), "-y", "-loglevel", "error", "-i", str(src)]
    if af:
        cmd += ["-af", ",".join(af)]
    cmd += ["-ar", str(SAMPLE_RATE), "-ac", "1", "-c:a", "pcm_s16le", str(dst)]
    dst.parent.mkdir(parents=True, exist_ok=True)
    run(cmd)


def read_wav(path: Path):
    import numpy as np
    with wave.open(str(path), "rb") as w:
        if w.getsampwidth() != 2:
            raise RuntimeError(f"{path} không phải WAV 16-bit (chạy lại voice.py)")
        n = w.getnframes()
        ch = w.getnchannels()
        sr = w.getframerate()
        data = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)
    if sr != SAMPLE_RATE:
        raise RuntimeError(f"{path} có sample rate {sr}, cần {SAMPLE_RATE}")
    return data


def write_wav(path: Path, data, channels: int = 1) -> None:
    import numpy as np
    data = np.clip(data, -1.0, 1.0)
    pcm = (data * 32767).astype(np.int16)
    if channels == 2 and pcm.ndim == 1:
        pcm = np.stack([pcm, pcm], axis=1)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(pcm.tobytes())


def silent_wav(path: Path, seconds: float) -> None:
    import numpy as np
    write_wav(path, np.zeros(int(round(seconds * SAMPLE_RATE)), dtype=np.float32))
