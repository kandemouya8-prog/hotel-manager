from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.db.models import Q
from django.contrib import messages as django_messages
import json
from .models import Conversation, Message, MessageTemplate
from accounts.models import CustomUser

@login_required
def conversation_list(request):
    """Liste des conversations pour les administrateurs"""
    if not request.user.user_type in ['reception', 'management'] and not request.user.is_staff:
        return redirect('accounts:dashboard')
    
    # Exclure les conversations de test
    conversations = Conversation.objects.exclude(
        Q(subject__icontains='test encors') |
        Q(subject__icontains='chat1') |
        Q(subject__icontains='777208100') |
        Q(subject__iregex=r'^Message \d+ - 777208100 - chat1')
    ).select_related('user', 'assigned_to')
    
    # Filtres
    status_filter = request.GET.get('status')
    if status_filter:
        conversations = conversations.filter(status=status_filter)
    
    type_filter = request.GET.get('type')
    if type_filter:
        conversations = conversations.filter(conversation_type=type_filter)
    
    search_query = request.GET.get('q')
    if search_query:
        conversations = conversations.filter(
            Q(user__phone_number__icontains=search_query) |
            Q(user__telephone__icontains=search_query) |
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query) |
            Q(subject__icontains=search_query)
        )
    
    # Statistiques (en excluant les tests)
    base_queryset = Conversation.objects.exclude(
        Q(subject__icontains='test encors') |
        Q(subject__icontains='chat1') |
        Q(subject__icontains='777208100') |
        Q(subject__iregex=r'^Message \d+ - 777208100 - chat1')
    )
    
    total_conversations = base_queryset.count()
    open_conversations = base_queryset.filter(status='open').count()
    pending_conversations = base_queryset.filter(status='pending').count()
    resolved_conversations = base_queryset.filter(status='resolved').count()
    
    context = {
        'conversations': conversations,
        'active_tab': 'messaging',
        'total_conversations': total_conversations,
        'open_conversations': open_conversations,
        'pending_conversations': pending_conversations,
        'resolved_conversations': resolved_conversations,
        'current_filter': status_filter,
    }
    return render(request, 'messaging/conversation_list.html', context)

@login_required
def conversation_detail(request, conversation_id):
    """Détail d'une conversation"""
    conversation = get_object_or_404(Conversation, id=conversation_id)
    
    # Vérifier les permissions
    if not (request.user.user_type in ['reception', 'management'] or 
            request.user.is_staff or 
            conversation.user == request.user):
        return redirect('accounts:dashboard')
    
    # Si c'est un client, rediriger vers la vue client
    if request.user.user_type == 'client' and conversation.user == request.user:
        return redirect('messaging:client_conversation_detail', conversation_id=conversation_id)
    
    # Marquer les messages comme lus si c'est un admin (sans is_visible temporairement)
    if request.user.user_type in ['reception', 'management'] or request.user.is_staff:
        # Version temporaire sans is_visible
        conversation.messages.filter(read=False, is_from_user=True).update(read=True)
    
    # Récupérer les utilisateurs staff pour l'assignation
    staff_users = CustomUser.objects.filter(
        Q(user_type__in=['reception', 'management']) | Q(is_staff=True)
    ).distinct()
    
    if request.method == 'POST':
        message_content = request.POST.get('message')
        if message_content:
            # Déterminer si le message vient de l'utilisateur ou du staff
            is_from_user = not (request.user.user_type in ['reception', 'management'] or request.user.is_staff)
            
            # Créer le message
            Message.objects.create(
                conversation=conversation,
                sender=request.user,
                content=message_content,
                is_from_user=is_from_user
            )
            
            # Mettre à jour le statut
            if is_from_user:
                # Si message du client, marquer comme ouvert
                conversation.status = 'open'
            else:
                # Si message du staff, marquer comme en attente
                conversation.status = 'pending'
            conversation.save()
            
            django_messages.success(request, 'Message envoyé avec succès!')
            return redirect('messaging:conversation_detail', conversation_id=conversation.id)
    
    # Filtrer les messages de test manuellement (version temporaire)
    messages = conversation.messages.exclude(
        Q(content__icontains='test encors') |
        Q(content__icontains='chat1') |
        Q(content__icontains='777208100') |
        Q(content__iregex=r'^Message \d+ - 777208100 - chat1')
    ).order_by('timestamp')
    
    context = {
        'conversation': conversation,
        'messages': messages,
        'staff_users': staff_users,
        'active_tab': 'messaging'
    }
    return render(request, 'messaging/conversation_detail.html', context)

