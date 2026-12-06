from datetime import date, timedelta
from html import escape

from data.loader import bot

PAGE_SIZE = 5
LOAN_DAYS = 14
MAX_BOOKS = 3
EXTEND_DAYS = 7


def check_text(text, max_len):
    if text is None:
        return None, 'Нужно отправить текст.'
    value = text.strip()
    if not value:
        return None, 'Поле не может быть пустым.'
    if not any(char.isalpha() for char in value):
        return None, 'Текст должен содержать хотя бы одну букву.'
    if value.startswith('/'):
        return None, 'Текст не может начинаться с «/».'
    if len(value) > max_len:
        return None, f'Слишком длинно (максимум {max_len} символов).'
    return value, None


def check_int(text, min_value, max_value):
    if text is None:
        return None, 'Нужно отправить число.'
    try:
        number = int(text.strip())
    except ValueError:
        return None, 'Нужно целое число, например 12.'
    if not min_value <= number <= max_value:
        return None, f'Число должно быть от {min_value} до {max_value}.'
    return number, None


def current_year():
    return date.today().year


def pages_count(total):
    return max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)


def book_card_text(book):
    return(
        f'Название: <b>{escape(book["title"])}</b>\n'
        f'Автор: {escape(book["author"])}\n'
        f'Год: {book["year"]}\n'
        f'Жанр: {escape(book["genre_name"])}\n'
        f'Свободно: {book["available_copies"]} из {book["total_copies"]}'
    )


def send_book_card(chat_id, book, reply_markup=None):
    text = book_card_text(book)
    if book['cover_file_id']:
        bot.send_photo(chat_id, book['cover_file_id'], caption=text, reply_markup=reply_markup)
    else:
        bot.send_message(chat_id, text, reply_markup=reply_markup)


def due_date_from_today():
    return (date.today() + timedelta(days=LOAN_DAYS)).isoformat()

def format_date(iso_date):
    return date.fromisoformat(iso_date).strftime('%d.%m.%Y')

def today_iso():
    return date.today().isoformat()


def extended_due_date(iso_date):
    return (date.fromisoformat(iso_date) + timedelta(days=EXTEND_DAYS)).isoformat()

def is_overdue(iso_date):
    return iso_date < today_iso()

def days_overdue(iso_date):
    return (date.today() - date.fromisoformat(iso_date)).days