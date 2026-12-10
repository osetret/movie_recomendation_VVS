import sqlite3 as sq
from contextlib import closing
from hashlib import pbkdf2_hmac
from secrets import compare_digest, token_bytes, token_hex

import catalog


movies_db = 'movies.db'
users_db = 'users.db'
films = catalog.load_films(movies_db)
films_by_id = {}
for film in films:
    film_id = film['id']
    films_by_id[film_id] = film

# русские названия жанров из каталога для интерфейса
genres = {
    'action': 'экшн',
    'adventure': 'приключения',
    'animation': 'анимация',
    'children': 'для детей',
    'comedy': 'комедия',
    'crime': 'криминал',
    'documentary': 'документальный',
    'drama': 'драма',
    'fantasy': 'фэнтези',
    'film-noir': 'нуар',
    'horror': 'ужасы',
    'imax': 'imax',
    'musical': 'мюзикл',
    'mystery': 'детектив',
    'romance': 'мелодрама',
    'sci-fi': 'фантастика',
    'thriller': 'триллер',
    'war': 'военный',
    'western': 'вестерн',
}
moods = {
    'funny': 'веселое',
    'atmospheric': 'атмосферное',
    'suspense': 'напряжённое',
    'surreal': 'сюрреалистичное',
    'thought-provoking': 'заставляет задуматься',
    'quirky': 'чудаковатое',
}


def connect_users_db():
    connection = sq.connect(users_db)
    connection.execute('PRAGMA foreign_keys = ON')
    return connection


def prepare_users_db():
    with closing(connect_users_db()) as connection:
        connection.executescript('''
            BEGIN IMMEDIATE;

            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                favorite_film TEXT NOT NULL,
                password_hash BLOB
            );
            CREATE UNIQUE INDEX IF NOT EXISTS users_name_unique ON users(name);

            CREATE TABLE IF NOT EXISTS app_ratings (
                user_id INTEGER NOT NULL REFERENCES users(id),
                film_id INTEGER NOT NULL,
                score INTEGER NOT NULL CHECK (score BETWEEN 1 AND 5),
                PRIMARY KEY (user_id, film_id)
            );

            CREATE TABLE IF NOT EXISTS rooms (
                code TEXT PRIMARY KEY NOT NULL,
                owner_id INTEGER NOT NULL REFERENCES users(id),
                mode TEXT NOT NULL CHECK (mode IN ('genres', 'mood'))
            );

            CREATE TABLE IF NOT EXISTS room_members (
                room_code TEXT NOT NULL REFERENCES rooms(code),
                user_id INTEGER NOT NULL REFERENCES users(id),
                genres TEXT NOT NULL DEFAULT '',
                PRIMARY KEY (room_code, user_id)
            );
        ''')

        rows = connection.execute('PRAGMA table_info(users)').fetchall()
        columns = [column[1] for column in rows]
        if 'password_hash' not in columns:
            connection.execute('ALTER TABLE users ADD COLUMN password_hash BLOB')

        rows = connection.execute('PRAGMA table_info(room_members)').fetchall()
        columns = [column[1] for column in rows]
        if 'genres' not in columns:
            # из старого поля choices переносим только выбор жанров
            connection.execute("ALTER TABLE room_members ADD COLUMN genres TEXT NOT NULL DEFAULT ''")
            connection.execute('''
                UPDATE room_members SET genres = choices
                WHERE room_code IN (SELECT code FROM rooms WHERE mode = 'genres')
            ''')
        connection.commit()


def hash_password(password, salt):
    password_bytes = password.encode('utf-8')
    return pbkdf2_hmac('sha256', password_bytes, salt, 600_000)


def save_user(name, password):
    salt = token_bytes(16)
    password_hash = salt + hash_password(password, salt)
    with closing(connect_users_db()) as connection:
        cursor = connection.execute('''
            INSERT INTO users (name, favorite_film, password_hash)
            VALUES (?, '', ?)
            ON CONFLICT (name) DO NOTHING
        ''', (name, password_hash))
        connection.commit()
        return cursor.rowcount == 1


def check_password(name, password):
    with closing(connect_users_db()) as connection:
        user = connection.execute(
            'SELECT password_hash FROM users WHERE name = ?', (name,)
        ).fetchone()

    if not user or user[0] is None:
        return False

    saved = user[0]
    salt = saved[:16]
    saved_hash = saved[16:]
    password_hash = hash_password(password, salt)
    return compare_digest(saved_hash, password_hash)


def get_user_id(connection, username):
    user = connection.execute('''
        SELECT id FROM users WHERE name = ? AND password_hash IS NOT NULL
    ''', (username,)).fetchone()
    if user is None:
        return None
    return user[0]


