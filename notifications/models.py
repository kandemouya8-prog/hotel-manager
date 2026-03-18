from django.db import models
from django.utils.translation import gettext_lazy as _
from accounts.models import CustomUser

class SMSLog(models.Model):
    STATUT_ENVOI = (
        ('sent', 'Envoyé'),
        ('failed', 'Échoué'),
        ('delivered', 'Livré'),
    )
    
    to_number = models.CharField(_("Numéro de destination"), max_length=30)
    message = models.TextField(_("Message"))
    status = models.CharField(_("Statut d'envoi"), max_length=20, choices=STATUT_ENVOI)
    error_message = models.TextField(_("Message d'erreur (si échec)"), blank=True)
    created_at = models.DateTimeField(_("Date d'envoi"), auto_now_add=True)
    user = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, 
                           related_name='sms_logs', verbose_name=_("Utilisateur"))

    class Meta:
        verbose_name = _('Log SMS')
        verbose_name_plural = _('Logs SMS')
        ordering = ['-created_at']

    def __str__(self):
        return f"SMS à {self.to_number} - {self.get_status_display()} - {self.created_at.date()}"