from django.db import models
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from reservations.models import Reservation
import uuid

User = get_user_model()

class PaymentMethod(models.Model):
    METHOD_CHOICES = [
        ('orange_money', 'Orange Money'),
        ('wave', 'Wave'),
        ('cash', 'Espèces'),
        ('card', 'Carte Bancaire'),
        ('virement', 'Virement Bancaire'),
    ]
    
    name = models.CharField(max_length=20, choices=METHOD_CHOICES, unique=True)
    is_active = models.BooleanField(default=True)
    description = models.TextField(blank=True)
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    
    def __str__(self):
        return self.get_name_display()
    
    class Meta:
        verbose_name = _("Méthode de paiement")
        verbose_name_plural = _("Méthodes de paiement")

class Payment(models.Model):
    STATUS_CHOICES = [
        ('pending', 'En attente'),
        ('completed', 'Complété'),
        ('failed', 'Échoué'),
        ('refunded', 'Remboursé'),
        ('cancelled', 'Annulé'),
    ]
    
    # Identifiant unique pour le paiement
    payment_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    reservation = models.ForeignKey(Reservation, on_delete=models.CASCADE, related_name='payments')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payments')
    
    # Informations de paiement
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='XOF')
    method = models.ForeignKey(PaymentMethod, on_delete=models.PROTECT)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Informations spécifiques aux méthodes digitales
    transaction_id = models.CharField(max_length=100, blank=True, null=True)
    operator_reference = models.CharField(max_length=100, blank=True, null=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    paid_at = models.DateTimeField(blank=True, null=True)
    
    # Métadonnées
    metadata = models.JSONField(default=dict, blank=True)
    
    def __str__(self):
        return f"Paiement #{self.payment_id} - {self.amount} {self.currency}"
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = _("Paiement")
        verbose_name_plural = _("Paiements")
    
    def save(self, *args, **kwargs):
        if not self.amount and self.reservation:
            self.amount = self.reservation.total_price
        super().save(*args, **kwargs)
    
    @property
    def is_paid(self):
        return self.status == 'completed'
    
    @property
    def can_refund(self):
        return self.status == 'completed' and not self.refunded_amount
    
    def mark_as_paid(self, transaction_id=None, operator_reference=None):
        from django.utils import timezone
        self.status = 'completed'
        self.transaction_id = transaction_id
        self.operator_reference = operator_reference
        self.paid_at = timezone.now()
        self.save()
        
        # Mettre à jour le statut de la réservation
        self.reservation.status = 'confirmed'
        self.reservation.save()

class Refund(models.Model):
    STATUS_CHOICES = [
        ('pending', 'En attente'),
        ('completed', 'Complété'),
        ('failed', 'Échoué'),
    ]
    
    refund_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name='refunds')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(blank=True, null=True)
    
    def __str__(self):
        return f"Remboursement #{self.refund_id}"
    
    class Meta:
        verbose_name = _("Remboursement")
        verbose_name_plural = _("Remboursements")

class TransactionLog(models.Model):
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name='logs')
    action = models.CharField(max_length=50)
    status = models.CharField(max_length=20)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    raw_data = models.JSONField(default=dict, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = _("Log de transaction")
        verbose_name_plural = _("Logs de transactions")