from html import escape

from telebot.types import Message
from telebot.states.sync import StateContext

from data.loader import bot
from db import register_user
from settings import ADMIN_IDS
from keyboards.reply import main_menu

@bot.message_handler(commands=['start'])
def start(message: Message, state: StateContext):
    state.delete()

    user = message.from_user
    first_name = user.first_name or 'читатель'
    register_user(user.id, first_name, user.username)

    name = escape(first_name)
    if user.id in ADMIN_IDS:
        text = f'Здравствуйте, <b>{name}</b>! Вы вошли как администратор.'
    else:
        text = f'Здравствуйте, <b>{name}</b>! Добро пожаловать в библиотеку!'

    bot.send_message(message.chat.id, text, reply_markup=main_menu(user.id))


@bot.message_handler(commands=['cancel'], state='*')
def cancel(message: Message, state: StateContext):
    state.delete()
    bot.send_message(
        message.chat.id,
        'Действие отменено.',
        reply_markup=main_menu(message.from_user.id),
    )


@bot.message_handler(commands=['cancel'])
def cancel_nothing(message: Message):
    bot.send_message(
        message.chat.id,
        'Сейчас нечего отменять.',
        reply_markup=main_menu(message.from_user.id),
    )