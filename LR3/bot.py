import argparse
import asyncio
from collections import deque
import logging
import os

from aiogram import Bot, Dispatcher, F, Router
from aiogram.exceptions import TelegramAPIError, TelegramBadRequest
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import SimpleEventIsolation
from aiogram.types import CallbackQuery, Message

from analytics import achievements, describe_map, parse_csv, read_game_log, stats, top
from config import BOT_LOG, MAX_UPLOAD, ROOT, SESSIONS
from keyboards import menu
from session import JsonStorage

LOG = logging.getLogger("chronos")
router = Router()
router.message.filter(F.chat.type == "private")
router.callback_query.filter(F.message.chat.type == "private")


class Screen(StatesGroup):
    menu = State()
    upload = State()
    name = State()


async def screen(bot: Bot, chat_id: int, state: FSMContext, text: str) -> None:
    data = await state.get_data()
    keys = menu(bool(data.get("watch")))
    if message_id := data.get("screen"):
        try:
            await bot.edit_message_text(chat_id=chat_id, message_id=message_id, text=text,
                                        reply_markup=keys)
            return
        except TelegramBadRequest as error:
            description = str(error).lower()
            if "not modified" in description:
                return
            if "message to edit not found" not in description and "can't be edited" not in description:
                raise
    message = await bot.send_message(chat_id, text, reply_markup=keys)
    await state.update_data(screen=message.message_id)


async def show(action: str, bot: Bot, chat_id: int, state: FSMContext) -> None:
    LOG.info("user=%s view=%s", chat_id, action)
    if action == "upload":
        await state.set_state(Screen.upload)
        await screen(bot, chat_id, state, "Прикрепи CSV через скрепку или вставь его содержимое текстом.\n"
                     "Заголовок: name,time_seconds,dynamic_blocks\n"
                     "До 1000 результатов, размер до 256 КБ. Новая выгрузка заменит предыдущую.")
        return
    if action == "name":
        await state.set_state(Screen.name)
        await screen(bot, chat_id, state, "Введи имя из графы name, чтобы отфильтровать личную статистику. "
                     "Отправь звёздочку (*) для сброса фильтра.")
        return
    await state.set_state(Screen.menu)
    data = await state.get_data()
    if action == "watch":
        watching = not data.get("watch")
        await state.update_data(watch=watching)
        await screen(bot, chat_id, state, "Уведомления включены." if watching else "Уведомления выключены.")
        return
    if action in {"top", "stats", "achievements"}:
        try:
            local_rows = await asyncio.to_thread(read_game_log)
        except (UnicodeError, OSError):
            LOG.warning("Не удалось прочитать журнал игры")
            local_rows = []
        imported = data.get("rows", [])
        name = data.get("name")
        personal = [row for row in imported if not name or row["name"].casefold() == name.casefold()]
        if action == "top":
            text = f"Рейтинг по времени\n{top(local_rows + imported)}"
        elif action == "stats":
            text = f"Журнал игры\n{stats(local_rows)}\n\nCSV в этом чате"
            if name:
                text += f" · {name}"
            text += f"\n{stats(personal)}"
        else:
            text = f"Достижения\n{achievements(personal if imported else local_rows)}"
        await screen(bot, chat_id, state, text)
        return
    description = await asyncio.to_thread(describe_map)
    await screen(bot, chat_id, state, f"Слепой Штурман\n{description}\n\n"
                 "/top — рейтинг · /stats — статистика · /achievements — награды\n"
                 "/upload — загрузить CSV · /name — фильтр по имени · /watch — уведомления")


@router.message(CommandStart())
@router.message(Command("help"))
async def start(message: Message, state: FSMContext, bot: Bot) -> None:
    await state.update_data(screen=None)
    await show("home", bot, message.chat.id, state)


@router.message(Command("top", "stats", "achievements", "upload", "name", "watch"))
async def command(message: Message, state: FSMContext, bot: Bot) -> None:
    action = message.text.split()[0].split("@")[0][1:]
    await state.update_data(screen=None)
    await show(action, bot, message.chat.id, state)


@router.callback_query(F.data.in_({"view:home", "view:top", "view:stats", "view:achievements",
                                  "view:upload", "view:watch"}))
async def callback(query: CallbackQuery, state: FSMContext, bot: Bot) -> None:
    try:
        await query.answer()
    except TelegramBadRequest as error:
        if "query is too old" not in str(error).lower():
            raise
        LOG.info("Expired callback ignored")
        return
    await show(query.data.split(":", 1)[1], bot, query.message.chat.id, state)


