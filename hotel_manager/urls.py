"""
URL configuration for hotel_manager project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView
from analytics.admin import analytics_admin_site  # Importez le site admin personnalisé

# Configuration de l'admin Django avec un namespace différent
admin.site.site_url = '/django-admin/'  # Change l'URL de base de l'admin

urlpatterns = [
    # Administration Django classique
    path('admin/', admin.site.urls),

    # Administration personnalisée Analytics
    path('admin/analytics/', analytics_admin_site.urls),  # Admin analytics

    # Administration personnalisée Hotel
    path('hotel-admin/', include('hotel_admin.urls')),

    # Applications avec namespaces cohérents utilisant le préfixe 'hotel_'
    path('accounts/', include(('accounts.urls', 'accounts'), namespace='hotel_accounts')),
    path('rooms/', include(('rooms.urls', 'rooms'), namespace='hotel_rooms')),
    path('reservations/', include(('reservations.urls', 'reservations'), namespace='hotel_reservations')),
    path('payments/', include(('payments.urls', 'payments'), namespace='hotel_payments')),
    path('analytics/', include(('analytics.urls', 'analytics'), namespace='hotel_analytics')),
    path('services/', include(('services.urls', 'services'), namespace='hotel_services')),
    path('offers/', include(('offers.urls', 'offers'), namespace='hotel_offers')),
    path('messaging/', include('messaging.urls')),
    

    # Redirection vers la page d'accueil
    path('', RedirectView.as_view(url='/rooms/', permanent=False)),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)