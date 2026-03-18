from django.shortcuts import render
from django.contrib.auth.decorators import login_required, user_passes_test
from django.utils import timezone
from datetime import datetime, timedelta
from django.http import JsonResponse, HttpResponse
from django.db.models import Sum, Count, Q
from django.contrib import messages
from .models import AnalyticsCalculator, MonthlyReport, DailyStats
from .utils import ExportUtils, DateUtils
from reservations.models import Reservation
from rooms.models import Room
import json
import calendar

def is_manager(user):
    return user.is_authenticated and hasattr(user, 'user_type') and user.user_type in ['management', 'admin', 'reception']

@login_required
@user_passes_test(is_manager)
def dashboard_view(request):
    """Tableau de bord principal avec gestion d'erreurs robuste"""
    try:
        filter_type = request.GET.get('filter', 'month')
        start_date, end_date = DateUtils.get_date_range(filter_type)
        
        # Statistiques de base avec gestion d'erreurs individuelles
        try:
            booking_stats = AnalyticsCalculator.get_booking_stats(start_date, end_date)
        except Exception as e:
            booking_stats = {'total_bookings': 0, 'confirmed_bookings': 0, 'cancelled_bookings': 0, 
                           'pending_reservations': 0, 'cancellation_rate': 0, 'average_stay_duration': 0}
        
        try:
            total_revenue = AnalyticsCalculator.calculate_revenue(start_date, end_date)
        except Exception as e:
            total_revenue = 0
        
        try:
            occupancy_rate = AnalyticsCalculator.calculate_occupancy_rate(start_date, end_date)
        except Exception as e:
            occupancy_rate = 0
        
        try:
            revenue_by_room_type = AnalyticsCalculator.get_revenue_by_room_type(start_date, end_date)
        except Exception as e:
            revenue_by_room_type = {}
        
        try:
            real_time_stats = AnalyticsCalculator.get_real_time_stats()
        except Exception as e:
            real_time_stats = {'today_checkins': 0, 'today_checkouts': 0, 'current_guests': 0, 'pending_reservations': 0}
        
        # Préparer les données pour les graphiques
        revenue_data = []
        total_revenue_float = float(total_revenue) if total_revenue else 0
        
        for room_type, revenue in revenue_by_room_type.items():
            revenue_float = float(revenue)
            percentage = round((revenue_float / total_revenue_float) * 100, 1) if total_revenue_float > 0 else 0
            revenue_data.append({
                'room_type': room_type,
                'revenue': revenue_float,
                'percentage': percentage,
                'color': AnalyticsCalculator.get_color_for_room_type(room_type)
            })
        
        # Statistiques comparatives
        prev_start_date, prev_end_date = DateUtils.get_previous_period(start_date, end_date)
        
        try:
            prev_revenue = AnalyticsCalculator.calculate_revenue(prev_start_date, prev_end_date)
            revenue_change = AnalyticsCalculator.calculate_percentage_change(total_revenue, prev_revenue)
        except Exception:
            revenue_change = 0
        
        try:
            prev_occupancy = AnalyticsCalculator.calculate_occupancy_rate(prev_start_date, prev_end_date)
            occupancy_change = AnalyticsCalculator.calculate_percentage_change(occupancy_rate, prev_occupancy)
        except Exception:
            occupancy_change = 0
        
        context = {
            'filter_type': filter_type,
            'start_date': start_date.strftime('%d/%m/%Y'),
            'end_date': end_date.strftime('%d/%m/%Y'),
            'booking_stats': booking_stats,
            'total_revenue': total_revenue,
            'occupancy_rate': occupancy_rate,
            'revenue_by_room_type': revenue_data,
            'real_time_stats': real_time_stats,
            'monthly_reports': MonthlyReport.objects.all()[:6],
            'revenue_change': revenue_change,
            'occupancy_change': occupancy_change,
            'period_days': (end_date - start_date).days,
        }
        
        return render(request, 'analytics/dashboard.html', context)
    
    except Exception as e:
        messages.error(request, f"Erreur lors du chargement des statistiques: {str(e)}")
        
        # Vue de fallback en cas d'erreur
        context = {
            'error': str(e),
            'booking_stats': {'total_bookings': 0, 'confirmed_bookings': 0, 'cancelled_bookings': 0, 
                            'pending_reservations': 0, 'cancellation_rate': 0, 'average_stay_duration': 0},
            'total_revenue': 0,
            'occupancy_rate': 0,
            'revenue_by_room_type': [],
            'real_time_stats': {'today_checkins': 0, 'today_checkouts': 0, 'current_guests': 0, 'pending_reservations': 0},
            'revenue_change': 0,
            'occupancy_change': 0,
        }
        return render(request, 'analytics/dashboard.html', context)

