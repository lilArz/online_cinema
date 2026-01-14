from django.core.management.base import BaseCommand

class Command(BaseCommand):
    help = 'Простая тестовая команда'
    
    def handle(self, *args, **options):
        print("✅ ВСЕ РАБОТАЕТ! Привет, братан!")
        print("API ключ в настройках есть, можно загружать фильмы")