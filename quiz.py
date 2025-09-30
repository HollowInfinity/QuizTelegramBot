# St1rDust was there, but he didnt refactor shit
from aiogram import Router, types, F, Bot
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
import sqlite3
import random

from keyboards import get_main_keyboard, quiz_start_keyboard, generate_answers_keyboard
from stats import update_user_stats_start, update_user_stats_finish
from game_manager import save_active_game, get_active_game, delete_active_game, has_active_game

quiz_router = Router()

# Глобальный словарь для хранения сообщений, ЧТОБЫ ВСЕ УДАЛИТЬ
user_messages = {}


async def delete_user_messages(user_id: int, bot: Bot):
    """Функция для удаления сообщений"""
    try:
        if user_id in user_messages:
            for msg_id in user_messages[user_id]:
                try:
                    await bot.delete_message(user_id, msg_id)
                except Exception as e:
                    print(f"Ошибка удаления сообщения {msg_id}: {e}")

            user_messages[user_id] = []
    except Exception as e:
        print(f"Ошибка очистки: {e}")


# Состояния FSM
class QuizState(StatesGroup):
    playing = State()
    answering = State()


# Клавиатура для начала квиза
def quiz_start_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Начать игру")]
        ],
        resize_keyboard=True
    )


# Клавиатура с вариантами ответов
def generate_answers_keyboard(answers):
    keyboard = []
    for answer in answers:
        keyboard.append([KeyboardButton(text=answer)])
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)


# случайные вопросы из базы (исключая вопросы с ответами "норма")
def get_random_questions(count=10):
    conn = sqlite3.connect('xraydbboss.db')
    cursor = conn.cursor()

    #TODO: КАКИЕ ЖЕ СПАГЕТТИ!
    cursor.execute('''
        SELECT q.id, q.question_text, q.photo_id, a.text as correct_answer, a.id as answer_id
        FROM questions q
        JOIN answers a ON q.correct_answer_id = a.id
        WHERE a.id NOT IN (6, 11)
        ORDER BY RANDOM()
        LIMIT ?
    ''', (count,))

    questions = cursor.fetchall()
    conn.close()

    # Проверяем что получили вопросы
    if not questions:
        print("⚠️ В базе нет вопросов (или все вопросы исключены по фильтру)")

    return questions


# Функция для получения вариантов ответов
def get_answer_options(correct_answer_id, correct_answer_text):
    conn = sqlite3.connect('xraydbboss.db')
    cursor = conn.cursor()

    # Получаем ответ "норма" (id 6) так как это ЗАБАВНО
    cursor.execute('SELECT text FROM answers WHERE id = 6')
    normal_answer_result = cursor.fetchone()
    normal_answer = normal_answer_result[0] if normal_answer_result else "Норма"

    # Получаем два случайных неправильных ответа
    cursor.execute('''
        SELECT text FROM answers 
        WHERE id NOT IN (?, 6) 
        ORDER BY RANDOM() 
        LIMIT 2
    ''', (correct_answer_id,))

    wrong_answers = [row[0] for row in cursor.fetchall()]
    conn.close()

    # Формируем список всех вариантов
    all_answers = [correct_answer_text, normal_answer] + wrong_answers
    random.shuffle(all_answers)

    return all_answers


