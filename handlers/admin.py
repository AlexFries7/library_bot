from html import escape

from telebot.types import Message, CallbackQuery
from telebot.states.sync import StateContext
from telebot.util import content_type_media

import db
from data.loader import bot
from data.states import GenreStates
from keyboards.inline import admin_genres_kb, admin_genre_actions_kb
from keyboards.reply import not_menu

GENRE_MAX_LEN = 50


def genres_text(genres):
    if not genres:
        return 'Жанров пока нет. Добавьте первый.'
    return f'Жанры ({len(genres)}). Выберите жанр или добавьте новый:'


def check_genre_name(text, exclude_id=None):
    if text is None:
        return None, 'Нужно отправить название текстом.'
    name = text.strip()
    if not name:
        return None, 'Название не может быть пустым.'
    if not any(char.isalpha() for char in name):
        return None, 'Название должно содержать хотя бы одну букву.'
    if name.startswith('/'):
        return None, 'Название не может начинаться с «/».'
    if len(name) > GENRE_MAX_LEN:
        return None, f'Название слишком длинное (максимум {GENRE_MAX_LEN} символов).'
    if db.genre_name_taken(name, exclude_id):
        return None, f'Жанр «{escape(name)}» уже существует.'
    return name, None


@bot.message_handler(func=lambda message: message.text == 'Жанры', is_admin=True)
def admin_genres(message: Message, state: StateContext):
    state.delete()
    genres = db.get_genres()
    bot.send_message(message.chat.id, genres_text(genres), reply_markup=admin_genres_kb(genres))


@bot.callback_query_handler(func=lambda call: call.data == 'admin_genres', is_admin=True)
def admin_genres_back(call: CallbackQuery):
    bot.answer_callback_query(call.id)
    genres = db.get_genres()
    bot.edit_message_text(
        genres_text(genres),
        call.message.chat.id,
        call.message.message_id,
        reply_markup=admin_genres_kb(genres),
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith('admin_genre:'), is_admin=True)
def admin_genre_card(call: CallbackQuery):
    genre_id = int(call.data.split(':')[1])
    genre = db.get_genre(genre_id)

    if genre is None:
        bot.answer_callback_query(call.id, 'Жанр не найден, возможно, его уже удалили.', show_alert=True)
        return

    bot.answer_callback_query(call.id)
    books_count = db.count_books_in_genre(genre_id)
    bot.edit_message_text(
        f'Жанр: <b>{escape(genre["name"])}</b>\nКниг в жанре: {books_count}',
        call.message.chat.id,
        call.message.message_id,
        reply_markup=admin_genre_actions_kb(genre_id),
    )


@bot.callback_query_handler(func=lambda call: call.data == 'admin_genre_add', is_admin=True)
def admin_genre_add_start(call: CallbackQuery, state: StateContext):
    bot.answer_callback_query(call.id)
    state.set(GenreStates.add_name)
    bot.send_message(call.message.chat.id, 'Введите название нового жанра.\nДля отмены - /cancel')


@bot.message_handler(state=GenreStates.add_name, is_admin=True, func=not_menu, content_types=content_type_media)
def admin_genre_add_finish(message: Message, state: StateContext):
    name, error = check_genre_name(message.text)
    if error:
        bot.send_message(message.chat.id, f'{error}\nВведите название еще раз или /cancel')
        return

    db.add_genre(name)
    state.delete()
    genres = db.get_genres()
    bot.send_message(message.chat.id, f'Жанр «{escape(name)}» добавлен.')
    bot.send_message(message.chat.id, genres_text(genres), reply_markup=admin_genres_kb(genres))


@bot.callback_query_handler(func=lambda call: call.data.startswith('admin_genre_rename:'), is_admin=True)
def admin_genre_rename_start(call: CallbackQuery, state: StateContext):
    genre_id = int(call.data.split(':')[1])
    genre = db.get_genre(genre_id)

    if genre is None:
        bot.answer_callback_query(call.id, 'Жанр не найден, возможно его удалили.', show_alert=True)
        return

    bot.answer_callback_query(call.id)
    state.set(GenreStates.rename)
    state.add_data(genre_id=genre_id)
    bot.send_message(
        call.message.chat.id,
        f'Введите новое название для жанра «{escape(genre["name"])}».\nДля отмены — /cancel',
    )


@bot.message_handler(state=GenreStates.rename, is_admin=True, func=not_menu, content_types=content_type_media)
def admin_genre_rename_finish(message: Message, state: StateContext):
    with state.data() as data:
        genre_id = data.get('genre_id')

    if db.get_genre(genre_id) is None:
        state.delete()
        bot.send_message(message.chat.id, 'Этот жанр уже удалён.')
        return

    name, error = check_genre_name(message.text, exclude_id=genre_id)
    if error:
        bot.send_message(message.chat.id, f'{error}\nВведите название ещё раз или /cancel')
        return

    db.rename_genre(genre_id, name)
    state.delete()
    bot.send_message(
        message.chat.id,
        f'Жанр переименован в «{escape(name)}».',
        reply_markup=admin_genre_actions_kb(genre_id),
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith('admin_genre_delete:'), is_admin=True)
def admin_genre_delete(call: CallbackQuery):
    genre_id = int(call.data.split(':')[1])
    genre = db.get_genre(genre_id)

    if genre is None:
        bot.answer_callback_query(call.id, 'Жанр не найден, возможно, его уже удалили.', show_alert=True)
        return

    books_count = db.count_books_in_genre(genre_id)
    if books_count > 0:
        bot.answer_callback_query(
            call.id,
            f'Нельзя удалить: в жанре {books_count} книг(и). Сначала удалите или перенесите их.',
            show_alert=True,
        )
        return

    db.delete_genre(genre_id)
    bot.answer_callback_query(call.id, 'Жанр удалён')
    genres = db.get_genres()
    bot.edit_message_text(
        f'🗑 Жанр «{escape(genre["name"])}» удалён.\n\n{genres_text(genres)}',
        call.message.chat.id,
        call.message.message_id,
        reply_markup=admin_genres_kb(genres),
    )











