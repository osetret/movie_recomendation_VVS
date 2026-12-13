from asyncio import Lock
from secrets import token_urlsafe

from nicegui import app, run, ui

from recommendations import recommender
from storage import database
import re

GENRES = {
    'action': 'Экшен',
    'adventure': 'Приключения',
    'animation': 'Анимация',
    'children': 'Для детей',
    'comedy': 'Комедия',
    'crime': 'Криминал',
    'documentary': 'Документальный',
    'drama': 'Драма',
    'fantasy': 'Фэнтези',
    'film-noir': 'Нуар',
    'horror': 'Ужасы',
    'imax': 'IMAX',
    'musical': 'Мюзикл',
    'mystery': 'Детектив',
    'romance': 'Романтика',
    'sci-fi': 'Фантастика',
    'thriller': 'Триллер',
    'war': 'Военный',
    'western': 'Вестерн',
}

MOODS = {
    'funny': 'Весёлое',
    'atmospheric': 'Атмосферное',
    'suspense': 'Напряжённое',
    'surreal': 'Сюрреалистичное',
    'thought-provoking': 'Заставляет задуматься',
    'quirky': 'Чудаковатое',
}


async def saved_scores(username):
    ratings = await run.io_bound(database.api_get_ratings, username)
    return {item['id']: item['score'] for item in ratings}


def api_get_similar_movies(film_id):
    film = database.films_by_id.get(film_id)
    if film is None:
        return []

    results = recommender.find_similar_films(film, database.films)
    return [item['film'] for item in results]


def api_get_personal_recommendations(user_ratings):
    ratings = {
        item['id']: item['score']
        for item in user_ratings
        if item['id'] in database.films_by_id
    }
    profile = recommender.build_taste_from_ratings(ratings, database.films_by_id)

    if not recommender.vector_length(profile):
        liked_genres = {
            genre
            for film_id, score in ratings.items()
            if score >= 4
            for genre in database.films_by_id[film_id]['genres']
        }
        profile = recommender.build_taste_vector(liked_genres)

    results = recommender.search_by_profile(database.films, profile, ratings)
    return [item['film'] for item in results[:3]]


def group_recommendations(friends, mode):
    if mode == 'mood':
        moods = list(dict.fromkeys(
            mood for choices in friends.values() for mood in choices
        ))
        results = recommender.search_by_mood(database.films, moods)
        return [
            dict(
                item['film'],
                explanation=', '.join(MOODS[mood] for mood in item['matched_moods']),
            )
            for item in results[:3]
        ]

    profiles = {
        name: recommender.build_taste_vector(choices)
        for name, choices in friends.items()
        if choices
    }
    results = []
    for item in recommender.rank_for_group(database.films, profiles, []):
        if item['average_score'] <= 0:
            continue

        reasons = []
        for name, reason in item['genre_reasons'].items():
            matches = [GENRES.get(genre, genre) for genre in reason['positive_genres']]
            if matches:
                reasons.append(f"{name}: {', '.join(matches)}")

        results.append(dict(item['film'], explanation=' · '.join(reasons)))

    return results


async def login(link_username, link_password):
    name = link_username.value.strip()
    password = link_password.value.strip()
    if not name or not password:
        ui.notify('Заполните все поля для входа', type='warning')
        return

    if not await run.io_bound(database.check_password, name, password):
        ui.notify('Неверное имя или пароль', type='negative')
        return

    app.storage.user['username'] = name
    ui.navigate.to('/')


async def register(link_username, link_password):
    name = link_username.value.strip()
    password = link_password.value.strip()
    if not name or not password:
        ui.notify('Имя и пароль не могут быть пустыми', type='warning')
        return

    if not await run.io_bound(database.save_user, name, password):
        ui.notify('Это имя уже занято, выберите другое', type='negative')
        return

    app.storage.user['username'] = name
    ui.notify('Регистрация прошла успешно!', type='positive')
    ui.navigate.to('/')


def logout():
    app.storage.user.clear()
    ui.navigate.to('/')