@router.message(Command("log"))
async def admin_log(message: Message, state: FSMContext, bot: Bot) -> None:
    await state.update_data(screen=None)
    if str(message.chat.id) != os.environ.get("ADMIN_ID"):
        await screen(bot, message.chat.id, state, "Команда доступна администратору.")
        return
    try:
        with BOT_LOG.open(encoding="utf-8") as source:
            tail = "".join(deque(source, 10)).strip()
    except OSError:
        tail = ""
    await screen(bot, message.chat.id, state, tail[-3000:] or "Журнал пуст.")


@router.message(Screen.name, F.text)
async def name_filter(message: Message, state: FSMContext, bot: Bot) -> None:
    name = message.text.strip()
    if not 1 <= len(name) <= 50 or any(not char.isprintable() for char in name):
        await screen(bot, message.chat.id, state, "Имя должно содержать 1–50 печатных символов.")
        return
    await state.update_data(name=None if name == "*" else name)
    await show("stats", bot, message.chat.id, state)


@router.message(F.document)
async def upload(message: Message, state: FSMContext, bot: Bot, store: JsonStorage) -> None:
    doc = message.document
    chat_id = message.chat.id
    if await state.get_state() != Screen.upload.state:
        await state.update_data(screen=None)
    if (not doc.file_name or not doc.file_name.lower().endswith(".csv") or
            doc.file_size is None or doc.file_size > MAX_UPLOAD):
        await state.set_state(Screen.upload)
        await screen(bot, chat_id, state, "Нужен CSV-файл размером до 256 КБ.")
        return
    await state.set_state(Screen.upload)
    try:
        download = await bot.download(doc, timeout=20)
        content = download.getvalue()
    except (TelegramAPIError, TimeoutError, OSError):
        LOG.warning("user=%s download_failed", chat_id)
        await screen(bot, chat_id, state, "Не удалось скачать документ. Попробуй снова.")
        return
    await accept_csv(content, chat_id, state, bot, store)


@router.message(Screen.upload, F.text)
async def upload_text(message: Message, state: FSMContext, bot: Bot, store: JsonStorage) -> None:
    content = message.text.strip()
    if "\n" not in content:
        await message.answer("Прикрепи сам файл example.csv через скрепку → Файл. "
                             "Можно также вставить весь текст CSV, включая заголовок и строки.")
        return
    await accept_csv(content.encode("utf-8"), message.chat.id, state, bot, store)


async def accept_csv(content: bytes, chat_id: int, state: FSMContext, bot: Bot, store: JsonStorage) -> None:
    try:
        if len(content) > MAX_UPLOAD:
            raise ValueError("Размер файла больше 256 КБ.")
        records = parse_csv(content)
    except ValueError as error:
        LOG.info("user=%s rejected_csv", chat_id)
        await screen(bot, chat_id, state, f"CSV не принят. {error}")
        return
    data = await state.get_data()
    changed = records != data.get("rows")
    await state.update_data(rows=records)
    await state.set_state(Screen.menu)
    LOG.info("user=%s accepted_csv rows=%s", chat_id, len(records))
    await screen(bot, chat_id, state, f"CSV принят. Загружено результатов: {len(records)}. "
                 "Открой рейтинг или статистику в меню.")
    if changed:
        for subscriber in await asyncio.to_thread(store.subscribers):
            if subscriber != chat_id:
                try:
                    await bot.send_message(subscriber, "Загружена новая выгрузка «Светового лабиринта».")
                except TelegramAPIError:
                    LOG.info("Не удалось уведомить подписчика %s", subscriber)


@router.message(Screen.upload)
async def ask_document(message: Message, state: FSMContext, bot: Bot) -> None:
    await message.answer("Прикрепи CSV как файл через скрепку или вставь его содержимое текстом.")


def create_dispatcher(store: JsonStorage) -> Dispatcher:
    dispatcher = Dispatcher(storage=store, events_isolation=SimpleEventIsolation(), store=store)
    dispatcher.include_router(router)
    return dispatcher


async def main() -> None:
    token = os.environ.get("BOT_TOKEN", "").strip()
    if not token:
        raise SystemExit("Укажи BOT_TOKEN в локальном файле LR3/.env.")
    logging.basicConfig(filename=BOT_LOG, encoding="utf-8", level=logging.INFO,
                        format="%(asctime)s | %(levelname)s | %(message)s")
    dispatcher = create_dispatcher(JsonStorage(SESSIONS))
    await dispatcher.start_polling(Bot(token), allowed_updates=dispatcher.resolve_used_update_types())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Слепой Штурман")
    parser.add_argument("--check", action="store_true", help="Локальная проверка без подключения к Telegram")
    if parser.parse_args().check:
        print(describe_map())
        print(top(parse_csv((ROOT / "example.csv").read_bytes())))
    else:
        asyncio.run(main())
