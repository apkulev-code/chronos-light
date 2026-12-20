from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def menu(watching: bool) -> InlineKeyboardMarkup:
    buttons = [
        [("Рейтинг", "top"), ("Статистика", "stats")],
        [("Достижения", "achievements"), ("Загрузить CSV", "upload")],
        [("Отключить новости" if watching else "Включить новости", "watch"), ("Главная", "home")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=label, callback_data=f"view:{action}") for label, action in row]
        for row in buttons
    ])
