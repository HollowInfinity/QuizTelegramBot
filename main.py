# St1rDust was there
import asyncio
import logging
import os
import sqlite3
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message

from keyboards import get_main_keyboard

# Нужно для клавы админа
ADMIN_ID = 332364259

# Импортируем роутеры
from quiz import quiz_router
from stats import stats_router
from upload import upload_router


logging.basicConfig(level=logging.DEBUG)


# Подключение к SQLite
def init_db():
    conn = sqlite3.connect('xraydbboss.db')
    cursor = conn.cursor()

    # Устанавливаем часовой пояс Moscow time #TODO: понять почему нихрена не работает
    cursor.execute("PRAGMA timezone = '+03:00'")

    conn.commit()
    conn.close()


# Инициализируем БД при запуске
init_db()

# session нуден для хоста на pythonanywhere

#session = AiohttpSession(proxy="http://proxy.server:3128")
#bot = Bot(token=os.environ.get("something_nice"), session=session)

bot = Bot(token=os.environ.get("quizBot"))


# Диспетчер
dp = Dispatcher()


# Хэндлер команды /start
@dp.message(Command("start"))
async def cmd_start(message: Message):
    user_name = message.from_user.first_name
    user_id = message.from_user.id

    # реплика админская или не админская
    if user_id == ADMIN_ID:
        greeting = f"Добро пожаловать, {user_name}! 👋\n\nВы администратор бота. Вы можете устроить лютую жесть."
    else:
        greeting = f"Добро пожаловать, {user_name}! 👋\n\nПредлагаю вам поучаствовать в увлекательном квизе на тему рентгенологии! Проверьте свои знания и узнайте что-то новое."

    main_keyboard = get_main_keyboard(user_id)

    await message.answer(
        greeting,
        reply_markup=main_keyboard
    )


# Подключаем роутеры
dp.include_router(quiz_router)
dp.include_router(stats_router)
dp.include_router(upload_router)


# Запуск процесса поллинга новых апдейтов
async def main():
    await dp.start_polling(bot, allowed_updates=[])  # игнорируем все сообщения пока бот был в оффлайне


if __name__ == "__main__":
    asyncio.run(main())