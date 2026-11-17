"""🧪 Đánh giá model — phần điều phối (dữ liệu và bản sao repo: tools/evals.py).

Mỗi lượt: bài A + bài B (song song, như việc AI thường) → đo tự động (làn lệnh máy) → 2 lượt chấm (thứ tự đảo) →
kết quả. eval_tick() (chạy cùng vòng hàng chờ) đẩy lượt sang bước sau và xếp việc vào hàng chờ chung; khi một việc
bắt đầu/kết thúc, eval_job_started/eval_job_ended ghi trạng thái vào eval.json.
"""
from __future__ import annotations

import re
import threading
import time

from common import claude_bin, CLAUDE_MISSING, read_json, write_json
import costs
import evals
import ideas

from . import agents, jobqueue, jobs, locks, resume


def eval_label(action: str, opts: dict) -> str:
    ev = evals.load(str(opts.get("eval") or ""))
    what = evals.TASKS[ev["task"]]["label"]
    if action == "claude_eval":
        return f"🧪 {what} · bài {opts.get('side')}"
    if action == "claude_judge":
        return f"🧪 {what} · chấm lượt {int(opts.get('pass', 0)) + 1}"
    return f"🧪 {what} · đo tự động"


def eval_cmd(action: str, opts: dict) -> tuple[str, list[str], str | None, str, dict]:
    """Việc của một lượt đánh giá: luôn chạy bằng Claude Code, trong thư mục của lượt đó (không phải repo thật)."""
    ev = evals.load(str(opts.get("eval") or ""))
    if ev.get("status") not in evals.ACTIVE:
        raise ValueError("Lượt đánh giá này đã dừng hoặc đã xong")
    label = eval_label(action, opts)
    if action == "claude_eval":
        side = str(opts.get("side"))
        if side not in evals.SIDES:
            raise ValueError("Bài không hợp lệ")
        text, argv = evals.contestant_prompt(ev, side)
        cmd = agents.claude_base() + ["--model", ev["models"][side]]
        extra = {"cwd": evals.side_dir(ev, side), "model": ev["models"][side], "eval": {"id": ev["id"], "role": side}}
        return label, cmd + [text] if argv else cmd, None if argv else text, "claude", extra
    p = int(opts.get("pass", 0))
    if not 0 <= p < len(ev["judging"]):
        raise ValueError("Lượt chấm không hợp lệ")
    extra = {"cwd": evals.eval_dir(ev["id"]), "model": ev["judge"], "eval": {"id": ev["id"], "role": f"judge{p}"}}
    return label, agents.judge_base() + ["--model", ev["judge"]], evals.judge_prompt(ev, ev["judging"][p]["order"]), "claude", extra


DONE_STATES = ("done", "failed", "stopped")


def render_tag(evinfo: dict) -> str:
    return f"eval-{evinfo['id']}-{evinfo['role']}--"


def eval_task(eid: str, active: bool = False) -> str | None:
    """Việc của lượt đánh giá (None nếu không còn lượt này, hoặc active=True mà lượt đã dừng/xong)."""
    try:
        ev = evals.load(eid)
    except (ValueError, OSError):
        return None
    return None if active and ev.get("status") not in evals.ACTIVE else ev["task"]


def eval_role(action: str, opts: dict) -> str:
    if action == "claude_eval":
        return str(opts.get("side"))
    if action == "claude_judge":
        return f"judge{int(opts.get('pass', 0))}"
    return "metrics"


def role_job(eid: str, role: str) -> tuple[str, dict]:
    if role in evals.SIDES:
        return "claude_eval", {"eval": eid, "side": role}
    if role == "metrics":
        return "eval_metrics", {"eval": eid}
    return "claude_judge", {"eval": eid, "pass": int(role[5:])}


def eval_slot(ev: dict, role: str) -> dict:
    """Phần trong eval.json ứng với một việc: bài A/B, đo tự động, hoặc một lượt chấm."""
    if role in evals.SIDES:
        return ev["sides"][role]
    if role == "metrics":
        return ev["metrics"]
    return ev["judging"][int(role[5:])]