@login_required
@user_passes_test(is_manager)
def revenue_report_view(request):
    """Rapport détaillé des revenus"""
    try:
        year = int(request.GET.get('year', datetime.now().year))
        month = int(request.GET.get('month', datetime.now().month))
        
        start_date = datetime(year, month, 1).date()
        end_date = datetime(year, month, calendar.monthrange(year, month)[1]).date()
        
        # Revenu quotidien
        daily_revenue = []
        total_month_revenue = 0
        
        for day in range(1, end_date.day + 1):
            day_date = datetime(year, month, day).date()
            try:
                day_revenue = AnalyticsCalculator.calculate_revenue(day_date, day_date)
                total_month_revenue += float(day_revenue) if day_revenue else 0
                daily_revenue.append({
                    'date': day_date,
                    'revenue': day_revenue or 0,
                    'day_name': day_date.strftime('%A')
                })
            except Exception:
                daily_revenue.append({
                    'date': day_date,
                    'revenue': 0,
                    'day_name': day_date.strftime('%A')
                })
        
        # Statistiques supplémentaires
        room_type_revenue = AnalyticsCalculator.get_revenue_by_room_type(start_date, end_date)
        avg_daily_revenue = total_month_revenue / len(daily_revenue) if daily_revenue else 0
        best_day = max(daily_revenue, key=lambda x: x['revenue']) if daily_revenue else None
        
        context = {
            'year': year,
            'month': month,
            'month_name': start_date.strftime('%B %Y'),
            'total_revenue': AnalyticsCalculator.calculate_revenue(start_date, end_date) or 0,
            'daily_revenue': daily_revenue,
            'room_type_revenue': room_type_revenue,
            'avg_daily_revenue': round(avg_daily_revenue, 2),
            'best_day': best_day,
            'available_years': AnalyticsCalculator.get_available_years(),
        }
        return render(request, 'analytics/revenue_report.html', context)
    
    except Exception as e:
        messages.error(request, f"Erreur lors du chargement du rapport revenu: {str(e)}")
        return render(request, 'analytics/revenue_report.html', {
            'error': str(e),
            'available_years': AnalyticsCalculator.get_available_years(),
        })

@login_required
@user_passes_test(is_manager)
def occupancy_report_view(request):
    """Rapport d'occupation détaillé"""
    try:
        year = int(request.GET.get('year', datetime.now().year))
        month = int(request.GET.get('month', datetime.now().month))
        
        start_date = datetime(year, month, 1).date()
        end_date = datetime(year, month, calendar.monthrange(year, month)[1]).date()
        
        daily_occupancy = AnalyticsCalculator.get_daily_occupancy(year, month)
        monthly_occupancy = AnalyticsCalculator.calculate_occupancy_rate(start_date, end_date)
        
        # Statistiques d'occupation
        occupied_days = [day for day in daily_occupancy if day['occupancy_rate'] > 0]
        avg_occupancy = sum(day['occupancy_rate'] for day in daily_occupancy) / len(daily_occupancy) if daily_occupancy else 0
        peak_occupancy = max((day['occupancy_rate'] for day in daily_occupancy), default=0)
        
        context = {
            'year': year,
            'month': month,
            'month_name': start_date.strftime('%B %Y'),
            'daily_occupancy': daily_occupancy,
            'monthly_occupancy': monthly_occupancy,
            'avg_occupancy': round(avg_occupancy, 1),
            'peak_occupancy': peak_occupancy,
            'occupied_days_count': len(occupied_days),
            'total_days': len(daily_occupancy),
            'total_rooms': Room.objects.filter(is_active=True).count(),
            'available_years': AnalyticsCalculator.get_available_years(),
        }
        return render(request, 'analytics/occupancy_report.html', context)
    
    except Exception as e:
        messages.error(request, f"Erreur lors du chargement du rapport occupation: {str(e)}")
        return render(request, 'analytics/occupancy_report.html', {
            'error': str(e),
            'available_years': AnalyticsCalculator.get_available_years(),
        })

