from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from datetime import datetime, timedelta
from django.http import JsonResponse
import json

@login_required
def admin_dashboard(request):
    """Tableau de bord principal"""
    from reservations.models import Reservation
    from rooms.models import Room
    from accounts.models import CustomUser
    from analytics.models import AnalyticsCalculator
    
    today = timezone.now().date()
    current_time = timezone.now().strftime('%H:%M:%S')
    
    # Statistiques en temps réel
    stats = {
        'total_rooms': Room.objects.filter(is_active=True).count(),
        'available_rooms': Room.objects.filter(is_active=True, status="available").count(),
        'occupied_rooms': Reservation.objects.filter(status='checked_in').count(),
        'today_checkins': Reservation.objects.filter(check_in=today, status='confirmed').count(),
        'today_checkouts': Reservation.objects.filter(check_out=today, status__in=['checked_in', 'checked_out']).count(),
        'pending_reservations': Reservation.objects.filter(status='pending').count(),
    }
    
    # Revenus du mois
    start_of_month = today.replace(day=1)
    monthly_revenue = AnalyticsCalculator.calculate_revenue(start_of_month, today)
    
    # Données pour les graphiques
    revenue_labels = []
    revenue_data = []
    occupancy_labels = []
    occupancy_data = []
    
    for i in range(7):
        date = today - timedelta(days=6-i)
        revenue_labels.append(date.strftime('%d/%m'))
        revenue_data.append(float(AnalyticsCalculator.calculate_revenue(date, date)))
        occupancy_data.append(AnalyticsCalculator.calculate_occupancy_rate(date, date))
        occupancy_labels.append(date.strftime('%d/%m'))
    
    # Réservations du jour
    today_reservations = Reservation.objects.filter(
        check_in=today
    ).select_related('guest', 'room')[:10]
    
    context = {
        'current_section': 'dashboard',
        'current_time': current_time,
        'stats': stats,
        'monthly_revenue': monthly_revenue,
        'revenue_labels': json.dumps(revenue_labels),
        'revenue_data': revenue_data,
        'occupancy_labels': json.dumps(occupancy_labels),
        'occupancy_data': occupancy_data,
        'today_reservations': today_reservations,
    }
    
    return render(request, 'hotel_admin/dashboard.html', context)

@login_required
def reservation_management(request):
    """Gestion des réservations"""
    from reservations.models import Reservation
    from django.db.models import Q
    
    status_filter = request.GET.get('status', 'all')
    date_filter = request.GET.get('date', 'all')
    
    reservations = Reservation.objects.select_related('guest', 'room', 'room__room_type')
    
    # Filtrage par statut
    if status_filter != 'all':
        reservations = reservations.filter(status=status_filter)
    
    # Filtrage par date
    today = timezone.now().date()
    if date_filter == 'today':
        reservations = reservations.filter(check_in=today)
    elif date_filter == 'week':
        start_week = today - timedelta(days=today.weekday())
        end_week = start_week + timedelta(days=6)
        reservations = reservations.filter(check_in__range=[start_week, end_week])
    elif date_filter == 'month':
        start_month = today.replace(day=1)
        end_month = (start_month + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        reservations = reservations.filter(check_in__range=[start_month, end_month])
    
    context = {
        'current_section': 'reservations',
        'reservations': reservations,
        'status_filter': status_filter,
        'date_filter': date_filter,
    }
    return render(request, 'hotel_admin/reservations.html', context)

@login_required
def room_management(request):
    """Gestion des chambres"""
    from rooms.models import Room, RoomType
    from django.db.models import Count, Q
    
    room_types = RoomType.objects.annotate(
        total_rooms=Count('room'),
        available_rooms=Count('room', filter=Q(room__is_available=True))
    )
    
    rooms = Room.objects.select_related('room_type').all()
    
    context = {
        'current_section': 'rooms',
        'room_types': room_types,
        'rooms': rooms,
    }
    return render(request, 'hotel_admin/rooms.html', context)

@login_required
def guest_management(request):
    """Gestion des clients"""
    from accounts.models import CustomUser
    from django.db.models import Count, Sum
    
    guests = CustomUser.objects.filter(user_type='guest').annotate(
        reservation_count=Count('reservations'),
        total_spent=Sum('reservations__total_price')
    )
    
    context = {
        'current_section': 'guests',
        'guests': guests,
    }
    return render(request, 'hotel_admin/guests.html', context)

@login_required
def staff_management(request):
    """Gestion du personnel"""
    from accounts.models import CustomUser
    
    staff_members = CustomUser.objects.filter(user_type__in=['staff', 'manager'])
    
    context = {
        'current_section': 'staff',
        'staff_members': staff_members,
    }
    return render(request, 'hotel_admin/staff.html', context)

@login_required
def finances(request):
    """Gestion financière"""
    from analytics.models import AnalyticsCalculator
    from datetime import datetime, timedelta
    
    # Statistiques financières
    today = timezone.now().date()
    start_of_month = today.replace(day=1)
    
    context = {
        'current_section': 'finances',
        'monthly_revenue': AnalyticsCalculator.calculate_revenue(start_of_month, today),
        'revenue_by_type': AnalyticsCalculator.get_revenue_by_room_type(start_of_month, today),
    }
    return render(request, 'hotel_admin/finances.html', context)

@login_required
def reports(request):
    """Rapports analytiques"""
    from analytics.models import AnalyticsCalculator
    
    context = {
        'current_section': 'reports',
    }
    return render(request, 'hotel_admin/reports.html', context)

@login_required
def settings(request):
    """Paramètres du système"""
    context = {
        'current_section': 'settings',
    }
    return render(request, 'hotel_admin/settings.html', context)

@login_required
def stats_api(request):
    """API pour les données en temps réel"""
    from reservations.models import Reservation
    from analytics.models import AnalyticsCalculator
    
    today = timezone.now().date()
    
    data = {
        'pending_reservations': Reservation.objects.filter(status='pending').count(),
        'today_checkins': Reservation.objects.filter(check_in=today, status='confirmed').count(),
        'revenue_trend': [100000, 150000, 120000, 180000, 200000, 170000, 190000],
        'occupancy_trend': [65, 70, 75, 80, 85, 78, 82],
    }
    
    return JsonResponse(data)