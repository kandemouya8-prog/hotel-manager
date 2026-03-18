from django.db import models
from accounts.models import CustomUser

class Conversation(models.Model):
    CONVERSATION_TYPES = [
        ('whatsapp', 'WhatsApp'),
        ('email', 'Email'),
        ('sms', 'SMS'),
        ('internal', 'Interne'),
    ]
    
    STATUS_CHOICES = [
        ('open', 'Ouvert'),
        ('pending', 'En attente'),
        ('resolved', 'Résolu'),
        ('closed', 'Fermé'),
    ]
    
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='conversations')
    conversation_type = models.CharField(max_length=20, choices=CONVERSATION_TYPES, default='whatsapp')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    subject = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    assigned_to = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_conversations')
    
    class Meta:
        ordering = ['-updated_at']
        verbose_name = 'Conversation'
        verbose_name_plural = 'Conversations'
    
    def __str__(self):
        user_phone = self.get_user_phone()
        return f"{user_phone} - {self.subject}"
    
    def get_unread_messages_count(self):
        # Version temporaire sans is_visible
        return self.messages.filter(read=False, is_from_user=False).count()
    
    def get_user_display_name(self):
        """Retourne le nom d'affichage de l'utilisateur"""
        try:
            if hasattr(self.user, 'get_display_name'):
                return self.user.get_display_name()
            elif self.user.get_full_name():
                return self.user.get_full_name()
            else:
                return self.get_user_phone()
        except AttributeError:
            return "Utilisateur inconnu"
    
    def get_user_phone(self):
        """Retourne le téléphone formaté de l'utilisateur de manière sécurisée"""
        try:
            if hasattr(self.user, 'get_phone_display'):
                return self.user.get_phone_display()
            elif hasattr(self.user, 'phone_number') and self.user.phone_number:
                return self.user.phone_number
            elif hasattr(self.user, 'telephone') and self.user.telephone:
                return self.user.telephone
            else:
                return "Non renseigné"
        except AttributeError:
            return "Non renseigné"
    
    def is_test_conversation(self):
        """Détermine si c'est une conversation de test à cacher"""
        test_patterns = [
            'test encors',
            'chat1',
            '777208100'
        ]
        subject_lower = self.subject.lower()
        
        # Vérifier les motifs dans le sujet
        for pattern in test_patterns:
            if pattern in subject_lower:
                return True
        
        # Vérifier le format spécifique "Message X - 777208100 - chat1"
        if subject_lower.startswith('message ') and '777208100' in subject_lower and 'chat1' in subject_lower:
            return True
            
        return False

class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    content = models.TextField()
    is_from_user = models.BooleanField(default=True)
    message_id = models.CharField(max_length=100, blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    read = models.BooleanField(default=False)
    is_visible = models.BooleanField(default=True)  # Ce champ sera ajouté par la migration
    
    class Meta:
        ordering = ['timestamp']
        verbose_name = 'Message'
        verbose_name_plural = 'Messages'
    
    def __str__(self):
        return f"Message {self.id} - {self.conversation}"
    
    def mark_as_read(self):
        self.read = True
        self.save()
    
    def is_test_message(self):
        """Détermine si c'est un message de test à cacher"""
        test_patterns = [
            'test encors',
            'chat1',
            '777208100'
        ]
        content_lower = self.content.lower()
        
        # Vérifier les motifs dans le contenu
        for pattern in test_patterns:
            if pattern in content_lower:
                return True
        
        # Vérifier le format spécifique
        if content_lower.startswith('message ') and '777208100' in content_lower and 'chat1' in content_lower:
            return True
            
        return False

class MessageTemplate(models.Model):
    TEMPLATE_TYPES = [
        ('welcome', 'Message de bienvenue'),
        ('reservation_confirmation', 'Confirmation de réservation'),
        ('payment_reminder', 'Rappel de paiement'),
        ('checkin_reminder', 'Rappel check-in'),
        ('checkout_reminder', 'Rappel check-out'),
        ('promotional', 'Promotionnel'),
        ('support', 'Support client'),
    ]
    
    name = models.CharField(max_length=100)
    template_type = models.CharField(max_length=50, choices=TEMPLATE_TYPES)
    content_fr = models.TextField()
    content_en = models.TextField(blank=True)
    variables = models.JSONField(default=list, help_text="Variables disponibles dans le template")
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Template de message'
        verbose_name_plural = 'Templates de messages'
    
    def __str__(self):
        return self.name