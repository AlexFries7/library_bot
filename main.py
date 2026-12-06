from data.loader import bot
from db import init_db

import handlers.common
import handlers.admin
import handlers.admin_books
import handlers.admin_readers
import handlers.user

def main():
    init_db()
    print('Бот запущен!')
    bot.infinity_polling()

if __name__ == '__main__':
    main()