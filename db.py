import sqlite3

DB_NAME = 'library.db'

def py_lower(text):
    return text.lower() if text else text

def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.create_function('py_lower', 1, py_lower)
    conn.execute('pragma foreign_keys = on')
    return conn

def init_db():
    conn = get_connection()
    conn.executescript('''
    create table if not exists users (
        id integer primary key autoincrement,
        telegram_id integer unique not null,
        first_name text not null,
        username text,
        created_at text not null default (date('now', 'localtime'))
    );
    
    create table if not exists genres (
        id integer primary key autoincrement,
        name text not null unique
    );
    
    create table if not exists books (
        id integer primary key autoincrement,
        title text not null,
        author text not null,
        year integer not null,
        genre_id integer not null references genres(id) on delete restrict,
        total_copies integer not null check (total_copies >= 0),
        available_copies integer not null
            check (available_copies between 0 and total_copies),
        cover_file_id text
    );
    
    create table if not exists loans (
        id integer primary key autoincrement,
        user_id integer not null references users(id),
        book_id integer not null references books(id) on delete cascade,
        taken_at text not null,
        due_date text not null,
        returned_at text,
        extended integer not null default 0
    );
    
    create unique index if not exists unique_active_loan
        on loans(user_id, book_id) where returned_at is null;
    ''')
    conn.commit()
    conn.close()

def register_user(telegram_id, first_name, username):
    conn = get_connection()
    conn.execute('''
        insert into users (telegram_id, first_name, username)
        values (?, ?, ?)
        on conflict(telegram_id) do update
            set first_name = excluded.first_name,
                username = excluded.username
    ''', (telegram_id, first_name, username))
    conn.commit()
    conn.close()


def get_genres():
    conn = get_connection()
    genres = conn.execute('select id, name from genres order by name').fetchall()
    conn.close()
    return genres


def get_genre(genre_id):
    conn = get_connection()
    genre = conn.execute('select id, name from genres where id = ?', (genre_id,)).fetchone()
    conn.close()
    return genre


def genre_name_taken(name, exclude_id=None):
    for genre in get_genres():
        if genre['name'].casefold() == name.casefold() and genre['id'] != exclude_id:
            return True
    return False


def add_genre(name):
    conn = get_connection()
    conn.execute('insert into genres (name) values (?)', (name,))
    conn.commit()
    conn.close()


def rename_genre(genre_id, new_name):
    conn = get_connection()
    conn.execute('update genres set name = ? where id = ?', (new_name, genre_id))
    conn.commit()
    conn.close()


def count_books_in_genre(genre_id):
    conn = get_connection()
    count = conn.execute('select count(*) from books where genre_id = ?', (genre_id,)).fetchone()[0]
    conn.close()
    return count


def delete_genre(genre_id):
    conn = get_connection()
    conn.execute('delete from genres where id = ?', (genre_id,))
    conn.commit()
    conn.close()


def add_book(title, author, year, genre_id, copies, cover_file_id):
    conn = get_connection()
    cursor = conn.execute('''
        insert into books (title, author, year, genre_id, total_copies, available_copies, cover_file_id)
        values (?, ?, ?, ?, ?, ?, ?)
    ''', (title, author, year, genre_id, copies, copies, cover_file_id))
    conn.commit()
    book_id = cursor.lastrowid
    conn.close()
    return book_id


def get_book(book_id):
    conn = get_connection()
    book = conn.execute('''
        select books.*, genres.name as genre_name
        from books join genres on genres.id = books.genre_id
        where books.id = ?
    ''', (book_id,)).fetchone()
    conn.close()
    return book


def count_books():
    conn = get_connection()
    count = conn.execute('select count(*) from books').fetchone()[0]
    conn.close()
    return count


def get_books_page(limit, offset):
    conn = get_connection()
    books = conn.execute('''
        select id, title, author from books order by title limit ? offset ?
    ''', (limit, offset)).fetchall()
    conn.close()
    return books


UPDATE_BOOK_QUERIES = {
    'title': 'update books set title = ? where id = ?',
    'author': 'update books set author = ? where id = ?',
    'year': 'update books set year = ? where id = ?',
    'genre_id': 'update books set genre_id = ? where id = ?',
    'cover_file_id': 'update books set cover_file_id = ? where id = ?',
}


def update_book_field(book_id, field, value):
    conn = get_connection()
    conn.execute(UPDATE_BOOK_QUERIES[field], (value, book_id))
    conn.commit()
    conn.close()


def update_book_copies(book_id, new_total):
    book = get_book(book_id)
    on_hands = book['total_copies'] - book['available_copies']
    if new_total < on_hands:
        return False

    conn = get_connection()
    conn.execute(
        'update books set total_copies = ?, available_copies = ? where id = ?',
        (new_total, new_total - on_hands, book_id),
    )
    conn.commit()
    conn.close()
    return True


def count_active_loans_for_book(book_id):
    conn = get_connection()
    count = conn.execute(
        'select count(*) from loans where book_id = ? and returned_at is null',  (book_id,),
    ).fetchone()[0]
    conn.close()
    return count


def delete_book(book_id):
    conn = get_connection()
    conn.execute('delete from books where id = ?', (book_id,))
    conn.commit()
    conn.close()



