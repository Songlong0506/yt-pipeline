"""Ngân hàng chủ đề: đề xuất có chấm điểm + nhớ chủ đề nào đã làm/đã bỏ để không đề xuất lại.

    python tools/ideas.py used        # in các chủ đề KHÔNG được đề xuất lại (đã làm, đã chọn, đã bỏ qua)
    python tools/ideas.py finalize    # kiểm tra ideas/suggestions.json, tính điểm tổng, đánh dấu chủ đề gần trùng
    python tools/ideas.py show        # in bảng đề xuất hiện tại

Claude (skill /suggest-topics) viết ideas/suggestions.json rồi chạy `finalize`.
Giao diện Xưởng video đọc file đó; khi chủ kênh chọn/bỏ qua, ghi vào ideas/topics.json.
Điểm tổng do file này tính (không để Claude tự cộng) để cách chấm luôn nhất quán.
"""
from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from datetime import datetime

from common import ROOT, channel_episodes, ideas_dir, read_json, write_json
from episode_status import status_of

# Mỗi kênh một ngân hàng chủ đề: ideas/ (kênh gốc) hoặc channels/<id>/ideas/ — theo kênh đang làm việc
# (--channel <id> trên dòng lệnh; Xưởng video đặt theo kênh đang chọn).


def suggestions_file():
    return ideas_dir() / "suggestions.json"


def history_file():
    return ideas_dir() / "topics.json"


def backlog_file():
    return ideas_dir() / "backlog.md"


def rel(p) -> str:
    return p.relative_to(ROOT).as_posix()

# tiêu chí chấm (mỗi tiêu chí 1–10) và trọng số — tổng trọng số = 100
CRITERIA = {
    "demand":    (30, "Nhu cầu", "Người xem đang tìm/hỏi nhiều, đang được nhắc tới gần đây"),
    "gap":       (25, "Khoảng trống", "Kênh tiếng Việt chưa giải thích kỹ hoặc giải thích sai"),
    "fit":       (20, "Hợp kênh", "Đúng ngách và khán giả trong channel.yaml"),
    "visual":    (15, "Dễ minh hoạ", "Có sơ đồ/luồng/so sánh rõ để dựng bằng hoạt hình code"),
    "timely":    (10, "Thời sự", "Đang nóng ngay lúc này: vừa ra mắt, vừa có sự kiện, lượt tìm đang tăng"),
    "evergreen": (10, "Sống lâu", "Vẫn còn đúng và có người xem sau 1–2 năm"),
}
# Mỗi chủ đề thuộc một nhóm ("kind"). Tiêu chí thứ năm tuỳ nhóm: chủ đề thời sự chấm "timely", chủ đề nền chấm
# "evergreen" — để chủ đề đang nóng không bị điểm sống lâu kéo xuống, và ngược lại. Tổng trọng số mỗi nhóm vẫn = 100.
KINDS = {"hot": "Thời sự", "evergreen": "Kiến thức nền"}
ONLY = {"timely": "hot", "evergreen": "evergreen"}
EVIDENCE_FROM = 8   # demand từ mức này trở lên phải kèm bằng chứng có con số (trường "evidence")
SIMILAR = 0.5   # ngưỡng gần trùng: tỉ lệ từ khoá chung so với tiêu đề ngắn hơn

