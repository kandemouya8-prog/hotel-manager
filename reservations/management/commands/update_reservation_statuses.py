from django.core.management.base import BaseCommand
from django.utils import timezone
from reservations.models import Reservation
from datetime import date

class Command(BaseCommand):
    help = 'Met à jour automatiquement les statuts des réservations'

    def handle(self, *args, **options):
        today = timezone.now().date()
        
        # Réservations confirmées dont la date d'arrivée est aujourd'hui → En séjour
        reservations_to_checkin = Reservation.objects.filter(
            status='confirmed',
            check_in__lte=today
        )
        
        for reservation in reservations_to_checkin:
            reservation.status = 'checked_in'
            reservation.save()
            self.stdout.write(f'Check-in automatique réservation #{reservation.id}')
        
        # Réservations en séjour dont la date de départ est passée → Terminée
        reservations_to_checkout = Reservation.objects.filter(
            status='checked_in',
            check_out__lt=today
        )
        
        for reservation in reservations_to_checkout:
            reservation.status = 'checked_out'
            reservation.save()
            self.stdout.write(f'Check-out automatique réservation #{reservation.id}')
        
        # Libérer les chambres des réservations terminées
        completed_reservations = Reservation.objects.filter(
            status='checked_out'
        )
        
        for reservation in completed_reservations:
            if hasattr(reservation, 'room'):
                # reservation.room.status = 'cleaning'  # Marquer pour nettoyage
                reservation.room.save()
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Statuts mis à jour: {reservations_to_checkin.count()} check-ins, '
                f'{reservations_to_checkout.count()} check-outs'
            )
        )