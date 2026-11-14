"""Bước 1: tạo giọng đọc cho từng cảnh + tính thời gian (timing.json).

    python tools/voice.py <tập>                 # dùng hồ sơ giọng channel.yaml → voice.backend
    python tools/voice.py <tập> --voice estimate   # hồ sơ khác (tên trong voice.profiles, hoặc estimate/recorded)
    python tools/voice.py <tập> --record-sheet  # tạo kịch bản thu âm (hồ sơ recorded)
    python tools/voice.py <tập> --force         # tạo lại tất cả, bỏ qua cache
    python tools/voice.py --profiles            # liệt kê các hồ sơ giọng
    python tools/voice.py --sample [--voice X]  # nghe thử một câu mẫu → state/voice_samples/<hồ sơ>.wav
    python tools/voice.py --list-voices [--voice X]   # giọng có sẵn của engine (VieNeu / ElevenLabs)
    python tools/voice.py --list-models --voice X     # model của ElevenLabs + ngôn ngữ mỗi model hỗ trợ

Thêm engine TTS mới: viết một lớp con của Backend (name = tên engine, synth() trả file âm thanh), thêm vào
BACKENDS và common.VOICE_ENGINES, rồi tạo hồ sơ trong channel.yaml → voice.profiles với "engine: <tên>".

Kết quả:
    build/audio/<cảnh>.wav   (48 kHz mono)
    build/timing.json        thời lượng từng cảnh, mốc [[cue]], phụ đề theo từng từ
"""
from __future__ import annotations

import argparse
import atexit
import difflib
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from common import (ROOT, STATE, VOICE_META_KEYS, Episode, die, estimate_seconds, info, load_env,
                    media_duration, normalize_audio, ok, parse_narration, proxy_env, quantize, read_json,
                    resolve_episode, sha1, sha1_file, silent_wav, step, voice_profile, voice_profiles, warn,
                    word_units, write_json, load_channel, read_wav, write_wav, SAMPLE_RATE)

SAMPLES = STATE / "voice_samples"
SAMPLE_TEXT = ("Xin chào, đây là giọng đọc thử của kênh. Hôm nay mình tìm hiểu cách một AI agent "
               "dùng công cụ để làm việc, và vì sao nó đôi khi trả lời sai.")

AUDIO_EXTS = (".wav", ".mp3", ".m4a", ".flac", ".ogg", ".aac")


# ===================================================================== backends
class Backend:
    """Một engine TTS. cfg = hồ sơ giọng trong channel.yaml (voice.profiles.<tên>), profile = tên hồ sơ."""
    name = "base"       # tên engine
    trim = True
    takes = False       # True = engine đọc mỗi lần một khác → "voice_takes" trong script.json được tính vào cache

    def __init__(self, cfg: dict, channel: dict, profile: str = ""):
        self.cfg = cfg or {}
        self.channel = channel
        self.profile = profile or self.name

    def sound_cfg(self) -> dict:
        """Tham số làm đổi giọng (bỏ nhãn, đường dẫn Python, tên biến API key… — đổi chúng không phải tạo giọng lại)."""
        return {k: v for k, v in self.cfg.items() if k not in VOICE_META_KEYS}

    def key(self, item_id: str, text: str, ep: Episode) -> str:
        take = voice_take(ep, item_id) if self.takes else 1
        # lần thu 1 giữ nguyên khoá cũ → không tạo lại giọng của các tập đã làm
        return sha1(f"{self.name}|{sorted(self.sound_cfg().items())}|{text}" + (f"|take{take}" if take > 1 else ""))

    def synth(self, item_id: str, text: str, raw_out: Path, ep: Episode) -> Path:
        raise NotImplementedError


class EstimateBackend(Backend):
    """Không có tiếng — chỉ ước lượng thời lượng để xem trước hình ảnh."""
    name = "estimate"
    trim = False

    def key(self, item_id, text, ep):
        return sha1(f"estimate|{self.channel['voice'].get('estimate_rate')}|{text}")

    def synth(self, item_id, text, raw_out, ep):
        sec = max(0.8, estimate_seconds(text, float(self.channel["voice"].get("estimate_rate", 4.2))))
        raw_out = raw_out.with_suffix(".wav")
        silent_wav(raw_out, sec)
        return raw_out


