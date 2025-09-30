from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


ADMIN_ID = 332364259


def get_main_keyboard(user_id: int):
    """Основная клавиатура как в /start"""
    from game_manager import has_active_game

    has_active = has_active_game(user_id)

    # Опять чек на админа.
    if user_id == ADMIN_ID:
        keyboard = [
            [KeyboardButton(text="Продолжить игру" if has_active else "Начать игру"),
             KeyboardButton(text="Статистика")],
            [KeyboardButton(text="Выгрузить картинки")]
        ]
    else:
        keyboard = [
            [KeyboardButton(text="Продолжить игру" if has_active else "Начать игру"),
             KeyboardButton(text="Статистика")]
        ]

    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)


def quiz_start_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="Начать игру")]],
        resize_keyboard=True
    )


def generate_answers_keyboard(answers):
    keyboard = []
    for answer in answers:
        keyboard.append([KeyboardButton(text=answer)])
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)