def eval_roles(ev: dict) -> list[str]:
    st = ev.get("status")
    if st == "running":
        return list(evals.SIDES)
    if st == "metrics":
        return ["metrics"]
    if st == "judging":
        return [f"judge{i}" for i in range(len(ev["judging"]))]
    return []


def eval_update(eid: str, fn) -> dict:
    with locks.EVAL_LOCK:
        ev = evals.load(eid)
        fn(ev)
        evals.save(ev)
        return ev


def eval_job_started(job: jobs.Job) -> None:
    def fn(ev: dict) -> None:
        slot = eval_slot(ev, job.eval["role"])
        slot.update(state="running", job=job.id, rkey=job.rkey, error=None)
        slot.setdefault("started", time.time())
    eval_update(job.eval["id"], fn)


def eval_job_ended(job: jobs.Job, code: int) -> None:
    role, m = job.eval["role"], job.meter
    ok = code == 0 and not job.error and not job.stopped
    resumable = job.rkey in resume.resume_state()["entries"]

    def fn(ev: dict) -> None:
        slot = eval_slot(ev, role)
        if m:
            slot["cost"] = round(float(slot.get("cost") or 0) + float(m.cost or 0), 4)
            slot["turns"] = int(slot.get("turns") or 0) + m.turns
            slot["tokens"] = int(slot.get("tokens") or 0) + sum(m.tokens.values())
        slot["seconds"] = round(float(slot.get("seconds") or 0) + time.time() - job.started)
        why = job.error or ("Bạn đã bấm Dừng" if job.stopped else f"thoát với mã {code}")
        if role in evals.SIDES:
            if job.result_text:
                (evals.eval_dir(ev["id"]) / f"report-{role}.md").write_text(job.result_text, encoding="utf-8")
            if ok:
                slot.update(state="done", error=None)
            elif ev.get("status") == "stopped":
                slot["state"] = "stopped"
            elif resumable:     # hết hạn mức / bấm Dừng: chờ "Tiếp tục phiên" (tự động hoặc bấm ở 📊 Bảng việc)
                slot.update(state="interrupted", error=why)
            else:
                slot.update(state="failed", error=why)
        elif role == "metrics":
            data = read_json(evals.eval_dir(ev["id"]) / "metrics.json")
            if code == 0 and data:
                slot.update(data)
                slot.update(state="done", error=None)
            else:
                slot.update(state="stopped" if ev.get("status") == "stopped" else "failed", error=why)
        else:
            slot["raw"] = job.result_text[-8000:]
            if ok:
                try:
                    slot.update(state="done", result=evals.parse_verdict(job.result_text, ev["task"]), error=None)
                except (ValueError, TypeError, KeyError, AttributeError) as e:
                    slot.update(state="failed", error=f"Không đọc được kết quả chấm: {e}")
            else:
                slot.update(state="stopped" if ev.get("status") == "stopped" else "failed", error=why)
    eval_update(job.eval["id"], fn)


def eval_alive(eid: str, role: str) -> bool:
    """Việc của (lượt, vai) đang chạy hoặc đang trong hàng chờ."""
    with locks.JOBS_LOCK:
        if any(j.eval and j.eval["id"] == eid and j.eval["role"] == role for j in jobs.running_jobs()):
            return True
    return any((i.get("opts") or {}).get("eval") == eid and eval_role(i["action"], i.get("opts") or {}) == role
               for i in jobqueue.queue_items() if i["action"] in jobs.EVAL_ACTIONS or i["action"] == "eval_metrics")