def change_mode(mode):
    app.storage.user['search_mode'] = mode.value
    ui.navigate.to('/')


def update_grid_layout(cards_container, link_data):
    cards_container.classes(remove='max-w-2xl max-w-6xl sm:grid-cols-2 lg:grid-cols-4')
    if len(link_data) == 1:
        cards_container.classes(add='max-w-2xl sm:grid-cols-2')
    else:
        cards_container.classes(add='max-w-6xl sm:grid-cols-2 lg:grid-cols-4')


def add_friend(link_data, cards_container, add_card, label_choice, choice_options):
    friends_cnt = len(link_data) + 1
    with cards_container:
        with ui.card().classes('w-full p-4 relative') as card:
            link_name = ui.input(label='Имя').classes('w-full')
            selected_choices = []

            def toggle_choice(key, button):
                if key in selected_choices:
                    selected_choices.remove(key)
                    button.props(add='outline')
                else:
                    selected_choices.append(key)
                    button.props(remove='outline')

            ui.label(label_choice).classes('text-sm font-medium')
            with ui.row().classes('w-full gap-2 flex-wrap'):
                for key, label in choice_options.items():
                    button = ui.button(label).props('outline dense no-caps rounded')
                    button.on_click(
                        lambda key=key, button=button: toggle_choice(key, button)
                    )

            pair = (link_name, selected_choices)
            link_data.append(pair)

            if friends_cnt > 1:
                close_button = (
                    ui.button(icon='close', color='grey')
                    .props('flat round dense size=sm')
                    .classes('absolute top-2 right-2 z-10')
                )

                def remove_friend():
                    link_data.remove(pair)
                    card.delete()
                    update_grid_layout(cards_container, link_data)

                close_button.on_click(remove_friend)

    add_card.move(cards_container)
    update_grid_layout(cards_container, link_data)


async def rate_movie(film_id, score):
    if score not in range(1, 6):
        return

    username = app.storage.user.get('username')
    if not username:
        ui.notify('Войдите, чтобы оценить фильм.', type='warning')
        return

    score = int(score)
    if await run.io_bound(database.api_save_rating, username, film_id, score):
        ui.notify(f'Оценка {score}/5 сохранена.', type='positive')
    else:
        ui.notify('Не удалось сохранить оценку. Попробуйте ещё раз.', type='negative')


def rating_handler(film_id):
    rating_lock = Lock()

    async def on_change(event):
        async with rating_lock:
            await rate_movie(film_id, event.value)

    return on_change


def user_menu(username):
    with ui.button(icon='person', color='black').props('flat round size=lg'):
        with ui.menu().props('anchor="bottom middle" self="top middle"').classes('p-1'):
            ui.menu_item(username).classes(
                'w-full text-center justify-center font-bold'
            ).props('disable')
            ui.separator()
            with ui.menu_item(on_click=show_my_ratings):
                with ui.row().classes('items-center gap-2'):
                    ui.icon('star_outline', size='xs', color='amber')
                    ui.label('Мои оценки')
            with ui.menu_item(on_click=logout).classes('text-red'):
                with ui.row().classes('items-center gap-2'):
                    ui.icon('logout', size='xs')
                    ui.label('Выйти')


async def show_personal_recommendations(ratings):
    recommendations = api_get_personal_recommendations(ratings)
    username = app.storage.user.get('username')
    user_ratings = await saved_scores(username)

    with ui.dialog() as dialog, ui.card().classes('w-full max-w-lg p-6 gap-3'):
        ui.label('Персональная подборка').classes('text-xl font-bold')
        if not recommendations:
            ui.label(
                'Пока нет персональных рекомендаций. Попробуйте оценить больше фильмов.'
            ).classes('text-gray-500')

        for movie in recommendations:
            film_id = movie['id']
            with ui.card().classes('w-full bg-white border-l-4 border-l-yellow-500 p-3 gap-1'):
                ui.label(movie['title']).classes('text-base font-bold text-gray-900')
                with ui.row().classes('items-center gap-2 mt-1'):
                    ui.label('Оценить:').classes('text-xs text-gray-500')
                    ui.rating(
                        value=user_ratings.get(film_id, 0),
                        max=5,
                        size='sm',
                        color='amber',
                        on_change=rating_handler(film_id),
                    )

        ui.button('Закрыть', on_click=dialog.close).classes('w-full mt-2').props('outline')
    dialog.open()


