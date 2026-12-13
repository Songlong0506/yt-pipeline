"""Từ điển phát âm cho giọng TTS: nghe thử các cách đọc, lưu cách đúng, và rà từ tiếng Anh chưa có cách đọc.

    python tools/pronounce.py try "AI agent" "ây ai ây giần" "ây-ai ây-giừn"   # tạo file nghe thử từng cách
    python tools/pronounce.py set "AI agent" "ây-ai ây-giừn"                   # lưu vào channel.yaml (mọi tập)
    python tools/pronounce.py keep n8n                                         # chủ kênh nghe rồi: để nguyên chữ là đúng
    python tools/pronounce.py scan <tập> [--json]                              # từ tiếng Anh trong lời đọc + cách đọc hiện tại
    python tools/pronounce.py show "Mình dùng AI agent và multi-agent"         # câu này sẽ được gửi sang TTS thế nào

`try` luôn thêm 2 phương án để so: để nguyên chữ gốc, và cách đọc hiện có trong từ điển (nếu có).
File nghe thử ở state/pronounce/<từ>/ — mở index.html trong trình duyệt để nghe lần lượt.
"""
from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path

from common import ROOT, STATE, die, info, load_channel, ok, resolve_episode, step, warn

CARRIER = "Hôm nay mình giải thích {} hoạt động thế nào, và khi nào nên dùng {}."

# Âm tiết tiếng Việt viết không dấu vẫn hợp lệ (vd "con", "hai", "khi") → không coi là tiếng Anh.
_VI_SYL = re.compile(r"^(ngh|ng|nh|ch|gh|gi|kh|ph|qu|th|tr|[bcdđghklmnpqrstvx])?"
                     r"(uye|uya|uyu|ieu|yeu|uoi|uou|oai|oay|oeo|uay|uây|"
                     r"ai|ao|au|ay|eo|eu|ia|ie|iu|oa|oe|oi|oo|ua|ue|ui|uo|uu|uy|ye|[aeiouy])"
                     r"(ch|nh|ng|[cmnpt])?$", re.I)
_WORD = re.compile(r"[A-Za-z][A-Za-z0-9]*(?:[-'][A-Za-z0-9]+)*")
# từ mượn mà giọng tiếng Việt đọc sẵn tự nhiên — không cần cách đọc riêng
LOANWORDS = {"video", "radio", "taxi", "email", "internet", "web", "website", "app", "camera", "online", "offline"}


def foreign_words(text: str) -> list[str]:
    """Từ viết bằng chữ Latin không dấu mà không phải âm tiết tiếng Việt (agent, model, RAG, multi-agent…)."""
    out = []
    for m in _WORD.finditer(text):
        w = m.group(0)
        # chữ dính liền chữ có dấu (vd "ngữ") đã bị cắt bởi regex → bỏ qua phần dính
        if m.start() > 0 and re.match(r"\w", text[m.start() - 1]):
            continue
        if m.end() < len(text) and re.match(r"\w", text[m.end()]):
            continue
        parts = re.split(r"[-']", w)
        if w.lower() in LOANWORDS or len(w) == 1:  # chữ cái đứng riêng ("vần L") đọc kiểu Việt là đúng
            continue
        if w.isupper() or not all(_VI_SYL.match(p) for p in parts):
            out.append(w)
    return out


def decided(word: str, lex: dict[str, str]) -> bool:
    """Từ đã có mục trong từ điển — kể cả mục "giữ nguyên chữ" (`keep`: từ → chính nó), tức chủ kênh đã nghe và chọn.
    Khớp theo đúng luật của apply_pronounce (hoa/thường, số nhiều, cụm từ)."""
    from voice import apply_pronounce
    return apply_pronounce(word, {k: "\x00" for k in lex}) != word


def unspoken(ep, channel: dict) -> dict[str, list[str]]:
    """Từ tiếng Anh trong lời đọc + hook có nguy cơ đọc sai → {từ: [cảnh…]}.
    Giọng VieNeu (tự đọc tiếng Anh): chỉ những từ chưa có trong từ điển mà VieNeu phiên âm như tiếng Việt.
    Giọng khác: mọi từ chưa có trong từ điển."""
    from voice import apply_pronounce, pronounce_map
    lex = pronounce_map(channel, ep)
    out: dict[str, list[str]] = {}
    for item_id, text in ep.narration_items():
        for w in foreign_words(re.sub(r"\[\[[^\]]+\]\]", "", text)):
            if apply_pronounce(w, lex) == w and not decided(w, lex):
                out.setdefault(w, []).append(item_id)
    if out and voice_engine(channel) == "vieneu":
        words = list(out)
        ph = vieneu_phonemes(channel, [f"mình dùng {w} mỗi ngày." for w in words])
        if ph:
            out = {w: out[w] for w, p in zip(words, ph) if re.search(r"\d", " ".join(p.split()[2:-2]))}
    return out


