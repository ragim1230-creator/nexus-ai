# NEXUS

Friendly AI assistant for Telegram, powered by Python, aiogram, and the OpenAI API.

## Version 0.1

- Friendly Russian-language assistant personality.
- Telegram commands: `/start`, `/help`, and `/reset`.
- Short per-user conversation context stored in memory.
- API credentials are read from environment variables, never from source code.

## Requirements

- Python 3.10 or newer.
- A Telegram bot token from [@BotFather](https://t.me/BotFather).
- An OpenAI API key from the [OpenAI Platform](https://platform.openai.com/api-keys).

## Setup

1. Install dependencies:

   `python -m pip install -r requirements.txt`

2. Add these environment variables using your development environment's Secrets:
   - `TELEGRAM_BOT_TOKEN`
   - `OPENAI_API_KEY`
   - Optional: `OPENAI_MODEL` (defaults to `gpt-4o-mini`)

3. Start the bot:

   `python -m bot.main`

## Important notes

- Never commit real tokens or API keys to GitHub.
- Conversation history is stored in RAM and is cleared when the bot restarts.
- The bot uses Telegram long polling, so the process must remain running.
- OpenAI API usage may cost money. Check account pricing and limits before enabling it.