async def show_my_ratings():
    username = app.storage.user.get('username')
    ratings = await run.io_bound(database.api_get_ratings, username)
    ratings_lock = Lock()

    async def delete_rating(film_id):
        nonlocal ratings
        async with ratings_lock:
            await run.io_bound(database.api_delete_rating, username, film_id)
            ratings = await run.io_bound(database.api_get_ratings, username)
            if not dialog.is_deleted and dialog.value:
                render_ratings.refresh()

    async def open_recommendations():
        async with ratings_lock:
            if dialog.is_deleted or not dialog.value:
                return
            dialog.close()
            current_ratings = ratings
        await show_personal_recommendations(current_ratings)

    @ui.refreshable
    def render_ratings():
        if not ratings:
            ui.label('У вас пока нет оценок').classes('text-gray-500')
        else:
            with ui.column().classes('w-full gap-2'):
                for item in ratings:
                    with ui.row().classes('w-full items-center justify-between border-b pb-2 last:border-none'):
                        ui.label(f"{item['title']} — {item['score']}/5")
                        ui.button(
                            'Удалить',
                            color='red',
                            on_click=lambda film_id=item['id']: delete_rating(film_id),
                        ).props('flat dense')

            ui.button('Подобрать для меня', on_click=open_recommendations).classes('w-full mt-2')

    with ui.dialog() as dialog, ui.card().classes('w-full max-w-md p-6 gap-3'):
        ui.label('Мои оценки').classes('text-xl font-bold')
        render_ratings()
        ui.button('Закрыть', on_click=dialog.close).classes('w-full mt-2').props('outline')
    dialog.open()


async def start_search_films(link_data, result_container):
    result_container.clear()
    friends = {}

    for number, (name_input, selected_choices) in enumerate(link_data, start=1):
        name = name_input.value.strip() or f'Зритель {number}'
        if name in friends:
            ui.notify(f'Имя «{name}» повторяется. Укажи разные имена.', type='warning')
            return
        friends[name] = selected_choices.copy()

    if not any(friends.values()):
        ui.notify('Выбери хотя бы один жанр или настроение.', type='warning')
        return

    mode = app.storage.user.get('search_mode', 'genres')
    results = group_recommendations(friends, mode)

    if not results:
        with result_container:
            ui.label(
                'Фильмы не найдены. Попробуйте выбрать другие жанры или настроения.'
            ).classes('text-gray-500 text-center w-full')
        return

    username = app.storage.user.get('username')
    user_ratings = await saved_scores(username)
    if result_container.is_deleted:
        return

    with result_container:
        ui.label('Лучшие фильмы для вашей компании:').classes(
            'text-xl font-bold text-center w-full'
        )
        for movie in results:
            film_id = movie['id']
            with ui.card().classes('w-full bg-white border-l-4 border-l-emerald-500 p-4 gap-2'):
                ui.label(movie['title']).classes('text-lg font-bold text-gray-900')
                ui.label(movie['explanation']).classes('text-sm text-gray-600')

                with ui.row().classes('items-center gap-2 mt-1'):
                    ui.label('Оценить:').classes('text-xs text-gray-500')
                    ui.rating(
                        value=user_ratings.get(film_id, 0),
                        max=5,
                        size='sm',
                        color='amber',
                        on_change=rating_handler(film_id),
                    )

                similar_movies = api_get_similar_movies(film_id)
                if similar_movies:
                    with ui.expansion('Также может заинтересовать').classes(
                        'w-full text-xs text-gray-600 mt-1 border-t pt-1'
                    ).props('dense header-class="px-0 text-xs font-medium"'):
                        with ui.row().classes('w-full gap-2 flex-wrap pt-2 pb-1'):
                            for similar_movie in similar_movies:
                                ui.label(similar_movie['title']).classes(
                                    'text-xs text-gray-700 bg-gray-100 px-3 py-1 rounded-full'
                                )

        ui.button('Начать заново', on_click=lambda: ui.navigate.to('/')).classes(
            'w-full mt-2'
        ).props('outline')


