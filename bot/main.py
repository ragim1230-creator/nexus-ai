import asyncio
import logging
import os
import sqlite3
from pathlib import Path

from aiogram import Bot, Dispatcher, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("nexus")

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
DB_PATH = Path(os.getenv("NEXUS_DB_PATH", "nexus.db"))

router = Router()

MENU = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📝 Заметки"), KeyboardButton(text="📋 Задачи")],
        [KeyboardButton(text="⚙️ Настройки"), KeyboardButton(text="❔ Помощь")],
    ],
    resize_keyboard=True,
    input_field_placeholder="Выбери действие или напиши команду",
)


def connect_db() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    with connect_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                body TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                body TEXT NOT NULL,
                done INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                body TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS preferences (
                user_id INTEGER PRIMARY KEY,
                display_name TEXT
            )
        """)


def save_history(user_id: int, role: str, body: str) -> None:
    with connect_db() as db:
        db.execute(
            "INSERT INTO history (user_id, role, body) VALUES (?, ?, ?)",
            (user_id, role, body[:4000]),
        )
        db.execute(
            """DELETE FROM history WHERE user_id = ? AND id NOT IN
               (SELECT id FROM history WHERE user_id = ? ORDER BY id DESC LIMIT 50)""",
            (user_id, user_id),
        )


def help_text() -> str:
    return (
        "Я пока работаю без подключённой нейросети, зато уже умею хранить твои данные. 🤖\n\n"
        "ЗАМЕТКИ\n"
        "/note текст — сохранить заметку\n"
        "/notes — показать заметки\n"
        "/delnote ID — удалить заметку\n\n"
        "ЗАДАЧИ\n"
        "/task текст — добавить задачу\n"
        "/tasks — показать задачи\n"
        "/done ID — отметить задачу выполненной\n"
        "/deltask ID — удалить задачу\n\n"
        "ДРУГОЕ\n"
        "/history — последние сообщения\n"
        "/clearhistory — очистить историю\n"
        "/name имя — задать обращение\n"
        "/settings — настройки\n"
        "/help — эта справка"
    )


@router.message(CommandStart())
async def start_handler(message: Message) -> None:
    user_id = message.from_user.id
    save_history(user_id, "bot", "Запуск NEXUS")
    await message.answer(
        "Привет! Я NEXUS. 🤖\n"
        "Сейчас я работаю в бесплатном режиме без внешнего ИИ. "
        "Уже доступны заметки, задачи, настройки и история.\n\n"
        "Нажми «❔ Помощь», чтобы увидеть команды.",
        reply_markup=MENU,
    )


@router.message(Command("help"))
async def help_handler(message: Message) -> None:
    await message.answer(help_text(), reply_markup=MENU)


@router.message(Command("note"))
async def add_note(message: Message) -> None:
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip():
        await message.answer("Напиши так: /note купить тетрадь")
        return
    with connect_db() as db:
        cursor = db.execute(
            "INSERT INTO notes (user_id, body) VALUES (?, ?)",
            (message.from_user.id, parts[1].strip()[:1000]),
        )
        note_id = cursor.lastrowid
    save_history(message.from_user.id, "user", message.text or "")
    await message.answer(f"Заметка сохранена! 📝 Её номер: {note_id}", reply_markup=MENU)


@router.message(Command("notes"))
async def list_notes(message: Message) -> None:
    with connect_db() as db:
        rows = db.execute(
            "SELECT id, body FROM notes WHERE user_id = ? ORDER BY id DESC LIMIT 30",
            (message.from_user.id,),
        ).fetchall()
    if not rows:
        await message.answer("Пока заметок нет. Добавить: /note текст")
        return
    text = "ТВОИ ЗАМЕТКИ 📝\n\n" + "\n".join(
        f"#{row['id']} — {row['body']}" for row in rows
    )
    await message.answer(text[:4000], reply_markup=MENU)


@router.message(Command("delnote"))
async def delete_note(message: Message) -> None:
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2 or not parts[1].isdigit():
        await message.answer("Укажи номер заметки: /delnote 3")
        return
    with connect_db() as db:
        cursor = db.execute(
            "DELETE FROM notes WHERE id = ? AND user_id = ?",
            (int(parts[1]), message.from_user.id),
        )
    await message.answer("Заметка удалена." if cursor.rowcount else "Заметка не найдена.")


@router.message(Command("task"))
async def add_task(message: Message) -> None:
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip():
        await message.answer("Напиши так: /task закончить проект")
        return
    with connect_db() as db:
        cursor = db.execute(
            "INSERT INTO tasks (user_id, body) VALUES (?, ?)",
            (message.from_user.id, parts[1].strip()[:500]),
        )
        task_id = cursor.lastrowid
    save_history(message.from_user.id, "user", message.text or "")
    await message.answer(f"Задача добавлена! 📋 Её номер: {task_id}", reply_markup=MENU)


@router.message(Command("tasks"))
async def list_tasks(message: Message) -> None:
    with connect_db() as db:
        rows = db.execute(
            "SELECT id, body, done FROM tasks WHERE user_id = ? ORDER BY done, id DESC LIMIT 40",
            (message.from_user.id,),
        ).fetchall()
    if not rows:
        await message.answer("Список задач пуст. Добавить: /task текст")
        return
    lines = [
        f"{'✅' if row['done'] else '▫️'} #{row['id']} — {row['body']}"
        for row in rows
    ]
    await message.answer("ТВОИ ЗАДАЧИ 📋\n\n" + "\n".join(lines), reply_markup=MENU)


@router.message(Command("done"))
async def complete_task(message: Message) -> None:
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2 or not parts[1].isdigit():
        await message.answer("Укажи номер задачи: /done 2")
        return
    with connect_db() as db:
        cursor = db.execute(
            "UPDATE tasks SET done = 1 WHERE id = ? AND user_id = ?",
            (int(parts[1]), message.from_user.id),
        )
    await message.answer("Отметил как выполненную! ✅" if cursor.rowcount else "Задача не найдена.")


@router.message(Command("deltask"))
async def delete_task(message: Message) -> None:
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2 or not parts[1].isdigit():
        await message.answer("Укажи номер задачи: /deltask 2")
        return
    with connect_db() as db:
        cursor = db.execute(
            "DELETE FROM tasks WHERE id = ? AND user_id = ?",
            (int(parts[1]), message.from_user.id),
        )
    await message.answer("Задача удалена." if cursor.rowcount else "Задача не найдена.")


@router.message(Command("history"))
async def show_history(message: Message) -> None:
    with connect_db() as db:
        rows = db.execute(
            "SELECT role, body, created_at FROM history WHERE user_id = ? ORDER BY id DESC LIMIT 15",
            (message.from_user.id,),
        ).fetchall()
    if not rows:
        await message.answer("История пока пустая.")
        return
    lines = [
        f"{'Ты' if row['role'] == 'user' else 'NEXUS'}: {row['body']}"
        for row in reversed(rows)
    ]
    await message.answer(("ИСТОРИЯ 🕘\n\n" + "\n".join(lines))[:4000])


@router.message(Command("clearhistory"))
async def clear_history(message: Message) -> None:
    with connect_db() as db:
        db.execute("DELETE FROM history WHERE user_id = ?", (message.from_user.id,))
    await message.answer("История очищена. Заметки и задачи не затронуты.")


@router.message(Command("name"))
async def set_name(message: Message) -> None:
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip():
        await message.answer("Напиши, как к тебе обращаться: /name Алекс")
        return
    name = parts[1].strip()[:40]
    with connect_db() as db:
        db.execute(
            """INSERT INTO preferences (user_id, display_name) VALUES (?, ?)
               ON CONFLICT(user_id) DO UPDATE SET display_name = excluded.display_name""",
            (message.from_user.id, name),
        )
    await message.answer(f"Хорошо, буду обращаться: {name}.")


@router.message(Command("settings"))
async def settings(message: Message) -> None:
    with connect_db() as db:
        row = db.execute(
            "SELECT display_name FROM preferences WHERE user_id = ?",
            (message.from_user.id,),
        ).fetchone()
    name = row["display_name"] if row and row["display_name"] else "не задано"
    await message.answer(
        f"⚙️ НАСТРОЙКИ NEXUS\nИмя для обращения: {name}\nИзменить: /name новое_имя",
        reply_markup=MENU,
    )


@router.message()
async def text_handler(message: Message) -> None:
    if not message.text:
        await message.answer("Пока я принимаю только текстовые сообщения.")
        return

    text = message.text.strip()
    if text == "📝 Заметки":
        await list_notes(message)
        return
    if text == "📋 Задачи":
        await list_tasks(message)
        return
    if text == "⚙️ Настройки":
        await settings(message)
        return
    if text == "❔ Помощь":
        await help_handler(message)
        return

    save_history(message.from_user.id, "user", text)
    answer = (
        "Я сохранил это сообщение в истории. Пока у меня нет подключённой нейросети, "
        "поэтому я не могу свободно отвечать на вопросы.\n\n"
        "Зато могу помочь с заметками и задачами — нажми «❔ Помощь»."
    )
    save_history(message.from_user.id, "bot", answer)
    await message.answer(answer, reply_markup=MENU)


async def main() -> None:
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError("Не задан TELEGRAM_BOT_TOKEN в секретах Codespaces.")

    init_db()
    bot = Bot(token=TELEGRAM_BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)

    try:
        logger.info("Starting NEXUS in free offline mode")
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("NEXUS stopped.")
