import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

# ---- Вставляем токен и ID канала ----
BOT_TOKEN = "8357464541:AAHYUv_Rprg1V0ru8u4K6Dn_DEEl3Ge-G9o"
CHANNEL_ID = -1003274535799   # <-- вставь сюда ID своего канала
ADMIN_ID = 8357464541              # <-- можно свой Telegram ID или None

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# ---- Кнопки ----
main_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📝 Оставить отзыв")],
        [KeyboardButton(text="📊 Статистика")]
    ],
    resize_keyboard=True
)

rating_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="1 ⭐"), KeyboardButton(text="2 ⭐"), KeyboardButton(text="3 ⭐")],
        [KeyboardButton(text="4 ⭐"), KeyboardButton(text="5 ⭐")]
    ],
    resize_keyboard=True
)

# ---- Память пользователей ----
user_state = {}

# ---- /start ----
@dp.message(Command("start"))
async def start(message: types.Message):
    await message.answer(
        f"Привет, {message.from_user.full_name}!\nНажмите кнопку, чтобы оставить отзыв.",
        reply_markup=main_kb
    )

# ---- Начало отзыва ----
@dp.message(F.text == "📝 Оставить отзыв")
async def start_review(message: types.Message):
    user_state[message.from_user.id] = {"stage": "rating"}
    await message.answer("Оцени услугу от 1 до 5 ⭐", reply_markup=rating_kb)

# ---- Выбор рейтинга ----
@dp.message(F.text.regexp(r"^[1-5] ⭐$"))
async def set_rating(message: types.Message):
    user_id = message.from_user.id
    rating = int(message.text[0])
    user_state[user_id] = {"stage": "comment", "rating": rating}
    await message.answer("Спасибо! Теперь напиши свои пожелания 📩", reply_markup=types.ReplyKeyboardRemove())

# ---- Текстовый отзыв ----
@dp.message(F.text)
async def set_comment(message: types.Message):
    user_id = message.from_user.id
    if user_id not in user_state:
        return
    stage = user_state[user_id].get("stage")
    if stage == "comment":
        user_state[user_id]["comment"] = message.text
        user_state[user_id]["stage"] = "photo"
        await message.answer("Если хочешь, можешь отправить фото 📷 или напиши «нет»")
    elif stage == "photo":
        if message.text.lower() == "нет":
            await save_review(message)
            await message.answer("Спасибо! Ваш отзыв сохранён ❤️", reply_markup=main_kb)

# ---- Фото отзыв ----
@dp.message(F.photo)
async def set_photo(message: types.Message):
    user_id = message.from_user.id
    if user_id not in user_state or user_state[user_id].get("stage") != "photo":
        return
    photo_id = message.photo[-1].file_id
    user_state[user_id]["photo"] = photo_id
    await save_review(message)
    await message.answer("Спасибо! Ваш отзыв сохранён ❤️", reply_markup=main_kb)

# ---- Усовершенствованная функция сохранения отзыва ----
async def save_review(message):
    user_id = message.from_user.id
    data = user_state.get(user_id, {})
    rating = data.get("rating", "?")
    comment = data.get("comment", "—")
    photo = data.get("photo", None)
    username = message.from_user.full_name

    text = f"📝 *Новый отзыв*\n👤 {username}\n⭐ Оценка: {rating}\n💬 Пожелания: {comment}"

    try:
        # Отправка текста
        await bot.send_message(CHANNEL_ID, text, parse_mode="Markdown")
        print(f"[INFO] Отзыв пользователя {username} отправлен в канал")

        # Отправка фото
        if photo:
            await bot.send_photo(CHANNEL_ID, photo)
            print(f"[INFO] Фото пользователя {username} отправлено в канал")

        # Уведомление админа
        if ADMIN_ID:
            await bot.send_message(ADMIN_ID, f"Новый отзыв от {username}: {rating}⭐")
            print(f"[INFO] Админ уведомлён о новом отзыве")

    except Exception as e:
        print(f"[ERROR] Не удалось отправить отзыв: {e}")

    # Чистим состояние пользователя
    user_state.pop(user_id, None)

# ---- Статистика ----
@dp.message(F.text == "📊 Статистика")
async def stats(message: types.Message):
    ratings = [v["rating"] for v in user_state.values() if "rating" in v]
    if not ratings:
        await message.answer("Пока нет данных для статистики 📉")
        return
    avg = sum(ratings)/len(ratings)
    await message.answer(f"📊 Статистика\nВсего отзывов: {len(ratings)}\nСредняя оценка: {avg:.1f} ⭐")

# ---- Запуск бота ----
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
