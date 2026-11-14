"""Hàng chờ chung (state/job_queue.json): việc chưa chạy được ngay thì xếp hàng, luồng nền queue_loop() tự chạy khi
đến lượt — xem drain_queue().
"""
from __future__ import annotations

import secrets
import time

from common import current_channel, DEFAULT_CHANNEL, read_json, STATE, use_channel, write_json
from episode_status import APPROVED
import ideas

from . import agents, commands, episodes, evalrun, jobs, locks, resume


def pick_topics(ids: list[str]) -> dict:
    """Viết nháp các chủ đề đã chọn, mỗi chủ đề một phiên AI; hết chỗ song song thì vào hàng chờ. Gọi trong IDEAS_LOCK."""
    topics = [ideas._take(i)[1] for i in dict.fromkeys(ids)]
    if not topics:
        raise ValueError("Chưa chọn chủ đề nào")
    jobs, queued, errors = [], 0, []
    cid = current_channel()     # chủ đề lấy từ ngân hàng của kênh đang chọn → tập mới thuộc kênh đó
    for t in topics:
        try:
            r = queue_run("claude_pick", None, {"topic": t, "channel": cid})     # báo lỗi → chưa ghi lịch sử
        except ValueError as e:
            errors.append(f"{t['title']}: {e}")
            continue
        ideas.mark(t["id"], "chosen")
        if r["job"]:
            jobs.append(r["job"])
        else:
            queued += 1
    if not jobs and not queued:
        raise ValueError("; ".join(errors))
    return {"jobs": jobs, "queued": queued, "errors": errors, "queue": queue_info()}


QUEUE_FILE = STATE / "job_queue.json"


QUEUE_SCAN = 5          # giây giữa hai lần xem có việc nào đến lượt


LIMIT_WAIT = 1800       # hết hạn mức mà không rõ giờ reset → hoãn việc AI trong hàng chờ bấy nhiêu giây


QUEUE_WHY: dict[str, str] = {}      # id việc → lý do đang chờ, tính lại mỗi lần quét nên không cần lưu


# Không xếp hàng: xác nhận đăng của chủ kênh chỉ có giá trị lúc bấm, không được tự chạy khi vắng mặt;
# tiktok_due là việc nền, claude_resume đã có đường tự tiếp tục riêng.
NO_QUEUE = ("publish", "tiktok_queue", "tiktok_due", "claude_resume")


def queue_items() -> list[dict]:
    try:
        return (read_json(QUEUE_FILE, None) or {}).get("items", [])
    except ValueError:      # file hỏng (tắt máy giữa lúc ghi) — đừng làm hỏng cả giao diện
        return []


def queue_hold() -> float | None:
    """Lúc việc AI trong hàng được chạy lại nếu AI đang chọn vừa hết hạn mức (None = không hoãn). Không hoãn thì mọi việc
    trong hàng sẽ lần lượt chạy và thất bại ngay. Hoãn quá giờ tự tiếp tục một chút để các phiên bị ngắt được làm tiếp trước."""
    engine = agents.engine_choice()["engine"]
    with locks.RESUME_LOCK:
        entries = resume.resume_state()["entries"].values()
    until = [e["reset_at"] + resume.RESUME_DELAY + 60 if e.get("reset_at") else e.get("ended", 0) + LIMIT_WAIT
             for e in entries if e.get("limit") and e.get("engine", "claude") == engine]
    return max((u for u in until if u > time.time()), default=None)


def queue_info() -> dict:
    with locks.QUEUE_LOCK:
        items = [{**{k: v for k, v in i.items() if k != "opts"}, "why": QUEUE_WHY.get(i["id"], "")} for i in queue_items()]
        return {"items": items, "hold_until": queue_hold()}


