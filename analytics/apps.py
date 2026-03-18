from django.apps import AppConfig

class AnalyticsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'analytics'
    verbose_name = 'Analytics et Statistiques'
    
    def ready(self):
        # Import des signaux - à décommenter si vous créez le fichier signals.py
        # try:
        #     import analytics.signals
        # except ImportError:
        #     pass
        pass