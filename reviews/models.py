from django.db import models

# Create your models here.
from django.db import models
from django.utils.translation import gettext_lazy as _
from accounts.models import CustomUser
from reservations.models import Reservation

class Review(models.Model):
    reservation = models.OneToOneField(Reservation, on_delete=models.CASCADE, 
                                     related_name='review', verbose_name=_("Réservation"))
    rating = models.PositiveIntegerField(_("Note"), choices=[(i, i) for i in range(1, 6)])
    comment = models.TextField(_("Commentaire"), blank=True)
    created_at = models.DateTimeField(_("Date de création"), auto_now_add=True)
    is_approved = models.BooleanField(_("Approuvé"), default=False)

    class Meta:
        verbose_name = _('Avis')
        verbose_name_plural = _('Avis')
        ordering = ['-created_at']

    def __str__(self):
        return f"Avis de {self.reservation.client.username} - {self.rating}/5"