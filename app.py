from nicegui import app, ui

# Заглушки API

users_db = {}
ratings_db = {}

def api_save_rating(username, film_id, score):
    if username not in ratings_db:
        ratings_db[username] = {}
    ratings_db[username][film_id] = score
    
def api_get_ratings(username):
    user_scores = ratings_db.get(username, {})
    return [{'id': film_id, 'title': f'Фильм №{film_id}', 'score': score}
            for film_id, score in user_scores.items()]

def api_delete_rating(username, film_id):
    if username in ratings_db and film_id in ratings_db[username]:
        del ratings_db[username][film_id]
        
def api_search_person(name, role):
    if role == 'actor':
        return [{'title': f'Фильм 1', 'year': 1991},
                {'title': f'Фильм 2', 'year': 1992}]
    else:
        return [{'title': f'Фильм 3', 'year': 1993},
                {'title': f'Фильм 4', 'year': 1994}]
    
def api_get_similar_movies(film_id):
    return [{'id': 1, 'title': f'Похожий фильм 1', 'year': 1995},
            {'id': 2, 'title': f'Похожий фильм 2', 'year': 1996},
            {'id': 3, 'title': f'Похожий фильм 3', 'year': 1997}]
        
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
    
    
def add_friend(link_data, cards_container, label_choice):
    friends_cnt = len(link_data) + 1
    with cards_container:
        with ui.card().classes('w-full') as card:
            if friends_cnt > 1:
                with ui.row().classes('w-full justify-end'):
                                    close_button = ui.button(icon = 'close',
                                                             color='grey').props('flat round dense size=sm')                
            link_name = ui.input(label = 'Имя').classes('w-full')
            link_choice = ui.input(label = label_choice).classes('w-full')
            link_data.append((link_name, link_choice))
            if friends_cnt > 1:
                close_button.on_click(lambda: (link_data.remove((link_name, link_choice)), card.delete()))


def rate_movie(film_id, score):
    username = app.storage.user.get('username')
    api_save_rating(username, film_id, score)
    ui.notify(f'Оценка {score}/5 сохранена!', type = 'positive')


def show_my_ratings():
    username = app.storage.user.get('username')
    with ui.dialog() as dialog, ui.card().classes('w-full max-w-md p-6 gap-3'):
        ui.label('Мои оценки').classes('text-xl font-bold')
        ratings = api_get_ratings(username)
        if not ratings:
            ui.label('У вас пока нет оценок').classes('text-gray-500')
        else:
            for item in ratings:
                with ui.row().classes('w-full items-center justify-between border-b pb-2'):
                    ui.label(f"{item['title']} — {item['score']}/5")
                    ui.button('Удалить', 
                              color='red', 
                              on_click = lambda film_id = item['id']: 
                              (api_delete_rating(username, film_id),
                              dialog.close(),
                              show_my_ratings())).props('flat dense')
                    
        ui.button('Закрыть', on_click=dialog.close).classes('w-full mt-2')
    dialog.open()


def start_search_films(link_data, result_container):
    friends = {}
    for name, choice in link_data:
        name = name.value.strip()
        choice = [item.strip() for item in choice.value.split(',') if item.strip()]
        friends[name] = choice 
        
    results = [{'id':1, 'title': '1. Toy Story (1995)',
                'explanation': 'Объяснение'},
               {'id':2, 'title': '2. Jumanji (1995)',
                'explanation': 'Объяснение'},
               {'id':3, 'title': '3. Grumpier Old Men (1995)',
                'explanation': 'Объяснение'}]
    
    result_container.clear()
    with result_container:
        ui.label('Лучший фильм для вашей компании:').classes('text-xl font-bold text-center w-full')
        for movie in results:
            with ui.card().classes('w-full bg-green-100 items-center text-center'):
                ui.label(movie['title']).classes('text-xl font-bold')
                ui.label(movie['explanation']).classes('text-sm text-gray-700')
                with ui.row().classes('items-center gap-1 mt-1'):
                    ui.label('Оценить:').classes('text-xs text-gray-500 mr-2')
                    for score in range(1, 6):
                        ui.button(str(score), 
                                  on_click = lambda m = movie, s = score: 
                                  rate_movie(m['id'], s)).props('outline dense size=sm')
                        
                similar_movies = api_get_similar_movies(movie['id'])
                if similar_movies:
                    ui.separator().classes('my-2 bg-green-300')
                    ui.label('Также может заинтересовать:').classes('text-xs font-bold text-gray-700')
                    with ui.row().classes('w-full justify-center gap-2 mt-1 flex-wrap'):
                        for similar_movie in similar_movies:
                            with ui.card().classes('bg-white px-3 py-1 shadow-none border border-green-200'):
                                ui.label(f"{similar_movie['title']} ({similar_movie['year']})").classes('text-xs text-gray-800')    
                                
        ui.button('Начать заново', on_click = lambda: ui.navigate.to('/'), 
                  color='grey').classes('w-full').props('outline')   
        
        
