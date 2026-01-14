import requests
import time
from django.core.management.base import BaseCommand
from django.conf import settings
from films.models import Film, Genre

class Command(BaseCommand):
    help = 'Загрузить фильмы с PoiskKino'
    
    def handle(self, *args, **options):
        print("🎬 Начинаем загрузку фильмов...")
        
        API_KEY = settings.POISKKINO_API_KEY
        
        if not API_KEY:
            print("❌ API ключ не найден!")
            return
        
        print(f"🔑 API ключ: {API_KEY[:8]}...")
        
        # Параметры запроса
        headers = {
            'X-API-Key': API_KEY,
            'accept': 'application/json'
        }
        
        params = {
            'limit': 20,  # 20 фильмов для начала
            'sortField': 'rating.kp',
            'sortType': '-1',  # по убыванию рейтинга
            'selectFields': 'id,name,year,rating,poster.url,genres.name'
        }
        
        try:
            print("🌐 Делаем запрос к API...")
            response = requests.get(
                'https://api.poiskkino.dev/movie',
                headers=headers,
                params=params,
                timeout=10
            )
            
            if response.status_code != 200:
                print(f"❌ Ошибка API: {response.status_code}")
                print(f"📄 Ответ: {response.text[:200]}")
                return
            
            data = response.json()
            films_data = data.get('docs', [])
            
            if not films_data:
                print("⚠️  Фильмы не найдены")
                return
            
            print(f"✅ Найдено {len(films_data)} фильмов")
            
            count = 0
            for film_data in films_data:
                try:
                    # Получаем или создаем фильм
                    film, created = Film.objects.update_or_create(
                        kinopoisk_id=film_data['id'],
                        defaults={
                            'title': film_data.get('name', 'Без названия'),
                            'year': film_data.get('year', 2024),
                            'rating_kinopoisk': film_data.get('rating', {}).get('kp', 0),
                        }
                    )
                    
                    # Добавляем жанры если есть
                    if 'genres' in film_data:
                        for genre_data in film_data['genres']:
                            genre_name = genre_data.get('name')
                            if genre_name:
                                genre, _ = Genre.objects.get_or_create(name=genre_name)
                                film.genres.add(genre)
                    
                    count += 1
                    status = "🆕 СОЗДАН" if created else "♻️  ОБНОВЛЕН"
                    print(f"{status} {count}. {film.title} ({film.year}) - рейтинг: {film.rating_kinopoisk}")
                    
                except Exception as e:
                    print(f"⚠️  Ошибка при обработке фильма: {str(e)}")
                    continue
            
            print(f"\n🎉 ГОТОВО! Обработано {count} фильмов")
            print(f"📊 Всего фильмов в базе: {Film.objects.count()}")
            
        except Exception as e:
            print(f"💥 Критическая ошибка: {str(e)}")