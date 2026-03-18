from django.conf import settings

def hotel_info(request):
    """Context processor pour les informations de l'hôtel"""
    return {
        'HOTEL_NAME': getattr(settings, 'HOTEL_NAME', 'Hôtel Sénégalais'),
        'HOTEL_ADDRESS': getattr(settings, 'HOTEL_ADDRESS', 'Dakar, Sénégal'),
        'HOTEL_PHONE': getattr(settings, 'HOTEL_PHONE', '+221 77 720 81 00'),
        'HOTEL_EMAIL': getattr(settings, 'HOTEL_EMAIL', 'contact@hotelsenegalais.sn'),
        'HOTEL_WEBSITE': getattr(settings, 'HOTEL_WEBSITE', 'www.hotelsenegalais.sn'),
    }