# reservations/middleware.py - VERSION CORRIGÉE
from django.utils import timezone
from datetime import timedelta, datetime

class ReservationStatusMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            # Vérifier si une mise à jour est nécessaire
            last_check_str = request.session.get('last_status_check')
            current_time = timezone.now()
            
            should_update = False
            
            if not last_check_str:
                should_update = True
            else:
                # Convertir le string en datetime
                try:
                    last_check = datetime.fromisoformat(last_check_str)
                    if last_check.tzinfo is None:
                        last_check = timezone.make_aware(last_check)
                    
                    # Vérifier si plus d'une minute s'est écoulée
                    if (current_time - last_check) > timedelta(minutes=1):
                        should_update = True
                except (ValueError, TypeError):
                    should_update = True
            
            if should_update:
                from reservations.models import Reservation
                today = timezone.now().date()
                
                # Mise à jour des statuts
                Reservation.objects.filter(
                    status='confirmed',
                    check_in__lte=today
                ).update(status='checked_in')
                
                Reservation.objects.filter(
                    status='checked_in',
                    check_out__lt=today
                ).update(status='checked_out')
                
                # Mettre à jour le timestamp
                request.session['last_status_check'] = current_time.isoformat()
                
        except Exception as e:
            # Ne pas bloquer la requête en cas d'erreur
            print(f"Middleware error: {e}")
        
        response = self.get_response(request)
        return response