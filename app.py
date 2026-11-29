from nicegui import ui

ui.query('.nicegui-content').classes('p-0 gap-0')

friends_cnt = 0
link_data = []

with ui.column().classes('w-full items-center bg-primary text-white py-14 px-5 gap-3'):
    ui.label('Умный поиск фильмов').classes('text-5xl font-bold text-center')
    ui.label('Укажите предпочтения зрителей, чтобы получить наилучшие рекомендации').classes(
        'text-xl text-center max-w-lg')
    
with ui.column().classes('w-full max-w-xl mx-auto p-6 gap-4'):
    cards_container = ui.column().classes('w-full gap-4')
    add_button = ui.button('Добавить зрителя').classes('w-full').props('outline')
    search_button = ui.button('Найти фильм').classes('w-full')
    result_container = ui.column().classes('w-full')

def add_friend():
    global friends_cnt
    friends_cnt += 1
    with cards_container:
        with ui.card().classes('w-full'):
            ui.label(f'Зритель {friends_cnt}').classes('text-lg font-bold')
            link_name = ui.input(label = 'Имя').classes('w-full')
            link_movies = ui.input(label = 'Предпочитаемые жанры').classes('w-full')
            link_data.append((link_name, link_movies))

def reset():
    global friends_cnt
    friends_cnt = 0
    link_data.clear()          
    cards_container.clear()    
    result_container.clear()   
    add_friend()       

def start_search():
    friends = {}
    for name, movies in link_data:
        name = name.value.strip()
        movies = [item.strip() for item in movies.value.split(',') if item.strip()]
        friends[name] = movies 
        
    result = "Интерстеллар"
    
    result_container.clear()
    with result_container:
        with ui.card().classes('w-full bg-green-100 items-center text-center'):
            ui.label('Лучший фильм для вашей компании:')
            ui.label(result).classes('text-2xl font-bold')
        ui.button('Начать заново', on_click = reset, color = 'grey').classes('w-full').props('outline')

add_button.on_click(add_friend)
search_button.on_click(start_search)
add_friend()

ui.run(port = 8085)