@login_required
@user_passes_test(is_manager)
def booking_trends_view(request):
    """Analyse des tendances de réservation"""
    try:
        months = int(request.GET.get('months', 6))
        
        trends = AnalyticsCalculator.get_booking_trends(months)
        
        # Calculer les tendances
        if len(trends) >= 2:
            latest = trends[-1]
            previous = trends[-2]
            booking_growth = AnalyticsCalculator.calculate_percentage_change(latest['bookings'], previous['bookings'])
            revenue_growth = AnalyticsCalculator.calculate_percentage_change(latest['revenue'], previous['revenue'])
        else:
            booking_growth = 0
            revenue_growth = 0
        
        # Séparer les données pour les graphiques
        labels = [trend['label'] for trend in trends]
        bookings_data = [trend['bookings'] for trend in trends]
        revenue_data = [trend['revenue'] for trend in trends]
        occupancy_data = [trend['occupancy'] for trend in trends]
        
        context = {
            'months': months,
            'trends': trends,
            'chart_labels': json.dumps(labels),  # Convertir en JSON pour JavaScript
            'bookings_data': json.dumps(bookings_data),
            'revenue_data': json.dumps(revenue_data),
            'occupancy_data': json.dumps(occupancy_data),
            'booking_growth': booking_growth,
            'revenue_growth': revenue_growth,
            'total_months': len(trends),
        }
        return render(request, 'analytics/booking_trends.html', context)
    
    except Exception as e:
        messages.error(request, f"Erreur lors du chargement des tendances: {str(e)}")
        # Retourner un contexte vide mais fonctionnel
        return render(request, 'analytics/booking_trends.html', {
            'error': str(e),
            'months': 6,
            'trends': [],
            'chart_labels': json.dumps([]),
            'bookings_data': json.dumps([]),
            'revenue_data': json.dumps([]),
            'occupancy_data': json.dumps([]),
            'booking_growth': 0,
            'revenue_growth': 0,
        })
@login_required
@user_passes_test(is_manager)
def export_data(request):
    """Export des données avec gestion d'erreurs"""
    try:
        export_format = request.GET.get('format', 'csv')
        data_type = request.GET.get('type', 'revenue')
        filter_type = request.GET.get('filter', 'month')
        
        start_date, end_date = DateUtils.get_date_range(filter_type)
        
        if data_type == 'revenue':
            data = AnalyticsCalculator.calculate_revenue(start_date, end_date)
            filename = f"revenue_report_{start_date}_{end_date}"
        elif data_type == 'occupancy':
            data = AnalyticsCalculator.calculate_occupancy_rate(start_date, end_date)
            filename = f"occupancy_report_{start_date}_{end_date}"
        elif data_type == 'bookings':
            data = AnalyticsCalculator.get_booking_stats(start_date, end_date)
            filename = f"bookings_report_{start_date}_{end_date}"
        elif data_type == 'monthly_trends':
            data = AnalyticsCalculator.get_booking_trends(12)
            filename = f"monthly_trends_report"
        else:
            return HttpResponse("Type de données non supporté")
        
        if export_format == 'csv':
            return ExportUtils.export_to_csv(data, filename)
        elif export_format == 'excel':
            return ExportUtils.export_to_excel(data, filename)
        elif export_format == 'pdf':
            return ExportUtils.export_to_pdf(data, filename)
        
        return HttpResponse("Format non supporté")
    
    except Exception as e:
        messages.error(request, f"Erreur lors de l'export: {str(e)}")
        return HttpResponse(f"Erreur lors de l'export: {str(e)}")

@login_required
@user_passes_test(is_manager)
def stats_api(request):
    """API JSON pour les graphiques"""
    try:
        filter_type = request.GET.get('filter', 'month')
        start_date, end_date = DateUtils.get_date_range(filter_type)
        
        # Données pour les graphiques
        trends = AnalyticsCalculator.get_booking_trends(6)
        
        data = {
            'success': True,
            'revenue': float(AnalyticsCalculator.calculate_revenue(start_date, end_date) or 0),
            'occupancy': AnalyticsCalculator.calculate_occupancy_rate(start_date, end_date) or 0,
            'bookings': AnalyticsCalculator.get_booking_stats(start_date, end_date),
            'trends': trends,
            'labels': [trend['label'] for trend in trends],
            'revenue_data': [trend['revenue'] for trend in trends],
            'booking_data': [trend['bookings'] for trend in trends],
            'period': f"{start_date.strftime('%d/%m/%Y')} - {end_date.strftime('%d/%m/%Y')}"
        }
        
        return JsonResponse(data)
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e),
            'revenue': 0,
            'occupancy': 0,
            'bookings': {},
            'trends': [],
            'labels': [],
            'revenue_data': [],
            'booking_data': [],
        })

