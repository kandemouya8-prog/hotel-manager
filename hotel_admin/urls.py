from django.urls import path
from . import views

app_name = 'hotel_admin'

urlpatterns = [
    path('', views.admin_dashboard, name='dashboard'),
    path('dashboard/', views.admin_dashboard, name='dashboard'),
    path('reservations/', views.reservation_management, name='reservation_management'),
    path('rooms/', views.room_management, name='room_management'),
    path('guests/', views.guest_management, name='guest_management'),
    path('staff/', views.staff_management, name='staff_management'),
    path('finances/', views.finances, name='finances'),
    path('reports/', views.reports, name='reports'),
    path('settings/', views.settings, name='settings'),
    path('api/stats/', views.stats_api, name='stats_api'),
]