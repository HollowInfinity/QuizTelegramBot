import sqlite3


def save_active_game(user_id: int, question_ids: list, current_score: int, current_question_index: int):
    """Сохраняет прогресс текущей игры"""
    conn = sqlite3.connect('xraydbboss.db')
    cursor = conn.cursor()

    # Подготавливаем данные для вставки
    columns = ["user_id", "current_score", "current_question_index"]
    values = [user_id, current_score, current_question_index]

    # Добавляем ВСЕ 10 вопросов (заполняем -1 только если вопросов меньше 10)
    for i in range(1, 11):
        if i <= len(question_ids):
            question_id = question_ids[i - 1]
        else:
            question_id = -1  # Заполняем -1 только если вопросов действительно меньше 10
        columns.append(f"question_{i}_id")
        values.append(question_id)


    # Создаем запрос INSERT OR REPLACE
    placeholders = ", ".join(["?"] * len(values))
    columns_str = ", ".join(columns)

    cursor.execute(f'''
        INSERT OR REPLACE INTO active_games ({columns_str})
        VALUES ({placeholders})
    ''', values)

    conn.commit()
    conn.close()


def get_active_game(user_id: int):
    """Получает активную игру пользователя"""
    conn = sqlite3.connect('xraydbboss.db')
    cursor = conn.cursor()

    cursor.execute('''
        SELECT question_1_id, question_2_id, question_3_id, question_4_id, question_5_id,
               question_6_id, question_7_id, question_8_id, question_9_id, question_10_id,
               current_score, current_question_index
        FROM active_games 
        WHERE user_id = ?
    ''', (user_id,))

    result = cursor.fetchone()
    conn.close()

    if result:
        # Фильтруем только валидные ID вопросов (игнорируем -1)
        question_ids = [q_id for q_id in result[:10] if q_id != -1]
        current_score = result[10]
        current_question_index = result[11]

        return {
            'question_ids': question_ids,
            'current_score': current_score,
            'current_question_index': current_question_index
        }
    return None


def delete_active_game(user_id: int):
    """Удаляет активную игру (при завершении)"""
    conn = sqlite3.connect('xraydbboss.db')
    cursor = conn.cursor()

    cursor.execute('DELETE FROM active_games WHERE user_id = ?', (user_id,))
    conn.commit()
    conn.close()


def has_active_game(user_id: int) -> bool:
    """Проверяет, есть ли у пользователя активная игра"""
    return get_active_game(user_id) is not None