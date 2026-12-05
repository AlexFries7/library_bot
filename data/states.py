from telebot.states import State, StatesGroup


class GenreStates(StatesGroup):
    add_name = State()
    rename = State()