"""Hồ sơ ngắn của một hoặc vài cảnh: mọi thứ cần để viết/soát cảnh mà không phải mò build/timing.json (file rất to).

    python tools/brief.py <tập> 05                # một cảnh
    python tools/brief.py <tập> 05,07 11-13       # nhiều cảnh / khoảng cảnh
    python tools/brief.py <tập> 05 --no-words     # bỏ dòng thời điểm từng từ

In ra: chương, thời lượng, lúc giọng đọc bắt đầu/kết thúc, cảnh có nằm trong Short không, lời đọc có gắn giây của từng
cue (`[[split@3.42]]`), mô tả hình, thời điểm từng từ, và các dòng nói về cảnh này trong sổ tay build/PROGRESS.md
(dòng kế hoạch + dòng trạng thái). Mọi mốc giây tính từ đầu cảnh — đúng hệ thời gian của V.cue / V.wordAt / t.
"""
from __future__ import annotations

import argparse
import re

from common import die, read_json, resolve_episode, warn

NOTEBOOK = "PROGRESS.md"


def scene_ids(ep, specs: list[str]) -> list[str]:
    """'05', '05,07', '11-13' → danh sách id theo thứ tự trong script.json."""
    all_ids = [str(s["id"]) for s in ep.scenes()]
    want: list[str] = []
    for spec in specs:
        for part in [p for p in spec.split(",") if p.strip()]:
            part = part.strip()
            if "-" in part and part not in all_ids:
                a, b = part.split("-", 1)
                if a not in all_ids or b not in all_ids:
                    die(f"Không có cảnh '{a if a not in all_ids else b}' trong script.json")
                i, j = all_ids.index(a), all_ids.index(b)
                want += all_ids[min(i, j): max(i, j) + 1]
            elif part in all_ids:
                want.append(part)
            else:
                die(f"Không có cảnh '{part}' trong script.json (có: {', '.join(all_ids)})")
    return list(dict.fromkeys(want))


def narration_with_cues(text: str, cues: dict) -> str:
    """[[ten]] → [[ten@giây]] (giây theo build/timing.json); cue chưa có mốc giữ nguyên kèm dấu ?."""
    def sub(m: re.Match) -> str:
        name = m.group(1)
        return f"[[{name}@{cues[name]:.2f}]]" if name in cues else f"[[{name}@?]]"
    return re.sub(r"\[\[([\w-]+)\]\]", sub, text)


def notebook_lines(text: str, sid: str) -> list[str]:
    """Các dòng trong sổ tay bắt đầu bằng id cảnh: '- 05 …', '- 05★ …', '- [x] 05 — …'."""
    pat = re.compile(rf"^\s*-\s+(?:\[[ xX]\]\s+)?{re.escape(sid)}(?![\w])")
    return [ln.rstrip() for ln in text.splitlines() if pat.match(ln)]


def brief(ep, timing: dict, sid: str, words: bool = True, notebook: str = "") -> list[str]:
    sc = ep.scene(sid)
    it = (timing.get("items") or {}).get(sid) or {}
    cues = {k: float(v) for k, v in (it.get("cues") or {}).items()}
    in_shorts = [str(sh["id"]) for sh in ep.shorts() if sid in [str(x) for x in sh.get("scenes", [])]]
    html = ep.scene_file(sc)
    head = [f"Cảnh {sid}"]
    if sc.get("chapter"):
        head.append(f"chương “{sc['chapter']}”")
    if it:
        head.append(f"dài {float(it.get('duration', 0)):.2f}s")
        head.append(f"giọng {float(it.get('voice_offset', 0)):.2f}→{float(it.get('voice_end', 0)):.2f}s")
    else:
        head.append("chưa có trong timing.json — chạy voice.py")
    if in_shorts:
        head.append("★ nằm trong Short " + ", ".join(in_shorts) + " (phải đẹp cả 9:16)")
    if sc.get("author_insight"):
        head.append("author_insight")
    if sc.get("transition"):
        head.append(f"chuyển cảnh: {sc['transition']}")
    if sc.get("min_duration"):
        head.append(f"min_duration {sc['min_duration']}")
    out = ["## " + " · ".join(head),
           f"- File: {html.relative_to(ep.path).as_posix()}" + ("" if html.exists() else " (chưa có)"),
           f"- Lời đọc: {narration_with_cues(sc.get('narration', ''), cues)}",
           f"- Hình dự kiến: {sc.get('visual', '')}"]
    if cues:
        out.append("- Cue: " + " · ".join(f"{k} {v:.2f}" for k, v in sorted(cues.items(), key=lambda x: x[1])))
    if words and it.get("words"):
        out.append("- Từng từ: " + " ".join(f"{w['w']}·{float(w['s']):.2f}" for w in it["words"]))
    for ln in notebook_lines(notebook, sid):
        out.append("- Sổ tay: " + ln.strip().lstrip("-").strip())
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="Hồ sơ ngắn của cảnh: lời đọc + mốc cue/từ + mô tả hình + dòng sổ tay")
    ap.add_argument("episode")
    ap.add_argument("scenes", nargs="+", help="id cảnh: 05 · 05,07 · 11-13")
    ap.add_argument("--no-words", action="store_true", help="không in thời điểm từng từ")
    args = ap.parse_args()
    ep = resolve_episode(args.episode)
    timing = read_json(ep.timing_path) or {}
    if not timing:
        warn("Chưa có build/timing.json — chưa có mốc giây (chạy: python tools/voice.py " + ep.path.name + ")")
    elif timing.get("script_hash") != ep.narration_hash():
        warn("Lời đọc đã đổi sau lần chạy voice.py — mốc giây có thể lệch. Nên chạy lại voice.py.")
    nb = ep.build / NOTEBOOK
    notebook = nb.read_text(encoding="utf-8") if nb.exists() else ""
    blocks = [brief(ep, timing, sid, not args.no_words, notebook) for sid in scene_ids(ep, args.scenes)]
    print("\n\n".join("\n".join(b) for b in blocks))


if __name__ == "__main__":
    main()
