from telebot.custom_filters import SimpleCustomFilter
from settings import ADMIN_IDS

class AdminFilter(SimpleCustomFilter):
    key = 'is_admin'

    def check(self, message):
        return message.from_user.id in ADMIN_IDS