class RecordedBackend(Backend):
    """Giọng thật: file thu âm đặt ở episodes/<tập>/voice/<cảnh>.wav (hoặc mp3/m4a…)."""
    name = "recorded"

    def find(self, item_id, ep):
        for ext in AUDIO_EXTS:
            for stem in (f"scene_{item_id}", item_id):
                p = ep.voice_dir / f"{stem}{ext}"
                if p.exists():
                    return p
        return None

    def key(self, item_id, text, ep):
        f = self.find(item_id, ep)
        return sha1(f"recorded|{sha1_file(f) if f else 'missing'}")

    def synth(self, item_id, text, raw_out, ep):
        f = self.find(item_id, ep)
        if not f:
            raise FileNotFoundError(item_id)
        return f


class _VieneuWorker:
    """Chạy tools/vieneu_worker.py bằng Python của bản VieNeu-TTS cài riêng; nạp model một lần."""

    def __init__(self, python: str, mode: str, init: dict):
        py = Path(python)
        if not py.exists():
            die(f"Không thấy Python của VieNeu-TTS: {py}  (sửa 'python' trong hồ sơ giọng, channel.yaml → voice)")
        info(f"Đang nạp VieNeu-TTS ({mode}) bằng {py} …")
        self.proc = subprocess.Popen(
            [str(py), "-I", str(ROOT / "tools" / "vieneu_worker.py"), "--mode", mode, "--init", json.dumps(init)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            encoding="utf-8", errors="replace", bufsize=1)
        self.log: list[str] = []
        threading.Thread(target=self._drain, daemon=True).start()
        atexit.register(self.close)
        self.read()  # chờ "ready"

    def _drain(self):
        for line in self.proc.stderr:
            self.log = (self.log + [line.rstrip()])[-40:]

    def read(self) -> dict:
        line = self.proc.stdout.readline()
        if not line:
            die("VieNeu-TTS dừng bất ngờ:\n" + "\n".join(self.log[-20:]))
        msg = json.loads(line)
        if not msg.get("ok"):
            die(f"VieNeu-TTS lỗi: {msg.get('error')}\n" + "\n".join(self.log[-10:]))
        return msg

    def infer(self, text: str, out: Path, kwargs: dict) -> None:
        self.proc.stdin.write(json.dumps({"text": text, "out": str(out), "kwargs": kwargs}, ensure_ascii=False) + "\n")
        self.proc.stdin.flush()
        self.read()

    def close(self):
        if self.proc.poll() is None:
            try:
                self.proc.stdin.close()
                self.proc.wait(timeout=10)
            except Exception:  # noqa: BLE001
                self.proc.kill()


class VieneuBackend(Backend):
    """VieNeu-TTS — https://github.com/pnnbao97/VieNeu-TTS (Apache-2.0).
    "python" của hồ sơ trống → import vieneu ngay trong Python này (pip install vieneu);
    có giá trị → gọi Python của bản VieNeu-TTS cài riêng (dùng được GPU mà repo này không cần torch)."""
    name = "vieneu"
    takes = True
    _engines: dict = {}     # mỗi (python, mode, init) nạp model một lần

    def engine(self):
        mode = self.cfg.get("mode") or "v3turbo"
        init = dict(self.cfg.get("init_kwargs") or {})
        py = str(self.cfg.get("python") or "")
        k = (py, mode, json.dumps(init, sort_keys=True))
        if k not in VieneuBackend._engines:
            if py:
                VieneuBackend._engines[k] = _VieneuWorker(py, mode, init)
            else:
                try:
                    from vieneu import Vieneu  # type: ignore
                except ImportError:
                    die(f"Chưa cài VieNeu-TTS. Chạy: pip install vieneu — hoặc đặt 'python' trong hồ sơ giọng "
                        f"'{self.profile}' trỏ tới Python của bản VieNeu-TTS đã cài (…/VieNeu-TTS/.venv/Scripts/python.exe)")
                VieneuBackend._engines[k] = Vieneu(mode=mode, **init)
        return VieneuBackend._engines[k]

    def synth(self, item_id, text, raw_out, ep):
        tts = self.engine()
        kwargs = dict(self.cfg.get("extra_kwargs") or {})
        ref = self.cfg.get("ref_audio")
        if ref:
            refp = (ROOT / ref) if not Path(ref).is_absolute() else Path(ref)
            if not refp.exists():
                die(f"Không thấy file mẫu giọng: {refp}")
            kwargs["ref_audio"] = str(refp)
            kwargs.setdefault("denoise", bool(self.cfg.get("denoise", True)))
        elif self.cfg.get("voice"):
            kwargs["voice"] = self.cfg["voice"]
        parts = split_sentences(text, 240)
        tmp_files = []
        for i, part in enumerate(parts):
            pth = raw_out.with_name(f"{raw_out.stem}_p{i}.wav")
            if isinstance(tts, _VieneuWorker):
                tts.infer(part, pth, kwargs)
            else:
                tts.save(tts.infer(part, **kwargs), str(pth))
            tmp_files.append(pth)
        return concat_parts(tmp_files, raw_out.with_suffix(".wav"))


class EdgeBackend(Backend):
    """Microsoft Edge TTS (edge-tts). Tiện để làm bản nháp; kiểm tra điều khoản trước khi kiếm tiền."""
    name = "edge"

    def synth(self, item_id, text, raw_out, ep):
        voice = self.cfg.get("voice", "vi-VN-NamMinhNeural")
        rate = self.cfg.get("rate", "+0%")
        out = raw_out.with_suffix(".mp3")
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write(text)
            tf = f.name
        cmd = [sys.executable, "-m", "edge_tts", "--voice", voice, f"--rate={rate}", "--file", tf, "--write-media", str(out)]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            die("edge-tts lỗi (đã pip install edge-tts chưa? có internet không?):\n" + res.stderr[-800:])
        return out


class ElevenLabsBackend(Backend):
    """ElevenLabs (cloud, tính tiền theo số ký tự). API key đặt trong .env: ELEVENLABS_API_KEY=…
    (đổi tên biến bằng api_key_env trong hồ sơ). Giọng đã tạo được giữ trong cache — chỉ cảnh đổi lời mới tốn ký tự."""
    name = "elevenlabs"
    takes = True
    API = "https://api.elevenlabs.io/v1"

    def api_key(self) -> str:
        var = self.cfg.get("api_key_env") or "ELEVENLABS_API_KEY"
        k = os.environ.get(var) or load_env().get(var)
        if not k:
            die(f"Thiếu API key ElevenLabs: thêm dòng {var}=… vào file .env (hồ sơ giọng '{self.profile}')")
        return k

    def request(self, path: str, body: dict | None = None, query: dict | None = None) -> bytes:
        for k, v in proxy_env().items():
            os.environ.setdefault(k, v)
        url = self.API + path + ("?" + urllib.parse.urlencode(query) if query else "")
        req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8") if body is not None else None,
                                     headers={"xi-api-key": self.api_key(), "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            die(f"ElevenLabs lỗi {e.code}: {e.read().decode('utf-8', 'replace')[:800]}")
        except urllib.error.URLError as e:
            die(f"Không gọi được ElevenLabs (có internet/proxy không?): {e.reason}")

    def synth(self, item_id, text, raw_out, ep):
        vid = self.cfg.get("voice_id")
        if not vid:
            die(f"Hồ sơ giọng '{self.profile}' thiếu voice_id — xem giọng có sẵn: "
                f"python tools/voice.py --list-voices --voice {self.profile}")
        body = {"text": text, "model_id": self.cfg.get("model") or "eleven_v3"}
        if self.cfg.get("language"):
            body["language_code"] = self.cfg["language"]
        if self.cfg.get("settings"):
            body["voice_settings"] = dict(self.cfg["settings"])
        body.update(self.cfg.get("extra") or {})
        out = raw_out.with_suffix(".mp3")
        out.write_bytes(self.request(f"/text-to-speech/{urllib.parse.quote(str(vid))}", body,
                                     {"output_format": self.cfg.get("output_format") or "mp3_44100_128"}))
        info(f"   ElevenLabs: {len(text)} ký tự")
        return out

    def list_voices(self) -> list[tuple[str, str]]:
        data = json.loads(self.request("/voices"))
        return [(f"{v.get('name', '')}  ({v.get('category', '')})", v["voice_id"]) for v in data.get("voices", [])]

    def list_models(self) -> list[tuple[str, str]]:
        data = json.loads(self.request("/models"))
        return [(m["model_id"], f"{m.get('name', '')} · " + ", ".join(x.get("language_id", "") for x in m.get("languages", [])))
                for m in data if m.get("can_do_text_to_speech", True)]


class CommandBackend(Backend):
    """Gọi một lệnh TTS bất kỳ: hồ sơ có "engine: command" và "command: '…{text_file}…{out}…'"."""
    name = "command"

    def synth(self, item_id, text, raw_out, ep):
        tpl = self.cfg.get("command") or ""
        if not tpl or "{out}" not in tpl:
            die(f"Hồ sơ giọng '{self.profile}': 'command' phải chứa {{out}} (và thường là {{text_file}})")
        out = raw_out.with_suffix(".wav")
        tf = raw_out.with_suffix(".txt")
        tf.write_text(text, encoding="utf-8")
        cmd = tpl.format(text_file=str(tf), out=str(out), root=str(ROOT), text=text.replace('"', "'"))
        res = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=str(ROOT))
        if res.returncode != 0 or not out.exists():
            die(f"Lệnh TTS lỗi cho {item_id}:\n$ {cmd}\n{(res.stderr or res.stdout)[-1200:]}")
        return out


BACKENDS = {"estimate": EstimateBackend, "recorded": RecordedBackend, "vieneu": VieneuBackend,
            "elevenlabs": ElevenLabsBackend, "edge": EdgeBackend, "command": CommandBackend}


def make_backend(name: str | None, channel: dict, ep: Episode | None = None) -> Backend:
    """Backend của hồ sơ giọng `name` (None = "voice" trong script.json của tập, không thì voice.backend)."""
    try:
        prof, cfg = voice_profile(channel, name, ep.script if ep else None)
    except ValueError as e:
        die(str(e))
    return BACKENDS[cfg["engine"]](cfg, channel, prof)


# ===================================================================== tiện ích
def voice_take(ep: Episode | None, item_id: str) -> int:
    """Lần thu của một cảnh/hook: script.json → "voice_takes": {"03": 2, "hook_a": 3}. Mặc định 1.
    VieNeu đọc mỗi lần một khác (lấy mẫu ngẫu nhiên trên GPU, không cố định được bằng seed): bản đã tạo được
    giữ trong cache; cảnh nào đọc dở (dính chữ, sai nhịp) thì tăng số này rồi chạy lại voice.py — chỉ cảnh đó thu lại."""
    if ep is None:
        return 1
    try:
        return max(1, int((ep.script.get("voice_takes") or {}).get(str(item_id), 1)))
    except (TypeError, ValueError):
        return 1


def pronounce_map(channel: dict, ep: Episode | None, profile: str | None = None) -> dict[str, str]:
    """voice.pronounce trong channel.yaml, ghi đè bởi "pronounce" của hồ sơ giọng (mỗi engine đọc sai một kiểu),
    rồi bởi "pronounce" trong script.json của tập."""
    lex = dict(channel["voice"].get("pronounce") or {})
    try:
        lex.update(voice_profile(channel, profile, ep.script if ep else None)[1].get("pronounce") or {})
    except ValueError:
        pass
    if ep is not None:
        lex.update(ep.script.get("pronounce") or {})
    return {str(k): str(v) for k, v in lex.items() if k and v}


def apply_pronounce(text: str, lex: dict[str, str]) -> str:
    """Thay cả từ/cụm từ theo từ điển phát âm — chỉ cho chữ gửi TTS, phụ đề vẫn giữ chữ gốc.
    - Cụm dài khớp trước ("AI agent" thắng "AI" + "agent"); khoảng trắng trong khoá khớp mọi khoảng trắng.
    - Khoá viết HOA toàn bộ (từ viết tắt) chỉ khớp đúng chữ hoa: "AI" không khớp từ tiếng Việt "ai".
      Khoá còn lại khớp mọi kiểu hoa/thường: "agent" khớp "Agent", "AI agent" khớp "AI Agent".
    - Khoá tiếng Anh khớp cả dạng số nhiều -s/-es: "agents" đọc như "agent"."""
    def rx(k: str) -> str:
        body = r"\s+".join(re.escape(p) for p in k.split())
        plural = "(?:e?s)?" if re.fullmatch(r"[A-Za-z][A-Za-z\- ]*[a-z]", k) else ""
        return rf"(?<!\w){body}{plural}(?!\w)"
    for k in sorted(lex, key=len, reverse=True):
        flags = 0 if k.isupper() else re.IGNORECASE
        text = re.sub(rx(k), lambda m, v=lex[k]: v, text, flags=flags)
    return text


def split_sentences(text: str, max_chars: int) -> list[str]:
    sents = re.split(r"(?<=[.!?…])\s+", text.strip())
    out, cur = [], ""
    for s in sents:
        if len(cur) + len(s) + 1 <= max_chars or not cur:
            cur = (cur + " " + s).strip()
        else:
            out.append(cur)
            cur = s
    if cur:
        out.append(cur)
    return out or [text]


def concat_parts(parts: list[Path], out: Path, gap: float = 0.16) -> Path:
    import numpy as np
    chunks = []
    for p in parts:
        tmp = p.with_name(p.stem + "_n.wav")
        normalize_audio(p, tmp, trim=True)
        chunks.append(read_wav(tmp))
        chunks.append(np.zeros(int(gap * SAMPLE_RATE), dtype=np.float32))
        tmp.unlink(missing_ok=True)
        p.unlink(missing_ok=True)
    write_wav(out, np.concatenate(chunks[:-1]) if chunks else np.zeros(1, dtype=np.float32))
    return out


# ===================================================================== căn thời gian
def estimate_word_times(words: list[str], speech_dur: float, offset: float) -> list[dict]:
    units = [word_units(w) for w in words]
    total = sum(u + p for u, p in units) or 1.0
    scale = speech_dur / total
    out, cur = [], 0.0
    for w, (u, p) in zip(words, units):
        s = offset + cur * scale
        e = s + u * scale
        out.append({"w": w, "s": round(s, 3), "e": round(e, 3)})
        cur += u + p
    return out


_WX = {}


def whisperx_word_times(wav: Path, words: list[str], offset: float, language: str) -> list[dict] | None:
    """Căn từng từ bằng WhisperX (tuỳ chọn, cần GPU cho nhanh). Lỗi → trả None để dùng ước lượng."""
    try:
        import whisperx  # type: ignore
        import torch  # type: ignore
    except ImportError:
        return None
    try:
        device = "cuda" if torch.cuda.is_available() else "cpu"
        if "model" not in _WX:
            _WX["model"] = whisperx.load_model("small", device, compute_type="float16" if device == "cuda" else "int8")
            _WX["align"] = whisperx.load_align_model(language_code=language, device=device)
        audio = whisperx.load_audio(str(wav))
        res = _WX["model"].transcribe(audio, language=language)
        am, meta = _WX["align"]
        aligned = whisperx.align(res["segments"], am, meta, audio, device)
        wx = [w for seg in aligned.get("segments", []) for w in seg.get("words", []) if "start" in w and "end" in w]
    except Exception as e:  # noqa: BLE001
        warn(f"WhisperX lỗi ({e}) — dùng ước lượng")
        return None
    norm = lambda s: re.sub(r"[^\w]", "", s.lower())
    a = [norm(w) for w in words]
    b = [norm(w["word"]) for w in wx]
    times: list[tuple[float, float] | None] = [None] * len(words)
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            w = wx[blk.b + k]
            times[blk.a + k] = (float(w["start"]), float(w["end"]))
    known = [i for i, t in enumerate(times) if t]
    if len(known) < max(2, len(words) // 3):
        return None
    # nội suy các từ không khớp
    for i in range(len(words)):
        if times[i]:
            continue
        prev = max([k for k in known if k < i], default=None)
        nxt = min([k for k in known if k > i], default=None)
        if prev is None:
            s = times[nxt][0] - 0.25 * (nxt - i); e = s + 0.2
        elif nxt is None:
            s = times[prev][1] + 0.05 * (i - prev); e = s + 0.2
        else:
            span = (times[nxt][0] - times[prev][1]) / (nxt - prev)
            s = times[prev][1] + span * (i - prev - 1); e = s + span
        times[i] = (max(0.0, s), max(0.0, e))
    return [{"w": w, "s": round(offset + t[0], 3), "e": round(offset + t[1], 3)} for w, t in zip(words, times)]


# Những từ thường mở đầu một cụm mới — ngắt dòng TRƯỚC chúng nghe tự nhiên ("tài liệu nội bộ | của công ty")
_BREAK_BEFORE = set("""và nhưng mà thì là của cho với để khi rồi nếu vì nên trong ngoài về ở tại từ đến tới các những
một mỗi được bị không chưa đã đang sẽ có thành như hay hoặc gọi sau trước giống bằng theo do qua ta nó bạn mình
chứ còn lại cũng vẫn đều chỉ rất""".split())


def build_captions(words: list[dict], max_words: int, max_chars: int, merge: bool = False) -> list[dict]:
    """Chia phụ đề theo cụm ý: tách ở dấu câu, rồi tìm chỗ ngắt tối ưu (quy hoạch động) —
    ưu tiên ngắt trước từ nối/giới từ, độ dài các dòng đều nhau, không vượt giới hạn."""
    import math

    phrases, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r"[.!?…:;,—–]$", w["w"]):
            phrases.append(cur)
            cur = []
    if cur:
        phrases.append(cur)

    hard = max_chars * 1.3
    chunks: list[list[dict]] = []
    for ph in phrases:
        n = len(ph)
        lens = [len(x["w"]) for x in ph]
        total = sum(lens) + n - 1
        k = max(1, math.ceil(total / max_chars), math.ceil(n / (max_words + 1)))
        ideal = total / k
        best = [0.0] + [math.inf] * n
        prev = [0] * (n + 1)
        for j in range(1, n + 1):
            for i in range(j - 1, -1, -1):
                L = sum(lens[i:j]) + (j - i - 1)
                if (L > hard or j - i > max_words + 1) and j - i > 1:
                    break
                brk = 0.0
                if j < n:
                    nxt = re.sub(r"[^\w]", "", ph[j]["w"].lower())
                    brk = 0.0 if nxt in _BREAK_BEFORE or nxt.isdigit() else 1.2
                c = best[i] + 4 * ((L - ideal) / ideal) ** 2 + brk + 0.35
                if c < best[j]:
                    best[j], prev[j] = c, i
        cuts, j = [], n
        while j > 0:
            cuts.append((prev[j], j))
            j = prev[j]
        for i, j in reversed(cuts):
            chunks.append(ph[i:j])

    if merge:  # phụ đề video dài: gộp các cụm ngắn liền nhau trong cùng một câu
        merged: list[list[dict]] = []
        for c in chunks:
            if merged:
                p = merged[-1]
                if (len(" ".join(x["w"] for x in p + c)) <= max_chars and len(p) + len(c) <= max_words
                        and not re.search(r"[.!?…]$", p[-1]["w"])):
                    merged[-1] = p + c
                    continue
            merged.append(c)
        chunks = merged

    caps = [{"s": c[0]["s"], "e": c[-1]["e"], "text": " ".join(w["w"] for w in c), "words": list(c)} for c in chunks if c]
    # giữ phụ đề trên màn hình tới khi câu kế tiếp bắt đầu (tối đa +0.6s)
    for i, c in enumerate(caps):
        nxt = caps[i + 1]["s"] if i + 1 < len(caps) else c["e"] + 0.6
        c["e"] = round(min(nxt, c["e"] + 0.6), 3)
    return caps


# ===================================================================== chính
def list_voices(channel: dict, name: str | None) -> None:
    backend = make_backend(name, channel)
    if isinstance(backend, ElevenLabsBackend):
        voices = backend.list_voices()
        step(f"Giọng ElevenLabs của tài khoản ({len(voices)}) — ghi id vào voice_id của hồ sơ '{backend.profile}'")
        for label, vid in voices:
            print(f"  {vid:<24} {label}")
        return
    if not isinstance(backend, VieneuBackend):
        die(f"Hồ sơ '{backend.profile}' (engine {backend.name}) không có danh sách giọng — dùng --voice <hồ sơ VieNeu/ElevenLabs>")
    list_vieneu_voices(backend)


def list_vieneu_voices(backend: "VieneuBackend") -> None:
    cfg = backend.cfg
    mode = cfg.get("mode") or "v3turbo"
    init = dict(cfg.get("init_kwargs") or {})
    if cfg.get("python"):
        res = subprocess.run([cfg["python"], "-I", str(ROOT / "tools" / "vieneu_worker.py"), "--list-voices",
                              "--mode", mode, "--init", json.dumps(init)],
                             capture_output=True, encoding="utf-8", errors="replace")
        lines = res.stdout.strip().splitlines()
        msg = json.loads(lines[-1]) if lines else {"ok": False, "error": res.stderr[-800:]}
        if not msg.get("ok"):
            die(f"VieNeu-TTS lỗi: {msg.get('error')}")
        voices = msg["voices"]
    else:
        voices = backend.engine().list_preset_voices()
    step(f"Giọng có sẵn ({len(voices)}) — ghi tên vào 'voice' của hồ sơ '{backend.profile}'")
    for label, vid in voices:
        print(f"  {vid:<16} {label}")


def record_sheet(ep: Episode) -> Path:
    ep.voice_dir.mkdir(parents=True, exist_ok=True)
    lines = [f"# Kịch bản thu âm — {ep.script.get('title', ep.slug)}", "",
             "Thu từng đoạn thành một file riêng, đặt vào thư mục `voice/` của tập này.",
             "Mẹo: đọc chậm rõ, nghỉ 1 giây trước và sau mỗi đoạn (pipeline tự cắt khoảng lặng).", ""]
    for item_id, text in ep.narration_items():
        clean, _, _ = parse_narration(text)
        fname = f"scene_{item_id}.wav" if not item_id.startswith("hook_") else f"{item_id}.wav"
        lines += [f"## {fname}", "", clean, ""]
    p = ep.voice_dir / "KICH_BAN_THU_AM.md"
    p.write_text("\n".join(lines), encoding="utf-8")
    return p


def list_profiles(channel: dict) -> None:
    cur = channel["voice"].get("backend")
    step("Hồ sơ giọng (channel.yaml → voice.profiles) — đổi bằng voice.backend hoặc ⚙ Cài đặt trong Xưởng video")
    for name, cfg in voice_profiles(channel).items():
        print(f"  {'●' if name == cur else ' '} {name:<18} {cfg['engine']:<11} {cfg.get('label', '')}")


def make_sample(channel: dict, name: str | None, text: str | None) -> Path:
    """Đọc thử một câu bằng hồ sơ giọng → state/voice_samples/<hồ sơ>.wav (để nghe trước khi đổi giọng)."""
    backend = make_backend(name, channel)
    if backend.name in ("estimate", "recorded"):
        die(f"Hồ sơ '{backend.profile}' không tạo tiếng (engine {backend.name}) — không có gì để nghe thử")
    SAMPLES.mkdir(parents=True, exist_ok=True)
    spoken = apply_pronounce(text or SAMPLE_TEXT, pronounce_map(channel, None, backend.profile))
    step(f"Nghe thử giọng: {backend.profile} ({backend.name})")
    info(f"câu mẫu: {spoken}")
    raw = SAMPLES / f"{backend.profile}_raw.tmp"
    src = backend.synth("sample", spoken, raw, None)
    out = SAMPLES / f"{backend.profile}.wav"
    normalize_audio(src, out, trim=backend.trim)
    if src.parent == SAMPLES and src != out:
        src.unlink(missing_ok=True)
    raw.with_suffix(".txt").unlink(missing_ok=True)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="Tạo giọng đọc + timing.json")
    ap.add_argument("episode", nargs="?")
    ap.add_argument("--voice", "--backend", dest="voice",
                    help="tên hồ sơ giọng (voice.profiles), hoặc estimate / recorded. Mặc định: voice.backend")
    ap.add_argument("--force", action="store_true", help="tạo lại toàn bộ, bỏ qua cache")
    ap.add_argument("--align", choices=["auto", "estimate", "whisperx"], default="auto",
                    help="cách căn thời gian từng từ (auto = WhisperX nếu đã cài, không thì ước lượng)")
    ap.add_argument("--record-sheet", action="store_true", help="chỉ tạo file kịch bản thu âm rồi thoát")
    ap.add_argument("--list-voices", action="store_true", help="liệt kê giọng có sẵn của engine (VieNeu / ElevenLabs) rồi thoát")
    ap.add_argument("--list-models", action="store_true", help="liệt kê model ElevenLabs + ngôn ngữ hỗ trợ rồi thoát")
    ap.add_argument("--profiles", action="store_true", help="liệt kê các hồ sơ giọng rồi thoát")
    ap.add_argument("--sample", nargs="?", const="", metavar="CÂU",
                    help="đọc thử một câu (mặc định: câu mẫu) → state/voice_samples/<hồ sơ>.wav rồi thoát")
    args = ap.parse_args()

    channel = load_channel()
    if args.profiles:
        list_profiles(channel)
        return
    if args.list_voices:
        list_voices(channel, args.voice)
        return
    if args.list_models:
        backend = make_backend(args.voice, channel)
        if not isinstance(backend, ElevenLabsBackend):
            die("--list-models chỉ dành cho hồ sơ ElevenLabs: --voice <hồ sơ>")
        for mid, desc in backend.list_models():
            print(f"  {mid:<28} {desc}")
        return
    if args.sample is not None:
        ok(f"Đã tạo {make_sample(channel, args.voice, args.sample).relative_to(ROOT)}")
        return
    if not args.episode:
        ap.error("cần tên tập")
    ep = resolve_episode(args.episode)
    channel = load_channel()        # cấu hình kênh của tập (giọng, timing có thể khác kênh gốc)
    if args.record_sheet:
        ok(f"Đã tạo {record_sheet(ep)}")
        return

    backend = make_backend(args.voice, channel, ep)
    backend_name = backend.profile          # tên hồ sơ (timing.json → backend); engine ghi riêng
    fps = int(channel["video"]["fps"])
    tcfg = channel["timing"]
    lang = channel["channel"].get("language", "vi")

    pin = " (ghim trong script.json)" if not args.voice and ep.script.get("voice") else ""
    step(f"Giọng đọc: {backend_name}{pin} · engine {backend.name}  ·  tập = {ep.slug}")
    items = ep.narration_items()
    if backend.name == "recorded":
        missing = [i for i, _ in items if not backend.find(i, ep)]
        if missing:
            sheet = record_sheet(ep)
            die("Thiếu file thu âm cho: " + ", ".join(missing) + f"\nXem danh sách cần thu: {sheet}")

    ep.audio_dir.mkdir(parents=True, exist_ok=True)
    lex = pronounce_map(channel, ep, backend_name) if backend.name not in ("estimate", "recorded") else {}
    timing = {"backend": backend_name, "engine": backend.name, "fps": fps, "script_hash": ep.narration_hash(), "items": {}}
    total = 0.0
    for item_id, text in items:
        clean, words, cue_idx = parse_narration(text)
        if not clean:
            warn(f"{item_id}: lời đọc trống")
        wav = ep.audio_dir / f"{item_id}.wav"
        meta_p = ep.audio_dir / f"{item_id}.json"
        spoken = apply_pronounce(clean, lex)
        key = backend.key(item_id, spoken, ep)
        meta = read_json(meta_p, {})
        if wav.exists() and meta.get("key") == key and not args.force:
            info(f"{item_id}: dùng lại (không đổi)")
        else:
            raw = ep.audio_dir / f"{item_id}_raw.tmp"
            src = backend.synth(item_id, spoken or "…", raw, ep)
            normalize_audio(src, wav, trim=backend.trim)
            if src.parent == ep.audio_dir and src != wav:
                src.unlink(missing_ok=True)
            raw.with_suffix(".txt").unlink(missing_ok=True)
            write_json(meta_p, {"key": key, "backend": backend_name})
            info(f"{item_id}: đã tạo giọng")
        audio_dur = media_duration(wav)

        offset = float(tcfg["pad_head"])
        is_hook = item_id.startswith("hook_")
        min_d = float(tcfg["hook_min"] if is_hook else tcfg["min_scene"])
        sc = None if is_hook else ep.scene(item_id)
        if sc and sc.get("min_duration"):
            min_d = max(min_d, float(sc["min_duration"]))
        duration = quantize(max(min_d, offset + audio_dur + float(tcfg["pad_tail"])), fps)

        wt = None
        if args.align in ("auto", "whisperx") and backend.name != "estimate" and words:
            wt = whisperx_word_times(wav, words, offset, lang)
            if wt is None and args.align == "whisperx":
                warn("Không dùng được WhisperX — chuyển sang ước lượng")
        if wt is None:
            wt = estimate_word_times(words, audio_dur, offset)

        cues = {}
        for name, idx in cue_idx.items():
            cues[name] = round(wt[idx]["s"], 3) if idx < len(wt) else round(offset + audio_dur, 3)

        timing["items"][item_id] = {
            "audio": f"build/audio/{item_id}.wav",
            "audio_dur": round(audio_dur, 3),
            "voice_offset": offset,
            "voice_end": round(offset + audio_dur, 3),
            "duration": round(duration, 4),
            "cues": cues,
            "words": wt,
            "captions_long": build_captions(wt, 14, 58, merge=True),
            "captions_short": build_captions(wt, 4, 22),
        }
        if not is_hook:
            total += duration

    write_json(ep.timing_path, timing)
    step("Thời lượng")
    for item_id, it in timing["items"].items():
        cues = ", ".join(f"{k}@{v:.2f}s" for k, v in it["cues"].items())
        info(f"{item_id:>8}  {it['duration']:6.2f}s   {cues}")
    m, s = divmod(int(round(total)), 60)
    ok(f"Video dài: {m}:{s:02d}  ·  timing → {ep.timing_path.relative_to(ROOT)}")
    if backend.name == "estimate":
        warn("Đang dùng giọng ước lượng (không có tiếng). Chọn giọng thật ở ⚙ Cài đặt (channel.yaml → voice.backend).")


if __name__ == "__main__":
    main()
