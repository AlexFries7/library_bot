import sqlite3

DB_NAME = 'library.db'

def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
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