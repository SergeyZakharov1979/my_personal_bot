import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.filters.command import Command
from datetime import datetime
from config_reader import config
# Включаем логирование
logging.basicConfig(level=logging.INFO)

# Объект бота
bot = Bot(token=config.bot_token.get_secret_value())

# Диспетчер
dp = Dispatcher()

# Передаём значение, когда бот запущен
dp['started_at'] = datetime.now().strftime('%d.%m.%Y %H:%M')


# Запуск поллинга новых апдейтов
async def main():
    # передаём список как доп. параметр
    await dp.start_polling(bot, my_list=[1, 2, 3])

# Хэндлер на команду /start
@dp.message(Command('start'))
async def cmd_start(message: types.Message):
    await message.answer('Hello!')

# Хэндлер на команду /test1
@dp.message(Command('test1'))
async def cmd_test1(message: types.Message):
    await message.reply('Test1')

# Хэндлер на команду /test2
@dp.message(Command('test2'))
async def cmd_test2(message: types.Message):
    await message.reply('Test2')

@dp.message(Command('answer'))
async def cmd_asw(message: types.Message):
    await message.answer('This is simple answer')


@dp.message(Command('reply'))
async def cmd_rpl(message: types.Message):
    await message.reply('This is answer with answer')


@dp.message(Command('dice'))
async def cmd_dice(message: types.Message):
    await message.reply_dice(emoji='🎲')

@dp.message(Command('add_to_list'))
async def cmd_add_to_list(message: types.Message, my_list: list[int]):
    my_list.append(7)
    await message.answer('Added number 7')

@dp.message(Command('show_list'))
async def cmd_show_list(message: types.Message, my_list: list[int]):
    await message.answer(f'Your list: {my_list}')

@dp.message(Command('info'))
async def cmd_info(message: types.Message, started_at: str):
    await message.answer(f'Bot starting {started_at}')


if __name__ == '__main__':
    asyncio.run(main())
