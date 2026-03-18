"""
Django settings for hotel_manager project.
"""

from pathlib import Path
import os
from django.utils.translation import gettext_lazy as _
#from dotenv import load_dotenv

# Charger les variables d'environnement
#load_dotenv()

from dotenv import load_dotenv
import os

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Quick-start development settings - unsuitable for production
SECRET_KEY = os.getenv('SECRET_KEY', 'django-insecure-#p+hq%o55#v&z#dhk+%n837+_^6^n9*&-cbss0#_5*wrt@e$i-')
DEBUG = os.getenv('DEBUG', 'True').lower() == 'true'
ALLOWED_HOSTS = ['localhost', '127.0.0.1', '0.0.0.0']

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
    
    # Third party apps
    'django_filters',
    'widget_tweaks',
    'crispy_forms',
    'crispy_bootstrap5',
    
    
    # Mes applications
    'accounts',
    'rooms',
    'reservations',
    'payments',
    'notifications',
    'reviews',
    'analytics',
    'hotel_admin',
    'services',
    'offers',
    'messaging',
]

# Configuration Crispy Forms
CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"

# Configuration d'authentification
AUTH_USER_MODEL = 'accounts.CustomUser'
AUTHENTICATION_BACKENDS = [
    'accounts.backends.PhoneBackend',
    'django.contrib.auth.backends.ModelBackend',
]

LOGIN_URL = 'accounts:login'
LOGIN_REDIRECT_URL = 'accounts:dashboard'
LOGOUT_REDIRECT_URL = 'accounts:login'

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    
    # Middlewares personnalisés
    'payments.middleware.PaymentNotificationMiddleware',
    'accounts.middleware.LoginRedirectMiddleware',
    'reservations.middleware.ReservationStatusMiddleware',
]

ROOT_URLCONF = 'hotel_manager.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'django.template.context_processors.media',
                'django.template.context_processors.static',
                
                # Context processors personnalisés
                'hotel_admin.context_processors.admin_stats',
                'accounts.context_processors.navigation_context',
                'reservations.context_processors.hotel_info',
            ],
        },
    },
]

WSGI_APPLICATION = 'hotel_manager.wsgi.application'

# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.getenv('DB_NAME', 'hotel'),
        'USER': os.getenv('DB_USER', 'postgres'),
        'PASSWORD': os.getenv('DB_PASSWORD', 'mouyakande'),
        'HOST': os.getenv('DB_HOST', 'localhost'),
        'PORT': os.getenv('DB_PORT', '5432'),
    }
}

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {'min_length': 8}
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Internationalization
LANGUAGE_CODE = 'fr-fr'
TIME_ZONE = 'Africa/Dakar'
USE_I18N = True
USE_L10N = True
USE_TZ = True

# Static files
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Session configuration
SESSION_ENGINE = 'django.contrib.sessions.backends.db'
SESSION_COOKIE_NAME = 'hotel_sessionid'
SESSION_COOKIE_AGE = 1209600  # 2 semaines en secondes

# ============ CONFIGURATION EMAIL PROFESSIONNELLE ============
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER', 'layeniaks0177@gmail.com')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD', 'bnul ktmc mdrj dlgo')
DEFAULT_FROM_EMAIL = os.getenv('DEFAULT_FROM_EMAIL', 'Hôtel Sénégalais <notifications@hotelsenegalais.com>')
SERVER_EMAIL = os.getenv('SERVER_EMAIL', 'Hôtel Sénégalais <notifications@hotelsenegalais.com>')

# Configuration avancée pour emails professionnels
EMAIL_USE_LOCALTIME = True
EMAIL_TIMEOUT = 30
EMAIL_SSL_KEYFILE = None
EMAIL_SSL_CERTFILE = None

# ============ CONFIGURATION TWILIO (SMS/WHATSAPP) ============
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER")
TWILIO_WHATSAPP_NUMBER = os.getenv("TWILIO_WHATSAPP_NUMBER")

# ============ CONFIGURATION WHATSAPP BUSINESS ============
WHATSAPP_API_TOKEN = os.getenv('WHATSAPP_API_TOKEN', '')
WHATSAPP_PHONE_NUMBER_ID = os.getenv('WHATSAPP_PHONE_NUMBER_ID', '')

