from django.contrib import admin
from django.contrib.admin import AdminSite
from django.utils.translation import gettext_lazy as _
from django.http import HttpResponse
import csv
from .models import MonthlyReport, DailyStats

# Création du site admin personnalisé pour analytics
class AnalyticsAdminSite(AdminSite):
    site_header = _("Administration Analytics - Hôtel Sénégalais")
    site_title = _("Analytics Admin")
    index_title = _("Tableau de bord Analytics")

# Instance du site admin
analytics_admin_site = AnalyticsAdminSite(name='analytics_admin')

@admin.register(MonthlyReport)
class MonthlyReportAdmin(admin.ModelAdmin):
    list_display = [
        'month', 'total_revenue', 'occupancy_rate', 
        'total_bookings', 'cancellation_rate', 'average_stay_duration'
    ]
    list_filter = ['month']
    ordering = ['-month']
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'month'
    search_fields = ['month']
    list_per_page = 20
    
    fieldsets = (
        (_('Période'), {
            'fields': ('month',)
        }),
        (_('Statistiques financières'), {
            'fields': ('total_revenue',)
        }),
        (_('Statistiques d\'occupation'), {
            'fields': ('occupancy_rate', 'average_stay_duration')
        }),
        (_('Statistiques de réservation'), {
            'fields': ('total_bookings', 'confirmed_bookings', 'cancelled_bookings', 'cancellation_rate')
        }),
        (_('Métadonnées'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    actions = ['export_as_csv']
    
    def export_as_csv(self, request, queryset):
        """Action pour exporter les rapports en CSV"""
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="monthly_reports.csv"'
        response.write('\ufeff')  # BOM pour Excel
        
        writer = csv.writer(response, delimiter=';')
        writer.writerow([
            'Mois', 'Revenu total (XOF)', 'Taux d\'occupation (%)', 
            'Nombre de réservations', 'Réservations confirmées',
            'Réservations annulées', 'Taux d\'annulation (%)',
            'Durée moyenne de séjour (jours)'
        ])
        
        for report in queryset:
            writer.writerow([
                report.month.strftime('%B %Y'),
                report.total_revenue,
                report.occupancy_rate,
                report.total_bookings,
                report.confirmed_bookings,
                report.cancelled_bookings,
                report.cancellation_rate,
                report.average_stay_duration
            ])
        
        self.message_user(request, f"{queryset.count()} rapports exportés avec succès.")
        return response
    export_as_csv.short_description = _("Exporter les rapports sélectionnés en CSV")

@admin.register(DailyStats)
class DailyStatsAdmin(admin.ModelAdmin):
    list_display = ['date', 'revenue', 'occupancy_rate', 'bookings_count', 'average_room_rate']
    list_filter = ['date']
    ordering = ['-date']
    date_hierarchy = 'date'
    search_fields = ['date']
    readonly_fields = ['date']
    list_per_page = 30
    
    fieldsets = (
        (_('Date'), {
            'fields': ('date',)
        }),
        (_('Statistiques quotidiennes'), {
            'fields': ('revenue', 'occupancy_rate', 'bookings_count', 'average_room_rate')
        }),
    )

# Enregistrement des modèles sur le site admin personnalisé
analytics_admin_site.register(MonthlyReport, MonthlyReportAdmin)
analytics_admin_site.register(DailyStats, DailyStatsAdmin)