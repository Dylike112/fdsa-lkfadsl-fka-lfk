from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

main_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🎬 Ввести код")],
        [KeyboardButton(text="🎲 Случайное видео"), KeyboardButton(text="🔥 Топ недели")],
        [KeyboardButton(text="❤️ Избранное"), KeyboardButton(text="🔎 Поиск")],
    ],
    resize_keyboard=True
)