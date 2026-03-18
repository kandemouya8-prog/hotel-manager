from django.db import models
from django.utils.translation import gettext_lazy as _
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.db.models.signals import post_save
from django.dispatch import receiver

CustomUser = get_user_model()

class Reservation(models.Model):
    STATUT_RESERVATION = (
        ('pending', 'En Attente'),
        ('confirmed', 'Confirmée'),
        ('checked_in', 'En Séjour'),
        ('checked_out', 'Terminée'),
        ('cancelled', 'Annulée'),
    )
    
    client = models.ForeignKey(
        CustomUser, 
        on_delete=models.CASCADE, 
        related_name='reservations', 
        verbose_name=_("Client")
    )
    room = models.ForeignKey(
        'rooms.Room', 
        on_delete=models.PROTECT, 
        related_name='reservations', 
        verbose_name=_("Chambre")
    )
    check_in = models.DateField(_("Date d'arrivée"))
    check_out = models.DateField(_("Date de départ"))
    number_of_guests = models.PositiveIntegerField(_("Nombre de personnes"), default=1)
    status = models.CharField(
        _("Statut"), 
        max_length=20, 
        choices=STATUT_RESERVATION, 
        default='pending'
    )
    special_requests = models.TextField(_("Demandes spéciales"), blank=True)
    total_price = models.DecimalField(
        _("Prix total"), 
        max_digits=10, 
        decimal_places=2, 
        default=0.00
    )
    created_at = models.DateTimeField(_("Date de création"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Dernière modification"), auto_now=True)

    class Meta:
        verbose_name = _('Réservation')
        verbose_name_plural = _('Réservations')
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['room', 'check_in', 'check_out'],
                condition=models.Q(status__in=['confirmed', 'checked_in']),
                name='unique_booking'
            )
        ]

    def __str__(self):
        return f"Réservation #{self.id} - {self.client.get_full_name()} - Chambre {self.room.number}"

    def clean(self):
        """Validation améliorée avec vérification des dates"""
        super().clean()
        
        if self.check_in and self.check_out:
            if self.check_in >= self.check_out:
                raise ValidationError("La date de départ doit être après la date d'arrivée.")
            
            # Vérifier que les dates ne sont pas dans le passé pour les nouvelles réservations
            if not self.pk and self.check_in < timezone.now().date():
                raise ValidationError("La date d'arrivée ne peut pas être dans le passé.")
            
            # Vérifier la disponibilité de la chambre
            if self.room_id and self.status in ['pending', 'confirmed', 'checked_in']:
                overlapping = Reservation.objects.filter(
                    room=self.room,
                    check_in__lt=self.check_out,
                    check_out__gt=self.check_in,
                    status__in=['confirmed', 'checked_in']
                ).exclude(pk=self.pk)
                
                if overlapping.exists():
                    raise ValidationError("La chambre n'est pas disponible pour ces dates.")

    def save(self, *args, **kwargs):
        """Mise à jour automatique du statut et calcul du prix à la sauvegarde"""
        today = timezone.now().date()
        
        # Mise à jour automatique des statuts
        if self.check_in and self.check_out:
            if self.status == 'confirmed' and self.check_in <= today:
                self.status = 'checked_in'
            elif self.status == 'checked_in' and self.check_out <= today:
                self.status = 'checked_out'
        
        # Calcul du prix total
        self.calculate_total_price()
        
        super().save(*args, **kwargs)

    def calculate_total_price(self):
        """Calcule le prix total de la réservation"""
        if self.room and self.check_in and self.check_out:
            try:
                nights = (self.check_out - self.check_in).days
                if nights <= 0:
                    nights = 1  # Au moins une nuit
                    
                # Vérifiez si le prix vient de Room ou RoomType
                if hasattr(self.room, 'price') and self.room.price is not None:
                    room_price = self.room.price
                elif hasattr(self.room, 'room_type') and hasattr(self.room.room_type, 'price'):
                    room_price = self.room.room_type.price
                else:
                    room_price = 0
                    
                self.total_price = room_price * nights
                
            except (AttributeError, TypeError) as e:
                print(f"Erreur calcul prix: {e}")
                self.total_price = 0
        else:
            self.total_price = 0

    def is_room_available(self):
        """Vérifie si la chambre est disponible pour les dates données"""
        if not self.room_id or not self.check_in or not self.check_out:
            return False
            
        overlapping = Reservation.objects.filter(
            room=self.room,
            check_in__lt=self.check_out,
            check_out__gt=self.check_in,
            status__in=['confirmed', 'checked_in']
        ).exclude(pk=self.pk)
        
        return not overlapping.exists()

    # PROPRIÉTÉ pour l'affichage en temps réel (lecture seule)
    @property
    def calculated_total(self):
        """Version calculée en temps réel (lecture seule)"""
        if self.check_in and self.check_out and self.room_id:
            num_nights = (self.check_out - self.check_in).days
            if num_nights <= 0:
                num_nights = 1
            
            # Même logique que calculate_total_price()
            if hasattr(self.room, 'price') and self.room.price is not None:
                room_price = self.room.price
            elif hasattr(self.room, 'room_type') and hasattr(self.room.room_type, 'price'):
                room_price = self.room.room_type.price
            else:
                room_price = 0
                
            return room_price * num_nights
        return self.total_price  # Fallback sur le champ sauvegardé

    # Alias pour la compatibilité
    @property
    def display_total(self):
        """Alias pour calculated_total"""
        return self.calculated_total

    @property
    def duree_sejour(self):
        """Retourne la durée du séjour en jours."""
        if self.check_in and self.check_out:
            return (self.check_out - self.check_in).days
        return 0

    @property
    def is_active(self):
        """Vérifie si la réservation est active"""
        return self.status in ['confirmed', 'checked_in']

    @property
    def can_be_cancelled(self):
        """Vérifie si la réservation peut être annulée"""
        return self.status in ['pending', 'confirmed'] and self.check_in > timezone.now().date()

    @property
    def nights_count(self):
        """Retourne le nombre de nuits"""
        return self.duree_sejour

    # ============ PROPRIÉTÉS POUR LE PAIEMENT ============

    @property
    def requires_payment(self):
        """Vérifie si la réservation nécessite un paiement."""
        return self.status in ['pending', 'confirmed'] and not self.has_completed_payment

    @property
    def has_completed_payment(self):
        """Vérifie si la réservation a un paiement complet"""
        try:
            return self.payments.filter(status='completed').exists()
        except:
            return False

    @property
    def paid_amount(self):
        """Montant total déjà payé pour cette réservation"""
        try:
            completed_payments = self.payments.filter(status='completed')
            return sum(payment.amount for payment in completed_payments)
        except:
            return 0

    @property
    def remaining_amount(self):
        """Montant restant à payer"""
        return max(self.total_price - self.paid_amount, 0)

    @property
    def is_fully_paid(self):
        """Vérifie si la réservation est entièrement payée"""
        return self.paid_amount >= self.total_price

    @property
    def payment_status(self):
        """Retourne le statut de paiement sous forme de texte"""
        if self.is_fully_paid:
            return "Payé"
        elif self.paid_amount > 0:
            return f"Acompte ({self.paid_amount} XOF)"
        else:
            return "En attente"

    @property
    def latest_payment(self):
        """Retourne le dernier paiement effectué"""
        try:
            return self.payments.order_by('-created_at').first()
        except:
            return None

    @property
    def can_check_in(self):
        """Vérifie si le client peut check-in (réservation confirmée et payée)"""
        return self.status == 'confirmed' and self.is_fully_paid

    def mark_as_paid(self, amount=None):
        """Marque la réservation comme payée."""
        if amount is None:
            amount = self.total_price
        
        # Si le paiement couvre le montant total, confirmer la réservation
        if amount >= self.total_price and self.status == 'pending':
            self.status = 'confirmed'
            self.save()

    def get_payment_info(self):
        """Retourne les informations de paiement pour l'affichage"""
        return {
            'total_price': float(self.total_price),
            'paid_amount': float(self.paid_amount),
            'remaining_amount': float(self.remaining_amount),
            'payment_status': self.payment_status,
            'requires_payment': self.requires_payment,
            'is_fully_paid': self.is_fully_paid
        }

    # ============ MÉTHODES DE STATUT ============

    def can_change_status(self, new_status):
        """Vérifie si le changement de statut est possible"""
        status_flow = {
            'pending': ['confirmed', 'cancelled'],
            'confirmed': ['checked_in', 'cancelled'],
            'checked_in': ['checked_out'],
            'checked_out': [],
            'cancelled': []
        }
        return new_status in status_flow.get(self.status, [])

    def update_status(self, new_status, commit=True):
        """Met à jour le statut de la réservation avec validation"""
        if not self.can_change_status(new_status):
            raise ValidationError(_("Changement de statut non autorisé."))
        
        self.status = new_status
        if commit:
            self.save()

    # ============ MÉTHODES DE PAIEMENT ============

    def create_payment(self, method, amount=None, **kwargs):
        """Crée un nouveau paiement pour cette réservation."""
        try:
            from payments.models import Payment, PaymentMethod
            
            if amount is None:
                amount = self.remaining_amount
            
            if amount <= 0:
                raise ValidationError(_("Le montant du paiement doit être positif."))
            
            # Vérifie que la méthode de paiement existe
            if isinstance(method, str):
                method = PaymentMethod.objects.get(name=method)
            
            payment = Payment.objects.create(
                reservation=self,
                user=self.client,
                amount=amount,
                method=method,
                **kwargs
            )
            
            # Si le paiement complète le montant, confirmer la réservation
            if self.remaining_amount - amount <= 0 and self.status == 'pending':
                self.status = 'confirmed'
                self.save()
            
            return payment
        except ImportError:
            # Si l'app payments n'est pas disponible
            return None

    def get_payment_history(self):
        """Retourne l'historique des paiements"""
        try:
            return self.payments.all().order_by('-created_at')
        except:
            return []