def eval_tick() -> None:
    """Đẩy các lượt đánh giá đang chạy sang bước kế tiếp và xếp việc của bước đó vào hàng chờ chung."""
    with locks.TICK_LOCK:
        todo: list[tuple[str, str]] = []
        entries = resume.resume_state()["entries"]
        for ev0 in evals.list_all():
            if ev0.get("status") not in evals.ACTIVE:
                continue

            def step(ev: dict) -> None:
                if ev.get("status") not in evals.ACTIVE:
                    return
                roles = eval_roles(ev)
                for role in roles:
                    slot = eval_slot(ev, role)
                    st = slot.get("state")
                    if st == "pending":
                        slot["state"] = "queued"
                        todo.append((ev["id"], role))
                    elif st in ("queued", "running") and not eval_alive(ev["id"], role):
                        # Xưởng video đã tắt giữa chừng, hoặc chủ kênh gỡ việc khỏi hàng chờ
                        if slot.get("rkey") in entries:
                            slot["state"] = "interrupted"
                        else:
                            slot.update(state="failed", error="Việc không còn chạy (Xưởng video đã tắt, hoặc bị gỡ khỏi hàng chờ)")
                    elif st == "interrupted" and slot.get("rkey") not in entries and not eval_alive(ev["id"], role):
                        slot.update(state="failed", error="Phiên dở đã bị bỏ")
                states = [eval_slot(ev, r).get("state") for r in roles]
                if not all(x in DONE_STATES for x in states):
                    return
                if ev["status"] == "running":
                    if "done" in states:
                        ev["status"] = "metrics"
                    else:
                        ev.update(status="failed", error="Không bài nào làm xong — xem nhật ký từng bài ở 📊 Bảng việc")
                elif ev["status"] == "metrics":
                    ev["status"] = "judging"
                else:
                    ev["verdict"] = evals.combine(ev)
                    ev.update(status="done", finished=time.time(),
                              error=None if ev["verdict"] else "Cả hai lượt chấm đều lỗi — bấm Chấm lại")
                step(ev)        # bước mới: xếp việc của nó luôn

            try:
                eval_update(ev0["id"], step)
            except (ValueError, OSError) as e:
                print("đánh giá:", ev0.get("id"), e, flush=True)
        for eid, role in todo:
            action, opts = role_job(eid, role)
            try:
                jobqueue.queue_run(action, None, opts)
            except ValueError as e:
                if "đã ở trong hàng chờ" in str(e):
                    continue
                eval_update(eid, lambda ev, r=role, msg=str(e): eval_slot(ev, r).update(state="failed", error=msg))


def eval_kick() -> None:
    threading.Thread(target=lambda: (time.sleep(0.2), eval_tick()), daemon=True).start()


def eval_new(data: dict) -> dict:
    if data.get("confirm") is not True:
        raise ValueError("Tick xác nhận chi phí trước khi bắt đầu")
    if not claude_bin():
        raise ValueError(CLAUDE_MISSING)
    for m, what in ((data.get("model1"), "Model thứ nhất"), (data.get("model2"), "Model thứ hai"), (data.get("judge"), "Giám khảo")):
        if m:
            agents.check_model(m, what)
            if str(data.get("task")) in agents.VISION_TASKS and m != data.get("judge") and not agents.get_model(m)["vision"]:
                raise ValueError(f"{what}: {m} không đọc được ảnh — việc này phải xem ảnh chụp cảnh")
    ev = evals.create(str(data.get("task") or ""), data.get("input") or {}, str(data.get("model1") or ""),
                      str(data.get("model2") or ""), str(data.get("judge") or ""))
    eval_kick()
    return evals.summary(ev)


def eval_stop(eid: str) -> None:
    ev = eval_update(eid, lambda ev: ev.update(status="stopped") if ev.get("status") in evals.ACTIVE else None)
    if ev.get("status") != "stopped":
        raise ValueError("Lượt này không còn chạy")
    with locks.QUEUE_LOCK:
        items = jobqueue.queue_items()
        write_json(jobqueue.QUEUE_FILE, {"items": [i for i in items if (i.get("opts") or {}).get("eval") != eid]})
    for j in jobs.running_jobs():
        if j.eval and j.eval["id"] == eid:
            jobs.stop_job(j)
    resume.update_resume(lambda s: [s["entries"].pop(k) for k, e in list(s["entries"].items())
                             if (e.get("eval") or {}).get("id") == eid])

    def fn(ev: dict) -> None:
        for slot in [*ev["sides"].values(), ev["metrics"], *ev["judging"]]:
            if slot.get("state") not in DONE_STATES:
                slot["state"] = "stopped"
    eval_update(eid, fn)


