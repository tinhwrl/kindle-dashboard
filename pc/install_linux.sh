#!/bin/bash
# Cài job gửi mức dùng Claude 10 phút/lần trên mini PC chạy Linux (dùng cron của user hiện tại).
# Chạy:  bash ~/kindle-dashboard-pc/install_linux.sh
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
PY="$(command -v python3 || true)"
[ -n "$PY" ] || { echo "Chưa có python3. Cài: sudo apt install -y python3"; exit 1; }
[ -s "$HOME/.kindle-dashboard-url" ] || { echo "Thiếu file ~/.kindle-dashboard-url (xem README, Phần 5, bước 3)"; exit 1; }
command -v crontab >/dev/null || { echo "Chưa có cron. Cài: sudo apt install -y cron"; exit 1; }

# PATH để cron tìm được lệnh claude (cài bằng install.sh nằm ở ~/.local/bin)
LINE="*/10 * * * * PATH=\$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin $PY $DIR/claude_usage.py >/dev/null 2>&1"
( crontab -l 2>/dev/null | grep -v "claude_usage.py" ; echo "$LINE" ) | crontab -
echo "Đã cài cron 10 phút/lần. Chạy thử lần đầu:"
"$PY" "$DIR/claude_usage.py" && echo "Thành công." || echo "Có lỗi, xem $DIR/claude_usage.log"