class ReservationNote(models.Model):
    """Notes internes sur les réservations"""
    reservation = models.ForeignKey(
        Reservation, 
        on_delete=models.CASCADE, 
        related_name='notes'
    )
    author = models.ForeignKey(
        CustomUser, 
        on_delete=models.SET_NULL, 
        null=True
    )
    note = models.TextField(_("Note"))
    created_at = models.DateTimeField(auto_now_add=True)
    is_internal = models.BooleanField(_("Interne"), default=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = _('Note de réservation')
        verbose_name_plural = _('Notes de réservation')

    def __str__(self):
        return f"Note #{self.id} - Réservation {self.reservation.id}"


# ============ SIGNAL POUR LES NOTIFICATIONS ============

@receiver(post_save, sender=Reservation)
def send_confirmation_on_reservation(sender, instance, created, **kwargs):
    """Envoie les notifications lors de la création/mise à jour d'une réservation"""
    try:
        from notifications.services import NotificationService
        
        if created and instance.status == 'confirmed':
            # Envoyer les confirmations pour les nouvelles réservations confirmées
            NotificationService.send_reservation_confirmation(instance)
        elif not created and instance.status == 'confirmed':
            # Envoyer les confirmations pour les réservations mises à jour en confirmé
            NotificationService.send_reservation_confirmation(instance)
            
    except ImportError:
        # Si le service de notifications n'est pas disponible
        print("Service de notifications non disponible")