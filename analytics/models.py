from django.db import models
from django.utils.translation import gettext_lazy as _
from django.db.models import Q
from datetime import datetime, timedelta
from decimal import Decimal
import calendar
from django.utils import timezone
import random

class MonthlyReport(models.Model):
    month = models.DateField(_("Mois"))
    total_revenue = models.DecimalField(_("Revenu total"), max_digits=12, decimal_places=2, default=Decimal('0.00'))
    occupancy_rate = models.FloatField(_("Taux d'occupation"), default=0)
    total_bookings = models.IntegerField(_("Nombre de réservations"), default=0)
    confirmed_bookings = models.IntegerField(_("Réservations confirmées"), default=0)
    cancelled_bookings = models.IntegerField(_("Réservations annulées"), default=0)
    cancellation_rate = models.FloatField(_("Taux d'annulation"), default=0)
    average_stay_duration = models.FloatField(_("Durée moyenne de séjour"), default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = _("Rapport mensuel")
        verbose_name_plural = _("Rapports mensuels")
        unique_together = ['month']
        ordering = ['-month']
    
    def __str__(self):
        return f"Rapport {self.month.strftime('%B %Y')}"
    
    @property
    def month_name(self):
        return self.month.strftime('%B %Y')
    
    @property
    def year(self):
        return self.month.year

class DailyStats(models.Model):
    date = models.DateField(_("Date"), unique=True)
    revenue = models.DecimalField(_("Revenu du jour"), max_digits=10, decimal_places=2, default=0)
    occupancy_rate = models.FloatField(_("Taux d'occupation"), default=0)
    bookings_count = models.IntegerField(_("Nombre de réservations"), default=0)
    average_room_rate = models.DecimalField(_("Prix moyen"), max_digits=8, decimal_places=2, default=0)
    
    class Meta:
        verbose_name = _("Statistique quotidienne")
        verbose_name_plural = _("Statistiques quotidiennes")
        ordering = ['-date']
    
    def __str__(self):
        return f"Stats {self.date}"

class AnalyticsCalculator:
    """Classe utilitaire pour calculer les statistiques"""
    
    # Couleurs pour les graphiques
    COLORS = [
        '#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', '#9966FF', 
        '#FF9F40', '#FF6384', '#C9CBCF', '#4BC0C0', '#FF6384'
    ]
    
    @staticmethod
    def get_reservations_queryset():
        """Retourne le queryset de base pour les réservations (évite les imports circulaires)"""
        from reservations.models import Reservation
        return Reservation.objects.all()
    
    @staticmethod
    def get_rooms_queryset():
        """Retourne le queryset de base pour les chambres (évite les imports circulaires)"""
        from rooms.models import Room
        return Room.objects.filter(is_active=True)
    
    @staticmethod
    def get_room_types_queryset():
        """Retourne le queryset de base pour les types de chambres"""
        from rooms.models import RoomType
        return RoomType.objects.all()
    
    @staticmethod
    def calculate_occupancy_rate(start_date, end_date):
        """Calcule le taux d'occupation sur une période"""
        try:
            rooms = AnalyticsCalculator.get_rooms_queryset()
            reservations = AnalyticsCalculator.get_reservations_queryset()
            
            total_rooms = rooms.count()
            if total_rooms == 0:
                return 0
            
            # Compter les chambres occupées pendant la période
            occupied_rooms = reservations.filter(
                Q(check_in__lte=end_date) & Q(check_out__gte=start_date),
                status__in=['confirmed', 'checked_in', 'checked_out']
            ).values('room').distinct().count()
            
            return round((occupied_rooms / total_rooms) * 100, 1)
        except Exception:
            return 0
    
    @staticmethod
    def calculate_revenue(start_date, end_date):
        """Revenu sur une période donnée"""
        try:
            from decimal import Decimal
            reservations = AnalyticsCalculator.get_reservations_queryset()
            
            total_revenue = Decimal('0.00')
            valid_reservations = reservations.filter(
                check_in__date__gte=start_date,
                check_out__date__lte=end_date,
                status__in=['confirmed', 'checked_in', 'checked_out']
            ).select_related('room__room_type')
            
            for reservation in valid_reservations:
                if reservation.room and reservation.room.room_type:
                    nights = (reservation.check_out - reservation.check_in).days
                    if nights <= 0:
                        nights = 1
                    total_revenue += Decimal(str(reservation.room.room_type.price)) * nights
            
            return total_revenue
        except Exception:
            return Decimal('0.00')

    @staticmethod
    def get_booking_stats(start_date=None, end_date=None):
        """Statistiques des réservations avec filtres optionnels"""
        try:
            reservations = AnalyticsCalculator.get_reservations_queryset()
            
            if not start_date:
                start_date = timezone.now().date() - timedelta(days=30)
            if not end_date:
                end_date = timezone.now().date()
            
            queryset = reservations.filter(
                created_at__date__range=[start_date, end_date]
            )
            
            total = queryset.count()
            confirmed = queryset.filter(status__in=['confirmed', 'checked_in', 'checked_out']).count()
            cancelled = queryset.filter(status='cancelled').count()
            pending = queryset.filter(status='pending').count()
            
            # Calculer la durée moyenne
            confirmed_reservations = reservations.filter(
                created_at__date__range=[start_date, end_date],
                status__in=['confirmed', 'checked_in', 'checked_out'],
                check_in__isnull=False,
                check_out__isnull=False
            )
            
            total_duration = 0
            count_with_duration = 0
            
            for res in confirmed_reservations:
                if res.check_in and res.check_out:
                    duration = (res.check_out - res.check_in).days
                    if duration > 0:
                        total_duration += duration
                        count_with_duration += 1
            
            avg_duration = total_duration / count_with_duration if count_with_duration > 0 else 0
            
            return {
                'total_bookings': total,
                'confirmed_bookings': confirmed,
                'cancelled_bookings': cancelled,
                'pending_reservations': pending,
                'cancellation_rate': round((cancelled / total * 100), 1) if total > 0 else 0,
                'average_stay_duration': round(avg_duration, 1),
            }
        except Exception:
            return {
                'total_bookings': 0,
                'confirmed_bookings': 0,
                'cancelled_bookings': 0,
                'pending_reservations': 0,
                'cancellation_rate': 0,
                'average_stay_duration': 0,
            }

    @staticmethod
    def get_revenue_by_room_type(start_date, end_date):
        """Revenu par type de chambre"""
        try:
            from decimal import Decimal
            reservations = AnalyticsCalculator.get_reservations_queryset()
            
            revenue_by_type = {}
            valid_reservations = reservations.filter(
                check_in__date__gte=start_date,
                check_out__date__lte=end_date,
                status__in=['confirmed', 'checked_in', 'checked_out']
            ).select_related('room__room_type')
            
            for reservation in valid_reservations:
                if reservation.room and reservation.room.room_type:
                    room_type_name = reservation.room.room_type.name
                    nights = (reservation.check_out - reservation.check_in).days
                    if nights <= 0:
                        nights = 1
                    revenue = Decimal(str(reservation.room.room_type.price)) * nights
                    
                    if room_type_name not in revenue_by_type:
                        revenue_by_type[room_type_name] = Decimal('0.00')
                    
                    revenue_by_type[room_type_name] += revenue
            
            return revenue_by_type
        except Exception:
            return {}

    @staticmethod
    def get_real_time_stats():
        """Statistiques en temps réel"""
        try:
            reservations = AnalyticsCalculator.get_reservations_queryset()
            today = timezone.now().date()
            
            return {
                'today_checkins': reservations.filter(
                    check_in=today,
                    status='confirmed'
                ).count(),
                'today_checkouts': reservations.filter(
                    check_out=today,
                    status__in=['checked_in', 'checked_out']
                ).count(),
                'current_guests': reservations.filter(
                    status='checked_in'
                ).count(),
                'pending_reservations': reservations.filter(
                    status='pending'
                ).count(),
            }
        except Exception:
            return {
                'today_checkins': 0,
                'today_checkouts': 0,
                'current_guests': 0,
                'pending_reservations': 0,
            }

    @staticmethod
    def get_daily_occupancy(year, month):
        """Occupation quotidienne pour un mois donné"""
        try:
            days_in_month = calendar.monthrange(year, month)[1]
            daily_data = []
            
            for day in range(1, days_in_month + 1):
                date = datetime(year, month, day).date()
                occupancy = AnalyticsCalculator.calculate_occupancy_rate(date, date)
                daily_data.append({
                    'date': date,
                    'occupancy_rate': occupancy,
                    'day_name': date.strftime('%A'),
                    'day_number': day
                })
            
            return daily_data
        except Exception:
            return []

    @staticmethod
    def get_booking_trends(months=6):
        """Tendances des réservations sur plusieurs mois"""
        try:
            end_date = timezone.now().date()
            start_date = end_date - timedelta(days=30*months)
            
            trends = []
            current_date = start_date.replace(day=1)
            
            while current_date <= end_date:
                month_start = current_date
                month_end = current_date.replace(day=calendar.monthrange(current_date.year, current_date.month)[1])
                
                if month_end > end_date:
                    month_end = end_date
                
                stats = AnalyticsCalculator.get_booking_stats(month_start, month_end)
                revenue = AnalyticsCalculator.calculate_revenue(month_start, month_end)
                occupancy = AnalyticsCalculator.calculate_occupancy_rate(month_start, month_end)
                
                trends.append({
                    'month': month_start.strftime('%Y-%m'),
                    'label': month_start.strftime('%b %Y'),
                    'bookings': stats['total_bookings'],
                    'confirmed': stats['confirmed_bookings'],
                    'cancelled': stats['cancelled_bookings'],
                    'revenue': float(revenue) if revenue else 0,
                    'occupancy': occupancy,
                    'month_start': month_start,
                    'month_end': month_end
                })
                
                # Passer au mois suivant
                next_month = current_date.month + 1
                next_year = current_date.year
                if next_month > 12:
                    next_month = 1
                    next_year += 1
                current_date = current_date.replace(year=next_year, month=next_month, day=1)
            
            return trends
        except Exception:
            return []

    @staticmethod
    def calculate_percentage_change(current, previous):
        """Calcule le pourcentage de changement"""
        try:
            if previous == 0:
                return 100 if current > 0 else 0
            return round(((current - previous) / previous) * 100, 1)
        except Exception:
            return 0

    @staticmethod
    def get_color_for_room_type(room_type):
        """Retourne une couleur unique pour un type de chambre"""
        try:
            room_types = list(AnalyticsCalculator.get_room_types_queryset().values_list('name', flat=True))
            index = room_types.index(room_type) if room_type in room_types else hash(room_type) % len(AnalyticsCalculator.COLORS)
            return AnalyticsCalculator.COLORS[index % len(AnalyticsCalculator.COLORS)]
        except Exception:
            return AnalyticsCalculator.COLORS[0]

    @staticmethod
    def calculate_adr(start_date, end_date):
        """Calcule l'Average Daily Rate (ADR)"""
        try:
            revenue = AnalyticsCalculator.calculate_revenue(start_date, end_date)
            rooms_sold = AnalyticsCalculator.get_booking_stats(start_date, end_date)['confirmed_bookings']
            
            if rooms_sold > 0:
                return float(revenue) / rooms_sold
            return 0
        except Exception:
            return 0

    @staticmethod
    def calculate_revpar(start_date, end_date):
        """Calcule le Revenue Per Available Room (RevPAR)"""
        try:
            revenue = AnalyticsCalculator.calculate_revenue(start_date, end_date)
            total_rooms = AnalyticsCalculator.get_rooms_queryset().count()
            days = (end_date - start_date).days + 1
            
            if total_rooms > 0 and days > 0:
                return float(revenue) / (total_rooms * days)
            return 0
        except Exception:
            return 0

    @staticmethod
    def get_available_years():
        """Retourne les années disponibles pour les rapports"""
        try:
            from reservations.models import Reservation
            years = Reservation.objects.dates('created_at', 'year')
            return [year.year for year in years]
        except Exception:
            return [datetime.now().year]