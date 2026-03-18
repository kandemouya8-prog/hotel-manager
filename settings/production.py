# hotel_manager/settings/production.py
from .base import *

DEBUG = False
ALLOWED_HOSTS = ['votre-domaine.com', 'www.votre-domaine.com']

# Serveur de production
WSGI_APPLICATION = 'hotel_manager.wsgi.application'

# Base de données production
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'hotel_manager',
        'USER': 'user_prod',
        'PASSWORD': 'password_securise',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}