_PHONEMIZE = r"""
import json, os, sys
sys.stdout.reconfigure(encoding="utf-8"); sys.stdin.reconfigure(encoding="utf-8")
import vieneu
sys.path.insert(0, os.path.dirname(os.path.dirname(vieneu.__file__)))
from vieneu_utils.phonemize_text import normalize_to_chunks_v3_with_gaps as N, phonemize_text_with_emotions as P
out = []
for t in json.loads(sys.stdin.read()):
    chunks, _ = N(t, max_chars=256)
    out.append(" | ".join(P(c) for c in chunks))
print("\x00" + json.dumps(out, ensure_ascii=False))
"""


def vieneu_phonemes(channel: dict, texts: list[str]) -> list[str] | None:
    """Phiên âm VieNeu thật sự dùng cho từng câu (chạy bằng Python của VieNeu). None nếu không chạy được."""
    import json
    import subprocess
    from common import vieneu_python
    py = vieneu_python(channel) or sys.executable
    try:
        r = subprocess.run([py, "-c", _PHONEMIZE], input=json.dumps(texts, ensure_ascii=False), capture_output=True,
                           text=True, encoding="utf-8", timeout=300)
        return json.loads(r.stdout.split("\x00", 1)[1])
    except Exception:  # noqa: BLE001
        return None


def voice_engine(channel: dict) -> str:
    """Engine của hồ sơ giọng đang chọn (vieneu, elevenlabs, …)."""
    from common import voice_profile
    try:
        return voice_profile(channel)[1]["engine"]
    except ValueError:
        return ""


def tts_backend(channel: dict):
    from voice import make_backend
    backend = make_backend(None, channel)
    if backend.name in ("estimate", "recorded"):
        die(f"Giọng hiện tại là '{backend.profile}' — không có TTS để nghe thử. Chọn giọng ở ⚙ Cài đặt (voice.backend).")
    return backend.profile, backend


def cmd_try(args, channel) -> None:
    from voice import apply_pronounce, normalize_audio, pronounce_map
    term = args.term
    lex = pronounce_map(channel, None)
    current = apply_pronounce(term, lex)
    variants: list[tuple[str, str]] = [("chữ gốc (không thay)", term)]
    if current != term:
        variants.append(("đang dùng", current))
    for v in args.variants:
        if v not in (x[1] for x in variants):
            variants.append(("thử", v))
    name, backend = tts_backend(channel)
    slug = re.sub(r"[^a-z0-9]+", "-", term.lower()).strip("-") or "tu"
    out_dir = STATE / "pronounce" / slug
    out_dir.mkdir(parents=True, exist_ok=True)
    sentence = args.sentence or CARRIER
    step(f"Nghe thử “{term}” · giọng {name} · {len(variants)} cách đọc")
    rows = []
    for i, (label, spoken) in enumerate(variants, 1):
        text = sentence.replace("{}", spoken)
        # chỉ thay đúng từ đang thử — phần còn lại của câu đi qua từ điển như khi làm video thật
        other = {k: v for k, v in lex.items() if k.lower() != term.lower()}
        text = apply_pronounce(text.replace(spoken, "\u0000"), other).replace("\u0000", spoken)
        raw = out_dir / f"{i:02d}_raw.tmp"
        src = backend.synth(f"try{i}", text, raw, None)
        wav = out_dir / f"{i:02d}.wav"
        normalize_audio(src, wav, trim=True)
        if src != wav:
            Path(src).unlink(missing_ok=True)
        info(f"{i:02d}. [{label}] {spoken}  →  {wav.relative_to(ROOT)}")
        rows.append((i, label, spoken, text, wav.name))
    page = out_dir / "index.html"
    items = "\n".join(
        f'<li><b>{i:02d}. {html.escape(spoken)}</b> <small>({html.escape(label)})</small><br>'
        f'<audio controls preload="auto" src="{wav}"></audio><br><small>{html.escape(text)}</small><br>'
        f'<code>python tools/pronounce.py set "{html.escape(term)}" "{html.escape(spoken)}"</code></li>'
        for i, label, spoken, text, wav in rows)
    page.write_text(f"""<!doctype html><meta charset="utf-8"><title>Nghe thử: {html.escape(term)}</title>
<style>body{{font:16px system-ui;max-width:760px;margin:30px auto;padding:0 16px}}li{{margin:18px 0}}
code{{background:#f2f0ea;padding:2px 6px;border-radius:4px;font-size:13px}}</style>
<h2>Nghe thử cách đọc “{html.escape(term)}”</h2><p>Chọn cách tự nhiên nhất rồi chạy lệnh <code>set</code> bên dưới nó.</p>
<ol style="list-style:none;padding:0">{items}</ol>""", encoding="utf-8")
    ok(f"Mở để nghe: {page}")


