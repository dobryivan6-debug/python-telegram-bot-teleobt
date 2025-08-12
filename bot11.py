# -*- coding: utf-8 -*-

import telebot
from telebot import types
import sqlite3
import random
import time
import os

# --- Конфигурация ---
# Вставьте сюда ваш токен. Для локального запуска это безопасно.
API_TOKEN = '7405764858:AAGJ6VxAp-Mn9Y8qTiGgwYazD8a07h-HpDA' 

# Имя файла базы данных. Он будет создан в той же папке, где и скрипт.
DB_NAME = 'bot_database.db'

bot = telebot.TeleBot(API_TOKEN)

# --- Настройка базы данных ---
def init_db():
    """Инициализирует базу данных и создает таблицу, если она не существует."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            balance INTEGER NOT NULL DEFAULT 0,
            last_reward_time INTEGER NOT NULL DEFAULT 0,
            in_game BOOLEAN NOT NULL DEFAULT 0,
            game_stage INTEGER NOT NULL DEFAULT 0,
            continues_used INTEGER NOT NULL DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()

# --- Игровые данные (неизменяемые) ---
facts = [
    "Мед не портится. Археологи находили горшки с медом в древнеегипетских гробницах, и он все еще был съедобен.",
    "Сердце синего кита настолько большое, что человек может проплыть по его артериям.",
    "На Юпитере и Сатурне идут дожди из алмазов.",
    "Осьминоги имеют три сердца.",
    "Бананы - это ягоды, а клубника - нет.",
    "Франция - самая посещаемая страна в мире.",
    "Самая короткая война в истории длилась всего 38 минут (между Британией и Занзибаром).",
    "Вороны могут запоминать лица людей и затаивать обиду.",
    "В мире больше пластиковых фламинго, чем настоящих.",
    "У коз прямоугольные зрачки."
]

game_stages = [
    {"text": "Вы — отважный искатель приключений в Затерянном Городе. Перед вами две двери: одна дубовая, другая — железная. Какую выберете?", "choices": {"Дубовая": 1, "Железная": 2}},
    {"text": "За дверью — комната с сокровищами, которую охраняет спящий грифон. Вы попытаетесь прокрасться мимо или схватить ближайший сундук и бежать?", "choices": {"Прокрасться": 3, "Схватить и бежать": 4}},
    {"text": "За железной дверью — ловушка! С потолка опускаются шипы. Вы пытаетесь найти механизм, чтобы остановить их, или пробуете выломать дверь?", "choices": {"Искать механизм": 4, "Выломать дверь": 5}},
    {"text": "Вы успешно прокрались мимо грифона и видите главный артефакт — Сияющий Кристалл. Вы берете его?", "choices": {"Да": 6, "Нет": 5}},
    {"text": "Вы разбудили грифона / не смогли найти механизм! Он в ярости. Вы проиграли.", "choices": {}},
    {"text": "Вы не решились взять кристалл / попытались выломать дверь. Сработала сигнализация, и вас поймала стража. Вы проиграли.", "choices": {}},
    {"text": "Вы взяли кристалл! Но это активировало древнее проклятие. Пол уходит из-под ног. Вы прыгаете на уступ справа или налево?", "choices": {"Направо": 7, "Налево": 8}},
    {"text": "Уступ справа обрушился. Вы проиграли.", "choices": {}},
    {"text": "Вы удачно прыгнули и видите выход из храма. Но на пути стоит огромный голем. Вы будете сражаться или попытаетесь его обмануть?", "choices": {"Сражаться": 9, "Обмануть": 10}},
    {"text": "Голем слишком силен. Вы проиграли.", "choices": {}},
    {"text": "Вы сказали голему, что его создатель ждет его снаружи. Он поверил и ушел. Путь свободен! Вы выходите из храма и видите перед собой мост через пропасть и узкую тропинку вдоль скалы. Куда пойдете?", "choices": {"По мосту": 11, "По тропинке": 12}},
    {"text": "Мост был иллюзией. Вы проиграли.", "choices": {}},
    {"text": "Тропинка привела вас к тайнику контрабандистов. Они предлагают вам подбросить вас до ближайшего порта. Согласитесь?", "choices": {"Согласиться": 13, "Отказаться": 14}},
    {"text": "Вы добрались до порта! Теперь нужно уплыть с острова. Вы нанимаете быстроходный, но дорогой корабль или дешевую, но старую шхуну?", "choices": {"Быстроходный корабль": 15, "Старая шхуна": 16}},
    {"text": "Вы решили идти пешком, но заблудились в джунглях. Вы проиграли.", "choices": {}},
    {"text": "Поздравляем! Вы успешно покинули остров с сокровищем! Вы прошли игру и получаете 100 баллов!", "choices": {}},
    {"text": "Старая шхуна попала в шторм и затонула. Вы проиграли.", "choices": {}}
]

# --- Вспомогательные функции для работы с БД ---

def ensure_user_exists(user_id):
    """Проверяет, есть ли пользователь в БД, и если нет - добавляет."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT user_id FROM users WHERE user_id = ?", (user_id,))
    if cursor.fetchone() is None:
        cursor.execute("INSERT INTO users (user_id) VALUES (?)", (user_id,))
        conn.commit()
    conn.close()

