# accounts/urls.py
from django.urls import path
from django.contrib.auth import views as auth_views
from . import views


app_name = 'accounts'

urlpatterns = [
    # Auth
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),

    # Dashboards
    path('dashboard/', views.dashboard_view, name='dashboard'),       # client/staff commun
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    # ⚠️ Supprimé le "client-dashboard" car il n’existe pas dans tes views.py

    # Profil utilisateur
    path('profile/', views.profile_view, name='profile'),

    # Gestion des utilisateurs (staff only)
    path('users/', views.user_list_view, name='user_list'),

    # Réinitialisation de mot de passe
    path(
        'password-reset/',
        auth_views.PasswordResetView.as_view(
            template_name='accounts/password_reset.html',
            email_template_name='accounts/password_reset_email.html',
            subject_template_name='accounts/password_reset_subject.txt',
            success_url='/accounts/password-reset/done/'
        ),
        name='password_reset'
    ),
    path(
        'password-reset/done/',
        auth_views.PasswordResetDoneView.as_view(
            template_name='accounts/password_reset_done.html'
        ),
        name='password_reset_done'
    ),
    path(
        'password-reset-confirm/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(
            template_name='accounts/password_reset_confirm.html',
            success_url='/accounts/password-reset-complete/'
        ),
        name='password_reset_confirm'
    ),
    path(
        'password-reset-complete/',
        auth_views.PasswordResetCompleteView.as_view(
            template_name='accounts/password_reset_complete.html'
        ),
        name='password_reset_complete'
    ),


    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/api/', views.admin_api, name='admin_api'),
    #path('admin/charts/', views.admin_charts_data, name='admin_charts_data'),

    # Tableaux de bord
    path('dashboard/', views.dashboard_view, name='dashboard'),  # Clients normaux
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),  # Admin
    path('admin/api/', views.admin_api, name='admin_api'),
    #path('admin/charts/', views.admin_charts_data, name='admin_charts_data'),
    
    # Gestion des utilisateurs
    path('profile/', views.profile_view, name='profile'),
    path('users/', views.user_list, name='user_list'),


    #==================================================================================
    # Gestion des utilisateurs (administration)
    path('users/', views.user_list_view, name='user_list'),
    path('users/create/', views.user_create_view, name='user_create'),
    path('users/<int:pk>/', views.user_detail_view, name='user_detail'),
    path('users/<int:pk>/edit/', views.user_edit_view, name='user_edit'),
    path('users/<int:pk>/delete/', views.user_delete_view, name='user_delete'),

    path('users/<int:pk>/toggle-active/', views.user_toggle_active, name='user_toggle_active'),
    
    path('reception/dashboard/', views.reception_dashboard, name='reception_dashboard'),
    
    
]