def get_genres_with_counts():
    conn = get_connection()
    genres = conn.execute('''
        select genres.id, genres.name, count(books.id) as books_count
        from genres
        left join books on books.genre_id = genres.id
        group by genres.id
        order by genres.name
    ''').fetchall()
    conn.close()
    return genres

def get_genre_books_page(genre_id, limit, offset):
    conn = get_connection()
    books = conn.execute('''
        select id, title, author
        from books
        where genre_id = ?
        order by title
        limit ? offset ?
    ''', (genre_id, limit, offset)).fetchall()
    conn.close()
    return books

def get_user_id(telegram_id):
    conn = get_connection()
    row = conn.execute('select id from users where telegram_id = ?', (telegram_id,)).fetchone()
    conn.close()
    return row['id'] if row else None

def get_active_loan(user_id, book_id):
    conn = get_connection()
    loan = conn.execute('''
        select * from loans
        where user_id = ? and book_id = ? and returned_at is null
    ''', (user_id, book_id)).fetchone()
    conn.close()
    return loan

def count_user_loans(user_id):
    conn = get_connection()
    count = conn.execute(
        'select count(*) from loans where user_id = ? and returned_at is null',
        (user_id,),
    ).fetchone()[0]
    conn.close()
    return count

def take_book(user_id, book_id, taken_at, due_date):
    conn = get_connection()
    try:
        cursor = conn.execute('''
            update books set available_copies = available_copies - 1
            where id = ? and available_copies > 0
        ''', (book_id,))
        if cursor.rowcount == 0:
            return False

        conn.execute('''
            insert into loans (user_id, book_id, taken_at, due_date)
            values (?, ?, ?, ?)
        ''', (user_id, book_id, taken_at, due_date))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        conn.rollback()
        return False
    finally:
        conn.close()



def get_user_loans(user_id):
    conn = get_connection()
    loans = conn.execute('''
        select loans.id, loans.due_date, loans.extended, books.title, books.author
        from loans
        join books on books.id = loans.book_id
        where loans.user_id = ? and loans.returned_at is null
        order by loans.due_date
    ''', (user_id,)).fetchall()
    conn.close()
    return loans

def get_loan(loan_id):
    conn = get_connection()
    loan = conn.execute('''
        select loans.*, books.title, books.author
        from loans
        join books on books.id = loans.book_id
        where loans.id = ?
    ''', (loan_id,)).fetchone()
    conn.close()
    return loan

def return_book(loan_id, returned_at):
    conn = get_connection()
    cursor = conn.execute(
        'update loans set returned_at = ? where id = ? and returned_at is null',
        (returned_at, loan_id),
    )
    if cursor.rowcount == 0:
        conn.close()
        return False

    conn.execute('''
        update books set available_copies = available_copies + 1
        where id = (select book_id from loans where id = ?)
    ''', (loan_id,))
    conn.commit()
    conn.close()
    return True

def extend_loan(loan_id, new_due_date):
    conn = get_connection()
    cursor = conn.execute('''
        update loans set due_date = ?, extended = 1
        where id = ? and extended = 0 and returned_at is null
    ''', (new_due_date, loan_id))
    conn.commit()
    conn.close()
    return cursor.rowcount == 1

def search_books(query):
    conn = get_connection()
    books = conn.execute('''
        select books.*, genres.name as genre_name
        from books
        join genres on genres.id = books.genre_id
        where instr(py_lower(books.title), ?) > 0
           or instr(py_lower(books.author), ?) > 0
        order by books.title
    ''', (query.lower(), query.lower())).fetchall()
    conn.close()
    return books


def get_users_with_loans():
    conn = get_connection()
    users = conn.execute('''
        select users.id, users.telegram_id, users.first_name, users.username,
               count(loans.id) as books_count
        from users
        left join loans on loans.user_id = users.id and loans.returned_at is null
        group by users.id
        order by users.first_name
    ''').fetchall()
    conn.close()
    return users

def get_active_loans():
    conn = get_connection()
    loans = conn.execute('''
        select loans.id, loans.due_date, books.title, users.first_name, users.username
        from loans
        join books on books.id = loans.book_id
        join users on users.id = loans.user_id
        where loans.returned_at is null
        order by loans.due_date
    ''').fetchall()
    conn.close()
    return loans

def get_loan_with_user(loan_id):
    conn = get_connection()
    loan = conn.execute('''
        select loans.*, books.title, users.telegram_id, users.first_name
        from loans
        join books on books.id = loans.book_id
        join users on users.id = loans.user_id
        where loans.id = ?
    ''', (loan_id,)).fetchone()
    conn.close()
    return loan

def count_active_loans():
    conn = get_connection()
    count = conn.execute('select count(*) from loans where returned_at is null').fetchone()[0]
    conn.close()
    return count

def count_overdue_loans(today):
    conn = get_connection()
    count = conn.execute(
        'select count(*) from loans where returned_at is null and due_date < ?',
        (today,),
    ).fetchone()[0]
    conn.close()
    return count

def get_top_books(limit):
    conn = get_connection()
    books = conn.execute('''
        select books.title, books.author, count(loans.id) as times
        from loans
        join books on books.id = loans.book_id
        group by books.id
        order by times desc, books.title
        limit ?
    ''', (limit,)).fetchall()
    conn.close()
    return books


