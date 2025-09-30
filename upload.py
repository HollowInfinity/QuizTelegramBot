from aiogram import Router, F
from aiogram.types import Message, PhotoSize, ReplyKeyboardRemove
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import sqlite3

upload_router = Router()


# Состояния для FSM
class QuestionUpload(StatesGroup):
    waiting_for_question = State()
    waiting_for_photo = State()
    waiting_for_answer = State()


# Начало процесса загрузки вопроса
@upload_router.message(F.text == "Выгрузить картинки")
async def start_upload(message: Message, state: FSMContext):
    await state.set_state(QuestionUpload.waiting_for_question)
    await message.answer(
        "📝 Давайте добавим новый вопрос в квиз!\n\n"
        "1. Сначала отправьте текст вопроса:",
        reply_markup=ReplyKeyboardRemove()
    )


# Получение текста вопроса
@upload_router.message(QuestionUpload.waiting_for_question)
async def process_question(message: Message, state: FSMContext):
    await state.update_data(question_text=message.text)
    await state.set_state(QuestionUpload.waiting_for_photo)
    await message.answer(
        "✅ Текст вопроса сохранен!\n\n"
        "2. Теперь отправьте картинку для этого вопроса:"
    )


# Получение картинки
@upload_router.message(QuestionUpload.waiting_for_photo, F.photo)
async def process_photo(message: Message, state: FSMContext):
    # Получаем фото с самым высоким разрешением
    photo = message.photo[-1]
    file_id = photo.file_id

    await state.update_data(photo_id=file_id)
    await state.set_state(QuestionUpload.waiting_for_answer)
    await message.answer(
        "✅ Картинка получена!\n\n"
        "3. Теперь отправьте правильный ответ на вопрос:"
    )


# Получение ответа и сохранение в БД
@upload_router.message(QuestionUpload.waiting_for_answer)
async def process_answer(message: Message, state: FSMContext):
    user_data = await state.get_data()

    question_text = user_data['question_text']
    photo_id = user_data['photo_id']
    correct_answer = message.text

    # Сохраняем в базу данных
    try:
        conn = sqlite3.connect('xraydbboss.db')
        cursor = conn.cursor()

        # Сначала сохраняем ответ в таблицу answers
        cursor.execute(
            "INSERT INTO answers (text) VALUES (?)",
            (correct_answer,)
        )
        answer_id = cursor.lastrowid

        # Затем сохраняем вопрос с привязкой к ответу
        cursor.execute(
            "INSERT INTO questions (question_text, photo_id, correct_answer_id) VALUES (?, ?, ?)",
            (question_text, photo_id, answer_id)
        )

        conn.commit()
        conn.close()

        await message.answer(
            f"✅ Вопрос успешно добавлен в базу!\n\n"
            f"📝 Вопрос: {question_text}\n"
            f"🖼️ Photo ID: {photo_id}\n"
            f"✅ Правильный ответ: {correct_answer}\n"
            f"🔗 ID ответа в базе: {answer_id}",
            reply_markup=admin_keyboard  # Вернем админскую клавиатуру
        )

    except Exception as e:
        await message.answer(
            f"❌ Ошибка при сохранении в базу: {str(e)}",
            reply_markup=admin_keyboard
        )

    await state.clear()


# Обработка отмены или неправильного ввода
@upload_router.message(QuestionUpload.waiting_for_photo)
async def wrong_input_photo(message: Message):
    await message.answer("❌ Пожалуйста, отправьте картинку.")


# Функция для получения админской клавиатуры (нужно импортировать из controller или определить здесь)
def get_admin_keyboard():
    from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="Начать игру"),
                KeyboardButton(text="Статистика")
            ],
            [
                KeyboardButton(text="Выгрузить картинки")
            ]
        ],
        resize_keyboard=True
    )


# Сохраняем для использования в этом файле
admin_keyboard = get_admin_keyboard()