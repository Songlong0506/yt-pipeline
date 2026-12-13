"""Việc chạy nền của Xưởng video: mỗi việc là một tiến trình con (lệnh thường hoặc phiên AI), nhật ký đọc từng dòng.

conflict() quyết định việc nào được chạy cùng lúc; start_job() là cửa duy nhất để bắt đầu một việc.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import threading
import time

import common
from common import check_channel, DEFAULT_CHANNEL, Episode, load_channel, render_tickets, ROOT
import ai_models
import costs
import evals
import llm_proxy
import make_progress
from make_progress import MakeProgress
import runlog
import tiktok

from . import agents, commands, episodes, evalrun, jobqueue, locks, resume, settings


class Job:
    def __init__(self, jid: int, label: str, episode: str | None, action: str = ""):
        self.id, self.label, self.episode, self.action = jid, label, episode, action
        self.lines: list[str] = []
        self.code: int | None = None
        self.proc: subprocess.Popen | None = None
        self.started = time.time()
        self.meter = costs.Meter() if action.startswith("claude_") else None
        self.before: set[str] = set()     # các tập có sẵn trước khi chạy — để biết việc viết nháp tạo ra tập nào
        self.touched: set[str] = set()    # thư mục tập Claude đã đụng tới (đọc từ lệnh/đường dẫn file trong stream-json)
        self.solo = True                  # không có việc tạo tập nào chạy chồng thời gian → mọi tập mới là của việc này
        self.created: list[str] = []      # tập mới việc này tạo ra (điền khi xong)
        self.rkey = ""                    # khoá điểm tiếp tục (resume_key)
        self.session_id: str | None = None      # phiên Claude (từ stream-json) để --resume
        self.error: str | None = None           # lời báo lỗi trong sự kiện result
        self.stopped = False
        self.tries = 0                          # số lần đã tự tiếp tục liên tiếp vì hết hạn mức
        self.base_label, self.action_resumed = label, False
        self.engine = "claude"                  # AI chạy việc này (Claude Code)
        self.make: MakeProgress | None = None   # tiến độ, chỉ việc "dựng video" mới có
        self.cwd: Path | None = None            # thư mục chạy (None = repo); việc của lượt đánh giá chạy trong bản sao
        self.model = ""                         # model chạy việc này (id trong 🤖 AI Models; "" = việc không phải AI)
        self.eval: dict | None = None           # {"id": lượt đánh giá, "role": A | B | metrics | judge0 | judge1}
        self.result_text = ""                   # câu trả lời cuối của AI (sự kiện result) — bài làm/kết quả chấm
        self.channel = DEFAULT_CHANNEL          # kênh của việc (của tập, hoặc kênh đang chọn lúc bấm) → YTP_CHANNEL
        self.phase: str | None = None           # dựng video theo giai đoạn (make_progress.PHASES): giai đoạn đang chạy
        # nhật ký từng lần gọi API (state/runs/<run>/, xem tools/runlog.py) — chỉ việc AI
        self.run = runlog.new_id(jid) if self.meter else ""
        self.route: tuple[str, str] | None = None     # (URL, mã tuyến) của proxy nội bộ — mở khi chạy tiến trình AI đầu tiên
        self.calls = runlog.Stats()             # các lần gọi proxy đã báo về

    @property
    def ai(self) -> str:
        return "Claude"

    def add(self, line: str) -> None:
        self.lines.append(line.rstrip("\r\n"))

    def info(self, n0: int | None = 0) -> dict:
        return {"id": self.id, "label": self.label, "episode": self.episode, "action": self.action, "code": self.code,
                "running": self.code is None, "lines": [] if n0 is None else self.lines[n0:], "n": len(self.lines),
                "elapsed": round(time.time() - self.started), "cost": self.meter.info() if self.meter else None,
                "resume_key": self.rkey, "created": self.created, "eval": self.eval, "model": self.model,
                "channel": self.channel, "run": self.run, "calls": self.calls.info() if self.meter else None,
                "progress": self.make.info() if self.make and self.code is None else None}

    def note_paths(self, ev: dict) -> None:
        if ev.get("type") != "assistant":
            return
        for c in (ev.get("message") or {}).get("content", []):
            if c.get("type") == "tool_use":
                self.touched.update(EP_PATH_RE.findall(json.dumps(c.get("input") or {}, ensure_ascii=False)))

    def new_episodes(self) -> list[str]:
        new = costs.episode_dirs() - self.before
        mine = new & self.touched
        # chạy song song với việc tạo tập khác → chỉ nhận những tập chính Claude của việc này đã ghi vào
        return sorted(mine if mine or not self.solo else new)

    def record_cost(self, code: int) -> None:
        if self.action in CREATES:
            eps = self.created = self.new_episodes()
        else:
            eps = [self.episode] if self.episode else []
        m = self.meter
        cost = (None if m.cost is None else round(m.cost, 4)) if m else 0.0
        tokens = m.tokens if m else {}
        calls = self.calls.info() if m else {"n": 0}
        extra: dict = {}
        if calls["n"]:      # có số từ proxy: token của mọi lần gọi (kể cả lần gọi ngầm Claude Code không in ra)
            tokens = calls["tokens"]
            extra["calls"] = {"n": calls["n"], "errors": calls["errors"], "ms": calls["ms"]}
            own = ai_models.get(self.model) if self.model else None
            if ai_models.priced(own):           # tiền theo giá khai báo trong 🤖 AI Models
                cost, extra["cost_by"] = round(calls["cost_usd"] or 0.0, 4), "prices"
            elif own and own["runner"] != "claude-code":
                cost, extra["unpriced"] = None, True    # endpoint riêng chưa khai giá — Claude Code không biết giá của nó
        costs.record({"kind": costs.kind_of(self.action), "action": self.action, "label": self.label, "episodes": eps,
                      "cost_usd": cost, "tokens": tokens, "models": m.models if m else {}, "turns": m.turns if m else 0,
                      "seconds": round(time.time() - self.started), "code": code, "source": "studio",
                      "session": m.session if m else "", **({"engine": self.engine} if m else {}),
                      # số cộng dồn Claude Code báo cho phiên — lần --resume sau trừ đi để không đếm trùng (costs.Meter)
                      **({"session_total_usd": round(m.session_total, 4)} if m and m.session_total is not None else {}),
                      **({"phases": m.runs} if m and any(r.get("phase") for r in m.runs) else {}),
                      **({"channel": self.channel} if self.channel != DEFAULT_CHANNEL else {}),
                      **({"model_set": self.model} if self.model else {}),
                      **({"run": self.run} if self.run else {}), **extra,
                      **({"eval": self.eval["id"], "role": self.eval["role"], "task": evalrun.eval_task(self.eval["id"])}
                         if self.eval else {})})


JOBS: dict[int, Job] = {}


EP_PATH_RE = re.compile(r"episodes[/\\]+([A-Za-z0-9][\w.-]*)")


CREATES = ("claude_draft", "claude_pick")       # việc Claude tạo tập mới


EVAL_ACTIONS = ("claude_eval", "claude_judge")  # việc AI của trang 🧪 Đánh giá (chạy trong bản sao repo, xem tools/evals.py)


PLANNERS = ("claude_draft", "claude_ideas")     # việc Claude tự chọn/đề xuất chủ đề


EP_BUSY = "Tập này đang có việc chạy — đợi xong hoặc bấm Dừng"


def running_jobs() -> list[Job]:
    return [j for j in JOBS.values() if j.code is None]


def conflict(action: str, ep: str | None, cid: str = DEFAULT_CHANNEL) -> str | None:
    """Lý do không được chạy việc này lúc này (None = chạy được). Gọi trong LOCK. cid = kênh của việc.

    - Mỗi tập chỉ một việc một lúc (Claude hay lệnh đều ghi vào cùng thư mục tập).
    - Lệnh thường (render, giọng, kiểm tra…) chạy từng cái một — nặng CPU/GPU.
    - Việc Claude chạy song song tối đa studio.claude_parallel, trừ khi đụng nhau:
      việc tự chọn chủ đề (viết nháp N tập, đề xuất 10 chủ đề) chạy một mình trong kênh để không trùng chủ đề
      (mỗi kênh một ngân hàng chủ đề nên hai kênh khác nhau không chặn nhau),
      yêu cầu chung không gắn tập có thể sửa bất cứ đâu nên chạy một mình."""
    run = running_jobs()
    if action == "tiktok_due":      # việc nền nhẹ (chỉ gửi mạng) — không chặn và không bị chặn bởi render
        return "Đang đăng TikTok" if any(j.action == "tiktok_due" for j in run) else None
    run = [j for j in run if j.action != "tiktok_due"]
    if ep and any(j.episode == ep for j in run):
        return EP_BUSY
    if not action.startswith("claude_"):
        if any(not j.action.startswith("claude_") for j in run):
            return "Đang có một lệnh (render, giọng, kiểm tra…) chạy — mỗi lúc một lệnh để máy không quá tải"
        return None
    cl = [j for j in run if j.action.startswith("claude_")]
    if any(j.action == "claude_ask" and not j.episode for j in cl):
        return "Claude đang làm một yêu cầu chung (không gắn tập) — đợi xong"
    if action == "claude_ask" and not ep and cl:
        return "Yêu cầu không gắn tập phải chạy một mình — đợi các việc Claude khác xong, hoặc mở một tập rồi gửi"
    acts = {j.action for j in cl if j.channel == cid}      # chọn chủ đề chỉ đụng nhau trong cùng một kênh
    if action in PLANNERS and acts & set(PLANNERS):
        return "Claude đang chọn/đề xuất chủ đề — đợi xong để không trùng chủ đề"
    if action == "claude_draft" and "claude_pick" in acts:
        return "Claude đang viết nháp chủ đề bạn đã chọn — đợi xong để không viết trùng chủ đề"
    if action == "claude_pick" and acts & set(PLANNERS):
        return "Claude đang tự chọn/đề xuất chủ đề — đợi xong rồi hãy chọn"
    n = settings.claude_parallel()
    if len(cl) >= n:
        return f"Đã chạy đủ {n} việc Claude song song (channel.yaml → studio.claude_parallel) — đợi một việc xong"
    return None


def jobs_info() -> list[dict]:
    """Mọi việc đang chạy + vài việc xong gần nhất (không kèm nhật ký)."""
    js = sorted(JOBS.values(), key=lambda j: -j.id)
    keep = [j for j in js if j.code is None] + [j for j in js if j.code is not None][:8]
    return [j.info(None) for j in sorted(keep, key=lambda j: j.id)]


def cost_line(m: costs.Meter, seconds: float) -> str:
    rate = costs.settings()["usd_to_vnd"]
    return f"💰 Chi phí: {costs.money(m.cost, rate)} · {costs.tokens_str(sum(m.tokens.values()))} · {costs.duration(seconds)}"


def tiktok_loop() -> None:
    """TikTok không có hẹn giờ → quét mỗi phút, có Short tới giờ thì chạy `tiktok.py due` (hiện trong danh sách việc)."""
    while True:
        time.sleep(60)
        try:
            if tiktok.has_due():
                start_job("tiktok_due", None, {})
        except ValueError:          # đang có lượt đăng chạy → phút sau
            pass
        except Exception as e:  # noqa: BLE001 — luồng nền không được chết
            print("tiktok:", e, flush=True)


def job_channel(action: str, ep: str | None, opts: dict) -> str:
    """Kênh của một việc: kênh của tập; không gắn tập thì kênh ghi trong opts (kênh đang chọn lúc bấm / lúc xếp hàng);
    tiếp tục phiên thì kênh của phiên cũ; việc của trang 🧪 Đánh giá chạy trên kênh gốc."""
    if ep:
        return episodes.ep_channel(episodes.ep_dir(ep))
    if action == "claude_resume":
        return check_channel(resume.resume_entry(str(opts.get("key", ""))).get("channel"))
    if action in EVAL_ACTIONS or action == "eval_metrics":
        return DEFAULT_CHANNEL
    return check_channel(opts.get("channel"))


@dataclass
class Plan:
    """Mọi thứ cần để chạy một việc — dựng xong (và báo lỗi đầu vào) trước khi xin chỗ trong danh sách việc."""
    action: str                     # action như lúc bấm ("claude_resume" khi tiếp tục phiên)
    label: str
    cmd: list[str]
    stdin_text: str | None = None   # lời nhắn gửi qua stdin (tránh lỗi trích dẫn của cmd.exe)
    engine: str | None = None       # AI chạy việc; None = lệnh thường
    extra: dict = field(default_factory=dict)   # cwd, model, eval, phase, fresh — xem agents.agent_cmd()
    resumed: dict | None = None     # điểm tiếp tục đang được làm tiếp (resume.resume_entry)

    @property
    def real(self) -> str:
        """Action gốc của việc: tiếp tục phiên thì là action của lần chạy đầu, để giao diện xử lý kết quả như nhau."""
        return self.resumed["action"] if self.resumed else self.action


def start_job(action: str, ep: str | None, opts: dict) -> Job:
    """Cửa duy nhất để bắt đầu một việc: dựng lệnh → xin chỗ → ghi nhật ký mở đầu → chạy trong một luồng riêng.
    Không chạy được lúc này (đầu vào sai, vướng việc khác) → ValueError kèm lý do, chưa có gì chạy."""
    if ep:
        episodes.ep_dir(ep)
    cid = job_channel(action, ep, opts)
    plan = _plan(action, ep, opts)
    job = _register(plan, ep, cid, opts)
    _setup(job, plan)
    _announce(job, plan)
    threading.Thread(target=_work, args=(job, plan), daemon=True).start()
    return job


def _plan(action: str, ep: str | None, opts: dict) -> Plan:
    if action.startswith("claude_"):       # mọi việc AI (Claude Code)
        label, cmd, stdin_text, engine, extra = agents.agent_cmd(action, ep, opts)
    else:
        (label, cmd), stdin_text, engine, extra = commands.tool_cmd(action, ep, opts), None, None, {}
        if action == "eval_metrics":
            extra = {"eval": {"id": str(opts.get("eval")), "role": "metrics"}}
    resumed = resume.resume_entry(str(opts.get("key", ""))) if action == "claude_resume" else None
    return Plan(action, label, cmd, stdin_text, engine, extra, resumed)


def _register(plan: Plan, ep: str | None, cid: str, opts: dict) -> Job:
    """Hỏi conflict() rồi thêm việc vào danh sách trong cùng một lần giữ JOBS_LOCK — hai yêu cầu đến cùng lúc không thể
    cùng lọt qua."""
    with locks.JOBS_LOCK:
        why = conflict(plan.real, ep, cid)
        if why:
            raise ValueError(why)
        job = Job(max(JOBS, default=0) + 1, plan.label, ep, plan.real)
        job.channel = cid
        job.before = costs.episode_dirs()
        job.rkey = str(opts.get("key")) if plan.resumed else resume.resume_key(ep, plan.action, opts)
        if job.action in CREATES:
            for j in running_jobs():
                if j.action in CREATES:
                    j.solo = job.solo = False
        JOBS[job.id] = job
    return job


def _setup(job: Job, plan: Plan) -> None:
    """Điền phần riêng của từng loại việc: engine, thư mục chạy, tiến độ dựng video, giai đoạn, số đã ghi sổ của phiên cũ."""
    resumed, extra = plan.resumed, plan.extra
    job.action_resumed = bool(resumed)
    job.engine = plan.engine or "claude"
    job.cwd, job.model, job.eval = extra.get("cwd"), extra.get("model") or "", extra.get("eval")
    progress = resumed.get("progress") if resumed else None
    if job.action == "claude_make":
        job.make = MakeProgress(Episode(episodes.ep_dir(job.episode)), progress)
    elif job.action == "claude_eval" and job.eval and evalrun.eval_task(job.eval["id"]) == "make-video":
        name = evals.load(job.eval["id"])["input"]["episode"]
        job.make = MakeProgress(Episode(job.cwd / "episodes" / name), progress)
        job.make.episode = evalrun.render_tag(job.eval) + name      # để tìm đúng phiếu render của bản sao này
    if resumed:
        job.base_label, job.tries = resumed["label"], resumed.get("tries", 0)
    job.phase = extra.get("phase")
    if job.meter:
        job.meter.tag = job.phase or ""
        if resumed and not extra.get("fresh"):      # --resume: Claude Code báo chi phí cộng dồn cả phiên
            job.meter.base = costs.session_total(resumed.get("session_id") or "")
    if job.phase and not resumed:
        make_progress.reset_phases(episodes.ep_dir(job.episode))


def _cmd_line(cmd: list[str]) -> str:
    return "$ " + " ".join(Path(c).name if i < 2 else c for i, c in enumerate(cmd))


def _phase_line(phase: str) -> str:
    n = make_progress.PHASES.index(phase) + 1
    return f"▸ Giai đoạn {n}/{len(make_progress.PHASES)}: {make_progress.PHASE_LABEL[phase]}"


def _announce(job: Job, plan: Plan) -> None:
    """Các dòng mở đầu nhật ký: lệnh, giai đoạn, nơi chạy, kênh."""
    job.add(_cmd_line(plan.cmd))
    if job.phase:
        job.add(_phase_line(job.phase)
                + (" — phiên mới, làm tiếp theo sổ tay build/PROGRESS.md" if plan.extra.get("fresh") else ""))
    if job.eval:
        if job.cwd:
            job.add(f"▸ Chạy trong bản sao: {job.cwd}")
        evalrun.eval_job_started(job)
    elif len(common.channel_ids()) > 1:
        job.add(f"▸ Kênh: {load_channel(job.channel)['channel'].get('name') or job.channel}")


def _work(job: Job, plan: Plan) -> None:
    """Thân luồng của một việc: chạy tiến trình, nối các giai đoạn dựng video, kiểm tra kết quả, ghi sổ."""
    code = _run(job, plan.cmd, plan.stdin_text)
    code = _run_later_phases(job, code)
    if job.action == "claude_make" and _succeeded(job, code):
        why = episodes.unfinished_render(job.episode)
        if why:     # Claude báo xong không có nghĩa là có video — tin vào file, và cho bấm Tiếp tục phiên
            code = _fail(job, why)
    _finish(job, code)


def _succeeded(job: Job, code: int) -> bool:
    return code == 0 and not job.error and not job.stopped


def _fail(job: Job, why: str) -> int:
    job.error = why
    job.add("✗ " + why)
    return 1


def _run(job: Job, cmd: list[str], stdin_text: str | None = None) -> int:
    """Chạy một tiến trình con tới khi xong, đưa từng dòng nó in vào nhật ký. Trả về mã thoát (-1 = không chạy được)."""
    try:
        if job.meter and job.route is None and settings.call_log():
            try:
                job.route = llm_proxy.open_route(job.run, job.model, job.calls.add)
            except OSError as e:
                job.add(f"⚠ Không mở được proxy ghi nhật ký ({e}) — chạy thẳng, không có số từng lần gọi")
        job.proc = subprocess.Popen(
            cmd, cwd=str(job.cwd or ROOT), env=commands.child_env(job.engine if job.meter else None, job.eval, job.channel,
                                                job.model if job.meter else "", job.route),
            text=True, encoding="utf-8", errors="replace",
            stdin=subprocess.PIPE if stdin_text else subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=1,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if stdin_text:
            job.proc.stdin.write(stdin_text)
            job.proc.stdin.close()
        with job.proc.stdout:
            for line in job.proc.stdout:
                if job.run:
                    try:
                        runlog.event_line(job.run, line)
                    except (OSError, ValueError):
                        pass
                # việc AI in stream-json: mỗi dòng một sự kiện; dòng không đọc được thì ghi nguyên văn
                if not (job.meter and line.lstrip().startswith("{") and _ai_event(job, line)):
                    job.add(line)
        return job.proc.wait()
    except Exception as e:  # noqa: BLE001
        job.add(f"✗ {e}")
        return -1


def _ai_event(job: Job, line: str) -> bool:
    """Một sự kiện stream-json của AI: cộng token/chi phí, nhớ phiên và tập đã đụng tới, ghi vài dòng dễ đọc vào nhật ký.
    False = không phải sự kiện đọc được."""
    try:
        ev = json.loads(line)
        job.meter.feed(ev)
        job.note_paths(ev)
        if job.make:
            job.make.feed(ev)
        job.session_id = ev.get("session_id") or job.session_id
        result = ev.get("type") == "result"
        if result and ev.get("is_error"):
            job.error = str(ev.get("result") or ev.get("subtype"))
        if result and isinstance(ev.get("result"), str):
            job.result_text = ev["result"]
        for l in agents.describe_event(ev, job.ai):
            job.add(l)
        if result and job.meter.cost is not None:
            job.add(cost_line(job.meter, time.time() - job.started))
        return True
    except (json.JSONDecodeError, AttributeError):
        return False


def _run_later_phases(job: Job, code: int) -> int:
    """Dựng video: xong một giai đoạn (có dấu trên đĩa) thì chạy giai đoạn kế trong phiên Claude MỚI — phiên sau không phải
    đọc lại code và ảnh chụp của phiên trước ở mỗi lượt gọi. Việc không chia giai đoạn thì trả lại mã thoát như cũ."""
    while job.phase and _succeeded(job, code):
        try:
            why = make_progress.phase_unfinished(Episode(episodes.ep_dir(job.episode)), job.phase)
        except (SystemExit, ValueError, OSError) as e:
            why = f"Không đọc được tập: {e}"
        if why:
            return _fail(job, why)
        i = make_progress.PHASES.index(job.phase) + 1
        if i == len(make_progress.PHASES):
            break
        job.phase, job.session_id = make_progress.PHASES[i], None
        job.meter.next_run(job.phase)
        try:
            nxt = agents.make_cmd(job.episode, job.phase, job.model)
        except ValueError as e:
            return _fail(job, str(e))
        job.add(_phase_line(job.phase) + " — phiên mới")
        job.add(_cmd_line(nxt))
        code = _run(job, nxt)
    return code


def _finish(job: Job, code: int) -> None:
    """Việc đã dừng (xong, lỗi hay bị bấm Dừng): ghi sổ chi phí, điểm tiếp tục, trạng thái lượt đánh giá."""
    if job.route:
        llm_proxy.close_route(job.route[1])
    if job.run:
        calls = job.calls.info()
        if calls["n"]:
            job.add(f"🧾 {calls['n']} lần gọi API" + (f" · {calls['errors']} lỗi" if calls["errors"] else "")
                    + f" · {calls['cache_pct']:.0f}% đầu vào đọc từ cache — xem ở 🧾 Nhật ký AI")
        try:
            runlog.prune()
        except OSError:
            pass
    if job.meter and not job.meter.done and sum(job.meter.tokens.values()):
        job.add(f"⚠ {job.ai} dừng giữa chừng — chưa có số chốt, đã dùng khoảng {costs.tokens_str(sum(job.meter.tokens.values()))}")
    try:
        with locks.COST_LOCK:
            job.record_cost(code)
    except OSError as e:
        job.add(f"⚠ Không ghi được sổ chi phí: {e}")
    if job.meter:
        try:
            resume.record_claude_end(job, code)
        except Exception as e:  # noqa: BLE001
            job.add(f"⚠ Không lưu được điểm tiếp tục: {e}")
    if job.eval:
        try:
            evalrun.eval_job_ended(job, code)
        except Exception as e:  # noqa: BLE001
            job.add(f"⚠ Không cập nhật được lượt đánh giá: {e}")
    job.add(f"— kết thúc (mã {code}) sau {round(time.time() - job.started)}s")
    job.code = code     # đặt sau cùng: giao diện thấy xong thì sổ chi phí và điểm tiếp tục đã ghi xong


def stop_job(job: Job) -> None:
    if job.proc and job.code is None:
        job.stopped = True      # đặt trước khi giết tiến trình: luồng đọc log dựa vào cờ này khi ghi điểm tiếp tục
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(job.proc.pid), "/T", "/F"], capture_output=True)
        else:
            job.proc.kill()
        job.add("— đã dừng theo yêu cầu")


def tiktok_waiting() -> list[dict]:
    """Các Short đang chờ giờ đăng hoặc đang đăng dở — để hiện trên Bảng việc."""
    out = []
    try:
        for d, st in tiktok.all_states():
            for sid, e in st["shorts"].items():
                if e.get("state") in ("queued", "posting", "processing"):
                    out.append({"episode": d.name, "short": sid, "state": e["state"], "channel": tiktok.channel_of(d),
                                "at": datetime.fromisoformat(e["at"]).timestamp() if e.get("at") else None})
    except (ValueError, OSError, KeyError):     # tiktok.json đang được ghi dở → lần hỏi sau
        return []
    return sorted(out, key=lambda x: x["at"] or 0)


def jobs_state() -> dict:
    return {"jobs": jobs_info(), "resume": resume.resume_state(), "parallel": settings.claude_parallel(), "queue": jobqueue.queue_info(),
            "render": render_tickets(), "tiktok": tiktok_waiting()}
