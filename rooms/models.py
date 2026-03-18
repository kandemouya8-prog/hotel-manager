from django.db import models
from django.utils.translation import gettext_lazy as _
from django.core.validators import MinValueValidator
import os

class RoomType(models.Model):
    """Type de chambre (Suite, Standard, etc.)"""
    name = models.CharField(_("Type de Chambre"), max_length=100, unique=True)
    description = models.TextField(_("Description"), blank=True)
    price = models.DecimalField(
        _("Prix par nuit (XOF)"),
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    capacity = models.PositiveIntegerField(
        _("Capacité (personnes)"),
        validators=[MinValueValidator(1)],
        default=1
    )
    size = models.CharField(_("Superficie"), max_length=50, blank=True, help_text=_("ex: 25 m²"))
    
    # Équipements
    has_ac = models.BooleanField(_("Climatisation"), default=False)
    has_tv = models.BooleanField(_("Télévision"), default=False)
    has_wifi = models.BooleanField(_("Wi-Fi"), default=True)
    has_minibar = models.BooleanField(_("Minibar"), default=False)
    has_safe = models.BooleanField(_("Coffre-fort"), default=False)
    private_bathroom = models.BooleanField(_("Salle de bain privée"), default=False)
    balcony = models.BooleanField(_("Balcon"), default=False)
    ocean_view = models.BooleanField(_("Vue sur mer"), default=False)
    
    # Image représentative du type de chambre
    image = models.ImageField(
        _("Image représentative"),
        upload_to='room_types/',
        blank=True,
        null=True
    )
    
    is_available = models.BooleanField(_("Disponible à la réservation"), default=True)
    created_at = models.DateTimeField(_("Date de création"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Dernière modification"), auto_now=True)

    class Meta:
        verbose_name = _('Type de Chambre')
        verbose_name_plural = _('Types de Chambre')
        ordering = ['name']

    def __str__(self):
        return f"{self.name} - {self.price} XOF/nuit"

    def get_equipments(self):
        """Retourne la liste des équipements disponibles"""
        equipments = []
        if self.has_ac: equipments.append(_("Climatisation"))
        if self.has_tv: equipments.append(_("Télévision"))
        if self.has_wifi: equipments.append(_("Wi-Fi"))
        if self.has_minibar: equipments.append(_("Minibar"))
        if self.has_safe: equipments.append(_("Coffre-fort"))
        if self.private_bathroom: equipments.append(_("Salle de bain privée"))
        if self.balcony: equipments.append(_("Balcon"))
        if self.ocean_view: equipments.append(_("Vue sur mer"))
        return equipments

    def delete(self, *args, **kwargs):
        """Supprime l'image lors de la suppression du type"""
        if self.image:
            if os.path.isfile(self.image.path):
                os.remove(self.image.path)
        super().delete(*args, **kwargs)


class Room(models.Model):
    """Chambre individuelle"""
    STATUT_CHAMBRE = (
        ('available', 'Disponible'),
        ('occupied', 'Occupée'),
        ('maintenance', 'Maintenance/Nettoyage'),
        ('cleaning', 'Nettoyage en cours'),
    )
    
    number = models.CharField(_("Numéro de Chambre"), max_length=10, unique=True)
    room_type = models.ForeignKey(
        RoomType,
        on_delete=models.PROTECT,
        related_name='rooms',
        verbose_name=_("Type de Chambre")
    )
    status = models.CharField(
        _("Statut"),
        max_length=20,
        choices=STATUT_CHAMBRE,
        default='available'
    )
    floor = models.PositiveIntegerField(
        _("Étage"),
        default=0,
        validators=[MinValueValidator(0)]
    )
    
    # Images supplémentaires pour cette chambre spécifique
    image = models.ImageField(
        _("Image principale"),
        upload_to='rooms/',
        blank=True,
        null=True
    )
    
    description = models.TextField(_("Description supplémentaire"), blank=True)
    special_features = models.TextField(_("Caractéristiques spéciales"), blank=True)
    
    is_active = models.BooleanField(_("Active"), default=True)
    created_at = models.DateTimeField(_("Date de création"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Dernière modification"), auto_now=True)

    class Meta:
        verbose_name = _('Chambre')
        verbose_name_plural = _('Chambres')
        ordering = ['floor', 'number']

    def __str__(self):
        return f"Chambre {self.number} ({self.room_type.name}) - Étage {self.floor}"

    def get_absolute_url(self):
        from django.urls import reverse
        return reverse('rooms:room_detail', kwargs={'pk': self.pk})

    def is_available_for_dates(self, check_in, check_out):
        """Vérifie si la chambre est disponible pour les dates données"""
        from reservations.models import Reservation
        from django.db.models import Q
        
        if self.status != 'available':
            return False
            
        conflicting_reservations = Reservation.objects.filter(
            room=self,
            status__in=['confirmed', 'checked_in'],
        ).filter(
            Q(check_in__lt=check_out) & Q(check_out__gt=check_in)
        )
        
        return not conflicting_reservations.exists()

    def get_main_image(self):
        """Retourne l'image de la chambre ou celle du type par défaut"""
        if self.image:
            return self.image
        return self.room_type.image

    def delete(self, *args, **kwargs):
        """Supprime l'image lors de la suppression de la chambre"""
        if self.image:
            if os.path.isfile(self.image.path):
                os.remove(self.image.path)
        super().delete(*args, **kwargs)

    def get_equipment_list(self):
        """Retourne la liste formatée des équipements"""
        return [
            {'icon': 'wifi', 'text': 'WiFi haute vitesse'},
            {'icon': 'snowflake', 'text': 'Climatisation'},
            {'icon': 'tv', 'text': 'TV LED 32"'},
            {'icon': 'coffee', 'text': 'Machine à café'},
            {'icon': 'utensils', 'text': 'Mini-bar'},
            {'icon': 'lock', 'text': 'Coffre-fort'},
            {'icon': 'phone', 'text': 'Téléphone direct'},
            {'icon': 'fan', 'text': 'Ventilateur'},
        ]
    
    def get_services_list(self):
        """Retourne la liste formatée des services"""
        return [
            {'icon': 'towel', 'text': 'Service de ménage quotidien'},
            {'icon': 't-shirt', 'text': 'Service blanchisserie'},
            {'icon': 'shield-alt', 'text': 'Sécurité 24/7'},
            {'icon': 'car', 'text': 'Parking gratuit'},
        ]