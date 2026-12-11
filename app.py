from nicegui import app, ui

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
    'romance': 'Мелодрама',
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

# Заглушки API

users_db = {}
ratings_db = {}

def api_save_rating(username, film_id, score):
    if username not in ratings_db:
        ratings_db[username] = {}
    ratings_db[username][film_id] = score
    return True
    
def api_get_ratings(username):
    user_scores = ratings_db.get(username, {})
    return [{'id': film_id, 'title': f'Фильм №{film_id}', 'score': score}
            for film_id, score in user_scores.items()]

def api_delete_rating(username, film_id):
    if username in ratings_db and film_id in ratings_db[username]:
        del ratings_db[username][film_id]
        
def api_search_person(name, role):
    people_by_role = {
        'actor': [('actor_1', 'Том Хэнкс'), ('actor_2', 'Том Харди')],
        'director': [('director_1', 'Стивен Спилберг'), ('director_2', 'Стивен Содерберг')],
    }
    query = name.casefold()
    return [(person_id, full_name)
            for person_id, full_name in people_by_role.get(role, [])
            if query in full_name.casefold()]

def api_get_filmography(person_id, role):
    demo_filmographies = {
        ('actor', 'actor_1'): [(1, 'Форрест Гамп (1994)')],
        ('actor', 'actor_2'): [(2, 'Безумный Макс: Дорога ярости (2015)')],
        ('director', 'director_1'): [(3, 'Парк юрского периода (1993)')],
        ('director', 'director_2'): [(4, 'Одиннадцать друзей Оушена (2001)')],
    }
    return demo_filmographies.get((role, person_id), [])

def api_get_similar_movies(film_id):
    return [{'id': 1, 'title': f'Похожий фильм 1', 'year': 1995},
            {'id': 2, 'title': f'Похожий фильм 2', 'year': 1996},
            {'id': 3, 'title': f'Похожий фильм 3', 'year': 1997}]

def api_get_personal_recommendations(user_ratings):
    return [{'id': 1, 'title': 'Начало (2010)'},
            {'id': 2, 'title': 'Интерстеллар (2014)'},
            {'id': 3, 'title': 'Остров проклятых (2010)'}]
        
# Далее GUI

def login(link_username, link_password):
    name = link_username.value.strip()
    password = link_password.value.strip()
    if not name or not password:
        ui.notify('Заполните все поля для входа', type = 'warning')
        return
    if name not in users_db or users_db[name] != password:
        ui.notify('Неверное имя или пароль', type = 'negative')
        return
    app.storage.user['username'] = name
    ui.navigate.to('/')


def register(link_username, link_password):
    name = link_username.value.strip()
    password = link_password.value.strip()
    if not name or not password:
        ui.notify('Имя и пароль не могут быть пустыми', type = 'warning')
        return
    if name in users_db:
        ui.notify('Это имя уже занято, выберите другое', type = 'negative')
        return
    users_db[name] = password
    app.storage.user['username'] = name
    ui.notify('Регистрация прошла успешно!', type = 'positive')
    ui.navigate.to('/')
    
    
def logout():
    app.storage.user.clear()
    ui.navigate.to('/')    


def change_mode(mode):
    app.storage.user['search_mode'] = mode.value
    ui.navigate.to('/')
    
    
def update_grid_layout(cards_container, link_data):    
    cards_container.classes(remove = 'max-w-2xl max-w-6xl sm:grid-cols-2 lg:grid-cols-4')
    if len(link_data) == 1:
        cards_container.classes(add = 'max-w-2xl sm:grid-cols-2')
    else:
        cards_container.classes(add = 'max-w-6xl sm:grid-cols-2 lg:grid-cols-4')


