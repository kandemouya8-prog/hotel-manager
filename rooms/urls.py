from django.urls import path
from . import views

app_name = 'rooms'

urlpatterns = [
    # =========================================================================
    # VUES PUBLIQUES (Frontend)
    # =========================================================================
    path('', views.HomeView.as_view(), name='home'),  # Page d'accueil
    path('rooms/', views.room_list, name='room_list'),  # Liste publique des chambres
    path('rooms/<int:pk>/', views.room_detail, name='room_detail'),  # Détail public d'une chambre
    path('types/', views.roomtype_list, name='roomtype_list'),  # Liste des types de chambres
    path('types/<int:pk>/', views.roomtype_detail, name='roomtype_detail'),  # Détail d'un type
    
    # =========================================================================
    # VUES ADMINISTRATION - CHAMBRES (Backend)
    # =========================================================================
    path('admin/dashboard/', views.room_dashboard, name='room_dashboard'),  # Tableau de bord admin
    path('admin/create/', views.room_create, name='room_create'),  # Créer une chambre
    path('admin/<int:pk>/edit/', views.room_edit, name='room_edit'),  # Modifier une chambre
    path('admin/<int:pk>/delete/', views.room_delete, name='room_delete'),  # Supprimer une chambre
    path('admin/<int:pk>/detail/', views.room_admin_detail, name='room_admin_detail'),  # Détail admin
    path('admin/<int:pk>/update-status/', views.room_update_status, name='room_update_status'),  # AJAX statut
    
    # =========================================================================
    # VUES ADMINISTRATION - TYPES DE CHAMBRES (Backend)
    # =========================================================================
    path('admin/types/', views.roomtype_admin_list, name='roomtype_admin_list'),  # Liste admin types
    path('admin/types/create/', views.roomtype_create, name='roomtype_create'),  # Créer un type
    path('admin/types/<int:pk>/edit/', views.roomtype_edit, name='roomtype_edit'),  # Modifier un type
    path('admin/types/<int:pk>/delete/', views.roomtype_delete, name='roomtype_delete'),  # Supprimer type
    
    # =========================================================================
    # URLS DE DÉBOGAGE ET UTILITAIRES
    # =========================================================================
    path('debug-test/', views.debug_test, name='debug_test'),  # Débogage permissions
]