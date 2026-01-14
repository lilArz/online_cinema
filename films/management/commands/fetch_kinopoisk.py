import requests
import os
from django.core.management.base import BaseCommand
from django.conf import settings
from films.models import Film, Genre
from datetime import datetime
import time

class Command(BaseCommand):
    help = 'Fetch films from PoiskKino API'
    
    def add_arguments(self, parser):
        parser.add_argument('--count', type=int, default=50, help='Number of films to fetch')
        parser.add_argument('--year', type=int, help='Filter by year')
        parser.add_argument('--genre', type=str, help='Filter by genre')
    
    def handle(self, *args, **options):
        API_KEY = settings.POISKKINO_API_KEY
        if not API_KEY:
            self.stdout.write(self.style.ERROR('POISKKINO_API_KEY not found in settings'))
            return
        
        BASE_URL = 'https://api.poiskkino.dev'
        headers = {
            'X-API-Key': API_KEY,
            'accept': 'application/json'
        }
        
        # Параметры запроса
        params = {
            'limit': min(options['count'], 100),
            'sortField': 'rating.kp',
            'sortType': '-1'
        }
        
        if options['year']:
            params['year'] = options['year']
        
        if options['genre']:
            params['genres.name'] = options['genre']
        
        try:
            self.stdout.write('Fetching films from PoiskKino...')
            
            response = requests.get(
                f'{BASE_URL}/movie',
                headers=headers,
                params=params
            )
            
            if response.status_code != 200:
                self.stdout.write(self.style.ERROR(f'API Error: {response.status_code}'))
                self.stdout.write(f'Response: {response.text}')
                return
            
            data = response.json()
            
            if not data.get('docs'):
                self.stdout.write(self.style.WARNING('No films found'))
                return
            
            total_films = len(data['docs'])
            self.stdout.write(f'Found {total_films} films')
            
            for i, film_data in enumerate(data['docs'], 1):
                self.process_film(film_data)
                self.stdout.write(f'Processed {i}/{total_films}: {film_data.get("name", "Unknown")}')
                
                if i % 10 == 0:
                    time.sleep(0.5)
            
            self.stdout.write(self.style.SUCCESS(f'Successfully processed {total_films} films!'))
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error: {str(e)}'))
    
    def process_film(self, film_data):
        if not film_data.get('id'):
            return
        
        # Обрабатываем жанры
        genres = []
        for genre_data in film_data.get('genres', []):
            genre_name = genre_data.get('name')
            if genre_name:
                genre, _ = Genre.objects.get_or_create(name=genre_name)
                genres.append(genre)
        
        # Получаем URL постера
        poster_url = ''
        if film_data.get('poster'):
            poster_data = film_data['poster']
            poster_url = poster_data.get('url') or ''
        
        # Парсим дату релиза
        release_date = None
        if film_data.get('releaseYears'):
            release_years = film_data['releaseYears']
            if release_years:
                year = release_years[0].get('start')
                if year:
                    try:
                        release_date = f"{year}-01-01"
                    except:
                        pass
        
        try:
            film, created = Film.objects.update_or_create(
                kinopoisk_id=film_data['id'],
                defaults={
                    'title': film_data.get('name', '') or film_data.get('alternativeName', ''),
                    'original_title': film_data.get('alternativeName', '') or film_data.get('enName', ''),
                    'description': film_data.get('description', '') or film_data.get('shortDescription', ''),
                    'year': film_data.get('year'),
                    'release_date': release_date,
                    'duration': film_data.get('movieLength'),
                    'poster_path': poster_url,
                    'rating_kinopoisk': film_data.get('rating', {}).get('kp'),
                    'rating_imdb': film_data.get('rating', {}).get('imdb'),
                    'country': ', '.join([c.get('name', '') for c in film_data.get('countries', [])]),
                    'age_rating': film_data.get('ageRating') or '',
                }
            )
            
            if genres:
                film.genres.set(genres)
            
            return film
            
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'Error processing film: {str(e)}'))
            return None