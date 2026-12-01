"""Steve's Telegram notice. Usage: python3 telegram_notify.py "message text"   (or text on stdin)

Needs the environment variable TELEGRAM_BOT_TOKEN (the user adds it in the cloud environment settings).
The chat id is found automatically from the last message the user sent to the bot, then saved in
telegram_chat_id.txt next to this script.
"""
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHAT_FILE = HERE / "telegram_chat_id.txt"


def api(token: str, method: str, **params) -> dict:
    url = f"https://api.telegram.org/bot{token}/{method}"
    data = urllib.parse.urlencode(params).encode() if params else None
    with urllib.request.urlopen(url, data=data, timeout=30) as r:
        return json.load(r)


def chat_id(token: str) -> str:
    if CHAT_FILE.exists() and CHAT_FILE.read_text().strip():
        return CHAT_FILE.read_text().strip()
    upd = api(token, "getUpdates").get("result", [])
    ids = [u["message"]["chat"]["id"] for u in upd if "message" in u and u["message"]["chat"]["type"] == "private"]
    if not ids:
        sys.exit("No chat found: open your bot in Telegram, press Start or send it any message, then run again.")
    CHAT_FILE.write_text(str(ids[-1]))
    return str(ids[-1])


def main() -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        sys.exit("TELEGRAM_BOT_TOKEN is not set in this environment.")
    text = " ".join(sys.argv[1:]) or sys.stdin.read()
    for i in range(0, len(text), 4000):  # Telegram limit is 4096 characters
        r = api(token, "sendMessage", chat_id=chat_id(token), text=text[i:i + 4000],
                disable_web_page_preview="true")
        if not r.get("ok"):
            sys.exit(f"Telegram error: {r}")
    print("sent")


if __name__ == "__main__":
    main()
