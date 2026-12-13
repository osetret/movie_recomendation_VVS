import csv
import sqlite3 as sq
from pathlib import Path

from .catalog import MOVIES_DB


DATA_DIR = Path(__file__).resolve().parents[1] / 'data'


def load_csv(connection, filename, query):
    with (DATA_DIR / filename).open(encoding="utf-8-sig", newline="") as file:
        rows = csv.reader(file)
        next(rows)
        connection.executemany(query, rows)


with sq.connect(MOVIES_DB) as connection:
    connection.execute("PRAGMA foreign_keys = ON")

    connection.executescript("""
        CREATE TABLE IF NOT EXISTS movies (
            id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            genres TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS ratings (
            user_id INTEGER NOT NULL,
            movie_id INTEGER NOT NULL REFERENCES movies(id),
            rating REAL NOT NULL CHECK (rating BETWEEN 0.5 AND 5),
            timestamp INTEGER NOT NULL,
            PRIMARY KEY (user_id, movie_id)
        );

        CREATE TABLE IF NOT EXISTS tags (
            userId INTEGER NOT NULL,
            movieId INTEGER NOT NULL REFERENCES movies(id),
            tag TEXT,
            timestamp INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS links (
            movie_id INTEGER PRIMARY KEY REFERENCES movies(id),
            imdb_id TEXT,
            tmdb_id INTEGER
        );
    """)

    load_csv(connection, "movies.csv", "INSERT INTO movies VALUES (?, ?, ?)")
    load_csv(connection, "ratings.csv", "INSERT INTO ratings VALUES (?, ?, ?, ?)")
    load_csv(connection, "tags.csv", "INSERT INTO tags VALUES (?, ?, ?, ?)")
    load_csv(connection, "links.csv", "INSERT INTO links VALUES (?, ?, NULLIF(?, ''))")
