from django.db import models
from django.utils.translation import gettext_lazy as _
from .models import Reservation
import datetime

from django.utils import timezone
from datetime import datetime, timedelta

def update_reservation_statuses():
    """
    Met à jour automatiquement les statuts des réservations
    - Check-in automatique pour les réservations confirmées dont la date d'arrivée est passée
    - Check-out automatique pour les réservations en séjour dont la date de départ est passée
    """
    try:
        today = timezone.now().date()
        updated_count = 0
        
        # Check-in automatique : réservations confirmées dont la date d'arrivée est aujourd'hui ou passée
        reservations_to_checkin = Reservation.objects.filter(
            status='confirmed',
            check_in__lte=today
        )
        
        checkin_count = reservations_to_checkin.count()
        if checkin_count > 0:
            reservations_to_checkin.update(status='checked_in')
            updated_count += checkin_count
            print(f"✅ {checkin_count} réservation(s) passée(s) en statut 'En Séjour'")
        
        # Check-out automatique : réservations en séjour dont la date de départ est passée
        reservations_to_checkout = Reservation.objects.filter(
            status='checked_in',
            check_out__lt=today
        )
        
        checkout_count = reservations_to_checkout.count()
        if checkout_count > 0:
            reservations_to_checkout.update(status='checked_out')
            updated_count += checkout_count
            print(f"✅ {checkout_count} réservation(s) passée(s) en statut 'Terminée'")
        
        return updated_count
        
    except Exception as e:
        print(f"❌ Erreur lors de la mise à jour des statuts: {e}")
        return 0

def check_and_update_reservation_statuses(request=None):
    """
    Vérifie et met à jour les statuts avec gestion de la fréquence
    Utilise la session pour éviter les mises à jour trop fréquentes
    """
    try:
        # Vérifier la fréquence des mises à jour (max 1 fois par minute)
        if request and hasattr(request, 'session'):
            last_check = request.session.get('last_status_check')
            current_time = timezone.now()
            
            if last_check:
                # Convertir en datetime si c'est un string
                if isinstance(last_check, str):
                    try:
                        last_check = datetime.fromisoformat(last_check)
                        if last_check.tzinfo is None:
                            last_check = timezone.make_aware(last_check)
                    except (ValueError, TypeError):
                        last_check = None
                
                # Vérifier si moins d'une minute s'est écoulée
                if last_check and (current_time - last_check).total_seconds() < 60:
                    return False  # Trop tôt pour une nouvelle mise à jour
        
        # Effectuer la mise à jour
        updated_count = update_reservation_statuses()
        
        # Mettre à jour le timestamp
        if request and hasattr(request, 'session'):
            request.session['last_status_check'] = timezone.now().isoformat()
        
        return updated_count > 0
        
    except Exception as e:
        print(f"❌ Erreur dans check_and_update_reservation_statuses: {e}")
        return False

def get_reservation_status_summary():
    """
    Retourne un résumé des statuts des réservations après mise à jour
    """
    update_reservation_statuses()  # Mettre à jour d'abord
    
    today = timezone.now().date()
    summary = {
        'total': Reservation.objects.count(),
        'pending': Reservation.objects.filter(status='pending').count(),
        'confirmed': Reservation.objects.filter(status='confirmed').count(),
        'checked_in': Reservation.objects.filter(status='checked_in').count(),
        'checked_out': Reservation.objects.filter(status='checked_out').count(),
        'cancelled': Reservation.objects.filter(status='cancelled').count(),
        'today_arrivals': Reservation.objects.filter(
            check_in=today, 
            status__in=['confirmed', 'checked_in']
        ).count(),
        'today_departures': Reservation.objects.filter(
            check_out=today,
            status__in=['checked_in', 'confirmed']
        ).count(),
        'overdue_checkouts': Reservation.objects.filter(
            status='checked_in',
            check_out__lt=today
        ).count(),
    }
    
    return summary

def validate_reservation_dates(check_in, check_out, reservation_id=None):
    """
    Valide les dates d'une réservation et vérifie les conflits
    """
    from rooms.models import Room
    
    errors = []
    
    # Conversion des dates si nécessaire
    if isinstance(check_in, str):
        try:
            check_in = datetime.strptime(check_in, '%Y-%m-%d').date()
        except ValueError:
            errors.append("Format de date d'arrivée invalide")
    
    if isinstance(check_out, str):
        try:
            check_out = datetime.strptime(check_out, '%Y-%m-%d').date()
        except ValueError:
            errors.append("Format de date de départ invalide")
    
    if errors:
        return False, errors
    
    # Validation des dates
    if check_in >= check_out:
        errors.append("La date de départ doit être après la date d'arrivée")
    
    if check_in < timezone.now().date():
        errors.append("La date d'arrivée ne peut pas être dans le passé")
    
    if (check_out - check_in).days > 30:
        errors.append("La durée du séjour ne peut pas dépasser 30 jours")
    
    return len(errors) == 0, errors

def auto_checkin_reservations():
    """
    Check-in automatique des réservations dont c'est la date d'arrivée
    """
    today = timezone.now().date()
    reservations = Reservation.objects.filter(
        status='confirmed',
        check_in=today
    )
    
    count = reservations.count()
    if count > 0:
        reservations.update(status='checked_in')
        print(f"✅ Check-in automatique pour {count} réservation(s)")
    
    return count

