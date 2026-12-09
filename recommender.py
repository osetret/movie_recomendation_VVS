from math import sqrt

def build_film_vector(film):
    vector = {}
    # все 1 - жанр есть у фильма, остальные не хранятся в словаре (вес 0)
    for genre in film['genres']:
        vector[genre] = 1
    return vector 

def build_taste_vector(liked_genres):
    taste_vector = {}
    for genre in liked_genres:
        taste_vector[genre] = 1
    return taste_vector

def build_taste_from_ratings(ratings, films_by_id):
    profile = {}
    ratings = {film_id: rating for film_id, rating in ratings.items() if film_id in films_by_id}
    if len(ratings) == 0:
        return {}
    else:
        # считаем среднее, так как каждый человек считает оценки по-разному (для одно 3 - плохо, для другого - очень хорошо)
        average_rating = sum(ratings.values())/len(ratings)
        for id, rating in ratings.items():
            weight = rating - average_rating
            card = films_by_id[id]
            film_genres = card['genres']
            for genre in film_genres:
                genre_weight = profile.get(genre, 0)
                genre_weight += weight 
                profile[genre] = genre_weight
        return profile

def build_group_profile(friends, ratings_by_friend, films_by_id):
    profiles = {}
    for friend in friends:
        ratings = ratings_by_friend.get(friend, {})
        profile = build_taste_from_ratings(ratings, films_by_id)
        length = vector_length(profile)
        # при отстутствии оценок или их равенстве смотрим по жанрам
        if length == 0:
            profile = build_taste_vector(friends[friend])
        profiles[friend] = profile
    return profiles

def vector_length(weights):
    square_sum = 0
    for weight in weights.values():
        square_sum += weight**2
    return sqrt(square_sum)
    
def cosine_similarity(vector, taste_vector):
    cosine_sum = 0
    for genre_name, film_rating in vector.items():
        viewer_rating = taste_vector.get(genre_name, 0)
        cosine_sum += film_rating * viewer_rating
    length_for_vector = vector_length(vector)
    length_for_taste_vector = vector_length(taste_vector)
    # функция вернет 0, если хотя бы один вектор нулевой (предотвращение ошибки деления на 0)
    if length_for_vector == 0 or length_for_taste_vector == 0:
        return 0
    return cosine_sum/(length_for_taste_vector * length_for_vector)

def score_for_film(film_vector, picked_genres):
    taste_vector = build_taste_vector(picked_genres)
    return cosine_similarity(film_vector, taste_vector)

def score_for_group(film, friends):
    scores = {}
    # вектор фильма - одинаков для всех, предпочтения у каждого свои 
    film_vector = build_film_vector(film)
    for name, liked_genres in friends.items():
        score_count = score_for_film(film_vector, liked_genres)
        scores[name] = score_count
    return scores

def score_for_profiles(film, profiles):
    scores = {}
    vector = build_film_vector(film)
    for name, profile in profiles.items():
        scores[name] = cosine_similarity(vector, profile)
    return scores

def match_moods(film, moods):
    picked_moods = film['moods']
    moods_similarity = []
    for mood in moods:
        if mood in picked_moods:
            moods_similarity.append(mood)
    return moods_similarity

def search_by_mood(films, moods):
    results = []
    # теги также сохраняются для пояснения выбора
    for film in films:
        matches = match_moods(film, moods)
        if len(matches) != 0:
            results.append({'film': film, 'matched_moods': matches})
    results.sort(key=lambda result: len(result['matched_moods']), reverse=True)
    return results

def search_by_genre(films, genres):
    results = []
    for film in films:
        film_vector = build_film_vector(film)
        score = score_for_film(film_vector, genres)
        if score > 0:
            results.append({'film': film, 'score': score})
    results.sort(key=lambda result: result['score'], reverse=True)
    return results

def search_by_profile(films, profile, ratings):
    results = []
    for film in films:
        if film['id'] in ratings:
            # пропускаем уже оцененные фильмы
            continue
        else:
            score = cosine_similarity(profile, build_film_vector(film))
            if score > 0:
                results.append({'film': film, 'score': score})
    results.sort(key=lambda result: result['score'], reverse=True)
    return results

def rank_for_group(films, profiles, wanted_moods):
    if len(profiles) == 0:
        return []
    else:
        results = []
        for film in films:
            scores = score_for_profiles(film, profiles)
            worst_score = min(scores.values())
            average_score = sum(scores.values())/len(scores)
            matched_moods = match_moods(film, wanted_moods)
            has_genre_match = any(score > 0 for score in scores.values())
            if not has_genre_match and not matched_moods:
                continue
            results.append({'film': film, 'scores': scores, 'worst_score': worst_score, 'average_score': average_score, 'matched_moods': matched_moods})
        # порядок: сначала зритель с самой низкой оценкой(принцип наименьшего недовольста), затем ощущения, потом средний балл
        results.sort(key=lambda result: (result['worst_score'], len(result['matched_moods']), result['average_score']), reverse=True)
        top_results = results[:3]
        for top_result in top_results:
            genre_reasons = {}
            for name, profile in profiles.items():
                genre_reasons[name] = explain_genres(top_result['film'], profile)
            top_result['genre_reasons'] = genre_reasons
        return top_results

def explain_genres(film, profile):
    positive_genres = []
    negative_genres = []
    for genre in film['genres']:
        genre_score = profile.get(genre, 0)
        if genre_score > 0:
            positive_genres.append(genre)
        elif genre_score < 0:
            negative_genres.append(genre)
        else:
            continue
    return {'positive_genres': positive_genres, 'negative_genres': negative_genres}

def find_similar_films(film, films):
    results = []
    vector = build_film_vector(film)
    for candidate in films:
        # если не отбросить сам фильм - он окажется в подборке, так как векторы буквально совпадают
        if candidate['id'] == film['id']:
            continue
        candidate_vector = build_film_vector(candidate)
        score = cosine_similarity(vector, candidate_vector)
        if score > 0:
            results.append({'film': candidate, 'score': score})
    results.sort(key=lambda result: result['score'], reverse=True)
    return results[:3]


def pick_film(films, friends):
    if len(films) == 0 or len(friends) == 0:
        return None
    else:
        best_film = None
        film_score = None
        for film in films:
            scores = score_for_group(film, friends)
            worst = min(scores.values())
            total = sum(scores.values())
            # принцип наименьшего недовольства, сначала ориентируемся на худшую оценку, а затем только на сумму
            current_score = (worst, total)
            if film_score == None:
                film_score = current_score
                best_film = film
            elif film_score < current_score:
                film_score = current_score
                best_film = film
        return best_film

def recommend(films, friends, ratings_by_friend, wanted_moods):
    films_by_id = {}
    for film in films:
        film_id = film['id']
        films_by_id[film_id] = film
    profiles = build_group_profile(friends, ratings_by_friend, films_by_id)
    results = rank_for_group(films, profiles, wanted_moods)
    for result in results:
        candidate = result['film']
        similar_films = find_similar_films(candidate, films)
        result['similar_films'] = similar_films
    return results
            
            