@login_required
@user_passes_test(is_manager)
def real_time_dashboard(request):
    """Tableau de bord en temps réel"""
    try:
        today = timezone.now().date()
        start_of_month = today.replace(day=1)
        
        # Calculs en temps réel
        revenue = AnalyticsCalculator.calculate_revenue(start_of_month, today) or 0
        occupancy = AnalyticsCalculator.calculate_occupancy_rate(start_of_month, today) or 0
        stats = AnalyticsCalculator.get_booking_stats(start_of_month, today)
        revenue_by_type = AnalyticsCalculator.get_revenue_by_room_type(start_of_month, today)
        real_time_stats = AnalyticsCalculator.get_real_time_stats()
        
        # Préparer les données de revenu par type
        revenue_data = []
        total_revenue_float = float(revenue) if revenue else 0
        
        for room_type, rev in revenue_by_type.items():
            revenue_float = float(rev) if rev else 0
            percentage = round((revenue_float / total_revenue_float) * 100, 1) if total_revenue_float > 0 else 0
            revenue_data.append({
                'room_type': room_type,
                'revenue': revenue_float,
                'percentage': percentage,
                'color': AnalyticsCalculator.get_color_for_room_type(room_type)
            })
        
        # Statistiques du jour
        today_revenue = AnalyticsCalculator.calculate_revenue(today, today) or 0
        today_occupancy = AnalyticsCalculator.calculate_occupancy_rate(today, today) or 0
        
        context = {
            'current_revenue': revenue,
            'current_occupancy': occupancy,
            'booking_stats': stats,
            'revenue_by_room_type': revenue_data,
            'real_time_stats': real_time_stats,
            'today_revenue': today_revenue,
            'today_occupancy': today_occupancy,
            'period': f"{start_of_month.strftime('%d/%m/%Y')} - {today.strftime('%d/%m/%Y')}"
        }
        
        return render(request, 'analytics/real_time_dashboard.html', context)
    
    except Exception as e:
        messages.error(request, f"Erreur lors du chargement du tableau de bord temps réel: {str(e)}")
        return render(request, 'analytics/real_time_dashboard.html', {
            'error': str(e),
            'current_revenue': 0,
            'current_occupancy': 0,
            'booking_stats': {},
            'revenue_by_room_type': [],
            'real_time_stats': {},
            'today_revenue': 0,
            'today_occupancy': 0,
        })

@login_required
@user_passes_test(is_manager)
def kpi_dashboard(request):
    """Tableau de bord des indicateurs de performance"""
    try:
        # KPIs mensuels
        today = timezone.now().date()
        start_of_month = today.replace(day=1)
        
        revenue = AnalyticsCalculator.calculate_revenue(start_of_month, today) or 0
        occupancy = AnalyticsCalculator.calculate_occupancy_rate(start_of_month, today) or 0
        stats = AnalyticsCalculator.get_booking_stats(start_of_month, today)
        
        # Calcul des KPIs
        adr = AnalyticsCalculator.calculate_adr(start_of_month, today)  # Average Daily Rate
        revpar = AnalyticsCalculator.calculate_revpar(start_of_month, today)  # Revenue Per Available Room
        
        # Comparaison avec mois précédent
        prev_month_end = start_of_month - timedelta(days=1)
        prev_month_start = prev_month_end.replace(day=1)
        
        prev_revenue = AnalyticsCalculator.calculate_revenue(prev_month_start, prev_month_end) or 0
        prev_occupancy = AnalyticsCalculator.calculate_occupancy_rate(prev_month_start, prev_month_end) or 0
        
        revenue_growth = AnalyticsCalculator.calculate_percentage_change(revenue, prev_revenue)
        occupancy_growth = AnalyticsCalculator.calculate_percentage_change(occupancy, prev_occupancy)
        
        context = {
            'current_revenue': revenue,
            'current_occupancy': occupancy,
            'adr': adr,
            'revpar': revpar,
            'booking_stats': stats,
            'revenue_growth': revenue_growth,
            'occupancy_growth': occupancy_growth,
            'month_name': start_of_month.strftime('%B %Y'),
        }
        
        return render(request, 'analytics/kpi_dashboard.html', context)
    
    except Exception as e:
        messages.error(request, f"Erreur lors du chargement des KPIs: {str(e)}")
        return render(request, 'analytics/kpi_dashboard.html', {
            'error': str(e),
            'current_revenue': 0,
            'current_occupancy': 0,
            'adr': 0,
            'revpar': 0,
            'booking_stats': {},
            'revenue_growth': 0,
            'occupancy_growth': 0,
        })