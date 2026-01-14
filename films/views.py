from django.shortcuts import render, redirect, get_object_or_404
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from .models import Film, Genre, Cinema, Session, Seat, Booking
from datetime import datetime, timedelta
import json

def home(request):
    """Главная страница"""
    # Кинотеатры
    cinemas = Cinema.objects.prefetch_related('halls').all()[:3]
    
    # Популярные фильмы (с рейтингом, отсортированные по рейтингу)
    popular_films = Film.objects.filter(
        rating_kinopoisk__isnull=False
    ).order_by('-rating_kinopoisk')[:12]
    
    # Скоро в кино (фильмы без рейтинга ИЛИ с будущей датой релиза)
    coming_soon = Film.objects.filter(
        Q(rating_kinopoisk__isnull=True) | 
        Q(release_date__gt=datetime.now().date())
    ).order_by('release_date')[:6]
    
    context = {
        'cinemas': cinemas,
        'popular_films': popular_films,
        'coming_soon': coming_soon,
    }
    return render(request, 'films/home.html', context)

def film_list(request):
    """Список всех фильмов"""
    films_list = Film.objects.all().order_by('-rating_kinopoisk', '-year')
    
    # Фильтрация
    genre_id = request.GET.get('genre')
    if genre_id:
        films_list = films_list.filter(genres__id=genre_id)
    
    year = request.GET.get('year')
    if year:
        films_list = films_list.filter(year=year)
    
    search_query = request.GET.get('q')
    if search_query:
        films_list = films_list.filter(
            Q(title__icontains=search_query) |
            Q(original_title__icontains=search_query)
        )
    
    # Пагинация
    paginator = Paginator(films_list, 24)
    page = request.GET.get('page')
    films = paginator.get_page(page)
    
    # Для фильтров
    years = Film.objects.values_list('year', flat=True).distinct().order_by('-year')
    genres = Genre.objects.all()
    
    context = {
        'films': films,
        'genres': genres,
        'years': years,
        'search_query': search_query or '',
    }
    return render(request, 'films/film_list.html', context)

def film_detail(request, film_id):
    """Детальная страница фильма"""
    film = get_object_or_404(Film.objects.prefetch_related('genres'), id=film_id)
    
    # Ближайшие сеансы
    now = datetime.now()
    upcoming_sessions = Session.objects.filter(
        film=film,
        start_time__gte=now
    ).select_related('hall__cinema').order_by('start_time')[:10]
    
    # Похожие фильмы
    similar_films = Film.objects.filter(
        genres__in=film.genres.all()
    ).exclude(id=film.id).distinct().order_by('-rating_kinopoisk')[:6]
    
    context = {
        'film': film,
        'upcoming_sessions': upcoming_sessions,
        'similar_films': similar_films,
    }
    return render(request, 'films/film_detail.html', context)

def cinema_list(request):
    """Список кинотеатров"""
    cinemas = Cinema.objects.prefetch_related('halls').all()
    return render(request, 'films/cinema_list.html', {'cinemas': cinemas})

def schedule(request):
    """Расписание сеансов"""
    date_str = request.GET.get('date')
    cinema_id = request.GET.get('cinema')
    film_id = request.GET.get('film')  # НОВЫЙ ПАРАМЕТР
    
    if date_str:
        try:
            selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except:
            selected_date = datetime.now().date()
    else:
        selected_date = datetime.now().date()
    
    # Сеансы на выбранную дату
    start_datetime = datetime.combine(selected_date, datetime.min.time())
    end_datetime = start_datetime + timedelta(days=1)
    
    sessions = Session.objects.filter(
        start_time__range=[start_datetime, end_datetime]
    ).select_related('film', 'hall__cinema').order_by('start_time')
    
    if cinema_id:
        sessions = sessions.filter(hall__cinema_id=cinema_id)
    
    # ФИЛЬТР ПО ФИЛЬМУ
    if film_id:
        sessions = sessions.filter(film_id=film_id)
        selected_film = Film.objects.get(id=film_id)
    else:
        selected_film = None
    
    # Даты на неделю вперед
    next_days = [selected_date + timedelta(days=i) for i in range(7)]
    
    context = {
        'sessions': sessions,
        'cinemas': Cinema.objects.all(),
        'selected_date': selected_date,
        'next_days': next_days,
        'selected_film': selected_film,
    }
    return render(request, 'films/schedule.html', context)

def hall_booking(request, session_id):
    """Бронирование мест в зале"""
    session = get_object_or_404(Session.objects.select_related('film', 'hall'), id=session_id)
    
    # Места в зале
    seats = session.hall.seats.all().order_by('row', 'seat')
    
    # Разбиваем места по рядам для отображения
    rows = {}
    for seat in seats:
        if seat.row not in rows:
            rows[seat.row] = []
        rows[seat.row].append(seat)
    
    # Занятые места
    occupied_seats = []
    bookings = Booking.objects.filter(session=session, status__in=['confirmed', 'pending'])
    for booking in bookings:
        for seat in booking.seats.all():
            occupied_seats.append(seat.id)
    
    context = {
        'session': session,
        'rows': dict(sorted(rows.items())),
        'total_seats': session.hall.total_seats,
        'occupied_seats': occupied_seats,
    }
    return render(request, 'films/hall_booking.html', context)

