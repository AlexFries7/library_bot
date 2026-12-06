from html import escape

from telebot.types import Message, CallbackQuery
from telebot.states.sync import StateContext

import db
from data.loader import bot
from keyboards.inline import user_genres_kb, user_genre_books_kb, take_book_kb
from utils import (
    PAGE_SIZE, LOAN_DAYS, MAX_BOOKS, pages_count, send_book_card, today_iso, due_date_from_today, format_date,
)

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
    _, genre_id, page = call.data.split(':')  # 'user_genre:3:1' -> жанр 3, страница 1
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