def get_user_data(user_id, columns):
    """Получает конкретные данные пользователя из БД."""
    ensure_user_exists(user_id)
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    query = f"SELECT {', '.join(columns)} FROM users WHERE user_id = ?"
    cursor.execute(query, (user_id,))
    data = cursor.fetchone()
    conn.close()
    return data

def update_user_data(user_id, data_dict):
    """Обновляет данные пользователя в БД."""
    ensure_user_exists(user_id)
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    set_clause = ", ".join([f"{key} = ?" for key in data_dict.keys()])
    values = list(data_dict.values())
    values.append(user_id)
    query = f"UPDATE users SET {set_clause} WHERE user_id = ?"
    cursor.execute(query, tuple(values))
    conn.commit()
    conn.close()

# --- Обработчики команд (остаются без изменений) ---

@bot.message_handler(commands=['start'])
def send_welcome(message):
    ensure_user_exists(message.from_user.id)
    welcome_text = (
        "👋 Привет! Я игровой бот с сохранением прогресса. Здесь ты можешь:\n"
        "- Получать ежечасные награды\n"
        "- Испытать удачу в рулетке фактов\n"
        "- Пройти увлекательную текстовую игру\n\n"
        "Список доступных команд:\n"
        "/ssilka - Получить ссылку на наш канал\n"
        "/nagrada - Получить ежечасную награду (5 баллов)\n"
        "/ruletkafatov - Крутить рулетку фактов (стоит 25 баллов)\n"
        "/igra - Начать новую игру\n"
        "/balance - Проверить свой баланс"
    )
    bot.reply_to(message, welcome_text)

@bot.message_handler(commands=['ssilka'])
def send_link(message):
    link_text = "Вот ссылка на наш основной канал: [Всё про всё](https://t.me/HyperPlanet0enter)"
    bot.reply_to(message, link_text, parse_mode='Markdown')

@bot.message_handler(commands=['balance'])
def check_balance(message):
    balance, = get_user_data(message.from_user.id, ['balance'])
    bot.reply_to(message, f"💰 Ваш баланс: {balance} баллов.")

@bot.message_handler(commands=['nagrada'])
def get_reward(message):
    user_id = message.from_user.id
    balance, last_reward_time = get_user_data(user_id, ['balance', 'last_reward_time'])
    current_time = time.time()
    
    if current_time - last_reward_time >= 3600:
        new_balance = balance + 5
        update_user_data(user_id, {'balance': new_balance, 'last_reward_time': current_time})
        bot.reply_to(message, f"🎉 Вы получили 5 баллов! Ваш новый баланс: {new_balance}.")
    else:
        time_left = 3600 - int(current_time - last_reward_time)
        minutes_left = time_left // 60
        seconds_left = time_left % 60
        bot.reply_to(message, f"Вы сможете получить следующую награду через {minutes_left} мин. {seconds_left} сек.")

@bot.message_handler(commands=['ruletkafatov'])
def spin_roulette(message):
    user_id = message.from_user.id
    balance, = get_user_data(user_id, ['balance'])
    
    if balance >= 25:
        new_balance = balance - 25
        update_user_data(user_id, {'balance': new_balance})
        fact = random.choice(facts)
        bot.reply_to(message, f"🎡 Вы крутите рулетку... и вам выпадает факт!\n\n_{fact}_\n\nС вашего баланса списано 25 баллов.", parse_mode='Markdown')
    else:
        bot.reply_to(message, f"Недостаточно средств. Для рулетки нужно 25 баллов, а у вас {balance}.")

# --- Логика игры (остается без изменений) ---

