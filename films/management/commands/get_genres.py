import requests
from django.core.management.base import BaseCommand
from django.conf import settings
from films.models import Genre

class Command(BaseCommand):
    help = 'Get available genres from PoiskKino'
    
    def handle(self, *args, **options):
        API_KEY = settings.POISKKINO_API_KEY
        
        response = requests.get(
            'https://api.poiskkino.dev/movie/possible-values-by-field',
            headers={'X-API-Key': API_KEY},
            params={'field': 'genres.name'}
        )
        
        if response.status_code == 200:
            genres_data = response.json()
            for genre in genres_data:
                name = genre.get('name')
                if name:
                    Genre.objects.get_or_create(name=name)
                    self.stdout.write(f'Added genre: {name}')
            
            self.stdout.write(self.style.SUCCESS(f'Total genres: {Genre.objects.count()}'))
        else:
            self.stdout.write(self.style.ERROR(f'Error: {response.status_code}'))