def confirm_booking(request):
    """Подтверждение бронирования"""
    if request.method == 'POST':
        try:
            session_id = request.POST.get('session_id')
            seat_ids = json.loads(request.POST.get('selected_seats', '[]'))
            total_price = request.POST.get('total_price')
            
            session = Session.objects.get(id=session_id)
            seats = Seat.objects.filter(id__in=[seat['id'] for seat in seat_ids])
            
            # Проверяем что места свободны
            for seat in seats:
                if Booking.objects.filter(
                    session=session, 
                    seats=seat, 
                    status__in=['confirmed', 'pending']
                ).exists():
                    return render(request, 'films/booking_error.html', {
                        'error': f'Место Ряд {seat.row}, Место {seat.seat} уже занято'
                    })
            
            # Создаем бронирование
            booking = Booking.objects.create(
                session=session,
                total_price=total_price,
                status='pending'
            )
            booking.seats.set(seats)
            
            # Сохраняем данные пользователя в сессии
            request.session['booking_id'] = booking.id
            request.session['customer_name'] = request.POST.get('customer_name')
            request.session['customer_email'] = request.POST.get('customer_email')
            request.session['customer_phone'] = request.POST.get('customer_phone')
            
            return redirect('booking_success', booking_id=booking.id)
            
        except Exception as e:
            return render(request, 'films/booking_error.html', {
                'error': str(e)
            })
    
    return redirect('home')

def booking_success(request, booking_id):
    """Страница успешного бронирования"""
    booking = get_object_or_404(Booking, id=booking_id)
    
    context = {
        'booking': booking,
        'customer_name': request.session.get('customer_name', ''),
        'customer_email': request.session.get('customer_email', ''),
        'customer_phone': request.session.get('customer_phone', ''),
    }
    return render(request, 'films/booking_success.html', context)

def cinema_bar(request):
    """Кино-бар (онлайн-магазин еды)"""
    # Здесь будут категории товаров
    categories = [
        {'name': 'Попкорн', 'icon': 'fa-popcorn'},
        {'name': 'Напитки', 'icon': 'fa-glass'},
        {'name': 'Снэки', 'icon': 'fa-cookie'},
        {'name': 'Десерты', 'icon': 'fa-ice-cream'},
        {'name': 'Комбо', 'icon': 'fa-gift'},
    ]
    
    context = {
        'categories': categories,
    }
    return render(request, 'films/cinema_bar.html', context)

# API функции
def get_occupied_seats(request, session_id):
    """API для получения занятых мест"""
    try:
        session = Session.objects.get(id=session_id)
        
        # Получаем ID занятых мест
        occupied_seats = []
        bookings = Booking.objects.filter(session=session, status__in=['confirmed', 'pending'])
        
        for booking in bookings:
            for seat in booking.seats.all():
                occupied_seats.append(seat.id)
        
        return JsonResponse({
            'success': True,
            'occupied_seats': occupied_seats,
            'total_seats': session.hall.total_seats,
            'occupied_count': len(occupied_seats)
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

@login_required
def create_booking_api(request):
    """API для создания бронирования"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            session_id = data.get('session_id')
            seat_ids = data.get('seat_ids', [])
            
            session = Session.objects.get(id=session_id)
            seats = Seat.objects.filter(id__in=seat_ids)
            
            # Проверяем что места свободны
            occupied_seats = []
            bookings = Booking.objects.filter(session=session, status__in=['confirmed', 'pending'])
            for booking in bookings:
                for seat in booking.seats.all():
                    if seat.id in seat_ids:
                        occupied_seats.append(seat.id)
            
            if occupied_seats:
                return JsonResponse({
                    'success': False,
                    'error': f'Места {occupied_seats} уже заняты'
                })
            
            # Рассчитываем общую цену
            total_price = 0
            for seat in seats:
                total_price += seat.get_price(session.price)
            
            # Создаем бронирование
            booking = Booking.objects.create(
                user=request.user,
                session=session,
                total_price=total_price,
                status='pending'
            )
            booking.seats.set(seats)
            
            return JsonResponse({
                'success': True,
                'booking_id': booking.id,
                'booking_code': booking.booking_code,
                'total_price': total_price
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            })
def book_film(request, film_id):
    """Перенаправление на бронирование фильма (первый доступный сеанс)"""
    film = get_object_or_404(Film, id=film_id)
    
    # Ищем ближайший сеанс этого фильма
    now = datetime.now()
    session = Session.objects.filter(
        film=film,
        start_time__gte=now
    ).order_by('start_time').first()
    
    if session:
        return redirect('hall_booking', session_id=session.id)
    else:
        # Если нет сеансов, показываем расписание
        return redirect('schedule')