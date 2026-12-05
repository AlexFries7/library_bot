from telebot.types import Message
from data.loader import bot

@bot.message_handler(commands=['start'], is_admin=True)
def test_admin(message: Message):
    bot.send_message(message.chat.id, f'Каркас работает. Вы <b>админ</b>, ID: {message.from_user.id}')

@bot.message_handler(commands=['start'], is_admin=False)
def test_admin(message: Message):
    bot.send_message(message.chat.id, f'Каркас работает. Вы <b>читатель</b>, ID: {message.from_user.id}')