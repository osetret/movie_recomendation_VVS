# first version for recommendation system
import sys
from catalog import load_films, load_filmography
from recommender import pick_film, build_film_vector, build_taste_vector, cosine_similarity, search_by_mood, search_by_genre, build_taste_from_ratings, search_by_profile, rank_for_group, build_group_profile, find_similar_films

# тестовые данные для вывода просто в терминал
if len(sys.argv) < 2:
    print('Надо указать путь к БД')
    sys.exit()
else:
    db_path = sys.argv[1]
films = load_films(db_path)

friends = {
    'Аня': ['action', 'comedy'],
    'Борис': ['drama'],
}

demo_ratings = {
    2: 1,  # Jumanji (1995)
    3: 3,  # Grumpier Old Men (1995)
}
def print_similar_films(film, films):
    watch_also = find_similar_films(film, films)
    if len(watch_also) > 0:
        print('Также стоит посмотреть: ')
        for candidate in watch_also:
            similar_film = candidate['film']
            title = similar_film['title']
            score = candidate['score']
            print(title, round(score, 3))
wanted_moods = ['динамичный']
selected_film = pick_film(films, friends)
vector = build_film_vector(selected_film)
friend = build_taste_vector(friends['Аня'])
similarity = cosine_similarity(vector, friend)
mood_results = search_by_mood(films, ['dark', 'funny'])
if len(mood_results[:3]) == 0:
    print('Ничего не найднено')
else:
    for result in mood_results[:3]:
        movie = result['film']
        title = movie['title']
        matches = result['matched_moods']
        print(title, matches)
genre_results = search_by_genre(films, ['comedy'])
if len(genre_results[:3]) == 0:
    print('Ничего не найднено')
else:
    for result in genre_results[:3]:
        film = result['film']
        title = film['title']
        score = result['score']
        print(title, score)
films_by_id = {}
for film in films:
    film_id = film['id']
    films_by_id[film_id] = film 
profile = build_taste_from_ratings(demo_ratings, films_by_id)
profile_results = search_by_profile(films, profile, demo_ratings)
if len(profile_results[:3]) == 0:
    print('Ничего не найдено')
else:
    for result in profile_results[:3]:
        film = result['film']
        title = film['title']
        score = result['score']
        print(title, score)
        print_similar_films(film, films)
print(selected_film, round(similarity, 3))
ratings_by_friend = {'Аня': demo_ratings}
group_profile = build_group_profile(friends, ratings_by_friend, films_by_id)
rank = rank_for_group(films, group_profile, ['dark', 'funny'])
for result in rank:
    film = result['film']
    title = film['title']
    scores = result['scores']
    matched_moods = result['matched_moods']
    print(title, scores, matched_moods)
    reasons = result['genre_reasons']
    for name, reason in reasons.items():
        if len(reason['positive_genres']) > 0:
            print(name, reason['positive_genres'])
    print_similar_films(film, films)
print(load_filmography(db_path, 'nm0000229', 'director'))