from aiogram import Router, F, types
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from keyboards import get_main_keyboard

import sqlite3
from datetime import datetime


#TODO: Это неактуально в связи с появлением таблицы game_history
def update_user_stats_start(user_id: int):
    """Обновляем статистику когда пользователь начинает игру.НЕАКТУАЛЬНО"""
    conn = sqlite3.connect('xraydbboss.db')
    cursor = conn.cursor()

    cursor.execute('''
        INSERT OR IGNORE INTO user_stats (user_id) VALUES (?)
    ''', (user_id,))

    cursor.execute('''
        UPDATE user_stats 
        SET games_started = games_started + 1,
            last_game_time = datetime('now', '+3 hours')
        WHERE user_id = ?
    ''', (user_id,))

    conn.commit()
    conn.close()


def update_user_stats_finish(user_id: int, score: int, total_questions: int):
    """Обновляем статистику когда пользователь завершает игру"""
    conn = sqlite3.connect('xraydbboss.db')
    cursor = conn.cursor()

    # 1. Добавляем запись в историю игр
    cursor.execute('''
        INSERT INTO game_history (user_id, score) 
        VALUES (?, ?)
    ''', (user_id, score))

    # 2. Обновляем статистику на основе истории игр
    cursor.execute('''
        UPDATE user_stats 
        SET max_score = COALESCE((SELECT MAX(score) FROM game_history WHERE user_id = ?), 0),
            average_score = COALESCE((SELECT AVG(score) FROM game_history WHERE user_id = ?), 0),
            last_game_time = datetime('now', '+3 hours')
        WHERE user_id = ?
    ''', (user_id, user_id, user_id))

    conn.commit()
    conn.close()


def get_user_stats(user_id: int):
    """Получаем статистику пользователя на основе истории игр"""
    conn = sqlite3.connect('xraydbboss.db')
    cursor = conn.cursor()

    # Получаем основную статистику
    cursor.execute('''
        SELECT games_started, average_score, max_score, last_game_time 
        FROM user_stats 
        WHERE user_id = ?
    ''', (user_id,))

    result = cursor.fetchone()

    if result:
        games_started, average_score, max_score, last_game_time = result

        # Получаем последние игры для детальной статистики
        cursor.execute('''
            SELECT score, game_time 
            FROM game_history 
            WHERE user_id = ? 
            ORDER BY game_time DESC 
            LIMIT 5
        ''', (user_id,))

        recent_games = cursor.fetchall()

        conn.close()

        # Формируем текст последних игр
        recent_games_text = ""
        if recent_games:
            recent_games_text = "\n\n🎯 Последние игры:\n"
            for i, (score, game_time) in enumerate(recent_games, 1):
                recent_games_text += f"{i}. {score}/10 - {game_time}\n"

        return {
            'games_started': games_started,
            'average_score': round(average_score, 1),
            'max_score': max_score,
            'last_game_time': last_game_time,
            'recent_games_text': recent_games_text
        }
    else:
        conn.close()
        return None

stats_router = Router()

@stats_router.message(F.text == "Статистика")
async def show_stats(message: types.Message):
    user_id = message.from_user.id
    stats = get_user_stats(user_id)

    if stats:
        stats_text = (
            f"📊 Ваша статистика:\n\n"
            f"🎮 Начато игр: {stats['games_started']}\n"
            f"📈 Средний результат: {stats['average_score']}/10\n"
            f"🏆 Лучший результат: {stats['max_score']}/10\n"
            f"🕐 Последняя игра: {stats['last_game_time']}"
            f"{stats['recent_games_text']}"
        )
    else:
        stats_text = "📊 У вас еще нет статистики. Начните первую игру!"

    await message.answer(
        stats_text,
        reply_markup=get_main_keyboard(user_id)
    )



@stats_router.message(F.text == "Статистика")
async def show_stats(message: types.Message):
    user_id = message.from_user.id
    stats = get_user_stats(user_id)

    if stats:
        stats_text = (
            f"📊 Ваша статистика:\n\n"
            f"🎮 Начато игр: {stats['games_started']}\n"
            f"📈 Средний результат: {stats['average_score']}/10\n"
            f"🏆 Лучший результат: {stats['max_score']}/10\n"
            f"🕐 Последняя игра: {stats['last_game_time']}"
            f"{stats['recent_games_text']}"
        )
    else:
        stats_text = "📊 У вас еще нет статистики. Начните первую игру!"

    await message.answer(
        stats_text,
        reply_markup=get_main_keyboard(user_id)
    )
