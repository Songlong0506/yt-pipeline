# Chạy /draft-scripts không cần người — dùng với Windows Task Scheduler.
# Cách đặt lịch: Task Scheduler → Create Task → Triggers: Weekly, Chủ nhật 20:00
#   Actions: Program = powershell.exe
#            Arguments = -ExecutionPolicy Bypass -File "C:\duong\dan\toi\yt-pipeline\scripts\weekly-draft.ps1"
# Yêu cầu: đã cài Claude Code CLI và đăng nhập bằng tài khoản Claude của bạn (chạy `claude` một lần để đăng nhập).

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
New-Item -ItemType Directory -Force -Path "$root\state\logs" | Out-Null
$log = "$root\state\logs\draft-$(Get-Date -Format 'yyyy-MM-dd_HHmm').json"

claude -p "/draft-scripts 3 unattended" `
  --permission-mode acceptEdits `
  --permission-prompts none `
  --output-format json | Out-File -Encoding utf8 $log

# ghi chi phí vào sổ (state/costs.jsonl) — lỗi ở bước này không làm hỏng tác vụ
try { python tools\costs.py import $log } catch { Write-Host "Không ghi được sổ chi phí: $_" }
Write-Host "Xong. Nhật ký: $log"
