from html import escape

from telebot.types import Message, CallbackQuery
from telebot.states.sync import StateContext
from telebot.util import content_type_media

import db
from data.loader import bot
from data.states import SearchStates
from keyboards.inline import user_genres_kb, user_genre_books_kb, take_book_kb, my_book_kb
from keyboards.reply import not_menu
from utils import (
    PAGE_SIZE, LOAN_DAYS, MAX_BOOKS, EXTEND_DAYS, pages_count, send_book_card, today_iso,
    due_date_from_today, format_date, extended_due_date, is_overdue, days_overdue, check_text,
)

SEARCH_MAX_LEN = 100
SEARCH_LIMIT = 10


def genres_message():
    genres = db.get_genres_with_counts()
    if not genres:
        return 'Жанров пока нет. Загляните позже.', None
    return 'Выберите жанр:', user_genres_kb(genres)

@bot.message_handler(func=lambda message: message.text == 'Жанры', is_admin=False)
def user_genres(message: Message, state: StateContext):
    state.delete()
    text, kb = genres_message()
    bot.send_message(message.chat.id, text, reply_markup=kb)

@bot.callback_query_handler(func=lambda call: call.data == 'user_genres', is_admin=False)
def user_genres_back(call: CallbackQuery):
    bot.answer_callback_query(call.id)
    text, kb = genres_message()
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=kb)

@bot.callback_query_handler(func=lambda call: call.data.startswith('user_genre:'), is_admin=False)
def user_genre_books(call: CallbackQuery):
    _, genre_id, page = call.data.split(':')
    genre_id, page = int(genre_id), int(page)

    genre = db.get_genre(genre_id)
    if genre is None:
        bot.answer_callback_query(call.id, 'Этот жанр уже удалён.', show_alert=True)
        return

    total = db.count_books_in_genre(genre_id)
    if total == 0:
        bot.answer_callback_query(call.id, 'В этом жанре пока нет книг.', show_alert=True)
        return

    bot.answer_callback_query(call.id)
    pages = pages_count(total)
    page = min(max(page, 0), pages - 1)
    books = db.get_genre_books_page(genre_id, PAGE_SIZE, page * PAGE_SIZE)

    bot.edit_message_text(
        f'Жанр «{escape(genre["name"])}», книг: {total}. Страница {page + 1} из {pages}:',
        call.message.chat.id,
        call.message.message_id,
        reply_markup=user_genre_books_kb(books, genre_id, page, pages),
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith('user_book:'), is_admin=False)
def user_book_card(call: CallbackQuery):
    book_id = int(call.data.split(':')[1])
    book = db.get_book(book_id)

    if book is None:
        bot.answer_callback_query(call.id, 'Книга не найдена, возможно, её уже убрали из каталога.',
                                  show_alert=True)
        return

    bot.answer_callback_query(call.id)
    send_book_card(call.message.chat.id, book, take_book_kb(book_id))


@bot.callback_query_handler(func=lambda call: call.data.startswith('take:'), is_admin=False)
def user_take_book(call: CallbackQuery):
    book_id = int(call.data.split(':')[1])

    user_id = db.get_user_id(call.from_user.id)
    if user_id is None:
        bot.answer_callback_query(call.id, 'Сначала нажмите /start', show_alert=True)
        return

    book = db.get_book(book_id)
    if book is None:
        bot.answer_callback_query(call.id, 'Книга не найдена, возможно, её уже убрали из каталога.',
                                  show_alert=True)
        return

    loan = db.get_active_loan(user_id, book_id)
    if loan is not None:
        bot.answer_callback_query(call.id, f'Эта книга уже у вас. Вернуть до {format_date(loan["due_date"])}.',
                                  show_alert=True)
        return

    if db.count_user_loans(user_id) >= MAX_BOOKS:
        bot.answer_callback_query(
            call.id, f'У вас уже {MAX_BOOKS} книги — это максимум. Сначала верните одну из них.',
            show_alert=True)
        return

    if book['available_copies'] == 0:
        bot.answer_callback_query(
            call.id, 'Свободных экземпляров нет — все на руках у других читателей.', show_alert=True)
        return

    due_date = due_date_from_today()
    if not db.take_book(user_id, book_id, today_iso(), due_date):
        bot.answer_callback_query(call.id, 'Свободных экземпляров нет — книгу только что взяли.',
                                  show_alert=True)
        return

    bot.answer_callback_query(call.id, 'Книга ваша!')
    bot.send_message(
        call.message.chat.id,
        f'Вы взяли «{escape(book["title"])}» на {LOAN_DAYS} дней.\n'
        f'Вернуть до <b>{format_date(due_date)}</b>.',
    )


def loan_text(loan):
    text = f'<b>{escape(loan["title"])}</b> — {escape(loan["author"])}\n'
    text += f'Вернуть до: {format_date(loan["due_date"])}'
    if loan['extended']:
        text += ' (продлена)'
    if is_overdue(loan['due_date']):
        text += f'\n<b>Просрочена</b> на {days_overdue(loan["due_date"])} дн.'
    return text

