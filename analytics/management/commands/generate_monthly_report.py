from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import datetime, timedelta
from analytics.models import MonthlyReport, AnalyticsCalculator
from decimal import Decimal
import calendar

class Command(BaseCommand):
    help = 'Génère le rapport mensuel des statistiques'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--month',
            type=int,
            help='Mois à générer (1-12), par défaut le mois précédent'
        )
        parser.add_argument(
            '--year',
            type=int,
            help='Année à générer, par défaut année courante'
        )
        parser.add_argument(
            '--all',
            action='store_true',
            help='Générer les rapports pour tous les mois depuis le début'
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Forcer la régénération même si le rapport existe déjà'
        )
    
    def handle(self, *args, **options):
        if options['all']:
            self.generate_all_reports(options.get('force', False))
            return
            
        now = timezone.now()
        month = options.get('month')
        year = options.get('year')
        
        if not month:
            month = now.month - 1 if now.month > 1 else 12
        if not year:
            year = now.year if now.month > 1 else now.year - 1
        
        self.generate_monthly_report(month, year, options.get('force', False))
    
    def generate_monthly_report(self, month, year, force=False):
        """Génère un rapport mensuel spécifique"""
        try:
            # Calculer les dates du mois
            last_day = calendar.monthrange(year, month)[1]
            start_date = datetime(year, month, 1).date()
            end_date = datetime(year, month, last_day).date()
            
            # Vérifier si le mois n'est pas dans le futur
            if start_date > timezone.now().date():
                self.stdout.write(
                    self.style.WARNING(f'Le mois {month}/{year} est dans le futur - rapport ignoré')
                )
                return
            
            # Vérifier si le rapport existe déjà
            existing_report = MonthlyReport.objects.filter(month=start_date).first()
            if existing_report and not force:
                self.stdout.write(
                    self.style.WARNING(f'Rapport {start_date.strftime("%B %Y")} existe déjà. Utilisez --force pour régénérer.')
                )
                return
            
            # Calculer les statistiques
            revenue = AnalyticsCalculator.calculate_revenue(start_date, end_date)
            occupancy = AnalyticsCalculator.calculate_occupancy_rate(start_date, end_date)
            stats = AnalyticsCalculator.get_booking_stats(start_date, end_date)
            
            # Créer ou mettre à jour le rapport
            if existing_report:
                report = existing_report
                action = "mis à jour"
            else:
                report = MonthlyReport(month=start_date)
                action = "créé"
            
            report.total_revenue = revenue
            report.occupancy_rate = occupancy
            report.total_bookings = stats['total_bookings']
            report.confirmed_bookings = stats['confirmed_bookings']
            report.cancelled_bookings = stats['cancelled_bookings']
            report.cancellation_rate = stats['cancellation_rate']
            report.average_stay_duration = stats['average_stay_duration']
            report.save()
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'Rapport {start_date.strftime("%B %Y")} {action}: '
                    f'{revenue} XOF, {occupancy}% occupation, {stats["total_bookings"]} réservations'
                )
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(
                    f'Erreur lors de la génération du rapport {month}/{year}: {str(e)}'
                )
            )
    
    def generate_all_reports(self, force=False):
        """Génère les rapports pour tous les mois depuis le début des réservations"""
        try:
            # Trouver la date de la première réservation
            from reservations.models import Reservation
            first_reservation = Reservation.objects.order_by('created_at').first()
            
            if not first_reservation:
                self.stdout.write(self.style.WARNING('Aucune réservation trouvée'))
                return
            
            start_date = first_reservation.created_at.date()
            current_date = timezone.now().date()
            
            # Générer les rapports mois par mois
            current = start_date.replace(day=1)
            reports_generated = 0
            
            while current <= current_date:
                self.generate_monthly_report(current.month, current.year, force)
                reports_generated += 1
                
                # Passer au mois suivant
                next_month = current.month + 1
                next_year = current.year
                if next_month > 12:
                    next_month = 1
                    next_year += 1
                current = current.replace(year=next_year, month=next_month)
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'Génération terminée: {reports_generated} rapports traités'
                )
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Erreur lors de la génération des rapports: {str(e)}')
            )