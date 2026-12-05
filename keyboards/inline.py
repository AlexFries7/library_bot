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
