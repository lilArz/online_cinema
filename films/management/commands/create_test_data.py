from django.core.management.base import BaseCommand
from films.models import Hall, Seat
import random

class Command(BaseCommand):
    help = 'Create seats for halls with different types'
    
    def handle(self, *args, **options):
        halls = Hall.objects.all()
        
        for hall in halls:
            print(f"Создаем места для зала: {hall.name}")
            
            # Удаляем старые места, чтобы не дублировать
            Seat.objects.filter(hall=hall).delete()
            
            # Создаем места с разными типами
            for row in range(1, hall.rows + 1):
                for seat_num in range(1, hall.seats_per_row + 1):
                    
                    # Определяем тип места
                    seat_type = 'standard'
                    
                    # VIP места в первых 2 рядах
                    if row <= 2:
                        seat_type = 'vip'
                    
                    # Парные места (каждое 3е место в рядах 3-5)
                    elif 3 <= row <= 5 and seat_num % 3 == 0:
                        seat_type = 'couple'
                    
                    # Премиум места в центральных рядах
                    elif 6 <= row <= 8 and 5 <= seat_num <= hall.seats_per_row - 4:
                        seat_type = 'premium'
                    
                    # Места для инвалидов в первом и последнем ряду
                    elif row == hall.rows and seat_num in [1, hall.seats_per_row]:
                        seat_type = 'disabled'
                    
                    # Некоторые места заблокированы (ремонт)
                    is_blocked = random.random() < 0.02  # 2% мест заблокированы
                    
                    Seat.objects.create(
                        hall=hall,
                        row=row,
                        seat=seat_num,
                        seat_type=seat_type,
                        is_blocked=is_blocked
                    )
            
            print(f"  Создано: {hall.seats.count()} мест")
        
        self.stdout.write(self.style.SUCCESS('✅ Места созданы!'))