def add_friend(link_data, cards_container, add_card, label_choice, choice_options):
    friends_cnt = len(link_data) + 1
    with cards_container:
        with ui.card().classes('w-full p-4 relative') as card:
            link_name = ui.input(label = 'Имя').classes('w-full')
            selected_choices = []
            def toggle_choice(key, button):
                if key in selected_choices:
                    selected_choices.remove(key)
                    button.props(add = 'outline')
                else:
                    selected_choices.append(key)
                    button.props(remove = 'outline')
            ui.label(label_choice).classes('text-sm font-medium')
            with ui.row().classes('w-full gap-2 flex-wrap'):
                for key, label in choice_options.items():
                    button = ui.button(label).props('outline dense no-caps rounded')
                    button.on_click( lambda key = key, button = button: toggle_choice(key, button))
            pair = (link_name, selected_choices)
            link_data.append(pair)
            
            if friends_cnt > 1:
                close_button = ui.button(icon = 'close', color = 'grey') \
                    .props('flat round dense size=sm') \
                    .classes('absolute top-2 right-2 z-10')
                def remove_friend():
                    link_data.remove(pair)
                    card.delete()
                    update_grid_layout(cards_container, link_data)
                close_button.on_click(remove_friend)

    add_card.move(cards_container)
    update_grid_layout(cards_container, link_data)


def rate_movie(film_id, score):
    # Ноль у звёзд означает, что оценка не выбрана
    if not score:
        return

    username = app.storage.user.get('username')
    if not username:
        ui.notify('Войдите, чтобы оценить фильм.', type = 'warning')
        return

    if api_save_rating(username, film_id, score):
        ui.notify(f'Оценка {score}/5 сохранена.', type = 'positive')
    else:
        ui.notify('Не удалось сохранить оценку. Попробуйте ещё раз.', type='negative')
    
    
def user_menu(username):
    with ui.button(icon = 'person', color = 'black').props('flat round size=lg'):
        with ui.menu().props('anchor="bottom middle" self="top middle"').classes('p-1'):
            ui.menu_item(username).classes('w-full text-center justify-center font-bold').props('disable')        
            ui.separator()
            with ui.menu_item(on_click = show_my_ratings):
                with ui.row().classes('items-center gap-2'):
                    ui.icon('star_outline', size = 'xs', color = 'amber')
                    ui.label('Мои оценки')
            with ui.menu_item(on_click = logout).classes('text-red'):
                with ui.row().classes('items-center gap-2'):
                    ui.icon('logout', size = 'xs')
                    ui.label('Выйти')
                    
                    
def show_personal_recommendations(ratings):
    recommendations = api_get_personal_recommendations(ratings)
    username = app.storage.user.get('username')
    user_ratings = ratings_db.get(username, {})
    
    with ui.dialog() as rec_dialog, ui.card().classes('w-full max-w-lg p-6 gap-3'):
        ui.label('Персональная подборка').classes('text-xl font-bold')
        # При пустой подборке окно всё равно можно закрыть
        if not recommendations:
            ui.label(
                'Пока нет персональных рекомендаций. Попробуйте оценить больше фильмов.'
            ).classes('text-gray-500')
        for movie in recommendations:
            current_score = user_ratings.get(movie['id'], 0)
            with ui.card().classes('w-full bg-white border-l-4 border-l-yellow-500 p-3 gap-1'):
                ui.label(movie['title']).classes('text-base font-bold text-gray-900')
                with ui.row().classes('items-center gap-2 mt-1'):
                    ui.label('Оценить:').classes('text-xs text-gray-500')
                    ui.rating(value = current_score,
                              max = 5,
                              size = 'sm',
                              color = 'amber',
                              on_change = lambda evaluate, m = movie: rate_movie(m['id'], evaluate.value)
                    )
        ui.button('Закрыть', on_click = rec_dialog.close).classes('w-full mt-2').props('outline')
    rec_dialog.open()


def show_my_ratings():
    username = app.storage.user.get('username')
    with ui.dialog() as dialog, ui.card().classes('w-full max-w-md p-6 gap-3'):
        ui.label('Мои оценки').classes('text-xl font-bold')
        ratings = api_get_ratings(username)
        if not ratings:
            ui.label('У вас пока нет оценок').classes('text-gray-500')
        else:
            with ui.column().classes('w-full gap-2'):
                for item in ratings:
                    with ui.row().classes('w-full items-center justify-between border-b pb-2 last:border-none'):
                        ui.label(f"{item['title']} — {item['score']}/5")
                        ui.button('Удалить', 
                                  color = 'red', 
                                  on_click = lambda film_id = item['id']: 
                                  (api_delete_rating(username, film_id),
                                  dialog.close(),
                                  show_my_ratings())).props('flat dense')            
            ui.button('Подобрать для меня', 
                      on_click = lambda: (dialog.close(), show_personal_recommendations(ratings))
                      ).classes('w-full mt-2')            
                    
        ui.button('Закрыть', on_click = dialog.close).classes('w-full mt-2').props('outline')
    dialog.open()
   

