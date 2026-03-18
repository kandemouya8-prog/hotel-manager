from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.core.validators import RegexValidator

class CustomUser(AbstractUser):
    TYPE_UTILISATEUR = (
        ('client', 'Client'),
        ('reception', 'Personnel de Réception'),
        ('management', 'Direction'),
    )
    
    # Validateur pour le numéro de téléphone sénégalais
    phone_regex = RegexValidator(
        regex=r'^(\+221|00221)?[7][0-9]{8}$',
        message=_("Le numéro de téléphone doit être au format sénégalais valide: '+221712345678' ou '771234567'")
    )
    
    # Champs personnalisés
    phone_number = models.CharField(
        _("Numéro de Téléphone"),
        max_length=30,
        unique=True,
        validators=[phone_regex],
        help_text=_("Numéro de téléphone sénégalais (ex: 771234567)")
    )
    
    user_type = models.CharField(
        _("Type d'utilisateur"),
        max_length=20,
        choices=TYPE_UTILISATEUR,
        default='client'
    )
    
    # Champs obligatoires pour l'inscription client
    email = models.EmailField(
        _("Adresse email"),
        unique=True,
        help_text=_("Une adresse email valide est requise")
    )
    
    first_name = models.CharField(
        _("Prénom"),
        max_length=150,
        blank=False
    )
    
    last_name = models.CharField(
        _("Nom"),
        max_length=150,
        blank=False
    )
    
    # Résolution du conflit de related_name
    groups = models.ManyToManyField(
        'auth.Group',
        verbose_name=_('groupes'),
        blank=True,
        help_text=_('Les groupes auxquels cet utilisateur appartient.'),
        related_name='customuser_set',
        related_query_name='user',
    )
    
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        verbose_name=_('permissions utilisateur'),
        blank=True,
        help_text=_('Permissions spécifiques à cet utilisateur.'),
        related_name='customuser_permissions_set',
        related_query_name='user',
    )
    
    # Métadonnées
    class Meta:
        verbose_name = _('Utilisateur')
        verbose_name_plural = _('Utilisateurs')
        ordering = ['-date_joined']

    def __str__(self):
        return f"{self.get_full_name()} ({self.phone_number})"

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip()