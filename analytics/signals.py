from django.db.models.signals import post_save
from django.dispatch import receiver
from reservations.models import Reservation
from .models import DailyStats
from django.utils import timezone

@receiver(post_save, sender=Reservation)
def update_daily_stats(sender, instance, created, **kwargs):
    """
    Met à jour les statistiques quotidiennes lorsqu'une réservation est créée/modifiée
    """
    if instance.check_in and instance.check_out:
        try:
            # Mettre à jour les stats pour la date du check-in
            date = instance.check_in
            daily_stats, created = DailyStats.objects.get_or_create(date=date)
            
            # Recalculer les stats pour cette date
            from .models import AnalyticsCalculator
            daily_stats.revenue = AnalyticsCalculator.calculate_revenue(date, date)
            daily_stats.occupancy_rate = AnalyticsCalculator.calculate_occupancy_rate(date, date)
            daily_stats.bookings_count = Reservation.objects.filter(
                check_in=date,
                status__in=['confirmed', 'checked_in', 'checked_out']
            ).count()
            
            daily_stats.save()
        except Exception as e:
            # Logger l'erreur mais ne pas bloquer l'application
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Erreur lors de la mise à jour des stats quotidiennes: {e}")