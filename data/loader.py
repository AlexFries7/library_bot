from telebot import TeleBot
from telebot.storage import StateMemoryStorage
from telebot.custom_filters import StateFilter
from telebot.states.sync.middleware import StateMiddleware

from settings import BOT_TOKEN
from data.filters import AdminFilter

bot = TeleBot(
    BOT_TOKEN,
    parse_mode='HTML',
    state_storage=StateMemoryStorage(),
    use_class_middlewares=True,
)

bot.add_custom_filter(AdminFilter())
bot.add_custom_filter(StateFilter(bot))
bot.setup_middleware(StateMiddleware(bot))