async def start_search_person(link_person, role_toggle, result_container):
    result_container.clear()
    name = link_person.value.strip()
    role = role_toggle.value

    if not name:
        ui.notify('Введите имя актёра или режиссёра', type='warning')
        return

    people = await run.io_bound(database.api_search_person, name, role)
    if result_container.is_deleted:
        return
    if name != link_person.value.strip() or role != role_toggle.value:
        return

    with result_container:
        if not people:
            ui.label('Персоналии не найдены. Проверьте имя.').classes(
                'text-gray-500 text-center w-full'
            )
            return

        ui.label('Уточните, кого вы искали:').classes('text-lg font-bold')
        people_row = ui.row().classes('w-full gap-2 flex-wrap')
        filmography_container = ui.column().classes('w-full')
        selected = []
        selection_request = 0

        async def toggle_person(person_id, full_name, button):
            nonlocal selection_request
            selection_request += 1
            request = selection_request

            if selected:
                previous_button = selected.pop()
                previous_button.props(add='outline')
                if previous_button is button:
                    filmography_container.clear()
                    return

            selected.append(button)
            button.props(remove='outline')
            await show_filmography(
                person_id, full_name, role, filmography_container,
                is_current=lambda: request == selection_request,
            )

        with people_row:
            for person_id, full_name in people:
                button = ui.button(full_name).props(
                    'outline dense no-caps rounded unelevated'
                ).classes('px-3')
                button.on_click(
                    lambda person_id=person_id, full_name=full_name, button=button:
                    toggle_person(person_id, full_name, button)
                )


def format_filmography_title(title):
    match = re.fullmatch(r'(.+), (The|An|A)( \(\d{4}\))?', title)
    if not match:
        return title
    name, article, year = match.groups()
    if name.startswith("'"):
        name = name[:1] + name[1:2].upper() + name[2:]

    return f'{article} {name}{year or ""}'


async def show_filmography(person_id, full_name, role, container, is_current):
    container.clear()
    movies = await run.io_bound(database.api_get_filmography, person_id, role)
    movies = [(film_id, format_filmography_title(title)) for film_id, title in movies]
    movies.sort(key=lambda movie: movie[1].casefold())
    username = app.storage.user.get('username')
    user_ratings = await saved_scores(username)

    if container.is_deleted or not is_current():
        return

    with container:
        ui.label(f'Фильмография: {full_name}').classes('text-lg font-bold')
        if not movies:
            ui.label('Фильмы не найдены').classes('text-gray-500')
            return

        for number, (film_id, title) in enumerate(movies, start=1):
            with ui.card().classes(
                'w-full bg-white border-l-4 border-l-emerald-500 p-3 gap-1'
            ):
                ui.label(f'{number}. {title}').classes('text-base font-bold text-gray-900')
                with ui.row().classes('items-center gap-2 mt-1'):
                    ui.label('Оценить:').classes('text-xs text-gray-500')
                    ui.rating(
                        value=user_ratings.get(film_id, 0),
                        max=5,
                        size='sm',
                        color='amber',
                        on_change=rating_handler(film_id),
                    )