_STOP = set("""
la gi va cua cho khi nao the nhu co khong mot nhung bang trong de vi sao hay hon nen duoc minh ban cac nhieu it rat
da se dang voi tu den ra vao len xuong nay do ay thi ma ca moi phai can lam hieu biet cach tai giai thich phut giay
hoat dong thuc te nguoi may chi con nua dung sai ai ve qua theo tren duoi giua sau truoc lai van
""".split())


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def keywords(text: str) -> set[str]:
    s = unicodedata.normalize("NFD", (text or "").replace("đ", "d").replace("Đ", "D"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").lower()
    return {w for w in re.findall(r"[a-z0-9]+", s) if len(w) > 1 and not w.isdigit() and w not in _STOP}


def similarity(a: str, b: str) -> float:
    ka, kb = keywords(a), keywords(b)
    if not ka or not kb:
        return 0.0
    return len(ka & kb) / min(len(ka), len(kb))


# ------------------------------------------------------------------ lịch sử
def load_history() -> dict:
    h = read_json(history_file(), {}) or {}
    h.setdefault("chosen", [])
    h.setdefault("dismissed", [])
    return h


def used_topics() -> list[dict]:
    """Mọi chủ đề không được đề xuất lại cho kênh này: tập đã có của kênh, chủ đề đã chọn, đã bỏ qua, dòng ✅ trong backlog."""
    out = []
    for d in channel_episodes():
        s = read_json(d / "script.json")
        if not s:
            continue
        out.append({"title": s.get("title") or d.name, "question": s.get("audience_question", ""),
                    "kind": "episode", "ref": d.name, "status": status_of(s)})
    BACKLOG = backlog_file()
    h = load_history()
    for t in h["chosen"]:
        out.append({"title": t["title"], "question": t.get("question", ""), "kind": "chosen", "ref": t.get("at", "")})
    for t in h["dismissed"]:
        out.append({"title": t["title"], "question": t.get("question", ""), "kind": "dismissed", "ref": t.get("at", "")})
    if BACKLOG.exists():
        for line in BACKLOG.read_text(encoding="utf-8").splitlines():
            if line.lstrip().startswith("-") and "✅" in line:
                out.append({"title": line.strip("-✅⭐ \t"), "question": "", "kind": "backlog_done", "ref": "backlog.md"})
    return out


def find_similar(title: str, question: str, used: list[dict]) -> dict | None:
    best, score = None, 0.0
    for u in used:
        sc = max(similarity(title, u["title"]), similarity(question, u["question"]) if question and u["question"] else 0)
        if sc > score:
            best, score = u, sc
    return best if score >= SIMILAR else None


# ------------------------------------------------------------------ đề xuất
def kind_of(t: dict) -> str:
    return t.get("kind") if t.get("kind") in KINDS else "evergreen"     # đề xuất cũ không ghi kind = kiến thức nền


def criteria_for(kind: str) -> list[str]:
    return [k for k in CRITERIA if ONLY.get(k, kind) == kind]


def criteria_json() -> dict:
    """Cho giao diện: 'only' = tiêu chí chỉ áp dụng cho một nhóm chủ đề."""
    return {k: {"weight": w, "label": lb, "help": hp, "only": ONLY.get(k)} for k, (w, lb, hp) in CRITERIA.items()}


def total(scores: dict, kind: str = "evergreen") -> int:
    return round(sum(CRITERIA[k][0] * max(0, min(10, float(scores.get(k) or 0))) / 10 for k in criteria_for(kind)))


def evidence_of(t: dict) -> list[dict]:
    """Chuẩn hoá 'evidence' thành [{signal, text, url}] — chấp nhận cả chuỗi trần."""
    out = []
    for e in t.get("evidence") or []:
        e = {"text": e} if isinstance(e, str) else e if isinstance(e, dict) else {}
        if str(e.get("text", "")).strip():
            out.append({"signal": str(e.get("signal", "")).strip(), "text": str(e["text"]).strip(), "url": str(e.get("url", "")).strip()})
    return out


def finalize() -> tuple[dict, list[str], list[str]]:
    """Chuẩn hoá suggestions.json. Trả (dữ liệu, lỗi, cảnh báo)."""
    data = read_json(suggestions_file())
    if not isinstance(data, dict) or not isinstance(data.get("topics"), list):
        return {}, [f"{rel(suggestions_file())} không có hoặc thiếu danh sách 'topics'"], []
    errs, warns = [], []
    used = used_topics()
    seen: list[dict] = []
    for i, t in enumerate(data["topics"], 1):
        name = t.get("title") or f"#{i}"
        for k in ("title", "question", "angle"):
            if not str(t.get(k, "")).strip():
                errs.append(f"{name}: thiếu '{k}'")
        if t.get("kind") not in (None, *KINDS):
            errs.append(f"{name}: 'kind' phải là {' hoặc '.join(KINDS)}")
        kind = t["kind"] = kind_of(t)
        sc = t.get("scores") or {}
        miss = [k for k in criteria_for(kind) if not isinstance(sc.get(k), (int, float))]
        if miss:
            errs.append(f"{name}: thiếu điểm {', '.join(miss)}")
        t["evidence"] = evidence_of(t)
        if isinstance(sc.get("demand"), (int, float)) and sc["demand"] >= EVIDENCE_FROM \
                and not any(re.search(r"\d", e["text"]) for e in t["evidence"]):
            errs.append(f"{name}: demand {sc['demand']:g} cần ít nhất một bằng chứng có con số trong 'evidence' "
                        f"(lượt xem, số bài hỏi, điểm Hacker News…) — không có thì hạ demand xuống {EVIDENCE_FROM - 1} trở xuống")
        if kind == "hot" and not str(t.get("why_now", "")).strip():
            errs.append(f"{name}: chủ đề thời sự phải ghi 'why_now'")
        t["total"] = total(sc, kind)
        t.setdefault("state", "new")
        dup = find_similar(t.get("title", ""), t.get("question", ""), used + seen)
        t["similar_to"] = {"title": dup["title"], "kind": dup["kind"], "ref": dup.get("ref", "")} if dup else None
        if dup:
            warns.append(f"{name}: gần giống '{dup['title']}' ({dup['kind']})")
        seen.append({"title": t.get("title", ""), "question": t.get("question", ""), "kind": "suggestion"})
    data["topics"].sort(key=lambda t: -t["total"])
    for i, t in enumerate(data["topics"], 1):
        t["id"] = f"t{i:02d}"
    hot = sum(1 for t in data["topics"] if t["kind"] == "hot")
    if len(data["topics"]) >= 5 and not hot:
        warns.append("không có chủ đề thời sự nào (kind: hot) — nếu tuần này thật sự không có gì nóng thì ghi rõ trong 'note'")
    elif hot * 2 > len(data["topics"]):
        warns.append(f"{hot}/{len(data['topics'])} chủ đề là thời sự — quá nửa; chủ đề nóng mau hết lượt xem, giữ phần lớn là kiến thức nền")
    data["generated"] = data.get("generated") or now()
    data["criteria"] = criteria_json()
    write_json(suggestions_file(), data)
    return data, errs, warns


def load_suggestions() -> dict:
    data = read_json(suggestions_file(), {}) or {}
    # phiên AI có thể ghi file rồi không chạy được `finalize` (vd lệnh shell bị từ chối) → thiếu id/điểm tổng,
    # giao diện sẽ coi mọi chủ đề là một và không chọn được. Bù lại ở đây; finalize chạy lại nhiều lần vẫn an toàn.
    if any(not t.get("id") for t in data.get("topics") or []):
        data = finalize()[0] or data
    return data


def _take(tid: str) -> tuple[dict, dict]:
    data = load_suggestions()
    t = next((t for t in data.get("topics", []) if t.get("id") == tid), None)
    if not t:
        raise ValueError("Không còn chủ đề này trong danh sách đề xuất — bấm đề xuất lại")
    if t.get("state") != "new":
        raise ValueError("Chủ đề này đã được chọn hoặc bỏ qua rồi")
    return data, t


def mark(tid: str, state: str) -> dict:
    """state = 'chosen' | 'dismissed'. Ghi lịch sử để lần sau không đề xuất lại."""
    data, t = _take(tid)
    h = load_history()
    rec = {k: t.get(k) for k in ("title", "question", "angle", "total")}
    rec["at"] = now()
    h["chosen" if state == "chosen" else "dismissed"].append(rec)
    write_json(history_file(), h)
    t["state"] = state
    write_json(suggestions_file(), data)
    return t


def restore(kind: str, at: str, title: str | None = None) -> None:
    """Gỡ một chủ đề khỏi lịch sử (vd bấm nhầm Bỏ qua, hoặc viết nháp thất bại) để có thể đề xuất lại.
    Chọn nhiều chủ đề cùng lúc thì trùng giờ 'at' → so thêm tiêu đề."""
    h = load_history()
    if kind not in ("chosen", "dismissed"):
        raise ValueError("Loại lịch sử không hợp lệ")
    rec = next((t for t in h[kind] if t.get("at") == at and (title is None or t.get("title") == title)), None)
    if not rec:
        raise ValueError("Không thấy mục này trong lịch sử")
    h[kind].remove(rec)
    write_json(history_file(), h)
    data = load_suggestions()
    for t in data.get("topics", []):
        if t.get("state") == kind and t.get("title") == rec["title"]:
            t["state"] = "new"
    if data:
        write_json(suggestions_file(), data)


def draft_prompt(t: dict) -> str:
    """Tham số cho /draft-scripts khi chủ kênh chọn một chủ đề."""
    parts = [f"Chủ đề chủ kênh đã chọn: {t['title']}", f"Câu hỏi người xem: {t.get('question', '')}",
             f"Góc nhìn: {t.get('angle', '')}"]
    if t.get("visual"):
        parts.append(f"Ý tưởng hình ảnh: {t['visual']}")
    if t.get("insight_hint"):
        parts.append(f"Gợi ý phần kinh nghiệm: {t['insight_hint']}")
    if t.get("sources"):
        parts.append("Nguồn tham khảo ban đầu: " + "; ".join(s.get("url", "") for s in t["sources"] if s.get("url")))
    return "1 unattended " + ". ".join(p.replace("\n", " ") for p in parts) + \
        ". Bỏ qua bước lập 6 đề xuất — viết đúng chủ đề này."


# ------------------------------------------------------------------ CLI
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["used", "finalize", "show"])
    a = ap.parse_args()
    if a.cmd == "used":
        rows = used_topics()
        label = {"episode": "đã có tập", "chosen": "đã chọn", "dismissed": "chủ kênh bỏ qua", "backlog_done": "✅ backlog"}
        print(f"{len(rows)} chủ đề KHÔNG được đề xuất lại (kể cả biến thể cùng ý):")
        for r in rows:
            q = f" — {r['question']}" if r["question"] else ""
            print(f"- [{label[r['kind']]}] {r['title']}{q}")
        return
    if a.cmd == "finalize":
        data, errs, warns = finalize()
        for e in errs:
            print(f"  ✗ {e}")
        for w in warns:
            print(f"  ⚠ {w}")
        if data:
            hot = sum(1 for t in data["topics"] if t["kind"] == "hot")
            print(f"  ✓ {len(data['topics'])} chủ đề ({hot} thời sự · {len(data['topics']) - hot} kiến thức nền), "
                  f"điểm cao nhất {data['topics'][0]['total'] if data['topics'] else 0}")
        sys.exit(1 if errs else 2 if warns else 0)
    data = load_suggestions()
    for t in data.get("topics", []):
        print(f"{t.get('total', 0):>3}  {t.get('id')}  [{t.get('state')}]  {'🔥' if kind_of(t) == 'hot' else '  '} {t.get('title')}  "
              f"({len(t.get('evidence') or [])} bằng chứng)")


if __name__ == "__main__":
    main()
