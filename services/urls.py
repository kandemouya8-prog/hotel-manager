# services/urls.py
from django.urls import path
from . import views  # Import unique de views

app_name = 'services'

urlpatterns = [
    # Tableau de bord principal
    path('admin/services/', views.services_dashboard, name='services_dashboard'),
    
    # Services en chambre
    path('admin/services/room-service/', views.room_service_requests, name='room_service'),
    path('admin/services/room-service/<int:request_id>/update/', views.update_request_status, name='update_request_status'),
    
    # Restaurant et room service - TOUTES les vues viennent de views.py
    path('admin/services/restaurant/', views.restaurant_dashboard, name='restaurant_dashboard'),
    path('admin/services/restaurant/orders/', views.restaurant_orders, name='restaurant_orders'),
    path('admin/services/restaurant/orders/<int:order_id>/', views.order_detail, name='order_detail'),
    path('admin/services/restaurant/orders/<int:order_id>/update/', views.update_order_status, name='update_order_status'),
    path('admin/services/restaurant/menu/', views.menu_management, name='menu_management'),
    path('admin/services/restaurant/menu/create/', views.create_menu_item, name='create_menu_item'),
    path('admin/services/restaurant/menu/<int:item_id>/edit/', views.edit_menu_item, name='edit_menu_item'),
    path('admin/services/restaurant/menu/<int:item_id>/delete/', views.delete_menu_item, name='delete_menu_item'),
    path('admin/services/restaurant/reports/', views.restaurant_reports, name='restaurant_reports'),
    
    # Maintenance
    path('admin/services/maintenance/', views.maintenance_requests, name='maintenance'),
    
    # Ménage
    path('admin/services/housekeeping/', views.housekeeping_dashboard, name='housekeeping'),

    path('admin/services/room-service/add/', views.add_room_service_request, name='add_room_service'),
    path('admin/services/restaurant/orders/add/', views.add_restaurant_order, name='add_restaurant_order'),

    path('admin/services/config/categories/', views.service_categories, name='service_categories'),
    path('admin/services/config/staff/', views.staff_management, name='staff_management'),

    path('service-categories/', views.service_categories, name='service_categories'),
    path('service-categories/add/', views.add_service_category, name='add_service_category'),
    path('service-categories/<int:category_id>/edit/', views.edit_service_category, name='edit_service_category'),
    path('service-categories/<int:category_id>/delete/', views.delete_service_category, name='delete_service_category'),
    
    # Catégories de nourriture
    path('food-categories/', views.food_categories, name='food_categories'),
    path('food-categories/add/', views.add_food_category, name='add_food_category'),
    
    path('food-categories/<int:category_id>/edit/', views.edit_food_category, name='edit_food_category'),
    path('food-categories/<int:category_id>/delete/', views.delete_food_category, name='delete_food_category'),
    path('menu/delete-ajax/', views.delete_menu_item_ajax, name='delete_menu_item_ajax'),


    # Services Chambre
    path('admin/services/room-service/', views.room_service_requests, name='room_service'),
    path('admin/services/room-service/dashboard/', views.room_service_dashboard, name='room_service_dashboard'),
    path('admin/services/room-service/create/', views.create_room_service_request, name='create_room_service'),
    path('admin/services/room-service/<int:request_id>/', views.room_service_request_detail, name='room_service_request_detail'),
    path('admin/services/room-service/<int:request_id>/update/', views.update_room_service_status, name='update_room_service_status'),
    
    # Types de service
    path('admin/services/room-service/types/', views.service_categories, name='service_categories'),


    path('admin/services/housekeeping/', views.housekeeping_dashboard, name='housekeeping_dashboard'),
    path('admin/services/housekeeping/tasks/', views.housekeeping_task_list, name='housekeeping_tasks'),

    # ===== URLS CLIENT =====
    # Services publics
    path('restaurant/', views.restaurant_service, name='restaurant_service'),
    path('spa/', views.spa_service, name='spa_service'),
    path('pool/', views.pool_service, name='pool_service'),
    path('wifi/', views.wifi_service, name='wifi_service'),
    path('fitness/', views.fitness_service, name='fitness_service'),
    path('request-service/', views.request_service, name='request_service'),
    
    # Room Service
    path('room-service/menu/', views.room_service_menu, name='room_service_menu'),
    path('room-service/cart/', views.room_service_cart, name='room_service_cart'),
    path('room-service/order/', views.room_service_order, name='room_service_order'),
    path('add-to-cart/', views.add_to_cart, name='add_to_cart'),
    
    # Gestion des demandes client
    path('my-requests/', views.my_service_requests, name='my_service_requests'),
    path('test-modal/', views.test_modal, name='test_modal'),
    path('restaurant-simple/', views.restaurant_simple, name='restaurant_simple'),

    # Spa URLs
    path('spa/', views.spa_service, name='spa_service'),
    path('spa/book/', views.book_spa_service, name='book_spa_service'),
    path('spa/my-bookings/', views.my_spa_bookings, name='my_spa_bookings'),

    path('spa/', views.spa_service_list, name='spa_services'),
    path('pool/', views.pool_service, name='pool_service'),
]