def start_search_films(link_data, result_container):
    result_container.clear()
    friends = {}

    for number, (name_input, selected_choices) in enumerate(link_data, start = 1):
        name = name_input.value.strip() or f'Зритель {number}'
        if name in friends:
            ui.notify(f'Имя «{name}» повторяется. Укажи разные имена.', type = 'warning')
            return
        friends[name] = selected_choices.copy()
    
    if not any(friends.values()):
            ui.notify('Выбери хотя бы один жанр или настроение.', type = 'warning')
            return
        
    results = [{'id':1, 'title': '1. Toy Story (1995)',
                'explanation': 'Объяснение'},
               {'id':2, 'title': '2. Jumanji (1995)',
                'explanation': 'Объяснение'},
               {'id':3, 'title': '3. Grumpier Old Men (1995)',
                'explanation': 'Объяснение'}]
    
    if not results:
        with result_container:
            ui.label(
                'Фильмы не найдены. Попробуйте выбрать другие жанры или настроения.'
            ).classes('text-gray-500 text-center w-full')
        return
    username = app.storage.user.get('username')
    user_ratings = ratings_db.get(username, {})    

    with result_container:
        ui.label('Лучшие фильмы для вашей компании:').classes('text-xl font-bold text-center w-full')
        for movie in results:
            current_score = user_ratings.get(movie['id'], 0)
            with ui.card().classes('w-full bg-white border-l-4 border-l-emerald-500 p-4 gap-2'):
                ui.label(movie['title']).classes('text-lg font-bold text-gray-900')
                ui.label(movie['explanation']).classes('text-sm text-gray-600')
                with ui.row().classes('items-center gap-2 mt-1'):
                    ui.label('Оценить:').classes('text-xs text-gray-500')
                    ui.rating(value = current_score,
                              max = 5,
                              size = 'sm',
                              color = 'amber',
                              on_change = lambda evaluate, m = movie: rate_movie(m['id'], evaluate.value)
                    )
                        
                similar_movies = api_get_similar_movies(movie['id'])
                if similar_movies:
                    with ui.expansion('Также может заинтересовать') \
                            .classes('w-full text-xs text-gray-600 mt-1 border-t pt-1') \
                            .props('dense header-class="px-0 text-xs font-medium"'):
                        with ui.row().classes('w-full gap-2 flex-wrap pt-2 pb-1'):
                            for similar_movie in similar_movies:
                                ui.label(f"{similar_movie['title']} ({similar_movie['year']})") \
                                    .classes('text-xs text-gray-700 bg-gray-100 px-3 py-1 rounded-full')
 
        ui.button('Начать заново', on_click = lambda: ui.navigate.to('/')
                  ).classes('w-full mt-2').props('outline')


def start_search_person(link_person, role_toggle, result_container):
    result_container.clear()
    name = link_person.value.strip()
    role = role_toggle.value

    if not name:
        ui.notify('Введите имя актёра или режиссёра', type = 'warning')
        return

    people = api_search_person(name, role)

    with result_container:
        if not people:
            ui.label('Персоналии не найдены. Проверьте имя.'
                     ).classes('text-gray-500 text-center w-full')
            return

        ui.label('Уточните, кого вы искали:').classes('text-lg font-bold')
        selected = []

        def toggle_person(person_id, full_name, button):
            if button in selected:
                selected.clear()
                button.props(add = 'outline')
                filmography_container.clear()
            else:
                if selected:
                    selected[0].props(add = 'outline')
                selected.clear()
                selected.append(button)
                button.props(remove = 'outline')
                show_filmography(person_id, full_name, role, filmography_container)

        with ui.row().classes('w-full gap-2 flex-wrap'):
            for person_id, full_name in people:
                button = ui.button(full_name).props('outline dense no-caps rounded unelevated').classes('px-3')
                button.on_click(lambda person_id = person_id, full_name = full_name, button = button:
                                toggle_person(person_id, full_name, button)
                )

        filmography_container = ui.column().classes('w-full')


