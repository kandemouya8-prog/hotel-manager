# services/models.py - VERSION CORRIGÉE
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from django.conf import settings
from datetime import timedelta  # ← AJOUTEZ CET IMPORT

class ServiceCategory(models.Model):
    name = models.CharField(max_length=100, verbose_name="Nom du service")
    description = models.TextField(blank=True, verbose_name="Description")
    icon = models.CharField(max_length=50, default='fas fa-concierge-bell', verbose_name="Icône FontAwesome")
    
    def __str__(self):
        return self.name
    
    class Meta:
        verbose_name = "Catégorie de service"
        verbose_name_plural = "Catégories de services"

# services/models.py - AJOUTS AU MODÈLE EXISTANT
class RoomServiceRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'En attente'),
        ('in_progress', 'En cours'),
        ('completed', 'Terminé'),
        ('cancelled', 'Annulé'),
    ]
    
    PRIORITY_CHOICES = [
        ('low', 'Basse'),
        ('medium', 'Moyenne'),
        ('high', 'Haute'),
        ('urgent', 'Urgent'),
    ]
    
    room_number = models.CharField(max_length=10, verbose_name="Numéro de chambre")
    guest_name = models.CharField(max_length=200, verbose_name="Nom du client")
    guest_phone = models.CharField(max_length=20, blank=True, verbose_name="Téléphone client")
    service_type = models.ForeignKey('ServiceCategory', on_delete=models.CASCADE, verbose_name="Type de service")
    description = models.TextField(verbose_name="Description de la demande")
    special_instructions = models.TextField(blank=True, verbose_name="Instructions spéciales")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="Statut")
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='medium', verbose_name="Priorité")
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        verbose_name="Assigné à"
    )
    
    # NOUVEAUX CHAMPS AJOUTÉS
    estimated_duration = models.PositiveIntegerField(default=30, verbose_name="Durée estimée (minutes)")
    started_at = models.DateTimeField(null=True, blank=True, verbose_name="Débuté le")
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name="Terminé le")
    guest_rating = models.PositiveIntegerField(null=True, blank=True, choices=[(i, f'{i} étoile(s)') for i in range(1, 6)])
    guest_feedback = models.TextField(blank=True, verbose_name="Feedback client")
    internal_notes = models.TextField(blank=True, verbose_name="Notes internes")
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Créé le")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Modifié le")
    
    def __str__(self):
        return f"Service {self.id} - Chambre {self.room_number}"
    
    class Meta:
        verbose_name = "Demande de service"
        verbose_name_plural = "Demandes de service"
        ordering = ['-created_at']
    
    # NOUVELLES MÉTHODES
    def get_response_time(self):
        """Calcule le temps de réponse en minutes"""
        if self.completed_at and self.created_at:
            return (self.completed_at - self.created_at).total_seconds() / 60
        return None
    
    def is_overdue(self):
        """Vérifie si la demande est en retard"""
        if self.status in ['pending', 'in_progress']:
            expected_completion = self.created_at + timedelta(minutes=self.estimated_duration)
            return timezone.now() > expected_completion
        return False
    
    def get_time_elapsed(self):
        """Temps écoulé depuis la création"""
        return (timezone.now() - self.created_at).total_seconds() / 60

class FoodCategory(models.Model):
    name = models.CharField(max_length=100, verbose_name="Nom de la catégorie")
    description = models.TextField(blank=True, verbose_name="Description")
    available = models.BooleanField(default=True, verbose_name="Disponible")
    order = models.PositiveIntegerField(default=0, verbose_name="Ordre d'affichage")
    
    def __str__(self):
        return self.name
    
    class Meta:
        verbose_name = "Catégorie de nourriture"
        verbose_name_plural = "Catégories de nourriture"
        ordering = ['order', 'name']

