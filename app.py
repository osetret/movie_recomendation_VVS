from nicegui import app, ui

users_db = {}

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
        with ui.card().classes('w-full'):
            link_name = ui.input(label = 'Имя').classes('w-full')
            link_choice = ui.input(label = label_choice).classes('w-full')
            link_data.append((link_name, link_choice))

def start_search(link_data, result_container):
    friends = {}
    for name, choice in link_data:
        name = name.value.strip()
        choice = [item.strip() for item in choice.value.split(',') if item.strip()]
        friends[name] = choice 
        
    result = "Интерстеллар"
    
    result_container.clear()
    with result_container:
        with ui.card().classes('w-full bg-green-100 items-center text-center'):
            ui.label('Лучший фильм для вашей компании:')
            ui.label(result).classes('text-2xl font-bold')
        ui.button('Начать заново', on_click = lambda: ui.navigate.to('/'), 
                  color='grey').classes('w-full').props('outline')
        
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
                            ui.menu_item('Выйти', on_click = logout).classes('w-full text-center') 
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

    link_data = []
    with ui.column().classes('w-full max-w-xl mx-auto p-6 gap-4'):
        ui.toggle({'genres': 'По жанрам', 'mood': 'По настроению'},
                  value = current_mode,
                  on_change = change_mode).classes('w-full').props('spread')
        cards_container = ui.column().classes('w-full gap-4')
        ui.button('Добавить зрителя', on_click = lambda: add_friend(link_data, cards_container, label_choice)
                  ).classes('w-full').props('outline')
        ui.button('Найти фильм', on_click = lambda: start_search(link_data, result_container),
                  ).classes('w-full')
        result_container = ui.column().classes('w-full')

    add_friend(link_data, cards_container, label_choice)    
    
ui.run(port = 8085, storage_secret = 'super-secret-key-123')
