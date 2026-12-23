# ðŸ¤– TG Bot â€” GitHub Actions Hosted

Telegram bot à¶‘à¶šà¶šà·Š **GitHub Actions** à¶¸à¶­ free à·€à·’à¶¯à·’à·„à¶§ run à·€à·™à¶±à·€à·. Server à¶‘à¶šà¶šà·Š à¶¶à·šà¶¯ à·€à·™à¶±à·Šà¶±à·š à¶±à·‘!

## à¶šà·œà·„à·œà¶¸à¶¯ à·€à·à¶© à¶šà¶»à¶±à·Šà¶±à·š

- `bot.py` â€” Telegram **long polling** (`getUpdates`) à¶‘à¶šà·™à¶±à·Š messages à¶œà¶±à·Šà¶±à·€à·
- `.github/workflows/tg-bot.yml` â€” à·„à·à¶¸ à¶´à·à¶º 5à¶šà¶§ à¶‘à¶šà¶´à·à¶» run à·€à·™à¶±à·€à· (GitHub Actions cron)
- à¶‘à¶š run à¶‘à¶šà¶šà·Š ~5h 30m run à·€à·™à¶½à·, à¶Šà¶§à¶´à·ƒà·Šà·ƒà·š à¶±à·à·€à¶­à·’à¶½à· à¶Šà·…à¶Ÿ schedule à¶‘à¶šà·™à¶±à·Š à¶†à¶ºà·™à¶­à·Š à¶´à¶§à¶±à·Š à¶œà¶±à·Šà¶±à·€à·
- Update offset à¶‘à¶š `offset.json` à¶‘à¶šà·š save à·€à·™à¶±à·€à· (à¶±à·à·€à¶­ messages process à·€à·™à¶±à·Šà¶±à·š à¶±à·‘)

## Setup (à·€à·’à¶±à·à¶©à·’ 2à¶šà·Š)

1. **@BotFather** à¶‘à¶šà·™à¶±à·Š à¶…à¶½à·”à¶­à·Š bot à¶‘à¶šà¶šà·Š à·„à¶¯à¶½à· token à¶‘à¶š à¶œà¶±à·Šà¶±
2. à¶¸à·š repo à¶‘à¶š GitHub à¶‘à¶šà¶§ push à¶šà¶»à¶±à·Šà¶±
3. Repo â†’ **Settings â†’ Secrets and variables â†’ Actions â†’ New repository secret**
   - Name: `BOT_TOKEN`
   - Value: à¶”à¶ºà·à¶œà·š bot token à¶‘à¶š
4. **Actions** tab â†’ "Telegram Bot" â†’ **Run workflow** (à·„à· schedule à¶‘à¶š à¶‘à¶±à¶šà¶½à·Š à¶‰à¶±à·Šà¶±)
5. Telegram à¶‘à¶šà·š bot à¶‘à¶šà¶§ `/start` à¶ºà·€à¶±à·Šà¶±

## Commands

| Command | à¶šà¶»à¶± à¶¯à·š |
|---|---|
| `/start` | Welcome message |
| `/help` | Commands list |
| `/id` | Chat ID + User ID |
| `/short <url>` | Shorten link à¶‘à¶šà¶šà·Š à·„à¶¯à¶±à·€à· |
| `/info` | Bot info |

## âš ï¸ à·ƒà·“à¶¸à·

- GitHub Actions free tier (public repo) â€” job à¶‘à¶šà¶šà¶§ à¶‹à¶´à¶»à·’à¶¸ **6 hours**
- Schedule à¶‘à¶š à·ƒà¶¸à·„à¶»à·€à·’à¶§ à¶´à·à¶ºà¶šà·Š/à¶¯à·™à¶šà¶šà·Š delay à·€à·™à¶±à·Šà¶± à¶´à·”à·…à·”à·€à¶±à·Š (GitHub busy à·€à·”à¶«à·à¶¸)
- à·€à·à¶©à·’ messages à¶œà·œà¶©à¶šà·Š à¶‘à¶± bot à¶‘à¶šà¶šà¶§ GitHub Actions à·ƒà·“à¶¸à·’à¶­à¶ºà·’ â€” à¶’à¶šà¶§ Railway/Render à·„à·œà¶³à¶ºà·’
- **Token à¶‘à¶š code à¶‘à¶šà·š à¶šà·€à¶¯à·à·€à¶­à·Š à¶¯à·à¶±à·Šà¶± à¶‘à¶´à·** â€” GitHub Secrets à¶‘à¶šà·š à¶­à·’à¶ºà·à¶œà¶±à·Šà¶±
