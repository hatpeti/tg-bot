"""Telegram bot that runs on GitHub Actions (free) using long polling.

- Reads BOT_TOKEN and DB_CHANNEL from environment (never hardcode the token).
- Runs for a bounded time (default ~5h30m, under GitHub Actions' 6h job limit),
  then exits cleanly. The workflow runs it again on a schedule.
- Saves the Telegram update offset in offset.json so messages aren't re-processed.
- Logs new users to DB_CHANNEL (e.g. -1001234567890 or @channelname).
"""
import base64
import json
import os
import time
from pathlib import Path

import requests

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
DB_CHANNEL = os.environ.get("DB_CHANNEL", "").strip()
API = f"https://api.telegram.org/bot{BOT_TOKEN}"
OFFSET_FILE = Path("offset.json")
USERS_FILE = Path("users.json")
RUN_SECONDS = int(os.environ.get("RUN_SECONDS", "19800"))  # 5h 30m, safely under 6h
SHORTLINK_BASE = "https://hatpeti.github.io/shortlink/"


def load_json(path, default):
    if path.is_file():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return default
    return default


def save_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def load_offset():
    return int(load_json(OFFSET_FILE, {}).get("offset", 0))


def save_offset(offset):
    save_json(OFFSET_FILE, {"offset": offset})


def send_message(chat_id, text):
    try:
        r = requests.post(
            f"{API}/sendMessage",
            json={"chat_id": chat_id, "text": text},
            timeout=20,
        )
        return r.ok
    except Exception as e:
        print("sendMessage error:", e)
        return False


def log_to_db_channel(text):
    """Send a log message to the DB channel (if configured)."""
    if not DB_CHANNEL:
        return
    ok = send_message(DB_CHANNEL, text)
    if not ok:
        print(f"DB channel log failed (chat_id={DB_CHANNEL})")


def make_short(url):
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    payload = base64.urlsafe_b64encode(url.encode()).decode().rstrip("=")
    return SHORTLINK_BASE + "#" + payload


def track_user(msg):
    """Log a user to the DB channel the first time they are seen."""
    user = msg.get("from") or {}
    uid = user.get("id")
    if not uid:
        return
    users = load_json(USERS_FILE, {})
    if str(uid) in users:
        return
    name = " ".join(x for x in [user.get("first_name"), user.get("last_name")] if x) or "User"
    username = user.get("username") or ""
    chat = msg.get("chat") or {}
    users[str(uid)] = {
        "name": name,
        "username": username,
        "chat_id": chat.get("id"),
        "when": int(time.time()),
    }
    save_json(USERS_FILE, users)

    lines = [
        "ðŸ†• New user detected!",
        f"ðŸ‘¤ Name: {name}",
    ]
    if username:
        lines.append(f"ðŸ”– Username: @{username}")
    lines += [
        f"ðŸ†” User ID: {uid}",
        f"ðŸ’¬ Chat ID: {chat.get('id')}",
        f"ðŸŒ Type: {chat.get('type')}",
    ]
    log_to_db_channel("\n".join(lines))


def forward_media_to_db_channel(msg, user, chat):
    """Forward a photo/video/document/sticker to the DB channel with sender info."""
    if not DB_CHANNEL:
        return False
    try:
        name = " ".join(x for x in [user.get("first_name"), user.get("last_name")] if x) or "User"
        username = user.get("username") or ""
        kind = "photo"
        if msg.get("document"):
            kind = "document"
        elif msg.get("video"):
            kind = "video"
        elif msg.get("animation"):
            kind = "animation"
        elif msg.get("sticker"):
            kind = "sticker"
        elif msg.get("voice"):
            kind = "voice"
        elif msg.get("audio"):
            kind = "audio"
        caption = (
            f"ðŸ“Ž {kind.upper()} from {name}" + (f" (@{username})" if username else "") + "\n"
            f"ðŸ†” User ID: {user.get('id')} | ðŸ’¬ Chat ID: {chat.get('id')}"
        )
        r = requests.post(
            f"{API}/copyMessage",
            json={"chat_id": DB_CHANNEL, "from_chat_id": chat.get("id"), "message_id": msg["message_id"], "caption": caption},
            timeout=30,
        )
        return r.ok
    except Exception as e:
        print("forward_media error:", e)
        return False


def handle(update):
    msg = update.get("message") or update.get("edited_message")
    if not msg:
        return
    chat_id = msg["chat"]["id"]
    chat = msg.get("chat") or {}
    user = msg.get("from") or {}
    name = user.get("first_name") or "friend"
    text = (msg.get("text") or "").strip()

    track_user(msg)

    # Media messages (photo/video/document/sticker/voice/audio) â†’ forward to DB channel
    if any(msg.get(k) for k in ("photo", "video", "document", "animation", "sticker", "voice", "audio")):
        ok = forward_media_to_db_channel(msg, user, chat)
        if text.startswith("/"):
            pass  # captions that are commands still get normal handling below
        else:
            send_message(chat_id, "ðŸ“Ž Media received & logged âœ…" if ok else "ðŸ“Ž Media received (logging failed)")
            return

    if text.startswith("/start"):
        send_message(chat_id, f"à·„à¶½à· {name}! ðŸ‘‹ à¶¸à¶¸ GitHub Actions à¶¸à¶­ run à·€à·™à¶± TG bot à¶‘à¶šà¶šà·Š.\n\n/help â€” commands")
    elif text.startswith("/help"):
        send_message(
            chat_id,
            "Commands:\n/start â€” welcome\n/id â€” your chat id\n/short <url> â€” short link\n/info â€” bot info",
        )
    elif text.startswith("/id"):
        send_message(chat_id, f"Chat ID: {chat_id}\nUser ID: {user.get('id')}")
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
    print("Bot started:", me["result"].get("username"), "| DB_CHANNEL:", DB_CHANNEL or "(not set)")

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