@login_required
def client_conversations(request):
    """Conversations pour les clients"""
    if request.user.user_type != 'client':
        return redirect('messaging:conversation_list')
    
    # Exclure les conversations de test
    conversations = Conversation.objects.filter(user=request.user).exclude(
        Q(subject__icontains='test encors') |
        Q(subject__icontains='chat1') |
        Q(subject__icontains='777208100') |
        Q(subject__iregex=r'^Message \d+ - 777208100 - chat1')
    ).order_by('-updated_at')
    
    # Marquer les messages comme lus (sans is_visible temporairement)
    for conversation in conversations:
        # Version temporaire sans is_visible
        conversation.messages.filter(read=False, is_from_user=False).update(read=True)
    
    context = {
        'conversations': conversations,
        'active_tab': 'support',
        'is_client': True
    }
    return render(request, 'messaging/client_conversations.html', context)

@login_required
def start_conversation(request):
    """Démarrer une nouvelle conversation"""
    if request.user.user_type != 'client':
        return redirect('messaging:conversation_list')
    
    if request.method == 'POST':
        subject = request.POST.get('subject')
        message_content = request.POST.get('message')
        
        if subject and message_content:
            # Vérifier que ce n'est pas un sujet de test
            subject_lower = subject.lower()
            test_patterns = ['test encors', 'chat1', '777208100', 'message ']
            
            if any(pattern in subject_lower for pattern in test_patterns):
                django_messages.error(request, 'Les sujets de test ne sont pas autorisés.')
                return render(request, 'messaging/start_conversation.html', {'active_tab': 'support'})
            
            # Créer la conversation
            conversation = Conversation.objects.create(
                user=request.user,
                subject=subject,
                conversation_type='whatsapp',
                status='open'
            )
            
            # Ajouter le premier message
            Message.objects.create(
                conversation=conversation,
                sender=request.user,
                content=message_content,
                is_from_user=True
            )
            
            django_messages.success(request, 'Votre message a été envoyé! Nous vous répondrons rapidement.')
            return redirect('messaging:client_conversation_detail', conversation_id=conversation.id)
        else:
            django_messages.error(request, 'Veuillez remplir tous les champs.')
    
    return render(request, 'messaging/start_conversation.html', {'active_tab': 'support'})

@login_required
def client_conversation_detail(request, conversation_id):
    """Détail d'une conversation pour les clients"""
    conversation = get_object_or_404(Conversation, id=conversation_id)
    
    # Vérifier que l'utilisateur est bien le propriétaire de la conversation
    if conversation.user != request.user:
        django_messages.error(request, "Vous n'avez pas accès à cette conversation.")
        return redirect('messaging:client_conversations')
    
    # Marquer les messages du support comme lus (sans is_visible temporairement)
    # Version temporaire sans is_visible
    conversation.messages.filter(read=False, is_from_user=False).update(read=True)
    
    if request.method == 'POST':
        message_content = request.POST.get('message')
        if message_content:
            # Vérifier que ce n'est pas un message de test
            content_lower = message_content.lower()
            test_patterns = ['test encors', 'chat1', '777208100', 'message ']
            
            if any(pattern in content_lower for pattern in test_patterns):
                django_messages.error(request, 'Les messages de test ne sont pas autorisés.')
                return redirect('messaging:client_conversation_detail', conversation_id=conversation.id)
            
            # Créer le message du client
            Message.objects.create(
                conversation=conversation,
                sender=request.user,
                content=message_content,
                is_from_user=True
            )
            
            # Mettre à jour le statut
            conversation.status = 'open'
            conversation.save()
            
            django_messages.success(request, 'Message envoyé avec succès!')
            return redirect('messaging:client_conversation_detail', conversation_id=conversation.id)
    
    # Filtrer les messages de test manuellement (version temporaire)
    messages = conversation.messages.exclude(
        Q(content__icontains='test encors') |
        Q(content__icontains='chat1') |
        Q(content__icontains='777208100') |
        Q(content__iregex=r'^Message \d+ - 777208100 - chat1')
    ).order_by('timestamp')
    
    context = {
        'conversation': conversation,
        'messages': messages,
        'active_tab': 'support'
    }
    return render(request, 'messaging/client_conversation_detail.html', context)

# ... (le reste des fonctions reste inchangé)

