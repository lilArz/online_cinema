from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Session, Booking, Seat
import json

@csrf_exempt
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

@csrf_exempt
def create_booking(request):
    """API для создания бронирования"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            session_id = data.get('session_id')
            seat_ids = data.get('seat_ids', [])
            customer_name = data.get('customer_name')
            customer_email = data.get('customer_email')
            customer_phone = data.get('customer_phone')
            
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
                session=session,
                total_price=total_price,
                status='pending'
            )
            booking.seats.set(seats)
            
            # Здесь можно добавить отправку email, создание чека и т.д.
            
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