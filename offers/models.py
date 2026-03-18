from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
import decimal
from django.db.models import Sum

class OfferManager(models.Manager):
    def active(self):
        """Retourne les offres actives"""
        today = timezone.now().date()
        return self.filter(
            status='active',
            start_date__lte=today,
            end_date__gte=today
        )
    
    def featured(self):
        """Retourne les offres en vedette actives"""
        return self.active().filter(is_featured=True)

class Offer(models.Model):
    OFFER_TYPE_CHOICES = [
        ('early_booking', 'Réservation anticipée'),
        ('last_minute', 'Last Minute'),
        ('seasonal', 'Saisonnière'),
        ('special_event', 'Événement spécial'),
        ('long_stay', 'Long séjour'),
        ('weekend', 'Week-end'),
    ]
    
    DISCOUNT_TYPE_CHOICES = [
        ('percentage', 'Pourcentage'),
        ('fixed_amount', 'Montant fixe'),
    ]
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('expired', 'Expirée'),
        ('draft', 'Brouillon'),
    ]

    # Champs de base uniquement
    title = models.CharField(max_length=200, verbose_name="Titre de l'offre")
    description = models.TextField(verbose_name="Description")
    offer_type = models.CharField(
        max_length=20, 
        choices=OFFER_TYPE_CHOICES,
        default='seasonal',
        verbose_name="Type d'offre"
    )
    discount_type = models.CharField(
        max_length=20,
        choices=DISCOUNT_TYPE_CHOICES,
        default='percentage',
        verbose_name="Type de réduction"
    )
    discount_value = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        default=10.00,
        verbose_name="Valeur de la réduction"
    )
    start_date = models.DateField(verbose_name="Date de début")
    end_date = models.DateField(verbose_name="Date de fin")
    min_stay_days = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        verbose_name="Nuits minimum"
    )
    max_stay_days = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        verbose_name="Nuits maximum"
    )
    advance_booking_days = models.PositiveIntegerField(
        default=0,
        verbose_name="Réservation à l'avance (jours)"
    )
    max_uses_per_client = models.PositiveIntegerField(
        default=1,
        verbose_name="Utilisations max par client"
    )
    priority = models.PositiveIntegerField(
        default=5,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        verbose_name="Priorité d'affichage",
        help_text="1 = plus haute priorité, 10 = plus basse"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft',
        verbose_name="Statut"
    )
    image = models.ImageField(
        upload_to='offers/',
        null=True,
        blank=True,
        verbose_name="Image de l'offre"
    )
    is_featured = models.BooleanField(
        default=False,
        verbose_name="Offre en vedette",
        help_text="Mettre en avant cette offre sur la page d'accueil"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_offers'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = OfferManager()

    class Meta:
        verbose_name = "Offre"
        verbose_name_plural = "Offres"
        ordering = ['priority', '-created_at']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        # Mise à jour automatique du statut basé sur les dates
        today = timezone.now().date()
        
        if self.status != 'draft':
            if today > self.end_date:
                self.status = 'expired'
            elif self.start_date <= today <= self.end_date:
                self.status = 'active'
        
        super().save(*args, **kwargs)

    def is_active(self):
        """Vérifie si l'offre est actuellement active"""
        today = timezone.now().date()
        return (
            self.status == 'active' and
            self.start_date <= today <= self.end_date
        )
    
    def is_expired(self):
        """Vérifie si l'offre est expirée"""
        today = timezone.now().date()
        return today > self.end_date or self.status == 'expired'

    def days_remaining(self):
        """Calcule le nombre de jours restants"""
        today = timezone.now().date()
        if today > self.end_date:
            return 0
        return (self.end_date - today).days

    def clean(self):
        """Validation du modèle"""
        errors = {}

        if self.start_date and self.end_date:
            if self.start_date >= self.end_date:
                errors['end_date'] = 'La date de fin doit être postérieure à la date de début.'

        if self.min_stay_days and self.max_stay_days:
            if self.min_stay_days > self.max_stay_days:
                errors['max_stay_days'] = 'Le nombre maximum de nuits doit être supérieur ou égal au minimum.'

        if self.discount_type == 'percentage' and self.discount_value > 100:
            errors['discount_value'] = 'La réduction en pourcentage ne peut pas dépasser 100%.'

        if errors:
            raise ValidationError(errors)

    # MÉTHODES POUR L'AFFICHAGE EN XOF
    def format_xof_price(self, amount):
        """Formate un prix en XOF avec séparateurs de milliers"""
        if amount is None:
            return "0 XOF"
        try:
            amount_float = float(amount)
            formatted = "{:,.0f}".format(amount_float).replace(",", " ")
            return f"{formatted} XOF"
        except (ValueError, TypeError):
            return "0 XOF"

    def get_discount_value_display_xof(self):
        """Retourne la valeur de réduction formatée en XOF"""
        if self.discount_type == 'fixed_amount':
            return self.format_xof_price(self.discount_value)
        else:
            return f"{self.discount_value}%"


class OfferReservationManager(models.Manager):
    def active(self):
        """Retourne les réservations actives (non annulées)"""
        return self.exclude(status='cancelled')
    
    def upcoming(self):
        """Retourne les réservations à venir"""
        today = timezone.now().date()
        return self.filter(check_in__gte=today).exclude(status='cancelled')

class OfferReservation(models.Model):
    STATUS_CHOICES = [
        ('pending', 'En attente'),
        ('confirmed', 'Confirmée'),
        ('cancelled', 'Annulée'),
        ('completed', 'Terminée'),
    ]

    # Relations
    offer = models.ForeignKey(
        Offer,
        on_delete=models.CASCADE,
        related_name='reservations'
    )
    client = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='offer_reservations'
    )
    
    # Dates de séjour
    check_in = models.DateField(verbose_name="Date d'arrivée")
    check_out = models.DateField(verbose_name="Date de départ")
    
    # Informations de réservation
    number_of_guests = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        verbose_name="Nombre de voyageurs"
    )
    special_requests = models.TextField(
        blank=True,
        verbose_name="Demandes particulières"
    )
    
    # Prix et réduction
    total_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0.00,
        verbose_name="Prix total",
        validators=[MinValueValidator(0)]
    )
    discount_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0.00,
        verbose_name="Montant de la réduction",
        validators=[MinValueValidator(0)]
    )
    final_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0.00,
        verbose_name="Prix final",
        validators=[MinValueValidator(0)]
    )
    
    # Statut
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name="Statut"
    )
    
    # Informations de contact
    guest_name = models.CharField(
        max_length=100,
        verbose_name="Nom du client"
    )
    guest_email = models.EmailField(
        verbose_name="Email du client"
    )
    guest_phone = models.CharField(
        max_length=20,
        blank=True,
        verbose_name="Téléphone du client"
    )
    
    # Métadonnées
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    reservation_code = models.CharField(
        max_length=20,
        unique=True,
        blank=True,
        verbose_name="Code de réservation"
    )

    objects = OfferReservationManager()

    class Meta:
        verbose_name = "Réservation d'offre"
        verbose_name_plural = "Réservations d'offres"
        ordering = ['-created_at']

    def __str__(self):
        return f"Réservation {self.reservation_code} - {self.offer.title}"

    def save(self, *args, **kwargs):
        # Génération du code de réservation
        if not self.reservation_code:
            if not self.id:
                super().save(*args, **kwargs)
            from datetime import datetime
            timestamp = datetime.now().strftime('%y%m%d')
            self.reservation_code = f"OFF{timestamp}{self.id:04d}"
        
        super().save(*args, **kwargs)

    @property
    def nights(self):
        """Calcule le nombre de nuits"""
        if self.check_in and self.check_out:
            return (self.check_out - self.check_in).days
        return 0

    def can_be_cancelled(self):
        """Vérifie si la réservation peut être annulée"""
        if not self.check_in:
            return False
            
        time_until_checkin = (self.check_in - timezone.now().date()).days
        return time_until_checkin >= 1 and self.status in ['pending', 'confirmed']

    def clean(self):
        """Validation de la réservation"""
        errors = {}
        
        if not self.guest_name:
            errors['guest_name'] = "Le nom du client est obligatoire."
        if not self.guest_email:
            errors['guest_email'] = "L'email du client est obligatoire."
        
        if self.check_in and self.check_out:
            if self.check_in >= self.check_out:
                errors['check_out'] = "La date de départ doit être postérieure à la date d'arrivée."
            
            if self.check_in < timezone.now().date():
                errors['check_in'] = "La date d'arrivée ne peut pas être dans le passé."
            
            if hasattr(self, 'offer') and self.offer and self.offer_id:
                nights = self.nights
                if nights < self.offer.min_stay_days:
                    errors['check_out'] = f"La durée minimum du séjour pour cette offre est de {self.offer.min_stay_days} nuit(s)."
                
                if self.offer.max_stay_days and nights > self.offer.max_stay_days:
                    errors['check_out'] = f"La durée maximum du séjour pour cette offre est de {self.offer.max_stay_days} nuit(s)."
        
        if errors:
            raise ValidationError(errors)

    # MÉTHODES POUR L'AFFICHAGE EN XOF
    def format_xof_price(self, amount):
        """Formate un prix en XOF avec séparateurs de milliers"""
        if amount is None:
            return "0 XOF"
        try:
            amount_float = float(amount)
            formatted = "{:,.0f}".format(amount_float).replace(",", " ")
            return f"{formatted} XOF"
        except (ValueError, TypeError):
            return "0 XOF"

    def get_total_price_display_xof(self):
        return self.format_xof_price(self.total_price)
    
    def get_discount_amount_display_xof(self):
        return self.format_xof_price(self.discount_amount)
    
    def get_final_price_display_xof(self):
        return self.format_xof_price(self.final_price)