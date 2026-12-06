from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton


def admin_genres_kb(genres):
    kb = InlineKeyboardMarkup(row_width=2)
    buttons = [
        InlineKeyboardButton(genre['name'], callback_data=f'admin_genre:{genre["id"]}')
        for genre in genres
    ]
    kb.add(*buttons)
    kb.row(InlineKeyboardButton('Добавить жанр', callback_data='admin_genre_add'))
    return kb


def admin_genre_actions_kb(genre_id):
    kb = InlineKeyboardMarkup()
    kb.row(
        InlineKeyboardButton('Переименовать', callback_data=f'admin_genre_rename:{genre_id}'),
        InlineKeyboardButton('Удалить', callback_data=f'admin_genre_delete:{genre_id}' ),
    )
    kb.row(InlineKeyboardButton('К списку жанров', callback_data='admin_genres'))
    return kb


def admin_books_kb(books, page, pages):
    kb = InlineKeyboardMarkup()
    for book in books:
        kb.row(InlineKeyboardButton(
            f'{book["title"]} — {book["author"]}',
            callback_data=f'admin_book:{book["id"]}',
        ))

    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton('Назад', callback_data=f'admin_books:{page - 1}'))
    if page < pages - 1:
        nav.append(InlineKeyboardButton('Вперёд', callback_data=f'admin_books:{page + 1}'))
    if nav:
        kb.add(*nav)

    kb.row(InlineKeyboardButton('Добавить книгу', callback_data='admin_book_add'))
    return kb


def book_genre_select_kb(genres):
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(*[
        InlineKeyboardButton(genre['name'], callback_data=f'book_genre:{genre["id"]}')
        for genre in genres
    ])
    return kb


def skip_cover_kb():
    kb = InlineKeyboardMarkup()
    kb.row(InlineKeyboardButton('Пропустить', callback_data='book_skip_cover'))
    return kb