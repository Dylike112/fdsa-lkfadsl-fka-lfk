import asyncio
from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from config import TOKEN, ADMIN_ID
from keyboards import main_menu

from db import (
    create_db,
    get_video,
    add_video,
    add_view,
    get_random_video,
    get_top_videos,
    add_favorite,
    get_favorites,
    add_request,
    delete_video,
    get_requests
)

bot = Bot(TOKEN)
dp = Dispatcher()

waiting = {}


# ───────── START ─────────
@dp.message(CommandStart())
async def start(message: Message):
    await message.answer("🎬 Добро пожаловать!", reply_markup=main_menu)


# ───────── КОД ВИДЕО ─────────
@dp.message(lambda m: m.text and m.text.isdigit())
async def handle_code(message: Message):

    video = await get_video(message.text)

    if not video:
        await message.answer("❌ Видео не найдено")
        return

    title, file_id = video

    await add_request(message.from_user.id)

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(
                text="❤️ В избранное",
                callback_data=f"fav_{message.text}"
            )]
        ]
    )

    await message.answer_video(
        video=file_id,
        caption=f"🎬 {title}",
        reply_markup=keyboard
    )

    count = await get_requests(message.from_user.id)

    if count % 4 == 0:
        await message.answer("📢 Реклама: подпишись на @example")


# ───────── CALLBACK (ИЗБРАННОЕ) ─────────
@dp.callback_query(lambda c: c.data.startswith("fav_"))
async def fav_cb(call: CallbackQuery):

    code = call.data.replace("fav_", "")

    await add_favorite(call.from_user.id, code)

    await call.answer("❤️ Добавлено в избранное")


# ───────── ИЗБРАННОЕ ─────────
@dp.message(lambda m: m.text == "❤️ Избранное")
async def fav(message: Message):

    data = await get_favorites(message.from_user.id)

    if not data:
        await message.answer("❤️ Пусто")
        return

    text = "❤️ Избранное:\n\n"

    for i, (code,) in enumerate(data, 1):
        text += f"{i}. {code}\n"

    await message.answer(text)


# ───────── RANDOM ─────────
@dp.message(lambda m: m.text == "🎲 Случайное видео")
async def random_video(message: Message):

    video = await get_random_video()

    if not video:
        return await message.answer("❌ Нет видео")

    title, file_id = video

    await message.answer_video(file_id, caption=f"🎲 {title}")


# ───────── TOP ─────────
@dp.message(lambda m: m.text == "🔥 Топ недели")
async def top(message: Message):

    videos = await get_top_videos()

    text = "🔥 ТОП:\n\n"

    for i, (code, title, views) in enumerate(videos, 1):
        text += f"{i}. {title} ({code}) — {views} 👁\n"

    await message.answer(text)


# ───────── ADMIN ADD ─────────
@dp.message(lambda m: m.text and m.text.startswith("/add"))
async def add_cmd(message: Message):

    if message.from_user.id != ADMIN_ID:
        return

    parts = message.text.split(maxsplit=2)

    if len(parts) < 3:
        return await message.answer("/add 0001 Название")

    waiting[message.from_user.id] = (parts[1], parts[2])

    await message.answer("🎬 Теперь отправь видео")


@dp.message(lambda m: m.video)
async def save_video(message: Message):

    if message.from_user.id != ADMIN_ID:
        return

    if message.from_user.id not in waiting:
        return

    code, title = waiting[message.from_user.id]
    file_id = message.video.file_id

    await add_video(code, title, file_id)

    del waiting[message.from_user.id]

    await message.answer("✅ Сохранено")

@dp.message(lambda m: m.text and m.text.startswith("/del"))
async def delete_cmd(message: Message):

    if message.from_user.id != ADMIN_ID:
        return

    parts = message.text.split()

    if len(parts) < 2:
        return await message.answer("Пример: /del 0001")

    code = parts[1]

    await delete_video(code)

    await message.answer(f"🗑 Видео {code} удалено")

# ───────── RUN ─────────
async def main():
    await create_db()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
    print("hello world")