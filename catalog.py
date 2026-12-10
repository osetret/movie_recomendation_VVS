import sqlite3

def load_films(db_path):
    connection = sqlite3.connect(db_path)
    cursor = connection.execute('''
        SELECT id, title, genres FROM movies
        ORDER BY id
    ''').fetchall()
    tag_rows = connection.execute('''
        SELECT movieId, tag FROM tags
    ''').fetchall()
    connection.close()
    tags_by_film = {}
    loaded_films = []
    # группирование тегов по ID (у фильма несколько строк в БД, нужен список)
    for movie_id, tag in tag_rows:
        if len(tag) == 0:
            continue
        else:
            tag = tag.lower().strip()
            if movie_id not in tags_by_film:
                tags_by_film[movie_id] = []    
            tags_by_film[movie_id].append(tag)
    for id, title, genres in cursor:
        if len(genres) == 0 or genres == '(no genres listed)':
            genres = []
        else:
            genres = genres.lower()
            genres = genres.split('|')
        film_card = {'id': id, 'title': title, 'genres': genres, 'moods': tags_by_film.get(id, [])}
        loaded_films.append(film_card)
    return loaded_films

def load_actor_filmography(db_path, actor_id):
    connection = sqlite3.connect(db_path)
    # внутри запроса используется DISTINCT, для того, чтобы отбросить те случаи, когда один человек исполняет несколько ролей
    cursor = connection.execute('''
        SELECT DISTINCT movies.id, movies.title
        FROM actors
        JOIN movies ON actors.id = movies.id
        WHERE actors.actor_id = ?
        ORDER BY movies.title, movies.id
    ''', (actor_id,)).fetchall()
    connection.close()
    return cursor

def load_director_filmography(db_path, director_id):
    connection = sqlite3.connect(db_path)
    cursor = connection.execute('''
        SELECT DISTINCT movies.id, movies.title
        FROM directors
        JOIN movies ON directors.id = movies.id
        WHERE directors.director_id = ?
        ORDER BY movies.title, movies.id
    ''', (director_id,)).fetchall()
    connection.close()
    return cursor

def load_filmography(db_path, person_id, role):
    if role == 'actor':
        return load_actor_filmography(db_path, person_id)
    elif role == 'director':
        return load_director_filmography(db_path, person_id)
    else:
        raise ValueError('такой роли нет')
