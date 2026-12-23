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
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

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


def _load_font(size):
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()


def make_screenshot_image(title, subtitle, lines):
    """Draw a small l.cm-style 'link preview' screenshot (PNG bytes)."""
    w, h = 640, 360
    img = Image.new("RGB", (w, h), "#0b1020")
    d = ImageDraw.Draw(img)
    big = _load_font(30)
    small = _load_font(19)
    tiny = _load_font(16)

    d.text((36, 34), "\U0001F517 " + title, fill="#e8edfb", font=big)
    d.text((36, 78), subtitle, fill="#93a0c0", font=small)

    d.rounded_rectangle([30, 120, w - 30, 168], radius=14, fill="#151c30", outline="#26304f")
    d.text((48, 134), lines[0] if lines else "", fill="#4cc4ff", font=small)
    if len(lines) > 1:
        d.text((48, 190), lines[1], fill="#e8edfb", font=small)
    if len(lines) > 2:
        d.text((48, 224), lines[2], fill="#93a0c0", font=tiny)

    d.text((36, h - 40), "lcm.link \u00b7 short link screenshot", fill="#7c5cff", font=tiny)

    buf = BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf


def send_photo_to_db_channel(buf, caption):
    if not DB_CHANNEL:
        return False
    try:
        files = {"photo": ("screenshot.png", buf, "image/png")}
        data = {"chat_id": DB_CHANNEL, "caption": caption}
        r = requests.post(f"{API}/sendPhoto", data=data, files=files, timeout=30)
        return r.ok
    except Exception as e:
        print("send_photo error:", e)
        return False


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
        "🆕 New user detected!",
        f"👤 Name: {name}",
    ]
    if username:
        lines.append(f"🔖 Username: @{username}")
    lines += [
        f"🆔 User ID: {uid}",
        f"💬 Chat ID: {chat.get('id')}",
        f"🌐 Type: {chat.get('type')}",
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
            f"📎 {kind.upper()} from {name}" + (f" (@{username})" if username else "") + "\n"
            f"🆔 User ID: {user.get('id')} | 💬 Chat ID: {chat.get('id')}"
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

    # Media messages (photo/video/document/sticker/voice/audio) → forward to DB channel
    if any(msg.get(k) for k in ("photo", "video", "document", "animation", "sticker", "voice", "audio")):
        ok = forward_media_to_db_channel(msg, user, chat)
        if text.startswith("/"):
            pass  # captions that are commands still get normal handling below
        else:
            send_message(chat_id, "📎 Media received & logged ✅" if ok else "📎 Media received (logging failed)")
            return

    if text.startswith("/start"):
        send_message(chat_id, f"හලෝ {name}! 👋 මම GitHub Actions මත run වෙන TG bot එකක්.\n\n/help — commands")
    elif text.startswith("/help"):
        send_message(
            chat_id,
            "Commands:\n/start — welcome\n/id — your chat id\n/short <url> — short link\n/info — bot info",
        )
    elif text.startswith("/id"):
        send_message(chat_id, f"Chat ID: {chat_id}\nUser ID: {user.get('id')}")
    elif text.startswith("/short"):
        parts = text.split(maxsplit=1)
        if len(parts) < 2:
            send_message(chat_id, "Usage: /short https://example.com")
        else:
            send_message(chat_id, "🔗 " + make_short(parts[1].strip()))
    elif text.startswith("/shot"):
        parts = text.split(maxsplit=1)
        if len(parts) < 2:
            send_message(chat_id, "Usage: /shot https://example.com  (sends a screenshot link to the DB channel)")
        else:
            url = parts[1].strip()
            if not url.startswith(("http://", "https://")):
                url = "https://" + url
            short = make_short(url)
            name = " ".join(x for x in [user.get("first_name"), user.get("last_name")] if x) or "User"
            buf = make_screenshot_image(
                "Short link created", "lcm-style preview",
                [short, url, "Requested by " + name],
            )
            caption = (
                "\U0001F517 New short link!\n"
                "\U0001F3F7 Code: lcm.link/" + short.split("#")[-1][:6] + "\n"
                "\U0001F310 Target: " + url + "\n"
                "\U0001F464 Requested by: " + name + " (@" + (user.get("username") or "-") + ")"
            )
            ok = send_photo_to_db_channel(buf, caption)
            send_message(chat_id, "📸 Screenshot link sent to the DB channel! " + ("✅" if ok else "⚠️ (logging failed)"))
    elif text.startswith("/info"):
        send_message(chat_id, "🤖 Hosted on GitHub Actions (free) · Long polling · No server")
    elif text:
        send_message(chat_id, f"ඔයා කීවේ: {text}\n\n/help — commands")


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

    print("Run window finished — exiting (workflow will restart me).")


if __name__ == "__main__":
    main()