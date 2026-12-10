import runpy
from unittest.mock import patch

from nicegui import ui

from catalog import load_films
from recommender import pick_film

films = load_films('movies.db')

with patch.object(ui, 'run'):
    page = runpy.run_path('app.py')

search_button = page['search_button']
result_container = page['result_container']


def start_search():
    friends = {}
    for number, (i, genres_input) in enumerate(page['link_data'], start=1):
        genres = [genre.strip() for genre in genres_input.value.split(',') if genre.strip()]
        if genres:
            friends[number] = genres

    film = pick_film(films, friends)
    result_container.clear()

    with result_container:
        if film is None:
            ui.label('Нет рекомендации. Попробуйте ввести жанры.')
            return

        with ui.card().classes('w-full bg-green-100 items-center text-center'):
            ui.label('Лучший фильм для вашей компании:')
            ui.label(film['title']).classes('text-2xl font-bold')
        ui.button('Начать заново', on_click=page['reset'], color='grey').classes('w-full').props('outline')


search_button._event_listeners.clear()
search_button.on_click(start_search)
ui.run(port=8085)