def eval_rejudge(eid: str, judge: str = "") -> None:
    judge = judge.strip()
    if judge:
        agents.check_model(judge, "Giám khảo")

    def fn(ev: dict) -> None:
        if ev.get("status") in evals.ACTIVE:
            raise ValueError("Lượt này đang chạy")
        if not any(ev["sides"][s].get("state") == "done" for s in evals.SIDES):
            raise ValueError("Chưa có bài nào làm xong để chấm")
        ev.setdefault("old_judging", []).append({"judge": ev["judge"], "judging": ev["judging"], "verdict": ev.get("verdict"),
                                                 "at": time.time()})
        if judge:
            ev["judge"] = judge
        ev["judging"] = [{"order": ["A", "B"], "state": "pending"}, {"order": ["B", "A"], "state": "pending"}]
        ev.update(verdict=None, status="judging", error=None)
    eval_update(eid, fn)
    eval_kick()


def eval_vote(eid: str, data: dict) -> None:
    w = str(data.get("winner") or "")
    if w not in ("A", "B", "tie", ""):
        raise ValueError("Chọn bài A, bài B hoặc hoà")

    def fn(ev: dict) -> None:
        if ev.get("status") in evals.ACTIVE:
            raise ValueError("Đợi hai bài làm xong rồi hãy chọn")
        ev["owner"] = {"winner": w, "note": str(data.get("note") or "")[:2000], "at": time.time()} if w else None
    eval_update(eid, fn)


def eval_delete(eid: str) -> None:
    ev = evals.load(eid)
    if ev.get("status") in evals.ACTIVE:
        raise ValueError("Lượt này đang chạy — bấm Dừng trước")
    resume.update_resume(lambda s: [s["entries"].pop(k) for k, e in list(s["entries"].items())
                             if (e.get("eval") or {}).get("id") == eid])
    with locks.EVAL_LOCK:
        evals.remove(eid)


def eval_detail(eid: str) -> dict:
    ev = evals.load(eid)
    out = {**ev, "summary": evals.summary(ev), "label": evals.TASKS[ev["task"]]["label"],
           "input_text": evals.input_text(ev), "dir": str(evals.eval_dir(eid)),
           "criteria": [{"key": k, "label": lb, "help": hp, "weight": w} for k, lb, hp, w in evals.CRITERIA[ev["task"]]],
           "files": {s: evals.file_list(ev, s) for s in evals.SIDES},
           "outputs": {s: evals.side_summary(ev, s) for s in evals.SIDES}}
    for p in out["judging"]:
        p.pop("raw", None) if p.get("state") == "done" else None
    return out


def main_model(e: dict) -> str:
    ms = e.get("models") or {}
    return max(ms, key=ms.get) if ms else ""


def norm_model(m: str) -> str:
    return re.sub(r"\[.*?\]$|-\d{8}$", "", (m or "").lower().strip())


