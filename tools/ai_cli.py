"""Tìm CLI của AI trên máy (Claude Code, Cursor) và chặn phiên AI chạy không người tự đăng video.
"""
from __future__ import annotations

import os
from pathlib import Path
import shutil

from channel_config import DEFAULT_CHANNEL, load_channel
from core import die


def _windows_path() -> str:
    """PATH mới nhất trong registry — thấy được `claude` cài sau khi mở cửa sổ Xưởng video."""
    try:
        import winreg  # type: ignore
    except ImportError:
        return ""
    parts = []
    for hive, key in ((winreg.HKEY_CURRENT_USER, "Environment"),
                      (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment")):
        try:
            with winreg.OpenKey(hive, key) as k:
                parts.append(os.path.expandvars(winreg.QueryValueEx(k, "Path")[0]))
        except OSError:
            pass
    return os.pathsep.join(parts)


def claude_bin() -> str | None:
    """Tìm lệnh `claude`: channel.yaml → studio.claude_bin, PATH, PATH trong registry (Windows), các chỗ cài hay gặp,
    rồi bản đi kèm extension Claude Code của VS Code (extension không tự thêm vào PATH)."""
    own = str(load_channel(DEFAULT_CHANNEL)["studio"].get("claude_bin") or os.environ.get("CLAUDE_BIN") or "").strip().strip('"')
    if own:
        p = Path(os.path.expandvars(own)).expanduser()
        return str(p) if p.is_file() else None
    exe = shutil.which("claude") or (os.name == "nt" and shutil.which("claude", path=_windows_path())) or None
    if exe:
        return exe
    home = Path.home()
    names = ["claude.exe", "claude.cmd"] if os.name == "nt" else ["claude"]
    dirs = [home / ".local/bin", home / ".claude/local", home / ".npm-global/bin", home / ".bun/bin",
            Path("/usr/local/bin"), Path("/opt/homebrew/bin")]
    for var in ("APPDATA", "LOCALAPPDATA"):
        if os.environ.get(var):
            dirs.append(Path(os.environ[var]) / "npm")
    for d in dirs:
        for n in names:
            if (d / n).is_file():
                return str(d / n)
    bundled = []
    for ext in (".vscode", ".vscode-insiders", ".cursor", ".windsurf"):
        for n in names:
            bundled += (home / ext / "extensions").glob(f"anthropic.claude-code-*/resources/native-binary/{n}")
    if bundled:
        return str(max(bundled, key=lambda p: p.stat().st_mtime))
    return None


def cursor_bin() -> str | None:
    """Tìm Cursor CLI (lệnh `agent`, tên cũ `cursor-agent`): channel.yaml → studio.cursor_bin, PATH, PATH trong registry
    (Windows), rồi các chỗ trình cài hay đặt."""
    own = str(load_channel(DEFAULT_CHANNEL)["studio"].get("cursor_bin") or os.environ.get("CURSOR_AGENT_BIN") or "").strip().strip('"')
    if own:
        p = Path(os.path.expandvars(own)).expanduser()
        return str(p) if p.is_file() else None
    for n in ("cursor-agent", "agent"):
        exe = shutil.which(n) or (os.name == "nt" and shutil.which(n, path=_windows_path())) or None
        if exe:
            return exe
    home = Path.home()
    exts = [".cmd", ".exe", ".ps1", ""] if os.name == "nt" else [""]
    dirs = [home / ".local/bin", home / ".cursor/bin"]
    if os.environ.get("LOCALAPPDATA"):
        dirs += [Path(os.environ["LOCALAPPDATA"]) / "cursor-agent", Path(os.environ["LOCALAPPDATA"]) / "cursor-agent" / "bin"]
    for d in dirs:
        for n in ("cursor-agent", "agent"):
            for e in exts:
                if (d / (n + e)).is_file():
                    return str(d / (n + e))
    return None


CURSOR_MISSING = ("Không thấy Cursor CLI (lệnh `agent`). Cài bằng PowerShell: "
                  "irm 'https://cursor.com/install?win32=true' | iex — rồi chạy `agent login` một lần để đăng nhập "
                  "tài khoản Cursor, đóng và mở lại Xuong-video.bat. Đã cài ở chỗ khác thì ghi đường dẫn vào "
                  "channel.yaml → studio.cursor_bin.")


# Xưởng video đặt biến này cho tiến trình AI (Claude Code / Cursor) nó chạy. Lệnh đăng thật kiểm tra biến này để
# AI chạy không người không bao giờ upload được — chỉ chủ kênh đăng (nút trong Xưởng video, hoặc /publish trong chat).
AGENT_ENV = "YTP_AGENT_JOB"


def refuse_if_agent(what: str) -> None:
    if os.environ.get(AGENT_ENV):
        die(f"Không được {what} từ một phiên AI chạy trong Xưởng video ({os.environ[AGENT_ENV]}). "
            "Chủ kênh tự đăng bằng nút trong Xưởng video, hoặc dùng /publish trong khung chat Claude Code.")


CLAUDE_MISSING = ("Không thấy Claude Code CLI (lệnh `claude`). Cài bằng PowerShell: "
                  "irm https://claude.ai/install.ps1 | iex — rồi chạy `claude` một lần để đăng nhập, "
                  "đóng và mở lại Xuong-video.bat. Đã cài ở chỗ khác thì ghi đường dẫn vào "
                  "channel.yaml → studio.claude_bin.")
