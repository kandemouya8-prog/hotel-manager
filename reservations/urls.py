from django.urls import path
from . import views

app_name = 'reservations'

urlpatterns = [
    # Vues publiques
    path('search/', views.reservation_search, name='reservation_search'),
    path('confirmation/<int:reservation_id>/', views.reservation_confirmation, name='reservation_confirmation'),
    
    # Vues clients
    path('my-reservations/', views.my_reservations, name='my_reservations'),
    path('create/<int:room_id>/', views.reservation_create, name='reservation_create'),
    path('detail/<int:reservation_id>/', views.reservation_detail, name='reservation_detail'),
    path('cancel/<int:reservation_id>/', views.reservation_cancel, name='reservation_cancel'),
    
    # Vues staff
    path('dashboard/', views.reservation_dashboard, name='reservation_dashboard'),
    path('list/', views.reservation_list, name='reservation_list'),
    path('edit/<int:reservation_id>/', views.reservation_edit, name='reservation_edit'),
    path('detail-staff/<int:reservation_id>/', views.reservation_detail_staff, name='reservation_detail_staff'),
    
    # API
    path('api/check-availability/', views.check_availability_api, name='check_availability_api'),

    # urls.py
    path('reservations/create/<int:room_id>/', views.reservation_create, name='reservation_create'),

    #===========================================================
    
    # URLs pour les actions
    path('<int:reservation_id>/confirm/', views.reservation_confirm, name='reservation_confirm'),
    path('<int:reservation_id>/checkin/', views.reservation_checkin, name='reservation_checkin'),
    path('<int:reservation_id>/checkout/', views.reservation_checkout, name='reservation_checkout'),
    path('<int:reservation_id>/cancel/', views.reservation_cancel, name='reservation_cancel'),
    path('<int:reservation_id>/delete/', views.reservation_delete, name='reservation_delete'),
    
    # URLs existantes (vérifiez qu'elles sont présentes)
    path('', views.reservation_list, name='reservation_list'),
    path('create/', views.reservation_create, name='reservation_create'),
    path('<int:reservation_id>/edit/', views.reservation_edit, name='reservation_edit'),
    path('<int:reservation_id>/detail-staff/', views.reservation_detail_staff, name='reservation_detail_staff'),

    #============================================================================================================
    path('admin/create/', views.reservation_create_admin, name='reservation_create_admin'),
    # URLs pour la réception
   

    # URLs Réception (NOUVEAU)
    path('reception/create/', views.reservation_create_reception, name='reservation_create_reception'),
    path('reception/list/', views.reservation_list_reception, name='reservation_list_reception'),
    path('reception/checkin/', views.checkin_list, name='checkin_list'),
    path('reception/checkout/', views.checkout_list, name='checkout_list'),
    path('reception/<int:pk>/checkin/', views.checkin_reservation, name='checkin_reservation'),
    path('reception/<int:pk>/checkout/', views.checkout_reservation, name='checkout_reservation'),
    
    # URLs communes
    path('<int:pk>/', views.reservation_detail, name='reservation_detail'),
    path('<int:pk>/edit/', views.reservation_edit, name='reservation_edit'),
    path('reception/create/', views.reservation_create_reception, name='reservation_create_reception'),
    
    # urls.py
    path('reservations/<int:reservation_id>/', views.reservation_detail, name='reservation_detail'),
    
    #path('reception/', views.reception_reservation_list, name='reception_reservation_list'),
    path('reception/<int:pk>/', views.reception_reservation_detail, name='reception_reservation_detail'),
    path('reception/', views.reception_reservation_list, name='reception_reservation_list'),

]