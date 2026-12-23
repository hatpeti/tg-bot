"""Telegram bot that runs on GitHub Actions (free) using long polling.

- Reads BOT_TOKEN from environment (never hardcode the token).
- Runs for a bounded time (default ~5h40m, under GitHub Actions' 6h job limit),
  then exits cleanly. The workflow runs it again on a schedule.
- Saves the Telegram update offset in offset.json so messages aren't re-processed.
"""
import base64
import json
import os
import time
from pathlib import Path

import requests

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
API = f"https://api.telegram.org/bot{BOT_TOKEN}"
OFFSET_FILE = Path("offset.json")
RUN_SECONDS = int(os.environ.get("RUN_SECONDS", "20000"))  # 5h 33m, safely under 6h
SHORTLINK_BASE = "https://hatpeti.github.io/shortlink/"


def load_offset():
    if OFFSET_FILE.is_file():
        try:
            return int(json.loads(OFFSET_FILE.read_text()).get("offset", 0))
        except Exception:
            return 0
    return 0


def save_offset(offset):
    OFFSET_FILE.write_text(json.dumps({"offset": offset}))


def send_message(chat_id, text):
    try:
        requests.post(
            f"{API}/sendMessage",
            json={"chat_id": chat_id, "text": text},
            timeout=20,
        )
    except Exception as e:
        print("sendMessage error:", e)


def make_short(url):
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    payload = base64.urlsafe_b64encode(url.encode()).decode().rstrip("=")
    return SHORTLINK_BASE + "#" + payload


def handle(update):
    msg = update.get("message") or update.get("edited_message")
    if not msg:
        return
    chat_id = msg["chat"]["id"]
    user = msg.get("from") or {}
    name = user.get("first_name") or "friend"
    text = (msg.get("text") or "").strip()

    if text.startswith("/start"):
        send_message(chat_id, f"à·„à¶½à· {name}! ðŸ‘‹ à¶¸à¶¸ GitHub Actions à¶¸à¶­ run à·€à·™à¶± TG bot à¶‘à¶šà¶šà·Š.\n\n/help â€” commands")
    elif text.startswith("/help"):
        send_message(
            chat_id,
            "Commands:\n/start â€” welcome\n/id â€” your chat id\n/short <url> â€” short link\n/info â€” bot info",
        )
    elif text.startswith("/id"):
        send_message(chat_id, f"Chat ID: `{chat_id}`\nUser ID: `{user.get('id')}`")
    elif text.startswith("/short"):
        parts = text.split(maxsplit=1)
        if len(parts) < 2:
            send_message(chat_id, "Usage: /short https://example.com")
        else:
            send_message(chat_id, "ðŸ”— " + make_short(parts[1].strip()))
    elif text.startswith("/info"):
        send_message(chat_id, "ðŸ¤– Hosted on GitHub Actions (free) Â· Long polling Â· No server")
    elif text:
        send_message(chat_id, f"à¶”à¶ºà· à¶šà·“à·€à·š: {text}\n\n/help â€” commands")


def main():
    if not BOT_TOKEN:
        raise SystemExit("BOT_TOKEN env var is missing (set it in GitHub repo Secrets).")
    me = requests.get(f"{API}/getMe", timeout=20).json()
    if not me.get("ok"):
        raise SystemExit(f"Invalid BOT_TOKEN: {me}")
    print("Bot started:", me["result"].get("username"))

    offset = load_offset()
    deadline = time.time() + RUN_SECONDS

    while time.time() < deadline:
        try:
            r = requests.get(
                f"{API}/getUpdates",
                params={"offset": offset, "timeout": 25, "allowed_updates": json.dumps(["message", "edited_message"])},
                timeout=35,
            )
            data = r.json()
        except Exception as e:
            print("poll error:", e)
            time.sleep(3)
            continue

        if not data.get("ok"):
            print("getUpdates failed:", data)
            time.sleep(5)
            continue

        for upd in data.get("result", []):
            offset = max(offset, upd["update_id"] + 1)
            save_offset(offset)
            try:
                handle(upd)
            except Exception as e:
                print("handler error:", e)

    print("Run window finished â€” exiting (workflow will restart me).")


if __name__ == "__main__":
    main()