@ui.page('/')
def main():
    ui.colors(primary='#0e7490')
    background = 'bg-gradient-to-r from-sky-600 to-teal-500'
    ui.query('.nicegui-content').classes('p-0 gap-0')
    current_user = app.storage.user.get('username')
    current_mode = app.storage.user.get('search_mode', 'genres')

    if current_mode == 'genres':
        label_choice = 'Предпочитаемые жанры'
        choice_options = GENRES
    else:
        label_choice = 'Настроение'
        choice_options = MOODS

    with ui.column().classes(f'w-full items-center {background} text-white pt-4 pb-14 px-4 min-h-56'):
        with ui.row().classes('w-full max-w-6xl mx-auto h-12 items-center'):
            if current_user:
                user_menu(current_user)
        ui.label('Умный поиск фильмов').classes('text-5xl font-bold text-center')
        ui.label('Укажите предпочтения зрителей, чтобы получить наилучшие рекомендации').classes(
            'text-xl text-center max-w-lg'
        )

    if not current_user:
        with ui.card().classes('w-full max-w-md mx-auto mt-8 p-6'):
            with ui.tabs().classes('w-full') as tabs:
                login_tab = ui.tab('Вход')
                register_tab = ui.tab('Регистрация')

            with ui.tab_panels(tabs, value=login_tab).classes('w-full'):
                with ui.tab_panel(login_tab).classes('gap-4'):
                    login_username = ui.input('Имя пользователя').classes('w-full')
                    login_password = ui.input(
                        'Пароль', password=True, password_toggle_button=True
                    ).classes('w-full')
                    ui.button(
                        'Войти', on_click=lambda: login(login_username, login_password)
                    ).classes('w-full')

                with ui.tab_panel(register_tab).classes('gap-4'):
                    reg_username = ui.input('Имя пользователя').classes('w-full')
                    reg_password = ui.input(
                        'Пароль', password=True, password_toggle_button=True
                    ).classes('w-full')
                    ui.button(
                        'Зарегистрироваться',
                        on_click=lambda: register(reg_username, reg_password),
                    ).classes('w-full')
        return

    with ui.column().classes('w-full max-w-6xl mx-auto p-6 gap-5 items-center'):
        ui.toggle(
            {'genres': 'По жанрам', 'mood': 'По настроению', 'person': 'По персоналии'},
            value=current_mode,
            on_change=change_mode,
        ).classes('w-full max-w-xl').props('spread')

        search_lock = Lock()

        if current_mode == 'person':
            async def search_person():
                async with search_lock:
                    await start_search_person(link_person, role_toggle, result_container)

            with ui.card().classes('w-full max-w-xl p-4 gap-3'):
                with ui.row().classes('w-full items-center gap-2 no-wrap'):
                    link_person = ui.input(label='Имя актёра/режиссёра').classes('flex-grow')
                    role_toggle = ui.toggle(
                        {'actor': 'Актёр', 'director': 'Режиссёр'},
                        value='actor',
                    ).props('unelevated toggle-color=primary text-color=black')
                ui.button(
                    'Найти фильмы',
                    on_click=search_person,
                ).classes('w-full')

            result_container = ui.column().classes('w-full max-w-xl')
            return

        link_data = []

        async def search_films():
            async with search_lock:
                await start_search_films(link_data, result_container)

        cards_container = ui.grid(columns=None).classes(
            'grid-cols-1 sm:grid-cols-2 gap-4 w-full max-w-2xl mx-auto'
        )
        with cards_container:
            with ui.card().classes(
                'w-full border-2 border-dashed border-gray-300 hover:border-primary '
                'cursor-pointer flex items-center justify-center min-h-[180px] shadow-none'
            ) as add_card:
                add_card.on(
                    'click',
                    lambda: add_friend(link_data, cards_container, add_card, label_choice, choice_options),
                )
                with ui.column().classes('items-center gap-1 text-gray-500'):
                    ui.icon('person_add', size='md')
                    ui.label('Добавить зрителя').classes('text-sm font-medium')

        ui.button(
            'Найти фильмы',
            on_click=search_films,
        ).classes('w-full max-w-xl')
        result_container = ui.column().classes('w-full max-w-xl')

        add_friend(link_data, cards_container, add_card, label_choice, choice_options)


database.prepare_users_db()
ui.run(port=8085, reload=False, storage_secret=token_urlsafe(32))
