"""Trạng thái của một tập (script.json → "status"): tên trạng thái và luật chuyển, ghi ở một chỗ duy nhất.

    draft ──(chủ kênh duyệt)──► approved ──/make-video──► rendered ──/publish hoặc nút 📤──► scheduled ──(qua giờ đăng)──► published

Ai được chuyển:
    draft ↔ approved, rendered → approved   chủ kênh bấm trong Xưởng video (OWNER_TRANSITIONS — studio_app/episodes.py)
    approved → rendered                      skill /make-video sau khi render xong
    rendered → scheduled                     tools/upload.py (nút 📤 hoặc /publish)
    scheduled → published                    tự chuyển khi video cuối cùng đã công khai (studio_app/episodes.auto_published)
    rendered ↔ published                     chủ kênh "Đánh dấu đã đăng" / bỏ đánh dấu khi tự upload tay

Thêm hay đổi trạng thái: sửa ở đây trước, rồi tìm các chỗ dùng hằng số bên dưới (và STATUSES trong
tools/studio_app/web/js/core.js — giao diện có bản sao tên trạng thái để hiển thị).
"""
from __future__ import annotations

DRAFT, APPROVED, RENDERED, SCHEDULED, PUBLISHED = STATUSES = ("draft", "approved", "rendered", "scheduled", "published")

EDITABLE = frozenset({DRAFT, APPROVED, RENDERED})       # còn sửa kịch bản được trong Xưởng video
UPLOADABLE = (RENDERED, SCHEDULED)                      # upload.py đăng được (scheduled: còn Short chưa upload)
HAS_VIDEO = (RENDERED, SCHEDULED, PUBLISHED)            # đã render: đăng TikTok, đánh dấu đã đăng tay
# chuyển trạng thái chủ kênh được bấm trong giao diện (scheduled chỉ do upload.py đặt; published do /publish, do tự chuyển
# khi qua giờ đăng, hoặc nút "Đánh dấu đã đăng" khi chủ kênh tự upload tay)
OWNER_TRANSITIONS = frozenset({(DRAFT, APPROVED), (APPROVED, DRAFT), (RENDERED, APPROVED)})


def status_of(script: dict | None) -> str:
    """Trạng thái ghi trong script.json; tập chưa ghi là nháp."""
    return (script or {}).get("status", DRAFT)
