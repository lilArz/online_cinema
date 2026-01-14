import requests
from django.core.management.base import BaseCommand
from django.conf import settings

class Command(BaseCommand):
    help = 'Test PoiskKino API connection'
    
    def handle(self, *args, **options):
        API_KEY = settings.POISKKINO_API_KEY
        
        if not API_KEY:
            self.stdout.write(self.style.ERROR('API Key is empty! Check .env file'))
            return
        
        self.stdout.write(f'API Key: {API_KEY[:10]}...')
        
        # Простой тестовый запрос
        response = requests.get(
            'https://api.poiskkino.dev/movie',
            headers={
                'X-API-Key': API_KEY,
                'accept': 'application/json'
            },
            params={'limit': 1}
        )
        
        if response.status_code == 200:
            self.stdout.write(self.style.SUCCESS('API connection successful!'))
            data = response.json()
            if data.get('docs'):
                film = data['docs'][0]
                self.stdout.write(f'Test film: {film.get("name")}')
        else:
            self.stdout.write(self.style.ERROR(f'API Error: {response.status_code}'))
            self.stdout.write(f'Response: {response.text}')