@bot.message_handler(commands=['igra'])
def start_game(message):
    user_id = message.from_user.id
    update_user_data(user_id, {'in_game': 1, 'game_stage': 0, 'continues_used': 0})
    send_game_stage(user_id, 0)

def send_game_stage(user_id, stage_id):
    update_user_data(user_id, {'game_stage': stage_id})
    stage = game_stages[stage_id]
    
    markup = types.InlineKeyboardMarkup()
    text = stage['text']
    
    if stage['choices']:
        for choice_text, next_stage_id in stage['choices'].items():
            markup.add(types.InlineKeyboardButton(text=choice_text, callback_data=f"game_choice:{next_stage_id}"))
    else: # Конец игры
        update_user_data(user_id, {'in_game': 0})
        if stage_id == 15: # Победа
            balance, = get_user_data(user_id, ['balance'])
            new_balance = balance + 100
            update_user_data(user_id, {'balance': new_balance})
            text += f"\n\nВаш итоговый баланс: {new_balance} баллов."
            
    bot.send_message(user_id, text, reply_markup=markup)

def handle_game_loss(user_id, loss_message):
    update_user_data(user_id, {'in_game': 0})
    continues_used, balance = get_user_data(user_id, ['continues_used', 'balance'])
    
    bot.send_message(user_id, loss_message)
    
    if continues_used < 5 and balance >= 2:
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton(text="Продолжить за 2 балла", callback_data="game_continue"))
        markup.add(types.InlineKeyboardButton(text="Закончить игру", callback_data="game_end"))
        bot.send_message(user_id, "Хотите потратить 2 балла и продолжить?", reply_markup=markup)
    elif continues_used >= 5:
        bot.send_message(user_id, "Вы использовали все 5 попыток для продолжения.")
    else:
        bot.send_message(user_id, "У вас недостаточно баллов для продолжения.")

@bot.callback_query_handler(func=lambda call: True)
def handle_callback_query(call):
    user_id = call.from_user.id
    
    if call.data.startswith('game_choice:'):
        in_game, = get_user_data(user_id, ['in_game'])
        if not in_game:
            bot.answer_callback_query(call.id, "Эта игра уже закончилась. Начните новую: /igra")
            bot.delete_message(call.message.chat.id, call.message.message_id)
            return

        bot.delete_message(call.message.chat.id, call.message.message_id)
        choice_id = int(call.data.split(':')[1])
        next_stage = game_stages[choice_id]

        if next_stage['choices'] or choice_id == 15:
            send_game_stage(user_id, choice_id)
        else:
            handle_game_loss(user_id, next_stage['text'])

    elif call.data == 'game_continue':
        bot.delete_message(call.message.chat.id, call.message.message_id)
        continues_used, balance = get_user_data(user_id, ['continues_used', 'balance'])
        
        if continues_used < 5 and balance >= 2:
            new_balance = balance - 2
            new_continues_used = continues_used + 1
            
            current_stage_id, = get_user_data(user_id, ['game_stage'])
            previous_safe_stage_id = 0
            for i, stage in enumerate(game_stages):
                if current_stage_id in stage.get('choices', {}).values():
                    previous_safe_stage_id = i
                    break
            
            update_user_data(user_id, {
                'balance': new_balance, 
                'continues_used': new_continues_used, 
                'in_game': 1
            })
            bot.send_message(user_id, f"Вы вернулись на шаг назад. Попробуйте снова. Потрачено 2 балла. Осталось попыток: {5 - new_continues_used}.")
            send_game_stage(user_id, previous_safe_stage_id)
        else:
            bot.send_message(user_id, "Не удалось продолжить игру.")

    elif call.data == 'game_end':
        bot.delete_message(call.message.chat.id, call.message.message_id)
        update_user_data(user_id, {'in_game': 0})
        bot.send_message(user_id, "Игра окончена. Чтобы начать заново, введите /igra.")

    bot.answer_callback_query(call.id)

# --- Запуск бота ---
if __name__ == '__main__':
    init_db()
    print("База данных инициализирована.")
    
    # --- ИСПРАВЛЕНИЕ ОШИБКИ 409 ---
    # Удаляем вебхук, если он был установлен ранее
    try:
        bot.delete_webhook()
        print("Старый вебхук успешно удален.")
    except Exception as e:
        print(f"Ошибка при удалении вебхука, это нормально, если его не было: {e}")
    # -----------------------------
    
    print("Бот запущен...")
    bot.polling(none_stop=True)