import requests
from django.core.management.base import BaseCommand
from django.conf import settings
from films.models import Film

class Command(BaseCommand):
    help = 'Search film by name'
    
    def add_arguments(self, parser):
        parser.add_argument('query', type=str, help='Film name to search')
    
    def handle(self, *args, **options):
        API_KEY = settings.POISKKINO_API_KEY
        
        response = requests.get(
            'https://api.poiskkino.dev/movie/search',
            headers={'X-API-Key': API_KEY},
            params={
                'page': 1,
                'limit': 10,
                'query': options['query']
            }
        )
        
        if response.status_code == 200:
            data = response.json()
            films = data.get('docs', [])
            
            self.stdout.write(f'Found {len(films)} films:')
            for film in films:
                self.stdout.write(f"- {film.get('name')} ({film.get('year')}) - Rating: {film.get('rating', {}).get('kp')}")
        else:
            self.stdout.write(self.style.ERROR(f'Error: {response.status_code}'))