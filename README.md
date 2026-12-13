# NEXUS

NEXUS is a Telegram personal assistant prototype. Version 0.2 works without a paid AI API.

## Features

- Telegram commands and a quick-action keyboard.
- Personal notes: add, list, delete.
- Tasks: add, list, mark complete, delete.
- Per-user display name setting.
- Per-user recent message history.
- Data stored locally in SQLite and kept across bot restarts.

## Requirements

- Python 3.10 or newer.
- A Telegram bot token from [@BotFather](https://t.me/BotFather).

## Setup in GitHub Codespaces

1. Add a Codespaces secret named `TELEGRAM_BOT_TOKEN` and grant access to this repository.
2. Install dependencies:

   `python -m pip install -r requirements.txt`

3. Start the bot:

   `python -m bot.main`

## Commands

- `/start`, `/help` — start and help.
- `/note text`, `/notes`, `/delnote ID` — manage notes.
- `/task text`, `/tasks`, `/done ID`, `/deltask ID` — manage tasks.
- `/name name`, `/settings` — personal settings.
- `/history`, `/clearhistory` — recent message history.

## Important notes

- No OpenAI key or paid AI API is required in this version.
- Never commit real tokens to GitHub.
- The SQLite database is stored as `nexus.db` in the Codespace workspace. Back it up if you need to preserve data beyond the Codespaces lifecycle.
- Codespaces has usage limits; stop the Codespace when you are not using it.
- This version does not generate free-form AI answers yet. It provides working personal-assistant tools without external AI costs.
