import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters.command import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from datetime import datetime, timedelta
from config_reader import config
from storage import update_user_topic, add_user_topic, get_user_topics

# Включаем логирование
logging.basicConfig(level=logging.INFO)

# Объект бота
bot = Bot(token=config.bot_token.get_secret_value(),
          default=DefaultBotProperties(
    parse_mode=ParseMode.HTML))

# Диспетчер
dp = Dispatcher()

# Меню бота
def get_main_menu():
    builder = ReplyKeyboardBuilder()
    
    builder.button(text='➕ Добавить тему')
    builder.button(text='🗑 Удалить тему')
    builder.button(text='🔄 Повторение')
    builder.button(text='📚 Статистика')
    builder.adjust(2, 2)
    return builder.as_markup(resize_keyboard=True)

# Группировка состояний
class TopicStates(StatesGroup):
    waiting_for_topic = State()
    waiting_del_topic = State()

# Хэндлер на команду /start
@dp.message(Command('start'))
async def cmd_start(message: types.Message):

    user = message.from_user.first_name
    emojy = u"\U0001F916"
    await message.answer(f"Приветствую, {user}.\nЯ <b>бот-напоминалка</b> {emojy}\nБуду напоминать тебе о темах, которые нужно повторить.\n\n", reply_markup=get_main_menu())


@dp.message(F.text == '➕ Добавить тему')  # обработчик добавления темы
async def add_topic(message: types.Message, state: FSMContext):
    await message.answer('Напиши название темы для добавления: ')
    await state.set_state(TopicStates.waiting_for_topic)


@dp.message(F.text == '🗑 Удалить тему')  # обработчик удаления темы
async def del_topic(message: types.Message, state: FSMContext):
    await message.answer('Введи тему для удаления: ')
    await state.set_state(TopicStates.waiting_del_topic)


# Ожидание ввода и запись темы в список
@dp.message(TopicStates.waiting_for_topic)
async def process_add_topic(message: types.Message, state: FSMContext):
    topic_text = message.text.strip()
    if not topic_text:
        await message.answer('Название темы не может быть пустым, попробуй ещё раз: ')
        return

    user_id = message.from_user.id

    topic_data = {
        'text': topic_text,
        'added_date': datetime.now().isoformat(),
        'next_review': datetime.now().isoformat(),  # сразу доступна для повторения
        'interval_days': 1,
        'reviews': 0
    }

    add_user_topic(user_id, topic_data)
    await message.answer(f'Добавлена тема: <b>{topic_text}</b>')
    await state.clear()  # выход из состояния


# Ожидание ввода и удаление темы из списка
@dp.message(TopicStates.waiting_del_topic)
async def process_del_topic(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    user_topics = get_user_topics(user_id)
    if not user_topics:
        await message.answer('У вас нет тем для удаления!')
        await state.clear()

    topic_to_delete = message.text.strip()

    for i in range(len(user_topics)):
        topic = user_topics[i]['text']
        if topic == topic_to_delete:
            user_topics.pop(i)
            update_user_topic(user_id, user_topics)
            await message.answer(f"Тема: <b>{topic_to_delete}</b> удалена!")
            await state.clear()
            break
    else:
        await message.answer(f'Темы: <b>{topic_to_delete}<b> в списке нет!')
        return


@dp.message(F.text == '🔄 Повторение')  # обработчик для вывода списка тем
async def repeate_topics(message: types.Message):
    user_id = message.from_user.id
    user_topics = get_user_topics(user_id)
    if not user_topics:
        await message.answer('У вас нет тем для повторения! Добавь через /add')
        return

    # Находим темы, которые нужно повторить сегодня
    today = datetime.now().date()
    due_topics = []

    for i, topic_data in enumerate(user_topics, 0):
        next_review = datetime.fromisoformat(topic_data['next_review']).date()

        if today >= next_review:
            due_topics.append((i, topic_data))

    if not due_topics:
        await message.answer('Сегодня у вас нет тем для повторения! 🎉')
        return

    for index, topic_data in due_topics:
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="😰 Сложно", callback_data=f"reviewed_{index}_1"),
                InlineKeyboardButton(
                    text="😐 Нормально", callback_data=f"reviewed_{index}_2"),
                InlineKeyboardButton(
                    text="😊 Легко", callback_data=f"reviewed_{index}_3")
            ]
        ])

        await message.answer(
            f"**Тема для повторения:**\n<b>{topic_data['text']}</b>\n\n"
            f"Повторений: {topic_data['reviews']}\n"
            f"Интервал: {topic_data['interval_days']} дн.",
            reply_markup=keyboard
        )