# Начало квиза - проверяем есть ли сохраненная игра
@quiz_router.message(F.text.in_(["Начать игру", "Продолжить игру"]))
async def start_quiz(message: types.Message, state: FSMContext, bot: Bot):
    # Сохраняем ID сообщения пользователя
    if message.from_user.id not in user_messages:
        user_messages[message.from_user.id] = []
    user_messages[message.from_user.id].append(message.message_id)

    await delete_user_messages(message.from_user.id, bot)

    user_id = message.from_user.id
    is_continue = message.text == "Продолжить игру"

    # Проверяем есть ли сохраненная игра (берем из базы ну и чекаем)
    active_game = get_active_game(user_id) if is_continue else None

    if is_continue and active_game:
        # Продолжаем существующую игру
        questions = get_questions_by_ids(active_game['question_ids']) # получаем из базы где мы остановились
        current_question_index = active_game['current_question_index']
        current_score = active_game['current_score']

        start_message = "🎯 Продолжаем игру!\n\n"
    else:
        # Начинаем новую игру
        update_user_stats_start(user_id)
        questions = get_random_questions(10)
        current_question_index = 0
        current_score = 0
        start_message = "🎯 Начинаем квиз по рентгенологии!\n\n"

        # Проверка на дурачка, но опыт подсказывает что такая хрень важнее самой программы, потому что самый большой дурачок - программист
        if not questions:
            msg = await message.answer(
                "❌ В базе данных нет вопросов для квиза. Обратитесь к администратору.",
                reply_markup=quiz_start_keyboard()
            )
            user_messages[message.from_user.id] = [msg.message_id] # для удаления сообщений
            return

    # В функции start_quiz при создании новой игры:
    question_ids = [q[0] for q in questions] + [-1] * (10 - len(questions))  # Заполняем оставшиеся -1

    await state.update_data(
        questions=questions,
        current_question=current_question_index,
        score=current_score,
        user_answers=[],
        total_questions=len(questions),
        question_ids=question_ids  # Теперь всегда 10 элементов, недостающие заполнены -1
    )

    # Сохраняем игру в базу
    save_active_game(user_id, [q[0] for q in questions], current_score, current_question_index)

    if current_question_index == 0:
        msg = await message.answer(
            f"{start_message}Вам будет предложено {len(questions)} вопросов с изображениями. "
            "Выберите правильный ответ из 4 вариантов.\n\nУдачи! 🍀",
            reply_markup=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Начать первый вопрос")]],
                                             resize_keyboard=True)
        )
    else:
        msg = await message.answer(
            f"{start_message}Продолжаем с вопроса {current_question_index + 1} из {len(questions)}.",
            reply_markup=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Продолжить вопрос")]],
                                             resize_keyboard=True)
        )

    user_messages[message.from_user.id] = [msg.message_id] # для удаления сообщений
    await state.set_state(QuizState.playing)


def get_questions_by_ids(question_ids):
    """Получает вопросы по их ID в том же порядке"""


    # Фильтруем валидные ID (игнорируем -1)
    valid_question_ids = [q_id for q_id in question_ids if q_id != -1]

    if not valid_question_ids:
        return []

    conn = sqlite3.connect('xraydbboss.db')
    cursor = conn.cursor()

    placeholders = ", ".join(["?"] * len(valid_question_ids))
    cursor.execute(f'''
            SELECT q.id, q.question_text, q.photo_id, a.text as correct_answer, a.id as answer_id
            FROM questions q
            JOIN answers a ON q.correct_answer_id = a.id
            WHERE q.id IN ({placeholders})
        ''', valid_question_ids)

    questions = cursor.fetchall()
    conn.close()

    # Сохраняем порядок, но игнорируем -1
    question_dict = {q[0]: q for q in questions}
    ordered_questions = [question_dict[q_id] for q_id in valid_question_ids if q_id in question_dict]

    return ordered_questions


# В функции ask_question добавляем сохранение прогресса
@quiz_router.message(QuizState.playing, F.text.in_(["Начать первый вопрос", "Продолжить вопрос"]))
@quiz_router.message(QuizState.answering, F.text.in_(["Следующий вопрос", "Завершить квиз"]))
async def ask_question(message: types.Message, state: FSMContext, bot: Bot):
    # Сохраняем ID сообщения пользователя
    if message.from_user.id not in user_messages:
        user_messages[message.from_user.id] = []
    user_messages[message.from_user.id].append(message.message_id)

    data = await state.get_data()
    save_active_game(
        message.from_user.id,
        data['question_ids'],
        data['score'],
        data['current_question']
    )
    questions = data['questions']
    current_question_index = data['current_question']

    await delete_user_messages(message.from_user.id, bot)

    # Проверяем, не закончились ли вопросы
    if current_question_index >= len(questions):
        await finish_quiz(message, state, bot)
        return

    # Получаем текущий вопрос (теперь 5 значений)
    question_id, question_text, photo_id, correct_answer, correct_answer_id = questions[current_question_index]

    # Получаем варианты ответов
    answer_options = get_answer_options(correct_answer_id, correct_answer)

    # Отправляем вопрос с картинкой
    try:
        photo_msg = await message.answer_photo(
            photo_id,
            caption=f"❓ Вопрос {current_question_index + 1}/{len(questions)}:\n{question_text}"
        )
        answers_msg = await message.answer(
            "Выберите правильный ответ:",
            reply_markup=generate_answers_keyboard(answer_options)
        )

        # Сохраняем ID сообщений для удаления
        user_messages[message.from_user.id] = [photo_msg.message_id, answers_msg.message_id]

        # Сохраняем правильный ответ для проверки
        await state.update_data(
            current_correct_answer=correct_answer,
            current_answer_options=answer_options
        )
        await state.set_state(QuizState.answering)

    except Exception as e:
        msg = await message.answer(
            f"❌ Ошибка загрузки изображения: {str(e)}",
            reply_markup=quiz_start_keyboard()
        )
        user_messages[message.from_user.id] = [msg.message_id]
        await state.clear()


