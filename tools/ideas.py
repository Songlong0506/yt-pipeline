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

from common import EPISODES, ROOT, read_json, write_json

IDEAS = ROOT / "ideas"
SUGGESTIONS = IDEAS / "suggestions.json"
HISTORY = IDEAS / "topics.json"
BACKLOG = IDEAS / "backlog.md"

# tiêu chí chấm (mỗi tiêu chí 1–10) và trọng số — tổng trọng số = 100
CRITERIA = {
    "demand":    (30, "Nhu cầu", "Người xem đang tìm/hỏi nhiều, đang được nhắc tới gần đây"),
    "gap":       (25, "Khoảng trống", "Kênh tiếng Việt chưa giải thích kỹ hoặc giải thích sai"),
    "fit":       (20, "Hợp kênh", "Đúng ngách và khán giả trong channel.yaml"),
    "visual":    (15, "Dễ minh hoạ", "Có sơ đồ/luồng/so sánh rõ để dựng bằng hoạt hình code"),
    "evergreen": (10, "Sống lâu", "Vẫn còn đúng và có người xem sau 1–2 năm"),
}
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
    h = read_json(HISTORY, {}) or {}
    h.setdefault("chosen", [])
    h.setdefault("dismissed", [])
    return h


def used_topics() -> list[dict]:
    """Mọi chủ đề không được đề xuất lại: tập đã có, chủ đề đã chọn, đã bỏ qua, dòng ✅ trong backlog."""
    out = []
    if EPISODES.exists():
        for d in sorted(EPISODES.iterdir()):
            s = read_json(d / "script.json")
            if not s:
                continue
            out.append({"title": s.get("title") or d.name, "question": s.get("audience_question", ""),
                        "kind": "episode", "ref": d.name, "status": s.get("status", "draft")})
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
def total(scores: dict) -> int:
    return round(sum(w * max(0, min(10, float(scores.get(k, 0)))) / 10 for k, (w, *_) in CRITERIA.items()))


def finalize() -> tuple[dict, list[str], list[str]]:
    """Chuẩn hoá suggestions.json. Trả (dữ liệu, lỗi, cảnh báo)."""
    data = read_json(SUGGESTIONS)
    if not isinstance(data, dict) or not isinstance(data.get("topics"), list):
        return {}, ["ideas/suggestions.json không có hoặc thiếu danh sách 'topics'"], []
    errs, warns = [], []
    used = used_topics()
    seen: list[dict] = []
    for i, t in enumerate(data["topics"], 1):
        name = t.get("title") or f"#{i}"
        for k in ("title", "question", "angle"):
            if not str(t.get(k, "")).strip():
                errs.append(f"{name}: thiếu '{k}'")
        sc = t.get("scores") or {}
        miss = [k for k in CRITERIA if not isinstance(sc.get(k), (int, float))]
        if miss:
            errs.append(f"{name}: thiếu điểm {', '.join(miss)}")
        t["total"] = total(sc)
        t.setdefault("state", "new")
        dup = find_similar(t.get("title", ""), t.get("question", ""), used + seen)
        t["similar_to"] = {"title": dup["title"], "kind": dup["kind"], "ref": dup.get("ref", "")} if dup else None
        if dup:
            warns.append(f"{name}: gần giống '{dup['title']}' ({dup['kind']})")
        seen.append({"title": t.get("title", ""), "question": t.get("question", ""), "kind": "suggestion"})
    data["topics"].sort(key=lambda t: -t["total"])
    for i, t in enumerate(data["topics"], 1):
        t["id"] = f"t{i:02d}"
    data["generated"] = data.get("generated") or now()
    data["criteria"] = {k: {"weight": w, "label": lb, "help": hp} for k, (w, lb, hp) in CRITERIA.items()}
    write_json(SUGGESTIONS, data)
    return data, errs, warns


def load_suggestions() -> dict:
    data = read_json(SUGGESTIONS, {}) or {}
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
    write_json(HISTORY, h)
    t["state"] = state
    write_json(SUGGESTIONS, data)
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
    write_json(HISTORY, h)
    data = load_suggestions()
    for t in data.get("topics", []):
        if t.get("state") == kind and t.get("title") == rec["title"]:
            t["state"] = "new"
    if data:
        write_json(SUGGESTIONS, data)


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
            print(f"  ✓ {len(data['topics'])} chủ đề, điểm cao nhất {data['topics'][0]['total'] if data['topics'] else 0}")
        sys.exit(1 if errs else 2 if warns else 0)
    data = load_suggestions()
    for t in data.get("topics", []):
        print(f"{t.get('total', 0):>3}  {t.get('id')}  [{t.get('state')}]  {t.get('title')}")


if __name__ == "__main__":
    main()