def api_save_rating(username, film_id, score):
    if film_id not in films_by_id:
        return False
    if type(score) is not int or not 1 <= score <= 5:
        return False

    with closing(connect_users_db()) as connection:
        user_id = get_user_id(connection, username)
        if user_id is None:
            return False

        cursor = connection.execute('''
            INSERT INTO app_ratings (user_id, film_id, score)
            VALUES (?, ?, ?)
            ON CONFLICT (user_id, film_id) DO UPDATE SET score = excluded.score
        ''', (user_id, film_id, score))
        connection.commit()
        return cursor.rowcount == 1


def api_get_ratings(username):
    with closing(connect_users_db()) as connection:
        rows = connection.execute('''
            SELECT r.film_id, r.score
            FROM app_ratings AS r JOIN users AS u ON r.user_id = u.id
            WHERE u.name = ?
            ORDER BY r.film_id
        ''', (username,)).fetchall()

    ratings = []
    for film_id, score in rows:
        film = films_by_id.get(film_id)
        if film:
            title = film['title']
        else:
            title = f'Фильм №{film_id}'
        ratings.append({'id': film_id, 'title': title, 'score': score})
    return ratings


def api_delete_rating(username, film_id):
    with closing(connect_users_db()) as connection:
        connection.execute('''
            DELETE FROM app_ratings
            WHERE film_id = ? AND user_id = (SELECT id FROM users WHERE name = ?)
        ''', (film_id, username))
        connection.commit()


def api_create_room(username):
    with closing(connect_users_db()) as connection:
        user_id = get_user_id(connection, username)
        if user_id is None:
            return None

        # если код уже занят, пробуем другой
        while True:
            code = token_hex(5).upper()
            cursor = connection.execute('''
                INSERT INTO rooms (code, owner_id, mode) VALUES (?, ?, 'genres')
                ON CONFLICT (code) DO NOTHING
            ''', (code, user_id))
            if cursor.rowcount == 1:
                break
        connection.execute('''
            INSERT INTO room_members (room_code, user_id) VALUES (?, ?)
        ''', (code, user_id))
        connection.commit()
        return code


def api_join_room(username, code):
    with closing(connect_users_db()) as connection:
        connection.execute('BEGIN IMMEDIATE')
        user_id = get_user_id(connection, username)
        if user_id is None:
            return False

        room = connection.execute('SELECT code FROM rooms WHERE code = ?', (code,)).fetchone()
        if room is None:
            return False

        connection.execute('''
            INSERT INTO room_members (room_code, user_id) VALUES (?, ?)
            ON CONFLICT (room_code, user_id) DO NOTHING
        ''', (code, user_id))
        connection.commit()
        return True


def api_get_room(code, username):
    with closing(connect_users_db()) as connection:
        rows = connection.execute('''
            SELECT u.name, m.user_id = r.owner_id, m.genres, u.password_hash IS NOT NULL
            FROM rooms AS r JOIN room_members AS m ON m.room_code = r.code
            JOIN users AS u ON u.id = m.user_id
            WHERE r.code = ?
            ORDER BY m.user_id != r.owner_id, m.user_id
        ''', (code,)).fetchall()

    members = []
    is_member = False
    for name, owner, choices, has_password in rows:
        members.append((name, owner, choices))
        if name == username and has_password:
            is_member = True

    if is_member:
        return members
    return []


def api_save_room_choices(code, username, choices):
    if not isinstance(choices, list) or not choices:
        return False

    picked_genres = []
    for genre in choices:
        if not isinstance(genre, str) or genre not in genres:
            return False
        if genre not in picked_genres:
            picked_genres.append(genre)

    saved_genres = ', '.join(picked_genres)

    with closing(connect_users_db()) as connection:
        user_id = get_user_id(connection, username)
        if user_id is None:
            return False

        cursor = connection.execute('''
            UPDATE room_members SET genres = ?
            WHERE room_code = ? AND user_id = ?
        ''', (saved_genres, code, user_id))
        connection.commit()
        return cursor.rowcount == 1


def api_search_person(name, role):
    if role == 'actor':
        table = 'actors'
        id_column = 'actor_id'
        name_column = 'actor_name'
    elif role == 'director':
        table = 'directors'
        id_column = 'director_id'
        name_column = 'director_name'
    else:
        return []

    path = 'file:' + movies_db + '?mode=ro'
    with closing(sq.connect(path, uri=True)) as connection:
        connection.create_function('casefold', 1, str.casefold)
        return connection.execute(f'''
            SELECT DISTINCT {id_column}, {name_column}
            FROM {table}
            WHERE instr(casefold({name_column}), ?) > 0
            ORDER BY {name_column}, {id_column}
            LIMIT 10
        ''', (name.casefold(),)).fetchall()


def api_get_filmography(person_id, role):
    return catalog.load_filmography(movies_db, person_id, role)