def _yaml_key(k: str) -> str:
    return k if re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", k) else '"' + k.replace('"', '\\"') + '"'


def cmd_set(args, channel) -> None:
    """Ghi/ghi đè một dòng trong voice.pronounce của channel.yaml, giữ nguyên chú thích và định dạng."""
    path = ROOT / "channel.yaml"
    with open(path, encoding="utf-8", newline="") as f:  # giữ nguyên kiểu xuống dòng (LF/CRLF) của file
        lines = f.read().splitlines(keepends=True)
    eol = "\r\n" if lines and lines[0].endswith("\r\n") else "\n"
    in_voice, start = False, None
    for i, ln in enumerate(lines):
        if re.match(r"^voice:\s*(#.*)?$", ln):
            in_voice = True
        elif in_voice and re.match(r"^\S", ln):
            break
        elif in_voice and re.match(r"^  pronounce:\s*(#.*)?$", ln):
            start = i
            break
    if start is None:
        die("Không tìm thấy mục voice → pronounce trong channel.yaml")
    end = start + 1
    while end < len(lines) and (re.match(r"^    \S", lines[end]) or not lines[end].strip()):
        if not lines[end].strip():
            break
        end += 1
    new = f'    {_yaml_key(args.term)}: "{args.spoken}"' + eol
    want = args.term.lower()
    for i in range(start + 1, end):
        m = re.match(r'^    ("(?:[^"\\]|\\.)*"|[^:#]+):', lines[i])
        if m and m.group(1).strip().strip('"').lower() == want:
            lines[i] = new
            break
    else:
        lines.insert(end, new)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("".join(lines))
    import yaml  # kiểm tra file vẫn đọc được
    got = (yaml.safe_load(path.read_text(encoding="utf-8"))["voice"]["pronounce"] or {}).get(args.term)
    if got != args.spoken:
        die("Ghi channel.yaml không như mong đợi — kiểm tra lại mục voice.pronounce")
    ok(f"channel.yaml: “{args.term}” → " + ("giữ nguyên chữ" if args.spoken == args.term else f"“{args.spoken}”") + " (mọi tập; tập nào cần khác thì ghi \"pronounce\" trong script.json)")
    info("Áp dụng cho video: chạy lại python tools/voice.py <tập> — chỉ cảnh có từ này được tạo giọng lại.")


def scan_words(ep, channel: dict) -> dict:
    """Từ tiếng Anh trong lời đọc + hook của tập và cách giọng hiện tại sẽ đọc chúng.
    {"engine", "checked": đã xem được phiên âm VieNeu thật chưa, "words": [{word, scenes, spoken, phon, flagged}]}.
    flagged = cần chủ kênh nghe và chọn: chưa có mục trong từ điển và (VieNeu) đang bị phiên âm như tiếng Việt,
    hoặc (giọng khác) chưa có cách đọc. Từ chủ kênh đã `set`/`keep` không bao giờ bị đánh dấu."""
    from voice import apply_pronounce, pronounce_map
    lex = pronounce_map(channel, ep)
    seen: dict[str, list[str]] = {}
    for item_id, text in ep.narration_items():
        clean = re.sub(r"\[\[[^\]]+\]\]", "", text)
        for w in foreign_words(clean):
            seen.setdefault(w, []).append(item_id)
    words = sorted(seen, key=str.lower)
    spoken = {w: apply_pronounce(w, lex) for w in words}
    engine = voice_engine(channel)
    phon = None
    if engine == "vieneu" and words:
        # VieNeu tự đọc tiếng Anh: xem phiên âm thật của từng từ trong một câu mẫu
        ph = vieneu_phonemes(channel, [f"mình dùng {spoken[w]} mỗi ngày." for w in words])
        if ph:
            phon = {w: " ".join(p.split()[2:-2]) for w, p in zip(words, ph)}
    out = []
    for w in words:
        known = spoken[w] != w or decided(w, lex)
        if phon is not None:
            flagged = not known and bool(re.search(r"\d", phon[w]))  # có số thanh điệu = đọc như tiếng Việt
        else:
            flagged = not known
        out.append({"word": w, "scenes": sorted(set(seen[w])), "spoken": spoken[w], "kept": spoken[w] == w and known,
                    "phon": phon[w] if phon is not None else None, "flagged": flagged})
    return {"engine": engine, "checked": phon is not None or engine != "vieneu", "words": out}