# Обработка ответа пользователя
@quiz_router.message(QuizState.answering)
async def check_answer(message: types.Message, state: FSMContext, bot: Bot):
    # Сохраняем ID сообщения пользователя перед удалением
    if message.from_user.id not in user_messages:
        user_messages[message.from_user.id] = []
    user_messages[message.from_user.id].append(message.message_id)

    data = await state.get_data()
    save_active_game(
        message.from_user.id,
        data['question_ids'],
        data['score'],
        data['current_question']
    )
    correct_answer = data['current_correct_answer']
    current_question_index = data['current_question']
    questions = data['questions']
    score = data['score']
    user_answers = data['user_answers']

    user_answer = message.text
    is_correct = user_answer == correct_answer

    # Обновляем счет
    if is_correct:
        score += 1

    # Сохраняем ответ пользователя
    user_answers.append({
        'question': current_question_index + 1,
        'user_answer': user_answer,
        'correct_answer': correct_answer,
        'is_correct': is_correct
    })

    await delete_user_messages(message.from_user.id, bot)

    # Сообщение о результате
    result_text = "✅ Правильно! 🎉" if is_correct else f"❌ Неправильно. Правильный ответ: {correct_answer}"

    # Проверяем, последний ли это вопрос
    if current_question_index + 1 >= len(questions):
        msg = await message.answer(
            f"{result_text}\n\nЭто был последний вопрос!",
            reply_markup=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Завершить квиз")]], resize_keyboard=True)
        )
    else:
        msg = await message.answer(
            f"{result_text}\n\nГотовы к следующему вопросу?",
            reply_markup=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Следующий вопрос")]], resize_keyboard=True)
        )

    user_messages[message.from_user.id] = [msg.message_id]

    # Обновляем состояние
    await state.update_data(
        current_question=current_question_index + 1,
        score=score,
        user_answers=user_answers
    )


# Завершение квиза и вывод результатов
async def finish_quiz(message: types.Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    score = data['score']
    total_questions = data['total_questions']
    user_answers = data['user_answers']

    # Обновляем статистику завершения игры
    update_user_stats_finish(message.from_user.id, score, total_questions)

    await delete_user_messages(message.from_user.id, bot)

    # Удаляем активную игру
    delete_active_game(message.from_user.id)

    # Определяем сообщение в зависимости от результата
    if score == total_questions:
        result_message = "🎉 Блестящий результат! Вы настоящий эксперт в рентгенологии! 🏆"
    elif score >= total_questions * 0.7:
        result_message = "👍 Отличный результат! Хорошие знания по рентгенологии!"
    elif score >= total_questions * 0.5:
        result_message = "😊 Неплохой результат! Есть куда стремиться!"
    else:
        result_message = "📚 Есть над чем поработать! Не расстраивайтесь, продолжайте учиться!"

    # Формируем детали результатов
    details = "\n".join([
        f"{ans['question']}. Ваш ответ: {ans['user_answer']} {'✅' if ans['is_correct'] else '❌'}"
        for ans in user_answers
    ])

    # Используем функцию из keyboards.py
    main_keyboard = get_main_keyboard(message.from_user.id)

    msg = await message.answer(
        f"🏁 Квиз завершен!\n\n"
        f"📊 Ваш результат: {score}/{total_questions}\n\n"
        f"{result_message}\n\n"
        f"Детали ответов:\n{details}",
        reply_markup=main_keyboard
    )

    user_messages[message.from_user.id] = [msg.message_id]
    await state.clear()