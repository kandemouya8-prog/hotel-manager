from django.urls import path
from . import views

app_name = 'analytics'

urlpatterns = [
    # Tableaux de bord
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('real-time/', views.real_time_dashboard, name='real_time_dashboard'),
    path('kpi/', views.kpi_dashboard, name='kpi_dashboard'),
    
    # Rapports détaillés
    path('revenue/', views.revenue_report_view, name='revenue_report'),
    path('occupancy/', views.occupancy_report_view, name='occupancy_report'),
    path('booking-trends/', views.booking_trends_view, name='booking_trends'),
    
    # API et export
    path('api/stats/', views.stats_api, name='stats_api'),
    path('export/', views.export_data, name='export_data'),
]