def start_search_person(link_person, role_toggle, person_results_container):
    name = link_person.value.strip()
    role = role_toggle.value
    
    if not name:
        ui.notify('Введите имя актёра или режиссёра', type = 'warning')
        return

    movies = api_search_person(name, role)
    person_results_container.clear()
    
    with person_results_container:
        if not movies:
            ui.label('Фильмы не найдены').classes('text-white text-sm italic')
        else:
            if role == 'actor':
                label_role = 'актёра'
            else:
                label_role = 'режиссёра'
            ui.label(f'Фильмы {label_role}:').classes('text-white font-bold text-sm mt-1')
            with ui.column().classes('w-full gap-2'):
                for movie in movies:
                    with ui.card().classes('w-full p-2 bg-white text-black flex-row justify-between items-center'):
                        ui.label(f"{movie['title']} ({movie['year']})").classes('text-sm font-medium')

        
@ui.page('/')
def main():
    ui.query('.nicegui-content').classes('p-0 gap-0')
    current_user = app.storage.user.get('username')  
    current_mode = app.storage.user.get('search_mode', 'genres')
    if current_mode == 'genres':
        label_choice = 'Предпочитаемые жанры' 
    else:
        label_choice = 'Настроение'
    
    with ui.column().classes('w-full items-center bg-primary text-white pt-4 pb-14 px-4 gap-3'):
        with ui.row().classes('w-full justify-end h-12 items-center'):
            if current_user:
                with ui.row().classes('w-full justify-end'):
                    with ui.button(icon = 'person', color = 'black').classes('mr-7').props('flat round size = lg'):
                        with ui.menu().props('anchor="bottom middle" self="top middle"'):
                            ui.menu_item(f'{current_user}').classes('w-full text-center').props('disable')
                            ui.separator()
                            ui.menu_item('Мои оценки', on_click = show_my_ratings).classes('w-full text-center')
                            ui.menu_item('Выйти', on_click = logout).classes('w-full text-center') 
        ui.label('Умный поиск фильмов').classes('text-5xl font-bold text-center')
        ui.label('Укажите предпочтения зрителей, чтобы получить наилучшие рекомендации'
                 ).classes('text-xl text-center max-w-lg')   
        
        with ui.column().classes('w-full max-w-xl mt-4 gap-2'):
            with ui.row().classes('w-full bg-white rounded-lg p-2 items-center gap-2 no-wrap'):
                link_person = ui.input(placeholder = 'Поиск фильмов по персоналии').classes('flex-grow').props('dense borderless')
                role_toggle = ui.toggle({'actor': 'Актёр', 'director': 'Режиссёр'}, 
                                        value = 'actor').props('dense unelevated toggle-color=primary text-color=black')
                ui.button(icon = 'search', 
                          on_click = lambda: start_search_person(link_person, role_toggle, person_results_container)
                          ).props('round dense color=primary')
            person_results_container = ui.column().classes('w-full')        
        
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

    link_data = []
    with ui.column().classes('w-full max-w-xl mx-auto p-6 gap-4'):
        ui.toggle({'genres': 'По жанрам', 'mood': 'По настроению'},
                  value = current_mode,
                  on_change = change_mode).classes('w-full').props('spread')
        cards_container = ui.column().classes('w-full gap-4')
        ui.button('Добавить зрителя', on_click = lambda: add_friend(link_data, cards_container, label_choice)
                  ).classes('w-full').props('outline')
        ui.button('Найти фильм', on_click = lambda: start_search_films(link_data, result_container),
                  ).classes('w-full')
        result_container = ui.column().classes('w-full')

    add_friend(link_data, cards_container, label_choice)    
    
    
ui.run(port = 8085, storage_secret = 'super-secret-key-123')
