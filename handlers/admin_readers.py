import time
from html import escape

from telebot.types import Message, CallbackQuery
from telebot.states.sync import StateContext
from telebot.util import content_type_media, smart_split
from telebot.apihelper import ApiTelegramException

import db
from data.loader import bot
from data.states import BroadcastStates
from keyboards.inline import remind_kb, broadcast_confirm_kb
from keyboards.reply import not_menu, admin_menu
from settings import ADMIN_IDS
from utils import today_iso, format_date, is_overdue, days_overdue

BROADCAST_MAX_LEN = 3000
TOP_BOOKS_LIMIT = 5

def reader_name(user):
    name = escape(user['first_name'])
    if user['username']:
        name += f' (@{escape(user["username"])})'
    return name

def get_readers():
    return [user for user in db.get_users_with_loans() if user['telegram_id'] not in ADMIN_IDS]

def send_long_text(chat_id, text, reply_markup=None):
    parts = smart_split(text)
    for part in parts[:-1]:
        bot.send_message(chat_id, part)
    bot.send_message(chat_id, parts[-1], reply_markup=reply_markup)


@bot.message_handler(func=lambda message: message.text == 'Читатели', is_admin=True)
def admin_readers(message: Message, state: StateContext):
    state.delete()
    readers = get_readers()
    if not readers:
        bot.send_message(message.chat.id, 'Читателей пока нет.')
        return

    lines = [f'<b>Читатели ({len(readers)})</b>\n']
    for number, user in enumerate(readers, start=1):
        lines.append(f'{number}. {reader_name(user)} — книг на руках: {user["books_count"]}')
    send_long_text(message.chat.id, '\n'.join(lines))


@bot.message_handler(func=lambda message: message.text == 'Выдачи', is_admin=True)
def admin_loans(message: Message, state: StateContext):
    state.delete()
    loans = db.get_active_loans()
    if not loans:
        bot.send_message(message.chat.id, 'Сейчас ни одна книга не выдана.')
        return

    overdue = [loan for loan in loans if is_overdue(loan['due_date'])]
    lines = [f'<b>Выданные книги ({len(loans)})</b>, просрочено: {len(overdue)}\n']
    for number, loan in enumerate(loans, start=1):
        line = f'{number}. «{escape(loan["title"])}» — {reader_name(loan)}, до {format_date(loan["due_date"])}'
        if is_overdue(loan['due_date']):
            line = f'{line} — <b>просрочена на {days_overdue(loan["due_date"])} дн.</b>'
        lines.append(line)

    send_long_text(message.chat.id, '\n'.join(lines), reply_markup=remind_kb(overdue) if overdue else None)


@bot.callback_query_handler(func=lambda call: call.data.startswith('remind:'), is_admin=True)
def admin_remind(call: CallbackQuery):
    loan_id = int(call.data.split(':')[1])
    loan = db.get_loan_with_user(loan_id)

    if loan is None or loan['returned_at'] is not None:
        bot.answer_callback_query(call.id, 'Книгу уже вернули — напоминать не нужно.', show_alert=True)
        return
    if not is_overdue(loan['due_date']):
        bot.answer_callback_query(call.id, 'Книга больше не просрочена (её продлили).', show_alert=True)
        return

    try:
        bot.send_message(
            loan['telegram_id'],
            f'<b>Напоминание из библиотеки</b>\n\n'
            f'Книга «{escape(loan["title"])}» просрочена на {days_overdue(loan["due_date"])} дн. '
            f'(вернуть нужно было до {format_date(loan["due_date"])}).\n'
            f'Пожалуйста, верните её — кнопка «Вернуть» в разделе «Мои книги».',
        )
    except ApiTelegramException:
        bot.answer_callback_query(call.id, 'Не удалось отправить: читатель заблокировал бота.', show_alert=True)
        return

    bot.answer_callback_query(call.id, f'Напоминание отправлено: {loan["first_name"]}', show_alert=True)


@bot.message_handler(func=lambda message: message.text == 'Рассылка', is_admin=True)
def broadcast_start(message: Message, state: StateContext):
    state.set(BroadcastStates.text)
    bot.send_message(message.chat.id, 'Введите текст сообщения для всех читателей.\nДля отмены — /cancel')


@bot.message_handler(state=BroadcastStates.text, is_admin=True, func=not_menu, content_types=content_type_media)
def broadcast_text(message: Message, state: StateContext):
    if message.text is None or not message.text.strip():
        bot.send_message(message.chat.id, 'Нужно отправить текст. Введите ещё раз или /cancel')
        return
    text = message.text.strip()
    if len(text) > BROADCAST_MAX_LEN:
        bot.send_message(message.chat.id,
                         f'Слишком длинно (максимум {BROADCAST_MAX_LEN} символов). Введите ещё раз или /cancel')
        return

    state.set(BroadcastStates.confirm)
    state.add_data(text=text)
    bot.send_message(
        message.chat.id,
        f'Читателей получит: {len(get_readers())}\nТекст рассылки:\n\n{escape(text)}',
        reply_markup=broadcast_confirm_kb(),
    )


@bot.callback_query_handler(func=lambda call: call.data == 'broadcast_cancel',
                            state=BroadcastStates.confirm, is_admin=True)
def broadcast_cancel(call: CallbackQuery, state: StateContext):
    state.delete()
    bot.answer_callback_query(call.id)
    bot.edit_message_text('Рассылка отменена.', call.message.chat.id, call.message.message_id)


@bot.callback_query_handler(func=lambda call: call.data == 'broadcast_send',
                            state=BroadcastStates.confirm, is_admin=True)
def broadcast_send(call: CallbackQuery, state: StateContext):
    with state.data() as data:
        text = data.get('text')
    state.delete()
    bot.answer_callback_query(call.id, 'Отправляю…')
    bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)

    sent, failed = 0, 0
    for user in get_readers():
        try:
            bot.send_message(user['telegram_id'], f'📢 <b>Сообщение от библиотеки</b>\n\n{escape(text)}')
            sent += 1
        except ApiTelegramException:
            failed += 1  # читатель заблокировал бота или удалил аккаунт
        time.sleep(0.05)  # не больше ~20 сообщений в секунду — лимит Telegram

    bot.send_message(call.message.chat.id, f'Рассылка завершена.\nДоставлено: {sent}\nНе доставлено: {failed}',
                     reply_markup=admin_menu())


@bot.message_handler(state=BroadcastStates.confirm, is_admin=True, func=not_menu, content_types=content_type_media)
def broadcast_confirm_text(message: Message):
    bot.send_message(message.chat.id, 'Нажмите «Отправить» или «Отмена» под текстом рассылки.')


@bot.message_handler(func=lambda message: message.text == 'Статистика', is_admin=True)
def admin_stats(message: Message, state: StateContext):
    state.delete()
    top_books = db.get_top_books(TOP_BOOKS_LIMIT)

    text = (
        '<b>Статистика библиотеки</b>\n\n'
        f'Книг в каталоге: {db.count_books()}\n'
        f'Читателей: {len(get_readers())}\n'
        f'Книг на руках: {db.count_active_loans()}\n'
        f'Из них просрочено: {db.count_overdue_loans(today_iso())}\n\n'
        f'<b>Топ-{TOP_BOOKS_LIMIT} популярных книг</b>\n'
    )
    if not top_books:
        text += 'Книги ещё никто не брал.'
    for number, book in enumerate(top_books, start=1):
        text += f'{number}. «{escape(book["title"])}» — {escape(book["author"])} — выдач: {book["times"]}\n'

    bot.send_message(message.chat.id, text)


