def navigation_context(request):
    """Ajoute des variables de contexte pour la navigation"""
    context = {}
    
    if request.user.is_authenticated:
        user = request.user
        
        # Détermine si l'utilisateur doit voir le lien d'admin hotel
        show_hotel_admin = (
            (hasattr(user, 'user_type') and user.user_type in ['admin', 'manager', 'staff']) or
            user.is_staff or 
            user.is_superuser
        )
        
        # Détermine si l'utilisateur doit voir le lien d'admin Django
        show_django_admin = user.is_superuser
        
        context.update({
            'show_hotel_admin': show_hotel_admin,
            'show_django_admin': show_django_admin,
        })
    
    return context



from messaging.models import Conversation, Message

def navigation_context(request):
    context = {}
    
    if request.user.is_authenticated:
        try:
            # Pour les administrateurs
            if hasattr(request.user, 'user_type') and (request.user.user_type in ['reception', 'management'] or request.user.is_staff):
                # Conversations non résolues pour les admins
                unread_conversations_count = Conversation.objects.filter(
                    status__in=['open', 'pending']
                ).count()
                context['unread_conversations_count'] = unread_conversations_count
            
            # Pour tous les utilisateurs connectés (clients)
            user_unread_messages_count = Message.objects.filter(
                conversation__user=request.user,
                read=False,
                is_from_user=False  # Messages des admins non lus
            ).count()
            context['user_unread_messages_count'] = user_unread_messages_count
            
        except Exception as e:
            # En cas d'erreur (tables pas encore créées, etc.)
            context['unread_conversations_count'] = 0
            context['user_unread_messages_count'] = 0
    
    return context