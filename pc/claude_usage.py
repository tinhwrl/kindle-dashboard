#!/usr/bin/env python3
"""Lấy mức dùng Claude (phiên 5 giờ, tuần, Fable) rồi gửi lên Apps Script cho dashboard Kindle.

Chạy trên mini PC luôn bật (Linux hoặc Windows), đã cài và đăng nhập Claude Code.
Bộ hẹn giờ (cron / Task Scheduler) gọi script này 10 phút/lần. Chỉ dùng thư viện có sẵn của Python.

Lưu ý: địa chỉ lấy mức dùng là địa chỉ nội bộ Claude Code dùng, chưa được Anthropic công bố,
có thể ngừng hoạt động bất cứ lúc nào.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HOME = Path.home()
DIR = Path(__file__).resolve().parent
LOG = DIR / "claude_usage.log"
URL_FILE = HOME / ".kindle-dashboard-url"          # chứa DATA_URL (link Web app + ?token=...)
CREDS = HOME / ".claude" / ".credentials.json"     # Claude Code lưu đăng nhập ở đây (Linux, Windows)
STAMP = DIR / ".last_refresh"
USAGE_URL = os.environ.get("CLAUDE_USAGE_URL", "https://api.anthropic.com/api/oauth/usage")


def log(msg: str) -> None:
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    try:
        old = LOG.read_text(encoding="utf-8").splitlines()[-499:] if LOG.exists() else []
        LOG.write_text("\n".join(old + [line]) + "\n", encoding="utf-8")
    except OSError:
        pass
    print(line)


def get_token() -> str | None:
    try:
        return json.loads(CREDS.read_text(encoding="utf-8"))["claudeAiOauth"]["accessToken"]
    except (OSError, ValueError, KeyError, TypeError):
        return None


def fetch_usage(token: str) -> tuple[int, bytes]:
    req = urllib.request.Request(USAGE_URL, headers={
        "Authorization": f"Bearer {token}",
        "anthropic-beta": "oauth-2025-04-20",
        "Content-Type": "application/json",
    })
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except (urllib.error.URLError, OSError) as e:
        log(f"Lỗi mạng khi lấy mức dùng: {e}")
        return 0, b""


def refresh_token() -> None:
    """Token hết hạn → chạy Claude Code 1 lệnh rất ngắn để nó tự làm mới token (tối đa 1 lần/giờ)."""
    if STAMP.exists() and time.time() - STAMP.stat().st_mtime < 3600:
        return
    STAMP.touch()
    exe = shutil.which("claude") or str(HOME / ".local" / "bin" / ("claude.exe" if os.name == "nt" else "claude"))
    log("Token hết hạn, làm mới bằng claude -p")
    try:
        flags = 0x08000000 if os.name == "nt" else 0   # CREATE_NO_WINDOW: không bật cửa sổ đen trên Windows
        subprocess.run([exe, "-p", "ok", "--max-turns", "1"], capture_output=True, timeout=180, creationflags=flags)
    except (OSError, subprocess.TimeoutExpired) as e:
        log(f"Không chạy được claude: {e}")


def main() -> int:
    try:
        data_url = URL_FILE.read_text(encoding="utf-8").strip()
    except OSError:
        data_url = ""
    if not data_url:
        log(f"Thiếu file {URL_FILE}")
        return 1

    token = get_token()
    if not token:
        log("Không đọc được token Claude Code (đã chạy `claude` và đăng nhập chưa?)")
        return 1
    code, body = fetch_usage(token)
    if code == 401:
        refresh_token()
        token = get_token() or token
        code, body = fetch_usage(token)
    if code != 200:
        log(f"Lấy mức dùng thất bại (HTTP {code})")
        return 1

    # Apps Script nhận POST rồi chuyển hướng 302; urllib tự đi theo bằng GET để đọc kết quả {"ok":true}
    req = urllib.request.Request(data_url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            resp = r.read().decode("utf-8", "replace")
    except (urllib.error.URLError, OSError) as e:
        log(f"Gửi lên Apps Script lỗi: {e}")
        return 1
    if '"ok":true' in resp:
        log("OK " + body.decode("utf-8", "replace").replace("\n", "")[:160])
        return 0
    log("Gửi lên Apps Script lỗi: " + resp[:160])
    return 1


if __name__ == "__main__":
    sys.exit(main())
