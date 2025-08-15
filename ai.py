import sys
import os
import telebot
import datetime
from datetime import datetime
from gtts import gTTS
import pytz
from geopy.geocoders import Nominatim

# Подавление лишнего вывода при импорте g4f
sys.stdout = open(os.devnull, 'w')
sys.stderr = open(os.devnull, 'w')
import g4f
sys.stdout = sys.__stdout__
sys.stderr = sys.__stderr__

API_TOKEN = "8289677425:AAHjAkXUbysWh49IfiakA9Y0yRhUH-IFmHc"
bot = telebot.TeleBot(API_TOKEN)

user_context = {}
user_mode = {}
MAX_CONTEXT_LENGTH = 10

SYSTEM_PROMPT = {
    "role": "system",
    "content": (
        "Ты умный и полезный Telegram-бот. Отвечай точно, кратко и понятно на русском языке. "
        "Используй естественный язык, избегай технических терминов, если они не нужны. "
        "Если пользователь спрашивает о времени, возвращай текущее время. "
        "Если пользователь просит перевести текст, переведи его на указанный язык."
    )
}

def отправить_голосовое_сообщение(chat_id, текст):
    try:
        текст = текст[:200] if len(текст) > 200 else текст
        tts = gTTS(text=текст, lang='ru')
        аудио_файл = f"voice_{chat_id}.mp3"
        tts.save(аудио_файл)
        with open(аудио_файл, 'rb') as audio:
            bot.send_voice(chat_id, audio)
        os.remove(аудио_файл)
    except Exception:
        bot.send_message(chat_id, "Не удалось сгенерировать голосовое сообщение. Попробуйте позже.")

def перевести_текст_через_g4f(текст, язык):
    try:
        перевод_запрос = f"Переведи текст '{текст}' на {язык} язык."
        ответ = g4f.ChatCompletion.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": перевод_запрос}],
            timeout=10
        )
        if isinstance(ответ, dict) and "choices" in ответ:
            перевод = ответ["choices"][0]["message"]["content"].strip()
        else:
            перевод = str(ответ).strip()
        return f"Перевод: {перевод}"
    except Exception:
        return "Ошибка перевода. Попробуйте снова или укажите другой язык."

def получить_время_по_городу(город):
    try:
        geolocator = Nominatim(user_agent="time_bot")
        location = geolocator.geocode(город)
        if not location:
            return "Не удалось определить город. Попробуйте точнее."
        # Пробуем получить первую страну и взять её часовой пояс
        country_code = location.raw.get('display_name', '').split(',')[-1].strip()
        if country_code in pytz.country_timezones:
            timezone_name = pytz.country_timezones[country_code][0]
        else:
            timezone_name = "UTC"
        tz = pytz.timezone(timezone_name)
        сейчас = datetime.now(tz)
        return сейчас.strftime("%H:%M, %d %B %Y")
    except Exception:
        return "Не удалось определить время для этого города."

@bot.message_handler(commands=['start'])
def начать(message):
    chat_id = message.chat.id
    user_context[chat_id] = [SYSTEM_PROMPT]
    user_mode[chat_id] = "text"

    keyboard = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    button_voice = telebot.types.KeyboardButton("Голосовой режим")
    button_text = telebot.types.KeyboardButton("Текстовый режим")
    button_translate = telebot.types.KeyboardButton("Режим переводчика")
    keyboard.add(button_voice, button_text, button_translate)

    bot.reply_to(message, "Добро пожаловать! Я бот который может помочь тебе с чем угодно", reply_markup=keyboard)

@bot.message_handler(commands=['mode'])
def сменить_режим(message):
    chat_id = message.chat.id
    keyboard = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    button_voice = telebot.types.KeyboardButton("Голосовой режим")
    button_text = telebot.types.KeyboardButton("Текстовый режим")
    button_translate = telebot.types.KeyboardButton("Режим переводчика")
    keyboard.add(button_voice, button_text, button_translate)
    bot.reply_to(message, "Выбери режим общения:", reply_markup=keyboard)

@bot.message_handler(commands=['translate'])
def быстрый_перевод(message):
    chat_id = message.chat.id
    текст = message.text.strip()
    if len(текст.split(maxsplit=1)) < 2:
        ответ = "Укажи текст и язык (например, /translate Привет, мир! английский)"
        if user_mode.get(chat_id) == "voice":
            отправить_голосовое_сообщение(chat_id, ответ)
        else:
            bot.reply_to(message, ответ)
        return
    текст_для_перевода = текст.split(maxsplit=1)[1]
    язык = текст_для_перевода.split()[-1]
    текст_для_перевода = текст_для_перевода.rsplit(" ", 1)[0] if len(текст_для_перевода.split()) > 1 else текст_для_перевода
    ответ = перевести_текст_через_g4f(текст_для_перевода, язык)
    if user_mode.get(chat_id) == "voice":
        отправить_голосовое_сообщение(chat_id, ответ)
    else:
        bot.reply_to(message, ответ)