def eval_estimate(task: str, models: list[str], judge: str) -> dict:
    """Ước tính chi phí + thời gian một lượt, từ sổ chi phí (việc thật cùng loại + các lượt đánh giá trước)."""
    if task not in evals.TASKS:
        raise ValueError("Chọn việc cần đánh giá")
    entries = costs.load()
    prior = {"suggest-topics": ("claude_ideas",), "draft-scripts": ("claude_pick",), "make-video": ("claude_make",)}.get(task, ())
    runs: list[tuple[str, float, float]] = []       # (model, USD, giây) của một lần làm trọn việc
    if task == "make-video":        # dựng video hay bị ngắt rồi tiếp tục → cộng theo tập
        per: dict[str, list] = {}
        for e in entries:
            if e.get("action") in prior and e.get("cost_usd") and e.get("episodes"):
                b = per.setdefault(e["episodes"][0], [{}, 0.0, 0.0])
                for k, v in (e.get("models") or {}).items():
                    b[0][k] = b[0].get(k, 0) + v
                b[1] += float(e["cost_usd"])
                b[2] += float(e.get("seconds") or 0)
        runs += [(max(ms, key=ms.get) if ms else "", c, sec) for ms, c, sec in per.values()]
    else:
        runs += [(main_model(e), float(e["cost_usd"]), float(e.get("seconds") or 0)) for e in entries
                 if e.get("action") in prior and e.get("cost_usd")]
    sides: dict[tuple, list] = {}
    for e in entries:       # các lượt đánh giá trước (cộng cả lần tiếp tục phiên)
        if e.get("kind") == "eval" and e.get("task") == task and e.get("cost_usd"):
            sides.setdefault((e.get("eval"), e.get("role")), [e.get("model_set") or main_model(e), 0.0, 0.0])
            b = sides[(e.get("eval"), e.get("role"))]
            b[1] += float(e["cost_usd"])
            b[2] += float(e.get("seconds") or 0)
    runs += [(m, c, sec) for (eid, role), (m, c, sec) in sides.items() if role in evals.SIDES]
    judged = [(m, c, sec) for (eid, role), (m, c, sec) in sides.items() if str(role).startswith("judge")]

    def guess(model: str, pool: list, fallback: tuple[float, float], unit: str) -> dict:
        want = norm_model(model)
        alias = model.lower() in evals.ALIASES
        mine = [r for r in pool if (evals.alias_of(r[0]) == model.lower() if alias else norm_model(r[0]) == want)]
        if mine:
            return {"usd": round(sum(r[1] for r in mine) / len(mine), 2), "min": round(sum(r[2] for r in mine) / len(mine) / 60),
                    "basis": f"trung bình {len(mine)} {unit} bằng chính model này"}
        if pool:
            usd = sum(r[1] for r in pool) / len(pool)
            ref = max({r[0] for r in pool}, key=lambda m: sum(1 for r in pool if r[0] == m))
            p_new, p_ref = evals.price_of(model), evals.price_of(ref)
            scaled = bool(p_new and p_ref)
            return {"usd": round(usd * (p_new / p_ref if scaled else 1), 2), "min": round(sum(r[2] for r in pool) / len(pool) / 60),
                    "basis": (f"quy đổi theo giá từ {len(pool)} {unit} (chủ yếu {ref})" if scaled
                              else f"trung bình {len(pool)} {unit} của model khác")}
        p = evals.price_of(model)
        return {"usd": round(fallback[0] * (p / 20 if p else 1), 2), "min": fallback[1], "basis": "ước đoán (chưa có lần chạy nào để so)"}

    g, gm = evals.GUESS[task], evals.GUESS_MIN[task]
    side_est = [{"model": m, **guess(m, runs, (g[0], gm[0]), "lần chạy")} for m in models if m]
    j = {"model": judge, **guess(judge, judged, (g[1], gm[1]), "lượt chấm")} if judge else None
    total = sum(x["usd"] for x in side_est) + (2 * j["usd"] if j else 0)
    minutes = max([x["min"] for x in side_est] or [0]) + (j["min"] if j else 0) + (10 if task == "make-video" else 2)
    return {"sides": side_est, "judge": j, "passes": 2, "total": round(total, 2), "minutes": minutes}


def evals_state() -> dict:
    evs = evals.list_all()
    with locks.IDEAS_LOCK:
        try:
            topics = [t for t in (ideas.load_suggestions().get("topics") or []) if (t.get("state") or "new") == "new"]
        except (ValueError, OSError):
            topics = []
    return {"evals": [evals.summary(e) for e in evs], "board": evals.leaderboard(evs), "root": str(evals.root()),
            "tasks": {k: {**v, "criteria": [{"key": c, "label": lb, "help": hp, "weight": w} for c, lb, hp, w in evals.CRITERIA[k]]}
                      for k, v in evals.TASKS.items()},
            "models": agents.model_choices(), "task_models": agents.task_models(),
            "eligible": {t: evals.eligible(t) for t in ("make-video", "review-video")},
            "topics": [{k: t.get(k) for k in ("id", "title", "question", "angle", "visual", "insight_hint", "sources", "total")}
                       for t in topics]}
