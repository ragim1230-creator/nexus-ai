import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from openai import AsyncOpenAI

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("nexus")

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

SYSTEM_PROMPT = (
    "Тебя зовут NEXUS. Ты дружелюбный, внимательный AI-ассистент. "
    "Отвечай на русском, если пользователь пишет по-русски. "
    "Объясняй понятно, не выдумывай факты и честно говори, если чего-то не знаешь. "
    "Будь доброжелательным, но не соглашайся автоматически: вежливо исправляй ошибки."
)

# Простая память в оперативной памяти: история исчезнет после перезапуска бота.
# Храним последние сообщения отдельно для каждого Telegram-пользователя.
user_histories: dict[int, list[dict[str, str]]] = {}
MAX_HISTORY_MESSAGES = 12

router = Router()


@router.message(CommandStart())
async def start_handler(message: Message) -> None:
    user_histories.pop(message.from_user.id, None)
    await message.answer(
        "Привет! Я NEXUS — твой дружелюбный AI-ассистент. 🤖\n\n"
        "Напиши мне вопрос, и я постараюсь помочь.\n"
        "Команда /help покажет, что я умею."
    )


@router.message(Command("help"))
async def help_handler(message: Message) -> None:
    await message.answer(
        "Я умею отвечать на вопросы, помогать с идеями, учёбой и программированием.\n\n"
        "Доступные команды:\n"
        "/start — начать заново\n"
        "/help — помощь\n"
        "/reset — очистить историю диалога"
    )


@router.message(Command("reset"))
async def reset_handler(message: Message) -> None:
    user_histories.pop(message.from_user.id, None)
    await message.answer("Историю нашего диалога очистил. Начнём с чистого листа! ✨")


@router.message()
async def chat_handler(message: Message, openai_client: AsyncOpenAI) -> None:
    if not message.text:
        await message.answer("Пока я умею работать только с текстовыми сообщениями 🙂")
        return

    user_id = message.from_user.id
    history = user_histories.setdefault(user_id, [])
    history.append({"role": "user", "content": message.text})

    try:
        response = await openai_client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                *history,
            ],
            temperature=0.7,
        )
        answer = response.choices[0].message.content
        if not answer:
            answer = "Не получилось сформировать ответ. Попробуй переформулировать вопрос."

        history.append({"role": "assistant", "content": answer})
        user_histories[user_id] = history[-MAX_HISTORY_MESSAGES:]

        # Telegram ограничивает длину одного сообщения.
        for start in range(0, len(answer), 4000):
            await message.answer(answer[start : start + 4000])

    except Exception:
        logger.exception("Failed to get an AI response")
        # Удаляем последнее сообщение, чтобы не сохранять неудачный запрос в контексте.
        if history and history[-1].get("role") == "user":
            history.pop()
        await message.answer(
            "У меня возникла техническая проблема с ответом. "
            "Попробуй ещё раз чуть позже."
        )


async def main() -> None:
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError("Не задан TELEGRAM_BOT_TOKEN в переменных окружения.")
    if not OPENAI_API_KEY:
        raise RuntimeError("Не задан OPENAI_API_KEY в переменных окружения.")

    bot = Bot(token=TELEGRAM_BOT_TOKEN)
    openai_client = AsyncOpenAI(api_key=OPENAI_API_KEY)
    dp = Dispatcher()
    dp.include_router(router)

    # Передаём клиент в обработчик через dependency injection aiogram.
    try:
        await dp.start_polling(bot, openai_client=openai_client)
    finally:
        await openai_client.close()
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("NEXUS stopped.")