def can_extend(loan):
    return not loan['extended'] and not is_overdue(loan['due_date'])


@bot.message_handler(func=lambda message: message.text == 'Мои книги', is_admin=False)
def my_books(message: Message, state: StateContext):
    state.delete()
    user_id = db.get_user_id(message.from_user.id)
    loans = db.get_user_loans(user_id) if user_id else []

    if not loans:
        bot.send_message(message.chat.id, 'У вас нет взятых книг. Выберите книгу в разделе «Жанры».')
        return

    bot.send_message(message.chat.id, f'Ваши книги ({len(loans)} из {MAX_BOOKS}):')
    for loan in loans:
        bot.send_message(message.chat.id, loan_text(loan),
                         reply_markup=my_book_kb(loan['id'], can_extend(loan)))


def get_my_active_loan(call, loan_id):
    loan = db.get_loan(loan_id)
    user_id = db.get_user_id(call.from_user.id)
    if loan is None or loan['user_id'] != user_id or loan['returned_at'] is not None:
        bot.answer_callback_query(call.id, 'Эта книга уже возвращена.', show_alert=True)
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
        return None
    return loan


@bot.callback_query_handler(func=lambda call: call.data.startswith('return:'), is_admin=False)
def return_book(call: CallbackQuery):
    loan_id = int(call.data.split(':')[1])
    loan = get_my_active_loan(call, loan_id)
    if loan is None:
        return

    if not db.return_book(loan_id, today_iso()):
        bot.answer_callback_query(call.id, 'Эта книга уже возвращена.', show_alert=True)
        return

    bot.answer_callback_query(call.id, 'Книга возвращена')
    bot.edit_message_text(
        f'«{escape(loan["title"])}» возвращена. Спасибо!',
        call.message.chat.id,
        call.message.message_id,
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith('extend:'), is_admin=False)
def extend_book(call: CallbackQuery):
    loan_id = int(call.data.split(':')[1])
    loan = get_my_active_loan(call, loan_id)
    if loan is None:
        return

    if loan['extended']:
        bot.answer_callback_query(call.id, 'Эту книгу уже продлевали. Продлить можно только один раз.',
                                  show_alert=True)
        return
    if is_overdue(loan['due_date']):
        bot.answer_callback_query(call.id, 'Просроченную книгу продлить нельзя. Пожалуйста, верните её.',
                                  show_alert=True)
        return

    new_due_date = extended_due_date(loan['due_date'])
    if not db.extend_loan(loan_id, new_due_date):
        bot.answer_callback_query(call.id, 'Не удалось продлить: книгу уже продлили или вернули.',
                                  show_alert=True)
        return

    bot.answer_callback_query(call.id, f'Продлено на {EXTEND_DAYS} дней')
    bot.edit_message_text(
        loan_text(db.get_loan(loan_id)),
        call.message.chat.id,
        call.message.message_id,
        reply_markup=my_book_kb(loan_id, can_extend=False),
    )


@bot.message_handler(func=lambda message: message.text == 'Поиск', is_admin=False)
def search_start(message: Message, state: StateContext):
    state.set(SearchStates.query)
    bot.send_message(message.chat.id,
                     'Введите название книги или автора — можно часть слова, например «толст».\n'
                     'Для отмены — /cancel')


@bot.message_handler(state=SearchStates.query, is_admin=False, func=not_menu, content_types=content_type_media)
def search_query(message: Message, state: StateContext):
    query, error = check_text(message.text, SEARCH_MAX_LEN)
    if error:
        bot.send_message(message.chat.id, f'{error}\nВведите запрос ещё раз или /cancel')
        return

    state.delete()
    books = db.search_books(query)
    if not books:
        bot.send_message(message.chat.id, f'По запросу «{escape(query)}» ничего не найдено.')
        return

    found = f'Найдено книг: {len(books)}'
    if len(books) > SEARCH_LIMIT:
        found += f'. Показаны первые {SEARCH_LIMIT} — уточните запрос'
    bot.send_message(message.chat.id, found + ':')

    for book in books[:SEARCH_LIMIT]:
        send_book_card(message.chat.id, book, take_book_kb(book['id']))



@bot.message_handler(func=lambda message: message.text == 'Помощь', is_admin=False)
def help_message(message: Message, state: StateContext):
    state.delete()
    bot.send_message(
        message.chat.id,
        '<b>Правила библиотеки</b>\n\n'
        f'• Книга выдаётся на <b>{LOAN_DAYS} дней</b>.\n'
        f'• Одновременно можно держать не более <b>{MAX_BOOKS} книг</b>.\n'
        f'• Книгу можно один раз продлить на {EXTEND_DAYS} дней, если она ещё не просрочена.\n'
        '• Просроченные книги отмечены в разделе «Мои книги» — верните их как можно скорее.\n\n'
        '<b>Как пользоваться</b>\n'
        '«Жанры» — каталог книг по жанрам\n'
        '«Поиск» — найти книгу по названию или автору\n'
        '«Мои книги» — ваши книги: вернуть или продлить\n'
        '/cancel — отменить ввод',
    )