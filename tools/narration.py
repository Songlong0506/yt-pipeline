"""Lời đọc: cue [[tên]], tách từ, ước lượng thời gian đọc.
"""
from __future__ import annotations

import re


CUE_RE = re.compile(r"\[\[([A-Za-z0-9_\-]+)\]\]")


def strip_marks(text: str) -> str:
    """Bỏ [[cue]] và *nhấn mạnh* khỏi lời đọc."""
    text = CUE_RE.sub("", text or "")
    text = text.replace("*", "")
    return re.sub(r"\s+", " ", text).strip()


def parse_narration(text: str) -> tuple[str, list[str], dict[str, int]]:
    """Trả về (lời sạch, danh sách từ, {cue: chỉ số từ đứng ngay sau cue})."""
    cues: dict[str, int] = {}
    words: list[str] = []
    pos = 0
    text = (text or "").replace("*", "")
    for m in CUE_RE.finditer(text):
        words.extend(text[pos:m.start()].split())
        cues[m.group(1)] = len(words)
        pos = m.end()
    words.extend(text[pos:].split())
    return " ".join(words), words, cues


def cue_names(text: str) -> list[str]:
    return CUE_RE.findall(text or "")


_PUNCT_PAUSE = {",": 1.0, ";": 1.2, ":": 1.1, "—": 1.0, "–": 1.0, ".": 2.0, "!": 2.0, "?": 2.0, "…": 2.2}


def word_units(word: str) -> tuple[float, float]:
    """(số đơn vị đọc, đơn vị nghỉ sau từ) — 1 đơn vị ≈ 1 âm tiết."""
    core = word.strip("\"'“”‘’()[]")
    pause = 0.0
    if core:
        last = core[-1]
        if core.endswith("..."):
            pause = 2.2
        elif last in _PUNCT_PAUSE:
            pause = _PUNCT_PAUSE[last]
    core = core.rstrip(".,;:!?…—–")
    if not core:
        return 0.3, pause
    digits = re.sub(r"\D", "", core)
    if digits and len(digits) >= len(core) - 1:
        units = 1.0 + 1.6 * max(0, len(digits) - 1)       # "2026" đọc thành nhiều âm tiết
    elif core.isupper() and 2 <= len(core) <= 5 and core.isalpha():
        units = float(len(core))                           # viết tắt đọc từng chữ: L-L-M
    elif re.search(r"[A-Za-z]{7,}", core) and not re.search(r"[À-ỹ]", core):
        units = 2.2                                        # từ tiếng Anh dài
    else:
        units = 1.0
    return units, pause


def estimate_seconds(text: str, rate: float) -> float:
    _, words, _ = parse_narration(text)
    total = sum(sum(word_units(w)) for w in words)
    return total / max(rate, 0.5)