def cmd_scan(args, channel) -> None:
    import json
    ep = resolve_episode(args.episode)
    channel = load_channel()        # cấu hình kênh của tập (giọng có thể khác kênh gốc)
    res = scan_words(ep, channel)
    flagged = sum(1 for x in res["words"] if x["flagged"])
    if args.json:
        print(json.dumps(res, ensure_ascii=False))
        sys.exit(2 if flagged else 0)
    step(f"Từ tiếng Anh trong lời đọc · {ep.slug}")
    vieneu = res["engine"] == "vieneu" and res["checked"]
    for x in res["words"]:
        w, where = x["word"], ", ".join(x["scenes"])
        mapped = f" → {x['spoken']}" if x["spoken"] != w else " (giữ nguyên chữ)" if x["kept"] else ""
        if vieneu:
            line = f"{w:<16}{mapped:<22} /{x['phon']}/"
            if x["flagged"]:
                warn(line + f"  ← đang đọc như tiếng Việt (cảnh {where})")
            else:
                info(line)
        elif x["flagged"]:
            warn(f"{w:<18} chưa có cách đọc  (cảnh {where})")
        else:
            info(f"{w:<18}{mapped}")
    print()
    if vieneu:
        info("VieNeu đọc tiếng Anh sẵn — chỉ thêm cách đọc khi nghe thấy sai. Phiên âm có số 1–6 = đọc như tiếng Việt.")
    elif res["engine"] == "vieneu":
        warn("Không chạy được VieNeu để xem phiên âm — danh sách trên là mọi từ chưa có trong từ điển.")
    if flagged:
        info("Nghe thử: python tools/pronounce.py try <từ> \"cách đọc 1\" \"cách đọc 2\"  rồi  set <từ> \"…\"  "
             "(hoặc  keep <từ>  nếu để nguyên chữ là đúng)")
    sys.exit(2 if flagged else 0)


def cmd_keep(args, channel) -> None:
    """Chủ kênh đã nghe: để nguyên chữ là đúng → ghi mục từ → chính nó, để scan/check/make-video không hỏi lại."""
    args.spoken = args.term
    cmd_set(args, channel)


def cmd_show(args, channel) -> None:
    from voice import apply_pronounce, pronounce_map
    spoken = apply_pronounce(args.text, pronounce_map(channel, resolve_episode(args.episode) if args.episode else None))
    info(f"gửi TTS : {spoken}")
    if voice_engine(channel) == "vieneu":
        ph = vieneu_phonemes(channel, [spoken])
        info(f"phiên âm: {ph[0] if ph else '(không chạy được VieNeu để xem phiên âm)'}")
        info("Chữ tiếng Anh đọc đúng sẽ ra phiên âm kiểu Anh (vd ˈeɪdʒənt); có số 1–6 sau nguyên âm = đang đọc như tiếng Việt.")


def main() -> None:
    ap = argparse.ArgumentParser(description="Từ điển phát âm cho TTS")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("try", help="tạo file nghe thử các cách đọc")
    p.add_argument("term")
    p.add_argument("variants", nargs="*")
    p.add_argument("--sentence", help='câu mẫu, {} = chỗ đặt từ (mặc định: một câu giải thích ngắn)')
    p = sub.add_parser("set", help="lưu cách đọc vào channel.yaml")
    p.add_argument("term")
    p.add_argument("spoken")
    p = sub.add_parser("keep", help="ghi nhận: để nguyên chữ là đúng (không hỏi lại)")
    p.add_argument("term")
    p = sub.add_parser("scan", help="liệt kê từ tiếng Anh trong lời đọc của một tập")
    p.add_argument("episode")
    p.add_argument("--json", action="store_true", help="in kết quả dạng JSON (cho Xưởng video)")
    p = sub.add_parser("show", help="xem một câu sẽ được gửi sang TTS thế nào")
    p.add_argument("text")
    p.add_argument("--episode")
    args = ap.parse_args()
    channel = load_channel()
    {"try": cmd_try, "set": cmd_set, "keep": cmd_keep, "scan": cmd_scan, "show": cmd_show}[args.cmd](args, channel)


if __name__ == "__main__":
    main()