class MenuItem(models.Model):
    name = models.CharField(max_length=200, verbose_name="Nom du plat")
    category = models.ForeignKey(FoodCategory, on_delete=models.CASCADE, verbose_name="Catégorie")
    description = models.TextField(verbose_name="Description")
    price = models.DecimalField(max_digits=8, decimal_places=2, verbose_name="Prix")
    available = models.BooleanField(default=True, verbose_name="Disponible")
    preparation_time = models.PositiveIntegerField(default=20, verbose_name="Temps de préparation (minutes)")
    image = models.ImageField(upload_to='menu_images/', null=True, blank=True, verbose_name="Image")
    ingredients = models.TextField(blank=True, verbose_name="Ingrédients")
    is_vegetarian = models.BooleanField(default=False, verbose_name="Végétarien")
    is_spicy = models.BooleanField(default=False, verbose_name="Épicé")
    calories = models.PositiveIntegerField(null=True, blank=True, verbose_name="Calories")
    
    def __str__(self):
        return self.name
    
    class Meta:
        verbose_name = "Élément du menu"
        verbose_name_plural = "Éléments du menu"
        ordering = ['category', 'name']

class RoomServiceOrder(models.Model):
    STATUS_CHOICES = [
        ('received', 'Reçue'),
        ('preparing', 'En préparation'),
        ('on_way', 'En chemin'),
        ('delivered', 'Livrée'),
        ('cancelled', 'Annulée'),
    ]
    
    PAYMENT_CHOICES = [
        ('room_charge', 'Facture chambre'),
        ('cash', 'Espèces'),
        ('card', 'Carte'),
        ('mobile', 'Paiement mobile'),
    ]
    
    order_number = models.CharField(max_length=10, unique=True, verbose_name="Numéro de commande")
    room_number = models.CharField(max_length=10, verbose_name="Numéro de chambre")
    guest_name = models.CharField(max_length=200, verbose_name="Nom du client")
    guest_phone = models.CharField(max_length=20, blank=True, verbose_name="Téléphone client")
    special_requests = models.TextField(blank=True, verbose_name="Demandes spéciales")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='received', verbose_name="Statut")
    payment_method = models.CharField(max_length=20, choices=PAYMENT_CHOICES, default='room_charge', verbose_name="Méthode de paiement")
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Montant total")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Créée le")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Modifiée le")
    delivered_at = models.DateTimeField(null=True, blank=True, verbose_name="Livrée le")
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Assigné à",
        related_name='assigned_orders'
    )
    
    def save(self, *args, **kwargs):
        if not self.order_number:
            # Générer un numéro de commande unique
            last_order = RoomServiceOrder.objects.order_by('-id').first()
            last_number = int(last_order.order_number[3:]) if last_order else 0
            self.order_number = f"RS{last_number + 1:06d}"
        super().save(*args, **kwargs)
    
    def calculate_total(self):
        total = sum(item.subtotal for item in self.order_items.all())
        self.total_amount = total
        self.save()
        return total
    
    def __str__(self):
        return f"Commande {self.order_number} - Chambre {self.room_number}"
    
    class Meta:
        verbose_name = "Commande room service"
        verbose_name_plural = "Commandes room service"
        ordering = ['-created_at']

class OrderItem(models.Model):
    order = models.ForeignKey(RoomServiceOrder, on_delete=models.CASCADE, verbose_name="Commande", related_name='order_items')
    menu_item = models.ForeignKey(MenuItem, on_delete=models.CASCADE, verbose_name="Article")
    quantity = models.PositiveIntegerField(default=1, verbose_name="Quantité")
    special_instructions = models.TextField(blank=True, verbose_name="Instructions spéciales")
    unit_price = models.DecimalField(max_digits=8, decimal_places=2, verbose_name="Prix unitaire")
    
    def save(self, *args, **kwargs):
        if not self.unit_price:
            self.unit_price = self.menu_item.price
        super().save(*args, **kwargs)
        self.order.calculate_total()
    
    @property
    def subtotal(self):
        return self.unit_price * self.quantity
    
    def __str__(self):
        return f"{self.quantity}x {self.menu_item.name}"
    
    class Meta:
        verbose_name = "Article de commande"
        verbose_name_plural = "Articles de commande"


from django.db import models
from django.contrib.auth.models import User

