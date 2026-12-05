from data.loader import bot

import handlers.admin
import handlers.user

def main():
    print('Бот запущен!')
    bot.infinity_polling()

if __name__ == '__main__':
    main()