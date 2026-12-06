from telebot.types import ReplyKeyboardMarkup, KeyboardButton
from settings import ADMIN_IDS

def user_menu():
    kb = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(
        KeyboardButton('Жанры'),
        KeyboardButton('Поиск'),
        KeyboardButton('Мои книги'),
        KeyboardButton('Помощь'),
    )
    return kb

def admin_menu():
    kb = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(
        KeyboardButton('Жанры'),
        KeyboardButton('Книги'),
        KeyboardButton('Читатели'),
        KeyboardButton('Выдачи'),
        KeyboardButton('Рассылка'),
        KeyboardButton('Статистика'),
    )
    return kb

def main_menu(user_id):
    if user_id in ADMIN_IDS:
        return admin_menu()
    return user_menu()


MENU_BUTTONS = {'Жанры', 'Книги', 'Читатели', 'Выдачи', 'Рассылка', 'Статистика', 'Поиск', 'Мои книги', 'Помощь'}

def not_menu(message):
    return message.text not in MENU_BUTTONS