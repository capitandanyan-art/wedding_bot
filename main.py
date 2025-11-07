from flask import Flask
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    Message, ReplyKeyboardMarkup, KeyboardButton, 
    ReplyKeyboardRemove, FSInputFile
)
from docx import Document
import os
import asyncio
import threading

app = Flask(__name__)

# ===== НАСТРОЙКИ =====
BOT_TOKEN = "7717368270:AAFSDxBs6YhjVoDCMvVTkfw5kWp8lsDkDE0"
ADMIN_ID = 420413548

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# ===== СПИСОК ВОПРОСОВ =====
questions = [
    "1/18 Как вас зовут и когда/где будет свадьба/ дресс-код?\nПример: Аня и Паша, свадьба 12.07.2025, обеденный зал White Hall, Москва, Total black",
    "2/18 Треки для выездной регистрации / церемонии\nПример: Мы любим фильм «Сумерки», можем включить музыку оттуда",
    "3/18 Песня для выхода жениха и невесты\nПример: Жених выходит под Eminem – Slim Shady (с 0:38)",
    "4/18 Песня для финала церемонии\nПример: Нас объявляют мужем и женой — включается «Бьютифул Бойс – Такая нежная любовь»",
    "5/18 Песня, под которую вы заходите в зал и вас встречают гости\nПример: Gimme Gimme Gimme a Man After Midnight / XOLIDAYBOY – Пожары",
    "6/18 Песня для первого танца\nПримечание: версий песен много, лучше оставьте ссылку или отправьте в лс файл",
    "7/18 Песня на вынос торта\nПример: Coldplay - paradise",
    "8/18 Танец жениха с мамой / невесты с папой",
    "9/18 Треки, которые связывают вас с гостями\nПояснение: с подругой Аленой мы как-то ходили по барам и везде играл 'патимейкер' и так мы решили, что это наш трек на века",
    "10/18 Ваш свадебный плейлист\nПояснение: это не'Мне нравится'на яндексе, а плейлист для свадьбы. Желательно ссылка на Яндекс/Вк, но можно и текстом",
    "11/18 Играть строго по плейлисту или просто ориентироваться, как референс?",
    "12/18 Стоп-лист ❌🎵 (что не должно играть)",
    "13/18 Топ-7 обязательных треков 🎶",
    "14/18 Исполнители / группы, которые вам нравятся",
    "15/18 Опишите вайб вашей свадьбы через трек",
    "16/18 Трек, под который закрываем вечер 🔥",
    "17/18 Важные пометки / мем про вас 😄/ Instagram (кстати, подписывайтесь @Djdanyafedorov))))",
    "18/18 Ваш Telegram для связи"
]

# ===== СОСТОЯНИЯ =====
class Form(StatesGroup):
    waiting_for_start = State()
    filling = State()

# ===== КЛАВИАТУРЫ =====
def start_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="Летс гооооооу")]],
        resize_keyboard=True,
    )

def navigation_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="⬅️ Назад"), KeyboardButton(text="➡️ Далее")],
        ],
        resize_keyboard=True,
    )

def finish_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📩 Отправить анкету")]],
        resize_keyboard=True,
    )

# ===== ХЭНДЛЕРЫ =====
@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await message.answer("Привет! 👋 Я бот Дани и помогу составить музыкальную анкету для вашей свадьбы 💒", reply_markup=start_keyboard())
    await message.answer("В анкете 18 вопросов. Можно писать ответы в несколько сообщений ✍️")
    await message.answer("Когда будете готовы — нажмите кнопку «Летс гооооооу» 👇")
    await state.set_state(Form.waiting_for_start)

@dp.message(Form.waiting_for_start, F.text.lower() == "летс гооооооу")
async def start_questions(message: Message, state: FSMContext):
    await state.update_data(current_question=0, answers={})
    await message.answer(questions[0], reply_markup=navigation_keyboard())
    await state.set_state(Form.filling)

@dp.message(Form.filling, F.text.in_(["➡️ Далее", "⬅️ Назад"]))
async def navigate(message: Message, state: FSMContext):
    data = await state.get_data()
    current = data.get("current_question", 0)
    answers = data.get("answers", {})

    if message.text == "➡️ Далее":
        if current < len(questions) - 1:
            current += 1
        else:
            await message.answer("Вы ответили на все вопросы 🎉", reply_markup=finish_keyboard())
            await state.update_data(current_question=current)
            return
    elif message.text == "⬅️ Назад":
        if current > 0:
            current -= 1

    await state.update_data(current_question=current, answers=answers)
    await message.answer(questions[current], reply_markup=navigation_keyboard())

@dp.message(Form.filling, F.text == "📩 Отправить анкету")
async def finish_form(message: Message, state: FSMContext):
    data = await state.get_data()
    answers = data.get("answers", {})
    
    # Создаем временный файл
    filename = f"анкета_{message.from_user.id}.docx"
    filepath = f"/tmp/{filename}"

    # создаём docx
    doc = Document()
    doc.add_heading("Анкета молодожёнов", level=1)
    for i, q in enumerate(questions):
        doc.add_paragraph(f"{i + 1}. {q}")
        doc.add_paragraph(answers.get(i, "—"))
        doc.add_paragraph()
    doc.save(filepath)

    # Отправляем пользователю
    await message.answer_document(FSInputFile(filepath))
    # Отправляем админу
    await bot.send_document(ADMIN_ID, FSInputFile(filepath), caption="📄 Новая анкета!")

    await message.answer("Спасибо! 💌 Анкета отправлена.", reply_markup=ReplyKeyboardRemove())
    await state.clear()

    # Удаляем временный файл
    if os.path.exists(filepath):
        os.remove(filepath)

@dp.message(Form.filling)
async def collect_answers(message: Message, state: FSMContext):
    data = await state.get_data()
    current = data.get("current_question", 0)
    answers = data.get("answers", {})
    existing = answers.get(current, "")
    answers[current] = (existing + "\n" + message.text).strip()
    await state.update_data(answers=answers)

# ===== ЗАПУСК БОТА В ОТДЕЛЬНОМ ПОТОКЕ =====
def run_bot():
    """Запускает бота в отдельном потоке"""
    print("🤖 Запускаем бота...")
    async def start():
        try:
            await dp.start_polling(bot)
        except Exception as e:
            print(f"❌ Ошибка бота: {e}")

# Запускаем бота при старте
print("🚀 Инициализация бота...")
bot_thread = threading.Thread(target=run_bot, daemon=True)
bot_thread.start()

@app.route('/')
def home():
    return "🤖 Свадебный бот работает! Используйте Telegram: @Djdanyafedorov"

@app.route('/health')
def health():
    return "✅ OK"

# Запуск Flask сервера
if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    print(f"🚀 Запускаем сервер на порту {port}")
    app.run(host='0.0.0.0', port=port)