class HousekeepingTask(models.Model):
    STATUS_CHOICES = [
        ('pending', 'En attente'),
        ('assigned', 'Assignée'),
        ('in_progress', 'En cours'),
        ('completed', 'Terminée'),
        ('verified', 'Vérifiée'),
    ]
    
    PRIORITY_CHOICES = [
        ('low', 'Basse'),
        ('medium', 'Moyenne'),
        ('high', 'Haute'),
        ('urgent', 'Urgente'),
    ]
    
    room_number = models.CharField(max_length=10, verbose_name="Numéro de chambre")
    task_type = models.CharField(max_length=50, verbose_name="Type de tâche")
    description = models.TextField(verbose_name="Description de la tâche")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='medium')
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,  # Utilise le modèle personnalisé
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True
    )
    
    # Horodatage
    created_at = models.DateTimeField(auto_now_add=True)
    assigned_at = models.DateTimeField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    
    # Notes et vérification
    special_instructions = models.TextField(blank=True, verbose_name="Instructions spéciales")
    staff_notes = models.TextField(blank=True, verbose_name="Notes du personnel")
    supervisor_notes = models.TextField(blank=True, verbose_name="Notes du superviseur")
    
    # Métriques
    estimated_duration = models.PositiveIntegerField(default=30, verbose_name="Durée estimée (minutes)")
    actual_duration = models.PositiveIntegerField(null=True, blank=True, verbose_name="Durée réelle (minutes)")
    
    def __str__(self):
        return f"Ménage {self.id} - Chambre {self.room_number}"
    
    class Meta:
        verbose_name = "Tâche de ménage"
        verbose_name_plural = "Tâches de ménage"
        ordering = ['-priority', '-created_at']


#===========================================================
# services/models.py
from django.conf import settings
from django.db import models

class SpaService(models.Model):
    SERVICE_TYPES = [
        ('massage', 'Massage'),
        ('soin_visage', 'Soin du visage'),
        ('soin_corps', 'Soin du corps'),
        ('detente', 'Détente'),
        ('esthetique', 'Esthétique'),
    ]
    
    DURATION_CHOICES = [
        (30, '30 minutes'),
        (60, '1 heure'),
        (90, '1 heure 30'),
        (120, '2 heures'),
    ]
    
    name = models.CharField(max_length=200, verbose_name="Nom du service")
    service_type = models.CharField(max_length=50, choices=SERVICE_TYPES, verbose_name="Type de service")
    description = models.TextField(verbose_name="Description")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Prix")
    duration = models.IntegerField(choices=DURATION_CHOICES, verbose_name="Durée")
    image = models.ImageField(upload_to='spa_services/', blank=True, null=True, verbose_name="Image")
    available = models.BooleanField(default=True, verbose_name="Disponible")
    includes = models.TextField(blank=True, verbose_name="Ce qui est inclus")
    benefits = models.TextField(blank=True, verbose_name="Bénéfices")
    
    class Meta:
        verbose_name = "Service Spa"
        verbose_name_plural = "Services Spa"
        ordering = ['service_type', 'price']
    
    def __str__(self):
        return f"{self.name} - {self.get_duration_display()}"

class SpaBooking(models.Model):
    STATUS_CHOICES = [
        ('pending', 'En attente'),
        ('confirmed', 'Confirmé'),
        ('in_progress', 'En cours'),
        ('completed', 'Terminé'),
        ('cancelled', 'Annulé'),
    ]
    
    # CORRECTION : Utiliser settings.AUTH_USER_MODEL au lieu de User
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        verbose_name="Client"
    )
    service = models.ForeignKey(SpaService, on_delete=models.CASCADE, verbose_name="Service")
    booking_date = models.DateField(verbose_name="Date de réservation")
    booking_time = models.TimeField(verbose_name="Heure de réservation")
    duration = models.IntegerField(verbose_name="Durée (minutes)")
    total_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Prix total")
    special_requests = models.TextField(blank=True, verbose_name="Demandes spéciales")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="Statut")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Dernière modification")
    
    class Meta:
        verbose_name = "Réservation Spa"
        verbose_name_plural = "Réservations Spa"
        ordering = ['-booking_date', '-booking_time']
    
    def __str__(self):
        return f"{self.user.username} - {self.service.name} - {self.booking_date}"