# ============ CONFIGURATION PAIEMENTS ============
# ORANGE_MONEY_API_URL = 'https://api.orange.com/orange-money-senegal/v1'
# ORANGE_MONEY_MERCHANT_CODE = os.getenv('ORANGE_MONEY_MERCHANT_CODE', '')
# ORANGE_MONEY_API_KEY = os.getenv('ORANGE_MONEY_API_KEY', '')

# WAVE_API_URL = 'https://api.wave.com/v1'
# WAVE_MERCHANT_KEY = os.getenv('WAVE_MERCHANT_KEY', '')
# WAVE_SECRET_KEY = os.getenv('WAVE_SECRET_KEY', '')


# settings.py
import environ
import os
from pathlib import Path

# load_dotenv()  # Charger les variables d'environnement depuis un fichier .env
load_dotenv()

# Initialise environment variables
env = environ.Env()
environ.Env.read_env()

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Configuration des APIs de paiement
ORANGE_MONEY_MERCHANT_KEY = env('ORANGE_MONEY_MERCHANT_KEY', default='votre_cle_test')
ORANGE_MONEY_SECRET_KEY = env('ORANGE_MONEY_SECRET_KEY', default='votre_secret_test')
ORANGE_MONEY_BASE_URL = env('ORANGE_MONEY_BASE_URL', default='https://api.orange.com')

WAVE_API_KEY = env('WAVE_API_KEY', default='votre_cle_wave_test')
WAVE_SECRET_KEY = env('WAVE_SECRET_KEY', default='votre_secret_wave_test')
WAVE_BASE_URL = env('WAVE_BASE_URL', default='https://api.wave.com')

SITE_URL = env('SITE_URL', default='http://localhost:8000')
# ============ CONFIGURATION HÔTEL ============
HOTEL_NAME = "Hôtel Sénégalais"
HOTEL_ADDRESS = "Dakar, Sénégal"
HOTEL_PHONE = "+221 77 720 81 00"
HOTEL_EMAIL = "contact@hotelsenegalais.sn"
HOTEL_WEBSITE = "www.hotelsenegalais.sn"
COMPANY_SIRET = "123 456 789 00012"
COMPANY_TVA = "FR 12 345 678 901"

# ============ CONFIGURATION LOGGING ============
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {message}',
            'style': '{',
        },
        'simple': {
            'format': '{levelname} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': BASE_DIR / 'logs' / 'django.log',
            'formatter': 'verbose',
        },
        'notifications_file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': BASE_DIR / 'logs' / 'notifications.log',
            'formatter': 'verbose',
        },
        'reservations_file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': BASE_DIR / 'logs' / 'reservations.log',
            'formatter': 'verbose',
        },
        'console': {
            'level': 'DEBUG',
            'class': 'logging.StreamHandler',
            'formatter': 'simple',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['file', 'console'],
            'level': 'INFO',
            'propagate': True,
        },
        'notifications': {
            'handlers': ['notifications_file', 'console'],
            'level': 'INFO',
            'propagate': False,
        },
        'reservations': {
            'handlers': ['reservations_file', 'console'],
            'level': 'INFO',
            'propagate': False,
        },
        'payments': {
            'handlers': ['file', 'console'],
            'level': 'INFO',
            'propagate': False,
        },
        'twilio': {
            'handlers': ['file', 'console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}

# Créer le dossier logs s'il n'existe pas
os.makedirs(BASE_DIR / 'logs', exist_ok=True)

# ============ CONFIGURATION SÉCURITÉ ============
if not DEBUG:
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

# ============ CONFIGURATION TEMPLATES ============
USE_THOUSAND_SEPARATOR = True
THOUSAND_SEPARATOR = ' '
NUMBER_GROUPING = 3

# ============ CONFIGURATION DES LANGUES ============
LANGUAGES = [
    ('fr', _('French')),
    ('en', _('English')),
]

LOCALE_PATHS = [
    BASE_DIR / 'locale',
]

# Configuration pour les exports
EXPORT_ROOT = BASE_DIR / 'exports'
os.makedirs(EXPORT_ROOT, exist_ok=True)