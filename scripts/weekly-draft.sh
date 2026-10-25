#!/usr/bin/env bash
# Chạy /draft-scripts không cần người — dùng với cron (macOS/Linux).
# Ví dụ crontab (Chủ nhật 20:00):  0 20 * * 0  /duong/dan/yt-pipeline/scripts/weekly-draft.sh
# Yêu cầu: đã cài Claude Code CLI và đăng nhập (chạy `claude` một lần).
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p state/logs
log="state/logs/draft-$(date +%F_%H%M).json"
claude -p "/draft-scripts 3 unattended" \
  --permission-mode acceptEdits \
  --permission-prompts none \
  --output-format json > "$log"
# ghi chi phí vào sổ (state/costs.jsonl) — lỗi ở bước này không làm hỏng tác vụ
python tools/costs.py import "$log" || true
echo "Xong. Nhật ký: $log"
