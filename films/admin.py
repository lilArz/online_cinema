from django.contrib import admin
from django.utils.html import format_html
from .models import (
    Cinema, Hall, Genre, Film, 
    Session, Seat, Booking
)

@admin.register(Cinema)
class CinemaAdmin(admin.ModelAdmin):
    list_display = ['name', 'address', 'contact_phone']
    search_fields = ['name', 'address']

@admin.register(Hall)
class HallAdmin(admin.ModelAdmin):
    list_display = ['name', 'cinema', 'rows', 'seats_per_row', 'total_seats']
    list_filter = ['cinema']

@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ['name', 'tmdb_id']

@admin.register(Film)
class FilmAdmin(admin.ModelAdmin):
    list_display = ['title', 'year', 'rating_kinopoisk', 'duration_formatted']
    list_filter = ['genres', 'year']
    search_fields = ['title', 'description']
    filter_horizontal = ['genres']

@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    list_display = ['film', 'hall', 'start_time', 'format', 'price']
    list_filter = ['hall__cinema', 'format', 'start_time']
    date_hierarchy = 'start_time'

@admin.register(Seat)
class SeatAdmin(admin.ModelAdmin):
    list_display = ['hall', 'row', 'seat', 'seat_type', 'is_blocked']
    list_filter = ['hall', 'seat_type']

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'session', 'booking_time', 'status', 'total_price']
    list_filter = ['status', 'booking_time']
    readonly_fields = ['booking_time']