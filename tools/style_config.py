"""Style làm video (styles/<tên>/style.yaml).

Một style = cả cách dựng video: giao diện (theme), mẫu cảnh/thẻ hook/thumbnail và guide.md (quy tắc hình ảnh riêng
cho Claude). Style đang bật: channel.yaml → brand.style (⚙ Cài đặt). Mỗi tập ghim style của mình trong script.json →
"style": ghi khi tạo tập, đổi được lúc còn nháp, khoá khi duyệt — đổi style kênh không đụng tới tập đã duyệt.
"""
from __future__ import annotations

from core import ROOT
from episode_status import DRAFT, status_of


# Một style = cả cách dựng video: giao diện (theme), mẫu cảnh/thẻ hook/thumbnail và guide.md (quy tắc hình ảnh riêng
# cho Claude). Style đang bật: channel.yaml → brand.style (⚙ Cài đặt). Mỗi tập ghim style của mình trong script.json →
# "style": ghi khi tạo tập, đổi được lúc còn nháp, khoá khi duyệt — đổi style kênh không đụng tới tập đã duyệt.
STYLES = ROOT / "styles"


LEGACY_STYLE = "so-tay"     # tập đã duyệt từ trước khi có style (không ghi "style") được làm bằng style này


THEMES = ("dark", "paper", "chalk", "flat")


STYLE_TEMPLATES = ("scene", "hook", "thumb")


def styles() -> dict[str, dict]:
    """Mọi style có trong styles/: {tên: {"label", "description", "theme", "guide": Path, "templates": {scene/hook/thumb: Path}}}.
    Đường dẫn trong style.yaml tính từ thư mục repo; thiếu thì dùng templates/<mẫu>.html và styles/<tên>/guide.md."""
    import yaml  # type: ignore
    out: dict[str, dict] = {}
    for f in sorted(STYLES.glob("*/style.yaml")) if STYLES.exists() else []:
        try:
            cfg = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as e:
            cfg = {"problem": f"style.yaml lỗi cú pháp: {e}"}
        name = f.parent.name
        tpl = cfg.get("templates") or {}
        out[name] = {
            "label": str(cfg.get("label") or name),
            "description": str(cfg.get("description") or ""),
            "theme": str(cfg.get("theme") or "paper"),
            "guide": ROOT / str(cfg.get("guide") or f"styles/{name}/guide.md"),
            "templates": {k: ROOT / str(tpl.get(k) or f"templates/{k}.html") for k in STYLE_TEMPLATES},
            "problem": cfg.get("problem") or "",
        }
        s = out[name]
        if not s["problem"]:
            if s["theme"] not in THEMES:
                s["problem"] = f"theme '{s['theme']}' không có (chọn: {', '.join(THEMES)})"
            elif not s["guide"].exists():
                s["problem"] = f"thiếu {s['guide'].relative_to(ROOT).as_posix()}"
            else:
                miss = [p for p in s["templates"].values() if not p.exists()]
                if miss:
                    s["problem"] = "thiếu mẫu " + ", ".join(p.relative_to(ROOT).as_posix() for p in miss)
    return out


def active_style(channel: dict) -> str:
    """Style đang bật cho tập mới: channel.yaml → brand.style."""
    return str(channel["brand"].get("style") or LEGACY_STYLE)


def style_name(channel: dict, script: dict) -> str:
    """Style của một tập: "style" trong script.json; chưa ghim thì nháp theo style đang bật (sẽ được ghim khi duyệt),
    còn tập đã duyệt trở đi (làm trước khi có style) là LEGACY_STYLE — đổi style kênh không làm chúng đổi theo."""
    if script.get("style"):
        return str(script["style"])
    return active_style(channel) if status_of(script) == DRAFT else LEGACY_STYLE


def style_for(channel: dict, script: dict) -> tuple[str, dict]:
    """(tên, cấu hình) style của tập. Không có style đó / style hỏng → ValueError."""
    name = style_name(channel, script)
    all_ = styles()
    if name not in all_:
        raise ValueError(f"Không có style '{name}' (có: {', '.join(all_) or 'chưa có style nào'} — thư mục styles/)")
    if all_[name]["problem"]:
        raise ValueError(f"Style '{name}' chưa dùng được: {all_[name]['problem']}")
    return name, all_[name]


def theme_of(channel: dict, script: dict) -> str:
    """Giao diện của tập: "theme" trong script.json (ghim riêng, vd các tập cũ 'dark') > theme của style."""
    th = script.get("theme")
    if not th:
        try:
            th = style_for(channel, script)[1]["theme"]
        except ValueError:
            th = channel["brand"].get("theme") or "paper"
    return th if th in THEMES else "paper"
