from django.db.models import Q
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

# utils.py
def get_available_rooms(check_in, check_out, room_type=None, capacity=None, equipment_filters=None):
    """
    Retourne les chambres disponibles pour les dates données avec filtres optionnels
    """
    from .models import Room
    from reservations.models import Reservation
    
    # Convertir les dates en objets date si ce sont des strings
    if isinstance(check_in, str):
        check_in = timezone.datetime.strptime(check_in, '%Y-%m-%d').date()
    if isinstance(check_out, str):
        check_out = timezone.datetime.strptime(check_out, '%Y-%m-%d').date()
    
    # Valider les dates
    if check_in >= check_out:
        raise ValidationError(_("La date de départ doit être après la date d'arrivée."))
    
    if check_in < timezone.now().date():
        raise ValidationError(_("La date d'arrivée ne peut pas être dans le passé."))
    
    # Base query pour les chambres disponibles
    rooms = Room.objects.filter(status='available', is_active=True)
    
    # Filtrer les chambres avec réservations conflictuelles
    conflicting_reservations = Reservation.objects.filter(
        Q(status='confirmed') | Q(status='checked_in'),
        Q(check_in__lt=check_out) & Q(check_out__gt=check_in)
    ).values_list('room_id', flat=True)
    
    rooms = rooms.exclude(id__in=conflicting_reservations)
    
    # Filtres supplémentaires
    if room_type:
        if isinstance(room_type, int):
            rooms = rooms.filter(room_type_id=room_type)
        else:
            rooms = rooms.filter(room_type=room_type)
    
    if capacity:
        rooms = rooms.filter(room_type__capacity__gte=capacity)
    
    # Filtres d'équipements
    if equipment_filters:
        for equipment_id in equipment_filters:
            rooms = rooms.filter(equipments__id=equipment_id)
    
    return rooms.distinct()

def check_room_availability(room, check_in, check_out, exclude_reservation_id=None):
    """
    Vérifie si une chambre spécifique est disponible pour les dates données
    """
    from reservations.models import Reservation
    
    # Convertir les dates si nécessaire
    if isinstance(check_in, str):
        check_in = timezone.datetime.strptime(check_in, '%Y-%m-%d').date()
    if isinstance(check_out, str):
        check_out = timezone.datetime.strptime(check_out, '%Y-%m-%d').date()
    
    # Vérifier le statut de base de la chambre
    if room.status != 'available' or not room.is_active:
        return False
    
    # Chercher les réservations conflictuelles
    conflicting_reservations = Reservation.objects.filter(
        room=room,
        status__in=['confirmed', 'checked_in'],
        check_in__lt=check_out,
        check_out__gt=check_in
    )
    
    # Exclure une réservation spécifique (pour l'édition)
    if exclude_reservation_id:
        conflicting_reservations = conflicting_reservations.exclude(id=exclude_reservation_id)
    
    return not conflicting_reservations.exists()

def calculate_stay_price(room, check_in, check_out):
    """
    Calcule le prix total d'un séjour pour une chambre
    """
    # Convertir les dates si nécessaire
    if isinstance(check_in, str):
        check_in = timezone.datetime.strptime(check_in, '%Y-%m-%d').date()
    if isinstance(check_out, str):
        check_out = timezone.datetime.strptime(check_out, '%Y-%m-%d').date()
    
    if not all([room, check_in, check_out]) or check_in >= check_out:
        return 0
    
    # Calculer le nombre de nuits
    nights = (check_out - check_in).days
    
    # Calculer le prix total
    total_price = nights * room.room_type.price
    
    return total_price

