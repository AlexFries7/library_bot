from telebot.custom_filters import SimpleCustomFilter
from settings import ADMIN_ADS

class AdminFilter(SimpleCustomFilter):
    key = 'is_admin'

    def check(selfself, message):
        return message.from_user.id in ADMIN_ADS