from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.conf import settings  # Добавляем для AUTH_USER_MODEL

class Cinema(models.Model):
    name = models.CharField(max_length=200)
    address = models.TextField()
    description = models.TextField(blank=True)
    contact_phone = models.CharField(max_length=20, blank=True)
    contact_email = models.EmailField(blank=True)
    
    def __str__(self):
        return self.name

class Hall(models.Model):
    cinema = models.ForeignKey(Cinema, on_delete=models.CASCADE, related_name='halls')
    name = models.CharField(max_length=100)  # "Зал 1", "IMAX"
    rows = models.IntegerField()  # количество рядов
    seats_per_row = models.IntegerField()  # мест в ряду
    
    @property
    def total_seats(self):
        return self.rows * self.seats_per_row
    
    def __str__(self):
        return f"{self.cinema.name} - {self.name}"

class Genre(models.Model):
    name = models.CharField(max_length=100)
    tmdb_id = models.IntegerField(unique=True, null=True, blank=True)
    
    def __str__(self):
        return self.name

class Film(models.Model):
    # Основная информация
    title = models.CharField(max_length=255)
    original_title = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    release_date = models.DateField(null=True, blank=True)
    
    # Изображения
    poster_path = models.CharField(max_length=500, blank=True)
    backdrop_path = models.CharField(max_length=500, blank=True)
    
    # ID из внешних API
    kinopoisk_id = models.IntegerField(null=True, blank=True, unique=True)
    
    # Рейтинги
    rating_kinopoisk = models.FloatField(null=True, blank=True)
    rating_imdb = models.FloatField(null=True, blank=True)
    
    # Техническая информация
    duration = models.IntegerField(null=True, blank=True)  # в минутах
    country = models.CharField(max_length=100, blank=True)
    year = models.IntegerField(null=True, blank=True)
    
    # Связи
    genres = models.ManyToManyField(Genre)
    
    # Дополнительно
    trailer_url = models.URLField(blank=True)
    age_rating = models.CharField(max_length=10, blank=True)  # "18+", "16+"
    
    def __str__(self):
        return self.title
    
    def get_poster_url(self):
        if self.poster_path:
            # Для Kinopoisk API путь полный, для TMDB нужно добавлять базовый URL
            return self.poster_path
        return "https://via.placeholder.com/500x750?text=No+Poster"
    
    def get_backdrop_url(self):
        if self.backdrop_path:
            return self.backdrop_path
        return ""
    
    @property
    def duration_formatted(self):
        if self.duration:
            hours = self.duration // 60
            minutes = self.duration % 60
            return f"{hours} ч {minutes} мин"
        return ""

class Session(models.Model):
    film = models.ForeignKey(Film, on_delete=models.CASCADE, related_name='sessions')
    hall = models.ForeignKey(Hall, on_delete=models.CASCADE, related_name='sessions')
    start_time = models.DateTimeField()
    end_time = models.DateTimeField(null=True, blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    
    class Format(models.TextChoices):
        _2D = '2D', '2D'
        _3D = '3D', '3D'
        IMAX = 'IMAX', 'IMAX'
        _4DX = '4DX', '4DX'
    
    format = models.CharField(max_length=10, choices=Format.choices, default=Format._2D)
    
    def save(self, *args, **kwargs):
        # Автоматически считаем время окончания
        if self.film.duration and self.start_time:
            self.end_time = self.start_time + timezone.timedelta(minutes=self.film.duration)
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.film.title} - {self.start_time.strftime('%d.%m %H:%M')}"

class Seat(models.Model):
    hall = models.ForeignKey(Hall, on_delete=models.CASCADE, related_name='seats')
    row = models.IntegerField()
    seat = models.IntegerField()  # место в ряду
    
    class SeatType(models.TextChoices):
        STANDARD = 'standard', 'Стандарт'
        VIP = 'vip', 'VIP'
        COUPLE = 'couple', 'Парные'
        DISABLED = 'disabled', 'Для инвалидов'
        PREMIUM = 'premium', 'Премиум'
    
    seat_type = models.CharField(max_length=10, choices=SeatType.choices, default=SeatType.STANDARD)
    is_blocked = models.BooleanField(default=False)  # для ремонта и т.п.
    
    class Meta:
        unique_together = ['hall', 'row', 'seat']
    
    def __str__(self):
        return f"Ряд {self.row}, Место {self.seat} ({self.get_seat_type_display()})"
    
    def get_price(self, base_price):
        """Возвращает цену места в зависимости от типа"""
        prices = {
            'standard': base_price,
            'vip': base_price * 1.5,
            'couple': base_price * 2,
            'disabled': base_price * 0.7,  # скидка
            'premium': base_price * 2,
        }
        return prices.get(self.seat_type, base_price)

class Booking(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='bookings', null=True, blank=True)
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name='bookings')
    seats = models.ManyToManyField(Seat)
    booking_time = models.DateTimeField(auto_now_add=True)
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    
    class Status(models.TextChoices):
        PENDING = 'pending', 'В обработке'
        CONFIRMED = 'confirmed', 'Подтвержден'
        CANCELLED = 'cancelled', 'Отменен'
        COMPLETED = 'completed', 'Завершен'
    
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    payment_id = models.CharField(max_length=100, blank=True)  # для интеграции с платежкой
    booking_code = models.CharField(max_length=20, unique=True, blank=True)  # уникальный код брони
    
    def __str__(self):
        return f"Бронь #{self.id} - {self.session.film.title}"
    
    def save(self, *args, **kwargs):
        if not self.booking_code:
            import random
            import string
            self.booking_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        super().save(*args, **kwargs)
    
    def get_seats_info(self):
        """Информация о выбранных местах"""
        seats = self.seats.all()
        return ", ".join([f"Ряд {s.row}, Место {s.seat}" for s in seats])