def get_room_occupancy_stats(start_date=None, end_date=None):
    """
    Retourne des statistiques d'occupation pour les chambres
    """
    from .models import Room
    from reservations.models import Reservation
    
    if not start_date:
        start_date = timezone.now().date()
    if not end_date:
        end_date = start_date + timezone.timedelta(days=30)
    
    # Statistiques globales
    total_rooms = Room.objects.filter(is_active=True).count()
    available_rooms = Room.objects.filter(status='available', is_active=True).count()
    
    # Réservations dans la période
    reservations = Reservation.objects.filter(
        check_in__lte=end_date,
        check_out__gte=start_date,
        status__in=['confirmed', 'checked_in']
    )
    
    # Calculer les nuitées
    total_nights = 0
    for reservation in reservations:
        nights = (min(reservation.check_out, end_date) - max(reservation.check_in, start_date)).days
        total_nights += max(0, nights)
    
    # Taux d'occupation
    max_possible_nights = total_rooms * (end_date - start_date).days
    occupancy_rate = (total_nights / max_possible_nights * 100) if max_possible_nights > 0 else 0
    
    return {
        'total_rooms': total_rooms,
        'available_rooms': available_rooms,
        'occupied_rooms': total_rooms - available_rooms,
        'total_reservations': reservations.count(),
        'total_nights': total_nights,
        'occupancy_rate': round(occupancy_rate, 2),
        'period': {
            'start': start_date,
            'end': end_date,
            'days': (end_date - start_date).days
        }
    }

def get_room_type_availability(room_type, start_date=None, end_date=None):
    """
    Retourne la disponibilité d'un type de chambre sur une période
    """
    from .models import Room
    
    if not start_date:
        start_date = timezone.now().date()
    if not end_date:
        end_date = start_date + timezone.timedelta(days=30)
    
    # Toutes les chambres de ce type
    rooms = Room.objects.filter(room_type=room_type, is_active=True)
    total_rooms = rooms.count()
    
    # Jours de la période
    dates = []
    current_date = start_date
    while current_date <= end_date:
        dates.append(current_date)
        current_date += timezone.timedelta(days=1)
    
    # Calculer la disponibilité par jour
    availability = {}
    for date in dates:
        available_count = 0
        for room in rooms:
            if check_room_availability(room, date, date + timezone.timedelta(days=1)):
                available_count += 1
        availability[date.isoformat()] = {
            'available': available_count,
            'total': total_rooms,
            'occupancy_rate': round((1 - available_count / total_rooms) * 100, 2) if total_rooms > 0 else 0
        }
    
    return {
        'room_type': room_type,
        'total_rooms': total_rooms,
        'period': {
            'start': start_date,
            'end': end_date,
            'days': len(dates)
        },
        'daily_availability': availability
    }

def validate_dates(check_in, check_out):
    """
    Valide une période de dates pour une réservation
    """
    # Convertir les dates si nécessaire
    if isinstance(check_in, str):
        check_in = timezone.datetime.strptime(check_in, '%Y-%m-%d').date()
    if isinstance(check_out, str):
        check_out = timezone.datetime.strptime(check_out, '%Y-%m-%d').date()
    
    today = timezone.now().date()
    
    if check_in < today:
        raise ValidationError(_("La date d'arrivée ne peut pas être dans le passé."))
    
    if check_in >= check_out:
        raise ValidationError(_("La date de départ doit être après la date d'arrivée."))
    
    if (check_out - check_in).days > 30:
        raise ValidationError(_("La durée maximum du séjour est de 30 jours."))
    
    if (check_out - check_in).days < 1:
        raise ValidationError(_("La durée minimum du séjour est de 1 nuit."))
    
    return True

def get_recommended_rooms(check_in, check_out, guests=2, max_recommendations=5):
    """
    Retourne des chambres recommandées basées sur les préférences
    """
    from .models import Room, RoomType
    
    available_rooms = get_available_rooms(check_in, check_out, capacity=guests)
    
    # Prioriser les chambres avec de bonnes reviews (si le système existe)
    # Pour l'instant, on priorise par prix et équipements
    recommended_rooms = available_rooms.order_by(
        'room_type__price',
        '-room_type__has_ac',
        '-room_type__ocean_view'
    )[:max_recommendations]
    
    return recommended_rooms