@csrf_exempt
@require_http_methods(["GET", "POST"])
def whatsapp_webhook(request):
    """Webhook pour recevoir les messages WhatsApp"""
    if request.method == "GET":
        mode = request.GET.get("hub.mode")
        token = request.GET.get("hub.verify_token")
        challenge = request.GET.get("hub.challenge")
        
        if mode == "subscribe" and token == "hotel_senegalais_test":
            return JsonResponse({"hub.challenge": challenge})
        return JsonResponse({"error": "Verification failed"}, status=403)
    
    elif request.method == "POST":
        try:
            body = json.loads(request.body.decode('utf-8'))
            print("📱 Webhook WhatsApp reçu:", body)
            return JsonResponse({
                "status": "success", 
                "message": "Webhook reçu en mode test",
                "data": body
            })
        except Exception as e:
            return JsonResponse({"status": "error", "message": str(e)}, status=500)

@login_required
def send_test_message(request):
    """Envoyer un message test"""
    if not request.user.user_type in ['reception', 'management'] and not request.user.is_staff:
        return JsonResponse({"status": "error", "message": "Non autorisé"})
    
    if request.method == 'POST':
        phone = request.POST.get('phone')
        message_content = request.POST.get('message')
        
        if phone and message_content:
            print(f"📱 Message test vers {phone}: {message_content}")
            return JsonResponse({
                "status": "success", 
                "message": "Message test envoyé (simulation)",
                "phone": phone,
                "content": message_content
            })
        else:
            return JsonResponse({"status": "error", "message": "Numéro et message requis"})
    
    return JsonResponse({"status": "error", "message": "Méthode non autorisée"})

@login_required
def mark_conversation_resolved(request, conversation_id):
    """Marquer une conversation comme résolue"""
    if not request.user.user_type in ['reception', 'management'] and not request.user.is_staff:
        return redirect('accounts:dashboard')
    
    conversation = get_object_or_404(Conversation, id=conversation_id)
    conversation.status = 'resolved'
    conversation.save()
    
    django_messages.success(request, 'Conversation marquée comme résolue.')
    
    if request.user.user_type == 'client':
        return redirect('messaging:client_conversations')
    else:
        return redirect('messaging:conversation_detail', conversation_id=conversation.id)

@login_required
def assign_conversation(request, conversation_id):
    """Assigner une conversation à un membre du staff"""
    if not request.user.user_type in ['reception', 'management'] and not request.user.is_staff:
        return redirect('accounts:dashboard')
    
    conversation = get_object_or_404(Conversation, id=conversation_id)
    
    if request.method == 'POST':
        assigned_to_id = request.POST.get('assigned_to')
        if assigned_to_id:
            try:
                assigned_user = CustomUser.objects.get(id=assigned_to_id)
                conversation.assigned_to = assigned_user
                conversation.status = 'pending'
                conversation.save()
                django_messages.success(request, f'Conversation assignée à {assigned_user.get_full_name()}')
            except CustomUser.DoesNotExist:
                django_messages.error(request, 'Utilisateur non trouvé')
        else:
            conversation.assigned_to = None
            conversation.save()
            django_messages.success(request, 'Conversation désassignée')
    
    return redirect('messaging:conversation_detail', conversation_id=conversation.id)

@login_required
def get_conversation_stats(request):
    """API pour les statistiques des conversations"""
    if not request.user.user_type in ['reception', 'management'] and not request.user.is_staff:
        return JsonResponse({"error": "Non autorisé"}, status=403)
    
    # Exclure les conversations de test des statistiques
    base_queryset = Conversation.objects.exclude(
        Q(subject__icontains='test encors') |
        Q(subject__icontains='chat1') |
        Q(subject__icontains='777208100') |
        Q(subject__iregex=r'^Message \d+ - 777208100 - chat1')
    )
    
    stats = {
        'total': base_queryset.count(),
        'open': base_queryset.filter(status='open').count(),
        'pending': base_queryset.filter(status='pending').count(),
        'resolved': base_queryset.filter(status='resolved').count(),
        'whatsapp': base_queryset.filter(conversation_type='whatsapp').count(),
    }
    
    return JsonResponse(stats)

@login_required
def template_list(request):
    """Liste des templates de messages"""
    if not request.user.user_type in ['reception', 'management'] and not request.user.is_staff:
        return redirect('accounts:dashboard')
    
    templates = MessageTemplate.objects.filter(active=True)
    
    context = {
        'templates': templates,
        'active_tab': 'messaging'
    }
    return render(request, 'messaging/template_list.html', context)

@login_required
def use_template(request, template_id):
    """Utiliser un template pour une conversation"""
    if not request.user.user_type in ['reception', 'management'] and not request.user.is_staff:
        return JsonResponse({"error": "Non autorisé"}, status=403)
    
    template = get_object_or_404(MessageTemplate, id=template_id)
    
    return JsonResponse({
        'content': template.content_fr,
        'variables': template.variables
    })