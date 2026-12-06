from telebot.states import State, StatesGroup


class GenreStates(StatesGroup):
    add_name = State()
    rename = State()


class BookAddStates(StatesGroup):
    title = State()
    author = State()
    year = State()
    copies= State()
    genre = State()
    cover = State()


class BookEditStates(StatesGroup):
    value = State()
    cover = State()


class SearchStates(StatesGroup):
    query = State()


class BroadcastStates(StatesGroup):
    text = State()
    confirm = State()