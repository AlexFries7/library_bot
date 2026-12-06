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


def admin_book_actions_kb(book_id):
    kb = InlineKeyboardMarkup()
    kb.row(
        InlineKeyboardButton('Изменить', callback_data=f'admin_book_edit:{book_id}'),
        InlineKeyboardButton('Удалить', callback_data=f'admin_book_del:{book_id}')
    )
    return kb


def admin_book_fields_kb(book_id):
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton('Название', callback_data=f'admin_book_field:{book_id}:title'),
        InlineKeyboardButton('Автор', callback_data=f'admin_book_field:{book_id}:author'),
        InlineKeyboardButton('Год', callback_data=f'admin_book_field:{book_id}:year'),
        InlineKeyboardButton('Количество', callback_data=f'admin_book_field:{book_id}:copies'),
        InlineKeyboardButton('Жанр', callback_data=f'admin_book_field:{book_id}:genre'),
        InlineKeyboardButton('Обложка', callback_data=f'admin_book_field:{book_id}:cover'),
    )
    kb.row(InlineKeyboardButton('Назад', callback_data=f'admin_book_back:{book_id}'))
    return kb


def admin_book_genres_kb(book_id, genres):
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(*[
        InlineKeyboardButton(genre['name'], callback_data=f'admin_book_genre:{book_id}:{genre["id"]}')
        for genre in genres
    ])
    kb.row(InlineKeyboardButton('Назад', callback_data=f'admin_book_edit:{book_id}'))
    return kb


def admin_book_delete_kb(book_id):
    kb = InlineKeyboardMarkup()
    kb.row(
        InlineKeyboardButton('Да, удалить', callback_data=f'admin_book_del_yes:{book_id}'),
        InlineKeyboardButton('Отмена', callback_data=f'admin_book_back:{book_id}'),
    )
    return kb


def remove_cover_kb(book_id):
    kb = InlineKeyboardMarkup()
    kb.row(InlineKeyboardButton('Убрать обложку', callback_data=f'admin_book_nocover:{book_id}'))
    return kb


def user_genres_kb(genres):
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(*[
        InlineKeyboardButton(f'{genre["name"]} ({genre["books_count"]})',
                             callback_data=f'user_genre:{genre["id"]}:0')
        for genre in genres
    ])
    return kb

def user_genre_books_kb(books, genre_id, page, pages):
    kb = InlineKeyboardMarkup()
    for book in books:
        kb.row(InlineKeyboardButton(
            f'{book["title"]} — {book["author"]}',
            callback_data=f'user_book:{book["id"]}',
        ))

    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton('Назад', callback_data=f'user_genre:{genre_id}:{page - 1}'))
    if page < pages - 1:
        nav.append(InlineKeyboardButton('Вперёд', callback_data=f'user_genre:{genre_id}:{page + 1}'))
    if nav:
        kb.row(*nav)

    kb.row(InlineKeyboardButton('К жанрам', callback_data='user_genres'))
    return kb

def take_book_kb(book_id):
    kb = InlineKeyboardMarkup()
    kb.row(InlineKeyboardButton('Взять книгу', callback_data=f'take:{book_id}'))
    return kb



def my_book_kb(loan_id, can_extend):
    kb = InlineKeyboardMarkup()
    buttons = [InlineKeyboardButton('Вернуть', callback_data=f'return:{loan_id}')]
    if can_extend:
        buttons.append(InlineKeyboardButton('Продлить на 7 дней', callback_data=f'extend:{loan_id}'))
    kb.row(*buttons)
    return kb


def remind_kb(overdue_loans):
    kb = InlineKeyboardMarkup()
    for loan in overdue_loans:
        title = loan['title'] if len(loan['title']) <= 25 else loan['title'][:24] + '…'
        kb.row(InlineKeyboardButton(
            f'Напомнить: {loan["first_name"]} — {title}',
            callback_data=f'remind:{loan["id"]}',
        ))
    return kb

def broadcast_confirm_kb():
    kb = InlineKeyboardMarkup()
    kb.row(
        InlineKeyboardButton('Отправить', callback_data='broadcast_send'),
        InlineKeyboardButton('Отмена', callback_data='broadcast_cancel'),
    )
    return kb