# Обработчик нажатия кнопки "Повторил"
@dp.callback_query(F.data.startswith('reviewed_'))
async def process_review(callback: types.CallbackQuery):
    def get_next_inteval(reviews, difficalty):
        if reviews == 0:
            return 1  # первое повторение - завтра
        elif reviews == 1:
            return 3 if difficalty <= 2 else 7  # Легко=неделя, сложно=3 дня
        else:
            base_interval = [1, 3, 7, 16, 35][min(reviews-1, 4)]
            if difficalty == 1:  # сложно
                return max(1, base_interval // 2)
            elif difficalty == 2:  # нормально
                return base_interval
            else:  # легко
                return base_interval * 2

    # Достаём индекс темы из callback_data
    parts = callback.data.split('_')
    topic_index = int(parts[1])
    difficalty = int(parts[2])

    user_id = callback.from_user.id
    user_topics = get_user_topics(user_id)
    # Проверяем, что такая тема существует
    if user_topics and topic_index < len(user_topics):
        topic_data = user_topics[topic_index]  # Получаем тему из списка

        # Рассчитываем новый интервал
        interval = get_next_inteval(topic_data['reviews'], difficalty)
        topic_data['interval_days'] = interval

        topic_data['reviews'] += 1  # Увеличиваем счётчик количкства повторений

        # Получаем новую дату повторения
        next_date = datetime.now() + \
            timedelta(days=topic_data['interval_days'])
        topic_data['next_review'] = next_date.isoformat()

        difficalty_text = ['', 'сложно', 'нормально', 'легко'][difficalty]

        update_user_topic(user_id, user_topics)
        # Редактируем оригинальное сообщение, показываем новую дату повторения
        await callback.message.edit_text(
            f"✅ Тема <b>{topic_data['text']}</b> отмечена как <b>{difficalty_text}</b>.\n"
            f"Следующее повторение <b>{next_date.strftime('%d.%m.%Y')}</b>\n"
            f"через {interval} дней"
        )

    await callback.answer()  # Отвечаем callback-запросу, чтобы Telegram убрал "часики"


@dp.message(F.text == '📚 Статистика')
async def stats_repeate(message: types.Message):
    user_id = message.from_user.id
    user_topics = get_user_topics(user_id)

    total = len(user_topics)
    total_reviews = 0
    today_due = ''

    today = datetime.now().date()

    for topic in user_topics:
        total_reviews += topic['reviews']
        next_review = datetime.fromisoformat(topic['next_review']).date()

        if today >= next_review:
            today_due += topic['text'] + ', '

    bar_chart = u"\U0001F4CA"
    books = u"\U0001F4DA"
    circle_arrows = u"\U0001F504"
    calendar = u"\U0001F4C5"
    stats_text = (
        f"{bar_chart} <b>**Твоя статистика:**</b>\n\n"
        f"{books} Всего тем: {total}\n"
        f"{circle_arrows} Всего повторений: {total_reviews}\n"
        f"{calendar} Сегодня к повторению: {'нет тем'if not today_due else today_due.strip(', ')}\n"
    )

    await message.answer(stats_text)


@dp.message()
async def any_text(message: types.Message):
    await message.reply('Страшно, очень страшно...\nЕсли бы мы знали что это такое...\nНо мы не знаем, что это такое 😱')


# Запуск поллинга новых апдейтов
async def main():
    await dp.start_polling(bot)

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print('Бот остановлен')