@bot.message_handler(func=lambda message: message.text in ["Голосовой режим", "Текстовый режим", "Режим переводчика"])
def обработать_выбор_режима(message):
    chat_id = message.chat.id
    if message.text == "Голосовой режим":
        user_mode[chat_id] = "voice"
        bot.reply_to(message, "Голосовой режим включён! Теперь я буду отвечать голосовыми сообщениями.")
    elif message.text == "Текстовый режим":
        user_mode[chat_id] = "text"
        bot.reply_to(message, "Текстовый режим включён! Теперь я буду отвечать текстовыми сообщениями.")
    else:
        user_mode[chat_id] = "translate"
        bot.reply_to(message, "Режим переводчика включён! Отправь текст и язык (например, 'Привет английский').")

@bot.message_handler(func=lambda message: True)
def ответить_ии(message):
    chat_id = message.chat.id
    текст = message.text.strip().lower()

    if chat_id not in user_context:
        user_context[chat_id] = [SYSTEM_PROMPT]
        user_mode[chat_id] = "text"

    # Проверка про создателя
    ключевые_вопросы_о_создателе = [
        "кто тебя создал", "кто твой создатель", "кто твой владелец", "кто тебя сделал",
        "мен сизни ким яратди", "сиз кимнинг боти", "siz kim yaratdi",
        "who created you", "who is your creator"
    ]
    if any(фраза in текст for фраза in ключевые_вопросы_о_создателе):
        ответ_текст = "Моего создателя зовут Назиров Джавохир."
        if user_mode.get(chat_id) == "voice":
            отправить_голосовое_сообщение(chat_id, ответ_текст)
        else:
            bot.reply_to(message, ответ_текст)
        return

    # Проверка про ник/номер/username
    ключевые_вопросы_о_пользователе = [
        "твой ник", "твой номер", "твой username", 
        "your username", "your nickname", "your number",
        "сенинг ник", "сенинг номер"
    ]
    if any(фраза in текст for фраза in ключевые_вопросы_о_пользователе):
        ответ_текст = "Мой никнейм: jovoMurdertop1"
        if user_mode.get(chat_id) == "voice":
            отправить_голосовое_сообщение(chat_id, ответ_текст)
        else:
            bot.reply_to(message, ответ_текст)
        return

    # Проверка запроса времени
    if "время в" in текст or "time in" in текст:
        try:
            город = текст.split("в")[-1].strip() if "в" in текст else текст.split("in")[-1].strip()
            ответ_текст = f"Текущее время в {город}: {получить_время_по_городу(город)}"
        except:
            ответ_текст = "Не удалось определить город для времени."
        if user_mode.get(chat_id) == "voice":
            отправить_голосовое_сообщение(chat_id, ответ_текст)
        else:
            bot.reply_to(message, ответ_текст)
        return

    # Режим переводчика
    if user_mode.get(chat_id) == "translate":
        язык = текст.split()[-1]
        текст_для_перевода = текст.rsplit(" ", 1)[0] if len(текст.split()) > 1 else текст
        ответ_текст = перевести_текст_через_g4f(текст_для_перевода, язык)
        if user_mode.get(chat_id) == "voice":
            отправить_голосовое_сообщение(chat_id, ответ_текст)
        else:
            bot.reply_to(message, ответ_текст)
        return

    # Обычные сообщения через g4f
    user_context[chat_id].append({"role": "user", "content": message.text.strip()})
    if len(user_context[chat_id]) > MAX_CONTEXT_LENGTH:
        user_context[chat_id] = [SYSTEM_PROMPT] + user_context[chat_id][-MAX_CONTEXT_LENGTH+1:]

    try:
        ответ = g4f.ChatCompletion.create(
            model="gpt-4o-mini",
            messages=user_context[chat_id],
            timeout=10
        )
        if isinstance(ответ, dict) and "choices" in ответ:
            текст_ответа = ответ["choices"][0]["message"]["content"].strip()
        else:
            текст_ответа = str(ответ).strip()

        user_context[chat_id].append({"role": "assistant", "content": текст_ответа})

        if user_mode.get(chat_id) == "voice":
            отправить_голосовое_сообщение(chat_id, текст_ответа)
        else:
            bot.reply_to(message, текст_ответа)

    except Exception as e:
        ошибка = "Извини, возникла ошибка. Попробуй еще раз или задай другой вопрос!"
        if user_mode.get(chat_id) == "voice":
            отправить_голосовое_сообщение(chat_id, ошибка)
        else:
            bot.reply_to(message, ошибка)
        user_context[chat_id].append({"role": "assistant", "content": ошибка})

if __name__ == "__main__":
    print("Бот запущен ✅")
    bot.infinity_polling()

