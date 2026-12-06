from html import escape

from telebot.types import Message, CallbackQuery
from telebot.states.sync import StateContext
from telebot.util import content_type_media

import db
from data.loader import bot
from data.states import BookAddStates
from keyboards.inline import admin_books_kb, book_genre_select_kb, skip_cover_kb
from keyboards.reply import not_menu, admin_menu
from utils import PAGE_SIZE, check_text, check_int, current_year, pages_count, send_book_card

TITLE_MAX_LEN = 100
AUTHOR_MAX_LEN = 100
MAX_COPIES = 1000
MIN_YEAR = 1000


def books_page(page):
    total = db.count_books()
    pages = pages_count(total)
    page = min(max(page, 0), pages - 1)

    books = db.get_books_page(PAGE_SIZE, page * PAGE_SIZE)
    if total == 0:
        text = 'Книг пока нет. Добавьте первую.'
    else:
        text = f'Книги ({total}). Страница {page + 1} из {pages}:'
    return text, admin_books_kb(books, page, pages)


@bot.message_handler(func=lambda message: message.text == 'Книги', is_admin=True)
def admin_books(message: Message, state: StateContext):
    state.delete()
    text, kb = books_page(0)
    bot.send_message(message.chat.id, text, reply_markup=kb)


@bot.callback_query_handler(func=lambda call: call.data.startswith('admin_books:'), is_admin=True)
def admin_books_page(call: CallbackQuery):
    bot.answer_callback_query(call.id)
    page = int(call.data.split(':')[1])
    text, kb = books_page(page)
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=kb)


@bot.callback_query_handler(func=lambda call: call.data.startswith('admin_book:'), is_admin=True)
def admin_book_card(call: CallbackQuery):
    book_id = int(call.data.split(':')[1])
    book = db.get_book(book_id)

    if book is None:
        bot.answer_callback_query(call.id, 'Книга не найдена, возможно, её уже удалили.', show_alert=True)
        return

    bot.answer_callback_query(call.id)
    send_book_card(call.message.chat.id, book)


@bot.callback_query_handler(func=lambda call: call.data == 'admin_book_add', is_admin=True)
def book_add_start(call: CallbackQuery, state: StateContext):
    if not db.get_genres():
        bot.answer_callback_query(call.id, 'Сначала добавьте хотя бы один жанр.', show_alert=True)
        return

    bot.answer_callback_query(call.id)
    state.set(BookAddStates.title)
    bot.send_message(call.message.chat.id, 'Шаг 1/6. Введите название книги.\nДля отмены - /cancel')



@bot.message_handler(state=BookAddStates.title, is_admin=True, func=not_menu, content_types=content_type_media)
def book_add_title(message: Message, state: StateContext):
    title, error = check_text(message.text, TITLE_MAX_LEN)
    if error:
        bot.send_message(message.chat.id, f'{error}\nВведите название ещё раз или /cancel')
        return

    state.add_data(title=title)
    state.set(BookAddStates.author)
    bot.send_message(message.chat.id, 'Шаг 2/6. Введите автора.')



@bot.message_handler(state=BookAddStates.author, is_admin=True, func=not_menu, content_types=content_type_media)
def book_add_author(message: Message, state: StateContext):
    author, error = check_text(message.text, AUTHOR_MAX_LEN)
    if error:
        bot.send_message(message.chat.id, f'{error}\nВведите автора ещё раз или /cancel')
        return

    state.add_data(author=author)
    state.set(BookAddStates.year)
    bot.send_message(message.chat.id, f'Шаг 3/6. Введите год издания ({MIN_YEAR}–{current_year()}).')


@bot.message_handler(state=BookAddStates.year, is_admin=True, func=not_menu, content_types=content_type_media)
def book_add_year(message: Message, state: StateContext):
    year, error = check_int(message.text, MIN_YEAR, current_year())
    if error:
        bot.send_message(message.chat.id, f'{error}\nВведите год ещё раз или /cancel')
        return

    state.add_data(year=year)
    state.set(BookAddStates.copies)
    bot.send_message(message.chat.id, f'Шаг 4/6. Сколько экземпляров? (1–{MAX_COPIES})')


@bot.message_handler(state=BookAddStates.copies, is_admin=True, func=not_menu, content_types=content_type_media)
def book_add_copies(message: Message, state: StateContext):
    copies, error = check_int(message.text, 1, MAX_COPIES)
    if error:
        bot.send_message(message.chat.id, f'{error}\nВведите количество ещё раз или /cancel')
        return

    genres = db.get_genres()
    if not genres:
        state.delete()
        bot.send_message(message.chat.id, 'Все жанры удалены. Добавьте жанр и начните заново.')
        return

    state.add_data(copies=copies)
    state.set(BookAddStates.genre)
    bot.send_message(message.chat.id, 'Шаг 5/6. Выберите жанр:', reply_markup=book_genre_select_kb(genres))



@bot.callback_query_handler(func=lambda call: call.data.startswith('book_genre:'),
                            state=BookAddStates.genre, is_admin=True)
def book_genre(call: CallbackQuery, state: StateContext):
    genre_id = int(call.data.split(':')[1])
    genre = db.get_genre(genre_id)

    if genre is None:
        bot.answer_callback_query(call.id, 'Этот жанр уже удалён, выберите другой.', show_alert=True)
        return

    bot.answer_callback_query(call.id)
    state.add_data(genre_id=genre_id)
    state.set(BookAddStates.cover)
    bot.edit_message_text(
        f'Шаг 5/6. Жанр: <b>{escape(genre["name"])}</b>',
        call.message.chat.id,
        call.message.message_id,
    )
    bot.send_message(
        call.message.chat.id,
        'Шаг 6/6. Пришлите фото обложки или нажмите «Пропустить».',
        reply_markup=skip_cover_kb(),
    )


@bot.message_handler(state=BookAddStates.genre, is_admin=True, func=not_menu, content_types=content_type_media)
def book_add_genre_text(message: Message):
    bot.send_message(message.chat.id, 'Выберите жанр кнопкой выше или /cancel')


def finish_book_add(chat_id, state, cover_file_id):
    with state.data() as data:
        title = data.get('title')
        author = data.get('author')
        year = data.get('year')
        copies = data.get('copies')
        genre_id = data.get('genre_id')

    state.delete()

    if db.get_genre(genre_id) is None:
        bot.send_message(chat_id, 'Выбранный жанр удалили, пока вы добавляли книгу. Начните заново.',
                         reply_markup=admin_menu())
        return

    book_id = db.add_book(title, author, year, genre_id, copies, cover_file_id)
    bot.send_message(chat_id, 'Книга добавлена:', reply_markup=admin_menu())
    send_book_card(chat_id, db.get_book(book_id))


@bot.message_handler(state=BookAddStates.cover, is_admin=True, content_types=['photo'])
def book_add_cover(message: Message, state: StateContext):
    cover_file_id = message.photo[-1].file_id
    finish_book_add(message.chat.id, state, cover_file_id)


@bot.callback_query_handler(func=lambda call: call.data == 'book_skip_cover',
                            state=BookAddStates.cover, is_admin=True)
def book_add_skip_cover(call: CallbackQuery, state: StateContext):
    bot.answer_callback_query(call.id)
    bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
    finish_book_add(call.message.chat.id, state, None)


@bot.message_handler(state=BookAddStates.cover, is_admin=True, func=not_menu, content_types=content_type_media)
def book_add_cover_wrong(message: Message):
    bot.send_message(message.chat.id, 'Пришлите именно фото (не файлом) или нажмите «Пропустить».')





