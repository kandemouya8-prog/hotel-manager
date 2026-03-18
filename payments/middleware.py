from django.utils.deprecation import MiddlewareMixin
from .models import Payment

class PaymentNotificationMiddleware(MiddlewareMixin):
    def process_request(self, request):
        if request.user.is_authenticated:
            # Compte les paiements en attente pour les notifications
            pending_payments = Payment.objects.filter(
                user=request.user, 
                status='pending'
            ).count()
            request.pending_payments_count = pending_payments
        else:
            request.pending_payments_count = 0