def auto_checkout_reservations():
    """
    Check-out automatique des réservations dont la date de départ est passée
    """
    today = timezone.now().date()
    reservations = Reservation.objects.filter(
        status='checked_in',
        check_out__lt=today
    )
    
    count = reservations.count()
    if count > 0:
        reservations.update(status='checked_out')
        print(f"✅ Check-out automatique pour {count} réservation(s)")
    
    return count

def check_room_availability(room, check_in, check_out, exclude_reservation_id=None):
    """
    Vérifie si une chambre est disponible pour les dates données
    """
    conflicting_reservations = Reservation.objects.filter(
        room=room,
        status__in=['confirmed', 'checked_in'],
    ).filter(
        models.Q(check_in__lt=check_out) & models.Q(check_out__gt=check_in)
    )
    
    if exclude_reservation_id:
        conflicting_reservations = conflicting_reservations.exclude(id=exclude_reservation_id)
    
    return not conflicting_reservations.exists()

def get_available_rooms(check_in, check_out, room_type=None, capacity=None):
    """
    Retourne les chambres disponibles pour les dates données
    """
    from rooms.models import Room
    from django.db.models import Q
    from .models import Reservation
    from django.utils import timezone
    
    # Convertir les dates en objets date si ce sont des strings
    if isinstance(check_in, str):
        check_in = timezone.datetime.strptime(check_in, '%Y-%m-%d').date()
    if isinstance(check_out, str):
        check_out = timezone.datetime.strptime(check_out, '%Y-%m-%d').date()
    
    # Base query pour les chambres disponibles
    rooms = Room.objects.filter(status='available', is_active=True)
    
    if room_type:
        rooms = rooms.filter(room_type=room_type)
    
    if capacity:
        rooms = rooms.filter(room_type__capacity__gte=capacity)
    
    # Filtrer les chambres qui ont des réservations conflictuelles
    conflicting_reservations = Reservation.objects.filter(
        status__in=['confirmed', 'checked_in'],
        check_in__lt=check_out,
        check_out__gt=check_in
    ).values_list('room_id', flat=True)
    
    # Exclure les chambres avec des réservations conflictuelles
    available_rooms = rooms.exclude(id__in=conflicting_reservations)
    
    return available_rooms
#==========================================================

# def calculate_total_price(room, check_in, check_out):
#     """
#     #Calcule le prix total pour un séjour
#     """
#     if not all([room, check_in, check_out]):
#         return 0
    
#     nights = (check_out - check_in).days
#     return nights * room.room_type.price

from datetime import datetime
from decimal import Decimal

def calculate_total_price(room, check_in, check_out):
    """
    Calcule le prix total pour un séjour
    Retourne: total_price (Decimal)
    """
    if not all([room, check_in, check_out]):
        return Decimal('0.00')

    # Si check_in et check_out sont des chaînes ("2025-08-30"), les convertir
    if isinstance(check_in, str):
        check_in = datetime.strptime(check_in, "%Y-%m-%d").date()
    if isinstance(check_out, str):
        check_out = datetime.strptime(check_out, "%Y-%m-%d").date()

    nights = (check_out - check_in).days
    if nights <= 0:  # éviter un séjour de 0 ou négatif
        nights = 1

    total_price = Decimal(str(room.room_type.price)) * nights
    return total_price

#=============================================================

def send_reservation_confirmation(reservation):
    """
    Envoie une confirmation de réservation (SMS/Email)
    """
    # À implémenter avec votre service de notifications
    pass

#============================================================
def get_room_availability_stats(date=None):
    """
    Calcule les statistiques de disponibilité des chambres pour une date donnée
    """
    from rooms.models import Room
    from reservations.models import Reservation
    from django.utils import timezone
    
    if date is None:
        date = timezone.now().date()
    
    total_rooms = Room.objects.filter(is_active=True).count()
    
    # Chambres occupées
    occupied_rooms_ids = Reservation.objects.filter(
        status='checked_in',
        check_in__lte=date,
        check_out__gte=date
    ).values_list('room_id', flat=True).distinct()
    occupied_count = len(occupied_rooms_ids)
    
    # Chambres réservées
    reserved_rooms_ids = Reservation.objects.filter(
        status='confirmed',
        check_in=date
    ).exclude(room_id__in=occupied_rooms_ids).values_list('room_id', flat=True).distinct()
    reserved_count = len(reserved_rooms_ids)
    
    # Chambres indisponibles
    unavailable_count = Room.objects.filter(is_active=True).exclude(status='available').count()
    
    # Calcul final
    available_count = total_rooms - occupied_count - reserved_count - unavailable_count
    available_count = max(0, available_count)
    
    occupancy_rate = round((occupied_count / total_rooms * 100), 1) if total_rooms > 0 else 0
    
    return {
        'total_rooms': total_rooms,
        'available_rooms_count': available_count,
        'occupied_rooms_count': occupied_count,
        'reserved_rooms_count': reserved_count,
        'unavailable_rooms_count': unavailable_count,
        'occupancy_rate': occupancy_rate,
        'date': date,
    }