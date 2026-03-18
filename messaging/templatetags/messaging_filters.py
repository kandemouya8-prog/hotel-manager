from django import template

register = template.Library()

@register.filter
def is_hidden_conversation(conversation):
    """Détermine si une conversation doit être cachée"""
    hidden_patterns = [
        'test encors',
        'chat1',
        '777208100'
    ]
    subject_lower = conversation.subject.lower()
    
    # Vérifier les motifs simples
    for pattern in hidden_patterns:
        if pattern in subject_lower:
            return True
    
    # Vérifier le format spécifique "Message X - 777208100 - chat1"
    if (subject_lower.startswith('message ') and 
        '777208100' in subject_lower and 
        'chat1' in subject_lower):
        return True
    
    # Vérifier si c'est une conversation de test via la méthode du modèle
    if hasattr(conversation, 'is_test_conversation'):
        return conversation.is_test_conversation()
    
    return False

@register.filter
def is_hidden_message(message):
    """Détermine si un message doit être caché"""
    hidden_patterns = [
        'test encors',
        'chat1',
        '777208100'
    ]
    content_lower = message.content.lower()
    
    # Vérifier les motifs simples
    for pattern in hidden_patterns:
        if pattern in content_lower:
            return True
    
    # Vérifier le format spécifique "Message X - 777208100 - chat1"
    if (content_lower.startswith('message ') and 
        '777208100' in content_lower and 
        'chat1' in content_lower):
        return True
    
    # Vérifier via la méthode du modèle si elle existe
    if hasattr(message, 'is_visible'):
        return not message.is_visible
    
    return False

@register.filter
def filter_hidden_conversations(conversations):
    """Filtre les conversations cachées d'une liste"""
    return [conv for conv in conversations if not is_hidden_conversation(conv)]

@register.filter
def filter_hidden_messages(messages):
    """Filtre les messages cachés d'une liste"""
    return [msg for msg in messages if not is_hidden_message(msg)]