def drain_queue() -> dict[str, jobs.Job]:
    """Chạy các việc đến lượt theo thứ tự xếp hàng; trả về {id trong hàng: việc vừa chạy}. Gọi trong QUEUE_LOCK.

    Việc của cùng một tập luôn chạy đúng thứ tự (vd tạo giọng rồi mới render). Việc bị chặn vì hết chỗ hoặc cần chạy một
    mình thì giữ cả làn của nó, để việc xếp sau không chen lên mãi; còn chờ riêng một tập bận thì không cản các tập khác.
    Tập dựng video không còn Đã duyệt (trả về nháp, đã dựng bằng cách khác) hoặc tập bị xoá thì việc tự rời hàng chờ.
    Việc đã chạy cũng rời hàng: nếu bị ngắt thì đi theo đường "Tiếp tục phiên", không tự làm lại từ đầu."""
    items, left, started = queue_items(), [], {}
    hold = queue_hold()
    eps, stuck, why_now = set(), set(), {}
    for it in items:
        action, ep = it["action"], it.get("episode")
        if ep:
            try:
                d = episodes.ep_dir(ep)
            except ValueError:
                continue
            if action == "claude_make":
                try:
                    if read_json(d / "script.json", {}).get("status") != APPROVED:
                        continue
                except (ValueError, OSError):       # script.json đang được ghi dở → lần quét sau xem lại
                    left.append(it)
                    continue
        it = {k: v for k, v in it.items() if k != "error"}
        lane = "ai" if action.startswith("claude_") else "cmd"
        hard = True     # True = giữ cả làn
        if hold and lane == "ai":
            why = "AI đang hết hạn mức"
        elif ep in eps:
            why, hard = "Đợi việc xếp trước của tập này", False
        elif lane in stuck:
            why = "Đợi việc xếp trước"
        else:
            try:
                cid = jobs.job_channel(action, ep, it.get("opts") or {})
            except ValueError:      # kênh đã bị xoá → để start_job báo lỗi lên hàng chờ
                cid = DEFAULT_CHANNEL
            with locks.JOBS_LOCK:      # hỏi trước: start_job còn dựng lệnh (Cursor ghi file lời nhắn), không gọi nó mỗi lần quét
                why = jobs.conflict(action, ep, cid)
            if why == jobs.EP_BUSY:
                hard = False
            if not why:
                try:
                    started[it["id"]] = jobs.start_job(action, ep, it.get("opts") or {})
                    continue
                except ValueError as e:     # vd chưa cài Claude — giữ chỗ trong hàng và báo lên giao diện
                    it["error"] = why = str(e)
                    hard = False
        why_now[it["id"]] = why
        if ep:
            eps.add(ep)
        if hard:
            stuck.add(lane)
        left.append(it)
    QUEUE_WHY.clear()
    QUEUE_WHY.update(why_now)
    if left != items:
        write_json(QUEUE_FILE, {"items": left})
    return started


def queue_run(action: str, ep: str | None, opts: dict) -> dict:
    """Xếp việc vào cuối hàng; có chỗ thì chạy luôn (cùng một đường với lúc đến lượt, nên không thể chen hàng)."""
    if action in NO_QUEUE:
        raise ValueError("Việc này không xếp hàng được")
    if ep:
        d = episodes.ep_dir(ep)
        if action == "claude_make" and read_json(d / "script.json", {}).get("status") != APPROVED:
            raise ValueError("Chỉ xếp hàng được tập đã duyệt")
    if action in jobs.EVAL_ACTIONS or action == "eval_metrics":
        label = evalrun.eval_label(action, opts)
    elif action.startswith("claude_"):      # kiểm tra đầu vào ngay, đừng để tới lượt mới báo lỗi
        label = agents.AI_NAME[agents.engine_choice()["engine"]] + agents.ai_task(action, ep, opts)[0]
    else:
        label = commands.tool_cmd(action, ep, opts)[0]
    item = {"id": secrets.token_hex(4), "action": action, "episode": ep, "opts": opts, "label": label, "queued_at": time.time()}
    with locks.QUEUE_LOCK:
        items = queue_items()
        if any(i["action"] == action and i.get("episode") == ep and i.get("opts") == opts for i in items):
            raise ValueError("Việc này đã ở trong hàng chờ")
        with locks.JOBS_LOCK:
            if action == "claude_make" and any(j.episode == ep and j.action == action for j in jobs.running_jobs()):
                raise ValueError("Tập này đang được dựng")
        write_json(QUEUE_FILE, {"items": items + [item]})
        job = drain_queue().get(item["id"])
        rest = queue_items()
        failed = next((i.get("error") for i in rest if i["id"] == item["id"] and i.get("error")), None)
        if failed:      # vừa bấm đã lỗi → báo ngay, đừng để lại trong hàng
            write_json(QUEUE_FILE, {"items": [i for i in rest if i["id"] != item["id"]]})
            raise ValueError(failed)
    return {"job": job.info() if job else None, "queue": queue_info()}


def queue_remove(qid: str) -> dict:
    with locks.QUEUE_LOCK:
        items = queue_items()
        gone = next((i for i in items if i["id"] == qid), None)
        write_json(QUEUE_FILE, {"items": [i for i in items if i["id"] != qid]})
    if gone and gone["action"] == "claude_pick":        # chủ đề chưa kịp viết → cho chọn lại được
        title = gone["opts"]["topic"]["title"]
        use_channel(gone["opts"].get("channel"))       # ngân hàng chủ đề của kênh đã chọn chủ đề này
        with locks.IDEAS_LOCK:
            rec = next((t for t in reversed(ideas.load_history()["chosen"]) if t.get("title") == title), None)
            if rec:
                ideas.restore("chosen", rec["at"], title)
    return {"queue": queue_info()}


def queue_loop() -> None:
    while True:
        time.sleep(QUEUE_SCAN)
        try:
            with locks.QUEUE_LOCK:
                drain_queue()
        except Exception as e:  # noqa: BLE001 — luồng nền không được chết
            print("hàng chờ:", e, flush=True)
        try:
            evalrun.eval_tick()
        except Exception as e:  # noqa: BLE001
            print("đánh giá:", e, flush=True)
