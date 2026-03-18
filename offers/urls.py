from django.urls import path
from . import views

app_name = 'offers'

urlpatterns = [
    # URLs administration
    path('dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('dashboard/offers/', views.admin_offer_list, name='dashboard_offer_list'),
    path('dashboard/offers/create/', views.admin_offer_create, name='dashboard_offer_create'),
    path('dashboard/offers/edit/<int:pk>/', views.admin_offer_edit, name='dashboard_offer_edit'),
    path('dashboard/offers/delete/<int:pk>/', views.admin_offer_delete, name='dashboard_offer_delete'),
    path('dashboard/offers/duplicate/<int:pk>/', views.admin_offer_duplicate, name='dashboard_offer_duplicate'),
    path('dashboard/offers/toggle-status/<int:pk>/', views.admin_offer_toggle_status, name='dashboard_offer_toggle_status'),
    path('dashboard/offers/analytics/', views.admin_offer_analytics, name='dashboard_offer_analytics'),
    path('dashboard/reservations/', views.admin_reservation_list, name='dashboard_reservation_list'),
    path('dashboard/reservations/update-status/<int:pk>/', views.admin_reservation_update_status, name='dashboard_reservation_update_status'),
    
    # URLs visiteurs
    path('', views.visitor_offer_list, name='offer_list'),
    path('offers/<int:pk>/', views.visitor_offer_detail, name='visitor_offer_detail'),
    
    # URLs clients
    path('client/offers/', views.client_offer_list, name='client_offer_list'),
    path('client/offers/<int:pk>/', views.client_offer_detail, name='client_offer_detail'),
    path('client/reservations/', views.client_reservation_list, name='client_reservation_list'),
    path('client/reservations/cancel/<int:pk>/', views.client_reservation_cancel, name='client_reservation_cancel'),
    
    # URLs API
    path('api/stats/', views.api_offer_stats, name='api_offer_stats'),
    path('api/calendar/<int:pk>/', views.api_offer_calendar, name='api_offer_calendar'),
    path('api/calculate-price/<int:pk>/', views.api_calculate_price, name='api_calculate_price'),
    
    # URLs utilitaires
    path('feed/', views.offer_feed, name='offer_feed'),
    path('health/', views.health_check, name='health_check'),
]