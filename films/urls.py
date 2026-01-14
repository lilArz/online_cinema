from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('films/', views.film_list, name='film_list'),
    path('film/<int:film_id>/', views.film_detail, name='film_detail'),
    path('cinemas/', views.cinema_list, name='cinema_list'),
    path('schedule/', views.schedule, name='schedule'),
    path('booking/<int:session_id>/', views.hall_booking, name='hall_booking'),
    path('booking/confirm/', views.confirm_booking, name='confirm_booking'),
    path('booking/success/<int:booking_id>/', views.booking_success, name='booking_success'),
    path('bar/', views.cinema_bar, name='cinema_bar'),
    path('api/session/<int:session_id>/occupied_seats/', views.get_occupied_seats, name='occupied_seats'),
    path('api/booking/create/', views.create_booking_api, name='create_booking_api'),
    path('book/film/<int:film_id>/', views.book_film, name='book_film'),
]