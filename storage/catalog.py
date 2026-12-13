import sqlite3 as sq
from contextlib import closing
from pathlib import Path


MOVIES_DB = Path(__file__).resolve().with_name('movies.db')


def load_films(db_path):
    with closing(sq.connect(db_path)) as connection:
        film_rows = connection.execute('''
            SELECT id, title, genres FROM movies
            ORDER BY id
        ''').fetchall()
        tag_rows = connection.execute('SELECT movieId, tag FROM tags').fetchall()

    tags_by_film = {}
    for film_id, tag in tag_rows:
        if len(tag) == 0:
            continue
        if film_id not in tags_by_film:
            tags_by_film[film_id] = []
        tags_by_film[film_id].append(tag.lower().strip())

    films = []
    for film_id, title, genres in film_rows:
        if len(genres) == 0 or genres == '(no genres listed)':
            film_genres = []
        else:
            film_genres = genres.lower().split('|')

        moods = tags_by_film.get(film_id, [])
        films.append({'id': film_id, 'title': title, 'genres': film_genres, 'moods': moods})
    return films


def load_filmography(db_path, person_id, role):
    if role == 'actor':
        table = 'actors'
        id_column = 'actor_id'
    elif role == 'director':
        table = 'directors'
        id_column = 'director_id'
    else:
        raise ValueError('такой роли нет')

    # в actors один фильм может встретиться несколько раз, по строке на роль
    with closing(sq.connect(db_path)) as connection:
        return connection.execute(f'''
            SELECT DISTINCT movies.id, movies.title
            FROM {table}
            JOIN movies ON {table}.id = movies.id
            WHERE {table}.{id_column} = ?
            ORDER BY movies.title, movies.id
        ''', (person_id,)).fetchall()


def load_actor_filmography(db_path, actor_id):
    return load_filmography(db_path, actor_id, 'actor')


def load_director_filmography(db_path, director_id):
    return load_filmography(db_path, director_id, 'director')