def show_filmography(person_id, full_name, role, container):
    container.clear()
    movies = api_get_filmography(person_id, role)
    username = app.storage.user.get('username')
    user_ratings = ratings_db.get(username, {})

    with container:
        ui.label('Фильмография:').classes('text-lg font-bold')
        if not movies:
            ui.label('Фильмы не найдены').classes('text-gray-500')
            return
        for idx, (film_id, title) in enumerate(movies, 1):
            with ui.card().classes('w-full bg-white border-l-4 border-l-emerald-500 p-3 gap-1'):             
                ui.label(f'{idx}. {title}').classes('text-base font-bold text-gray-900')
                with ui.row().classes('items-center gap-2'):
                    ui.label('Оценить:').classes('text-xs text-gray-500')
                    ui.rating(value = user_ratings.get(film_id, 0),
                              max = 5,
                              size = 'sm',
                              color = 'amber',
                              on_change = lambda evaluate, film_id = film_id: rate_movie(film_id, evaluate.value)
                    )
                
    
@ui.page('/')
def main():
    ui.colors(primary = '#0e7490')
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
        with ui.row().classes('w-full max-w-6xl justify-end h-12 items-center'):
            if current_user:
                user_menu(current_user)
        ui.label('Умный поиск фильмов').classes('text-5xl font-bold text-center')
        ui.label('Укажите предпочтения зрителей, чтобы получить наилучшие рекомендации'
                 ).classes('text-xl text-center max-w-lg')   
        
    if not current_user:
        with ui.card().classes('w-full max-w-md mx-auto mt-8 p-6'):
            with ui.tabs().classes('w-full') as tabs:
                login_tab = ui.tab('Вход')
                register_tab = ui.tab('Регистрация')
            with ui.tab_panels(tabs, value = login_tab).classes('w-full'):
                with ui.tab_panel(login_tab).classes('gap-4'):
                    login_username = ui.input('Имя пользователя').classes('w-full')
                    login_password = ui.input('Пароль', 
                                              password = True, 
                                              password_toggle_button = True).classes('w-full')
                    ui.button('Войти', on_click = lambda: login(login_username, login_password)
                              ).classes('w-full')
                with ui.tab_panel(register_tab).classes('gap-4'):
                    reg_username = ui.input('Имя пользователя').classes('w-full')
                    reg_password = ui.input('Пароль', 
                                            password = True, 
                                            password_toggle_button = True).classes('w-full')
                    ui.button('Зарегистрироваться', on_click = lambda: register(reg_username, reg_password)
                              ).classes('w-full')
        return

    with ui.column().classes('w-full max-w-6xl mx-auto p-6 gap-5 items-center'):
        
        ui.toggle({'genres': 'По жанрам', 'mood': 'По настроению', 'person': 'По персоналии'},
                  value = current_mode,
                  on_change = change_mode).classes('w-full max-w-xl').props('spread')
        
        if current_mode == 'person':
            with ui.card().classes('w-full max-w-xl p-4 gap-3'):
                with ui.row().classes('w-full items-center gap-2 no-wrap'):
                    link_person = ui.input(label = 'Имя актёра/режиссёра').classes('flex-grow')
                    role_toggle = ui.toggle({'actor': 'Актёр', 'director': 'Режиссёр'}, 
                                            value = 'actor').props('unelevated toggle-color=primary text-color=black')
                ui.button('Найти фильмы', 
                          on_click = lambda: start_search_person(link_person, role_toggle, result_container)
                          ).classes('w-full')
            result_container = ui.column().classes('w-full max-w-xl')
        else:
            link_data = []
            cards_container = ui.grid(columns = None).classes('grid-cols-1 sm:grid-cols-2 gap-4 w-full max-w-2xl mx-auto')
            with cards_container:
                with ui.card().on('click', lambda: add_friend(link_data, cards_container, add_card, label_choice, choice_options))\
                     .classes('w-full border-2 border-dashed border-gray-300 hover:border-primary '
                              'cursor-pointer flex items-center justify-center min-h-[180px] shadow-none') as add_card:
                    with ui.column().classes('items-center gap-1 text-gray-500'):
                        ui.icon('person_add', size='md')
                        ui.label('Добавить зрителя').classes('text-sm font-medium')

            ui.button('Найти фильмы', on_click = lambda: start_search_films(link_data, result_container),
                      ).classes('w-full max-w-xl')
            result_container = ui.column().classes('w-full max-w-xl')

            add_friend(link_data, cards_container, add_card, label_choice, choice_options)

ui.run(port = 8085, storage_secret = 'super-secret-key-123')    
