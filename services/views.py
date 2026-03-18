from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render

# services/views.py
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.db.models import Count, Q

from django.shortcuts import get_object_or_404, redirect
from django.contrib import messages
from django.utils import timezone
from .models import RoomServiceRequest, RoomServiceOrder, ServiceCategory
from django.utils import timezone
from datetime import datetime
from django.contrib import messages
# Version simplifiée et sécurisée
@staff_member_required
def services_dashboard(request):
    today = timezone.now().date()
    current_time = timezone.now()
    
    # Initialiser toutes les variables avec des valeurs par défaut
    stats = {
        'current_time': current_time,
        'today': today,
        'pending_requests': 0,
        'active_orders': 0,
        'completed_today': 0,
        'menu_items_count': 0,
        'categories_count': 0,
        'spa_services_count': 0,
        'today_spa_bookings': 0,
        'pending_spa_bookings': 0,
        'active_spa_bookings': 0,
        'urgent_requests_count': 0,
        'today_requests': 0,
        'today_orders': 0,
        'today_revenue': 0,
        'completion_rate': 0,
        'avg_response_time': 15,
        'delayed_orders': 0,
        'recent_requests': [],
        'recent_orders': [],
        'recent_spa_bookings': [],
    }
    
    # Liste des modèles à essayer de charger
    models_to_try = [
        'RoomServiceRequest', 'RoomServiceOrder', 'MenuItem', 'FoodCategory',
        'SpaService', 'SpaBooking'
    ]
    
    for model_name in models_to_try:
        try:
            model = getattr(models, model_name)
            
            if model_name == 'RoomServiceRequest':
                stats['pending_requests'] = model.objects.filter(status='pending').count()
                stats['completed_today'] = model.objects.filter(
                    status='completed', completed_at__date=today
                ).count()
                stats['urgent_requests_count'] = model.objects.filter(
                    status='pending', priority='high'
                ).count()
                stats['today_requests'] = model.objects.filter(created_at__date=today).count()
                stats['recent_requests'] = model.objects.select_related('service_type').order_by('-created_at')[:5]
                
            elif model_name == 'RoomServiceOrder':
                stats['active_orders'] = model.objects.filter(
                    Q(status='received') | Q(status='preparing') | Q(status='on_way')
                ).count()
                stats['today_orders'] = model.objects.filter(created_at__date=today).count()
                
                # Revenus
                revenue_result = model.objects.filter(
                    created_at__date=today,
                    status='delivered'
                ).aggregate(total=Sum('total_amount'))
                stats['today_revenue'] = (revenue_result['total'] or 0) // 1000
                
                # Commandes en retard
                time_threshold = timezone.now() - timedelta(minutes=30)
                stats['delayed_orders'] = model.objects.filter(
                    status__in=['received', 'preparing'],
                    created_at__lt=time_threshold
                ).count()
                
                stats['recent_orders'] = model.objects.prefetch_related('order_items').order_by('-created_at')[:5]
                
            elif model_name == 'MenuItem':
                stats['menu_items_count'] = model.objects.filter(available=True).count()
                
            elif model_name == 'FoodCategory':
                stats['categories_count'] = model.objects.filter(available=True).count()
                
            elif model_name == 'SpaService':
                stats['spa_services_count'] = model.objects.filter(available=True).count()
                
            elif model_name == 'SpaBooking':
                stats['today_spa_bookings'] = model.objects.filter(booking_date=today).count()
                stats['pending_spa_bookings'] = model.objects.filter(status='pending').count()
                stats['active_spa_bookings'] = model.objects.filter(status='confirmed').count()
                
                # Revenus SPA
                spa_revenue = model.objects.filter(
                    booking_date=today,
                    status__in=['confirmed', 'completed']
                ).aggregate(total=Sum('total_price'))
                stats['today_revenue'] += (spa_revenue['total'] or 0) // 1000
                
                stats['recent_spa_bookings'] = model.objects.select_related('service', 'user').order_by('-created_at')[:5]
                
        except (AttributeError, Exception) as e:
            # Continuer avec les autres modèles si un échoue
            continue
    
    # Calcul du taux de complétion
    if stats['today_requests'] > 0:
        stats['completion_rate'] = round(
            (stats['completed_today'] / stats['today_requests'] * 100), 1
        )
    
    return render(request, 'services/services_dashboard.html', stats)

# services/views.py
@staff_member_required
def service_categories(request):
    """Gestion des types de services"""
    categories = ServiceCategory.objects.all()
    context = {
        'categories': categories,
        'page_title': 'Types de Services'
    }
    return render(request, 'services/config/categories.html', context)

@staff_member_required
def staff_management(request):
    """Gestion de l'équipe des services"""
    # Logique pour gérer le personnel (à compléter selon vos besoins)
    context = {
        'page_title': 'Gestion du Personnel'
    }
    return render(request, 'services/config/staff_management.html', context)

#===========================================================================================================
# services/views.py - AJOUT DES VUES SERVICES CHAMBRE
from django.db.models import Q, Count, Avg
from django.utils import timezone
from datetime import timedelta

@staff_member_required
def room_service_requests(request):
    """Liste complète des demandes de service en chambre"""
    requests = RoomServiceRequest.objects.select_related('service_type', 'assigned_to').all()
    
    # Filtres
    status_filter = request.GET.get('status')
    priority_filter = request.GET.get('priority')
    service_type_filter = request.GET.get('service_type')
    overdue_filter = request.GET.get('overdue')
    
    if status_filter:
        requests = requests.filter(status=status_filter)
    if priority_filter:
        requests = requests.filter(priority=priority_filter)
    if service_type_filter:
        requests = requests.filter(service_type_id=service_type_filter)
    if overdue_filter:
        requests = [r for r in requests if r.is_overdue()]
    
    # Recherche
    search_query = request.GET.get('search')
    if search_query:
        requests = requests.filter(
            Q(room_number__icontains=search_query) |
            Q(guest_name__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    # Statistiques pour le template
    stats = {
        'total': requests.count(),
        'pending': requests.filter(status='pending').count(),
        'in_progress': requests.filter(status='in_progress').count(),
        'completed_today': requests.filter(
            status='completed', 
            completed_at__date=timezone.now().date()
        ).count(),
        'urgent': requests.filter(priority='urgent', status__in=['pending', 'in_progress']).count(),
    }
    
    context = {
        'requests': requests,
        'service_types': ServiceCategory.objects.all(),
        'status_filter': status_filter,
        'priority_filter': priority_filter,
        'service_type_filter': service_type_filter,
        'search_query': search_query or '',
        'stats': stats,
        'page_title': 'Demandes de Service Chambre'
    }
    return render(request, 'services/room_service/requests.html', context)

@staff_member_required
def room_service_request_detail(request, request_id):
    """Détail d'une demande de service"""
    service_request = get_object_or_404(
        RoomServiceRequest.objects.select_related('service_type', 'assigned_to'),
        id=request_id
    )
    
    # Calcul des métriques
    response_time = service_request.get_response_time()
    time_elapsed = service_request.get_time_elapsed()
    is_overdue = service_request.is_overdue()
    
    context = {
        'request': service_request,
        'response_time': response_time,
        'time_elapsed': time_elapsed,
        'is_overdue': is_overdue,
        'page_title': f'Demande #{service_request.id}'
    }
    return render(request, 'services/room_service/request_detail.html', context)

@staff_member_required
def create_room_service_request(request):
    """Créer une nouvelle demande de service"""
    if request.method == 'POST':
        try:
            # Création de la demande
            service_request = RoomServiceRequest.objects.create(
                room_number=request.POST.get('room_number'),
                guest_name=request.POST.get('guest_name'),
                guest_phone=request.POST.get('guest_phone', ''),
                service_type_id=request.POST.get('service_type'),
                description=request.POST.get('description'),
                special_instructions=request.POST.get('special_instructions', ''),
                priority=request.POST.get('priority', 'medium'),
                estimated_duration=request.POST.get('estimated_duration', 30)
            )
            
            messages.success(request, f"✅ Demande créée pour la chambre {service_request.room_number}!")
            return redirect('services:room_service_request_detail', request_id=service_request.id)
            
        except Exception as e:
            messages.error(request, f"❌ Erreur: {str(e)}")
    
    context = {
        'service_types': ServiceCategory.objects.all(),
        'page_title': 'Nouvelle Demande de Service'
    }
    return render(request, 'services/room_service/create_request.html', context)

@staff_member_required
def update_room_service_status(request, request_id):
    """Mettre à jour le statut d'une demande"""
    service_request = get_object_or_404(RoomServiceRequest, id=request_id)
    
    if request.method == 'POST':
        new_status = request.POST.get('status')
        assigned_to_id = request.POST.get('assigned_to')
        internal_notes = request.POST.get('internal_notes', '')
        
        if new_status in dict(RoomServiceRequest.STATUS_CHOICES):
            # Sauvegarde de l'ancien statut pour le log
            old_status = service_request.status
            
            # Mise à jour du statut
            service_request.status = new_status
            service_request.internal_notes = internal_notes
            
            # Gestion des horodatages
            if new_status == 'in_progress' and not service_request.started_at:
                service_request.started_at = timezone.now()
            elif new_status == 'completed' and not service_request.completed_at:
                service_request.completed_at = timezone.now()
            
            # Assignation du personnel
            if assigned_to_id:
                try:
                    service_request.assigned_to_id = assigned_to_id
                except User.DoesNotExist:
                    messages.error(request, "Utilisateur non trouvé.")
            
            service_request.save()
            
            # Message de confirmation
            status_display = dict(RoomServiceRequest.STATUS_CHOICES)[new_status]
            messages.success(request, f"✅ Statut mis à jour: {status_display}")
            
        else:
            messages.error(request, "❌ Statut invalide")
    
    return redirect('services:room_service_request_detail', request_id=request_id)



from django.db.models import F, ExpressionWrapper, DurationField
from django.db.models.functions import ExtractMinute

@staff_member_required
def room_service_dashboard(request):
    """Tableau de bord spécifique aux services chambre"""
    today = timezone.now().date()
    
    # Statistiques principales
    stats = {
        'total_today': RoomServiceRequest.objects.filter(created_at__date=today).count(),
        'pending': RoomServiceRequest.objects.filter(status='pending').count(),
        'in_progress': RoomServiceRequest.objects.filter(status='in_progress').count(),
        'completed_today': RoomServiceRequest.objects.filter(
            status='completed', completed_at__date=today
        ).count(),
        'urgent': RoomServiceRequest.objects.filter(priority='urgent').count(),
        'avg_response_time': RoomServiceRequest.objects.filter(
            completed_at__isnull=False
        ).annotate(
            response_time=ExpressionWrapper(
                F('completed_at') - F('created_at'),
                output_field=DurationField()
            )
        ).aggregate(
            avg=Avg(ExtractMinute('response_time'))
        )['avg'] or 0,  # Valeur par défaut si aucun résultat
    }
    
    # Demandes récentes
    recent_requests = RoomServiceRequest.objects.select_related(
        'service_type', 'assigned_to'
    ).order_by('-created_at')[:10]
    
    # Demandes urgentes
    urgent_requests = RoomServiceRequest.objects.filter(
        priority='urgent', 
        status__in=['pending', 'in_progress']
    ).order_by('created_at')
    
    context = {
        'stats': stats,
        'recent_requests': recent_requests,
        'urgent_requests': urgent_requests,
        'page_title': 'Tableau de Bord Services Chambre',
        'page_subtitle': 'Vue d\'ensemble des services en chambre'
    }
    return render(request, 'services/room_service/dashboard.html', context)
#======================================================================

@staff_member_required
def restaurant_orders(request):
    """Gestion des commandes de restaurant/room service"""
    orders = RoomServiceOrder.objects.prefetch_related('orderitem_set__menu_item').all()
    
    # Filtrage par statut
    status_filter = request.GET.get('status')
    if status_filter:
        orders = orders.filter(status=status_filter)
    
    context = {
        'orders': orders,
        'page_title': 'Commandes Restaurant'
    }
    return render(request, 'services/restaurant/orders.html', context)


@staff_member_required
def maintenance_requests(request):
    """Gestion de la maintenance"""
    return render(request, 'services/maintenance/dashboard.html', {
        'page_title': 'Maintenance'
    })

@staff_member_required
def housekeeping_dashboard(request):
    """Gestion du ménage"""
    return render(request, 'services/housekeeping/dashboard.html', {
        'page_title': 'Gestion du Ménage'
    })


@staff_member_required
def update_request_status(request, request_id):
    """Mettre à jour le statut d'une demande de service"""
    service_request = get_object_or_404(RoomServiceRequest, id=request_id)
    
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in dict(RoomServiceRequest.STATUS_CHOICES):
            service_request.status = new_status
            if new_status == 'completed':
                service_request.completed_at = timezone.now()
            service_request.save()
            messages.success(request, f"Statut de la demande #{request_id} mis à jour avec succès.")
        else:
            messages.error(request, "Statut invalide.")
    
    return redirect('services:room_service')

# Dans views_restaurant.py - corriger la redirection
@staff_member_required
def update_order_status(request, order_id):
    """Mettre à jour le statut d'une commande"""
    order = get_object_or_404(RoomServiceOrder, id=order_id)
    
    if request.method == 'POST':
        new_status = request.POST.get('status')
        assigned_to_id = request.POST.get('assigned_to')
        
        if new_status in dict(RoomServiceOrder.STATUS_CHOICES):
            order.status = new_status
            
            if new_status == 'delivered':
                order.delivered_at = timezone.now()
            
            if assigned_to_id:
                from django.contrib.auth.models import User
                try:
                    order.assigned_to = User.objects.get(id=assigned_to_id)
                except User.DoesNotExist:
                    messages.error(request, "Utilisateur assigné non trouvé.")
            
            order.save()
            messages.success(request, f"Statut de la commande {order.order_number} mis à jour avec succès.")
        else:
            messages.error(request, "Statut invalide.")
    
    # CORRECTION : Utiliser le nom avec namespace
    return redirect('services:restaurant_orders')

# services/views_restaurant.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from django.db.models import Count, Q, Sum, Avg  # Ajout de Avg
from django.utils import timezone
from django.http import JsonResponse
from .models import RoomServiceOrder, MenuItem, FoodCategory, OrderItem

@staff_member_required
def restaurant_dashboard(request):
    """Tableau de bord de la restauration"""
    today = timezone.now().date()
    
    # Calcul du temps moyen de préparation (exemple)
    delivered_orders = RoomServiceOrder.objects.filter(
        status='delivered',
        created_at__date=today
    )
    avg_prep_time = 25  # Valeur par défaut
    
    if delivered_orders.exists():
        # Calcul simplifié - à adapter selon votre modèle
        total_minutes = 0
        count = 0
        for order in delivered_orders:
            if order.delivered_at and order.created_at:
                prep_time = (order.delivered_at - order.created_at).total_seconds() / 60
                total_minutes += prep_time
                count += 1
        if count > 0:
            avg_prep_time = round(total_minutes / count, 1)
    
    stats = {
        'total_orders_today': RoomServiceOrder.objects.filter(created_at__date=today).count(),
        'pending_orders': RoomServiceOrder.objects.filter(
            Q(status='received') | Q(status='preparing') | Q(status='on_way')
        ).count(),
        'revenue_today': RoomServiceOrder.objects.filter(
            created_at__date=today, 
            status='delivered'
        ).aggregate(Sum('total_amount'))['total_amount__sum'] or 0,
        'avg_preparation_time': avg_prep_time,
    }
    
    recent_orders = RoomServiceOrder.objects.select_related('assigned_to').prefetch_related('order_items').order_by('-created_at')[:10]
    
    popular_items = MenuItem.objects.annotate(
        order_count=Count('orderitem')
    ).filter(order_count__gt=0).order_by('-order_count')[:5]
    
    context = {
        'page_title': 'Tableau de Bord Restauration',
        'page_subtitle': 'Gestion du restaurant et room service',
        'stats': stats,
        'recent_orders': recent_orders,
        'popular_items': popular_items,
    }
    return render(request, 'services/restaurant/dashboard.html', context)

@staff_member_required
def restaurant_orders(request):
    """Gestion des commandes de restaurant"""
    orders = RoomServiceOrder.objects.select_related('assigned_to').prefetch_related('order_items__menu_item').order_by('-created_at')
    
    status_filter = request.GET.get('status')
    if status_filter:
        orders = orders.filter(status=status_filter)
    
    search_query = request.GET.get('search')
    if search_query:
        orders = orders.filter(
            Q(room_number__icontains=search_query) |
            Q(guest_name__icontains=search_query) |
            Q(order_number__icontains=search_query)
        )
    
    context = {
        'orders': orders,
        'page_title': 'Gestion des Commandes',
        'status_filter': status_filter,
        'search_query': search_query or '',
        'status_choices': RoomServiceOrder.STATUS_CHOICES,
    }
    return render(request, 'services/restaurant/orders.html', context)

@staff_member_required
def order_detail(request, order_id):
    """Détail d'une commande"""
    order = get_object_or_404(
        RoomServiceOrder.objects.select_related('assigned_to').prefetch_related('order_items__menu_item'),
        id=order_id
    )
    
    context = {
        'order': order,
        'page_title': f'Commande {order.order_number}',
    }
    return render(request, 'services/restaurant/order_detail.html', context)

@staff_member_required
def update_order_status(request, order_id):
    """Mettre à jour le statut d'une commande"""
    order = get_object_or_404(RoomServiceOrder, id=order_id)
    
    if request.method == 'POST':
        new_status = request.POST.get('status')
        assigned_to_id = request.POST.get('assigned_to')
        
        if new_status in dict(RoomServiceOrder.STATUS_CHOICES):
            order.status = new_status
            
            if new_status == 'delivered':
                order.delivered_at = timezone.now()
            
            if assigned_to_id:
                from django.contrib.auth.models import User  # Ajout de l'import
                try:
                    order.assigned_to = User.objects.get(id=assigned_to_id)
                except User.DoesNotExist:
                    messages.error(request, "Utilisateur assigné non trouvé.")
            
            order.save()
            
            messages.success(request, f"Statut de la commande {order.order_number} mis à jour avec succès.")
        else:
            messages.error(request, "Statut invalide.")
    
    return redirect('restaurant_orders')  # Correction du nom de la vue

# services/views.py
@staff_member_required
def menu_management(request):
    """Gestion du menu - configuration des plats disponibles"""
    # CORRECTION : Utiliser prefetch_related pour optimiser les requêtes
    categories = FoodCategory.objects.prefetch_related('menuitem_set').all().order_by('order')
    
    # Calcul des statistiques
    total_items = MenuItem.objects.count()
    available_items = MenuItem.objects.filter(available=True).count()
    
    # DEBUG - À ajouter temporairement
    print("=== DEBUG MENU MANAGEMENT ===")
    print(f"Catégories trouvées: {categories.count()}")
    for category in categories:
        items_count = category.menuitem_set.count()
        print(f"Catégorie '{category.name}': {items_count} plats")
        for item in category.menuitem_set.all():
            print(f"  - {item.name} (ID: {item.id}, Disponible: {item.available})")
    
    context = {
        'categories': categories,
        'total_items': total_items,
        'available_items': available_items,
        'page_title': 'Gestion du Menu'
    }
    return render(request, 'services/restaurant/menu_management.html', context)

# Ajoutez en haut du fichier
from django.contrib import messages

@staff_member_required
def create_menu_item(request):
    """Créer un nouvel élément de menu"""
    categories = FoodCategory.objects.all()
    
    if request.method == 'POST':
        try:
            # Récupération de tous les champs
            name = request.POST.get('name', '').strip()
            category_id = request.POST.get('category')
            price = request.POST.get('price')
            description = request.POST.get('description', '').strip()
            
            # Vérification de TOUS les champs obligatoires
            if not name:
                messages.error(request, "Le nom du plat est obligatoire.")
            elif not category_id:
                messages.error(request, "Veuillez sélectionner une catégorie.")
            elif not price:
                messages.error(request, "Le prix est obligatoire.")
            elif not description:
                messages.error(request, "La description est obligatoire.")
            else:
                # Conversion du prix
                try:
                    price_value = float(price)
                    if price_value <= 0:
                        messages.error(request, "Le prix doit être supérieur à 0.")
                    else:
                        # Création du plat
                        menu_item = MenuItem(
                            name=name,
                            category_id=category_id,
                            price=price_value,
                            description=description,
                            preparation_time=int(request.POST.get('preparation_time', 20)),
                            ingredients=request.POST.get('ingredients', ''),
                            is_vegetarian=request.POST.get('is_vegetarian') == 'on',
                            is_spicy=request.POST.get('is_spicy') == 'on',
                            available=request.POST.get('available') == 'on',
                        )
                        
                        # Gestion de l'image
                        if 'image' in request.FILES:
                            menu_item.image = request.FILES['image']
                        
                        menu_item.save()
                        messages.success(request, f"Le plat '{name}' a été ajouté avec succès!")
                        return redirect('services:menu_management')
                        
                except ValueError:
                    messages.error(request, "Le prix doit être un nombre valide.")
                    
        except Exception as e:
            messages.error(request, f"Erreur lors de la création: {str(e)}")
    
    context = {
        'categories': categories,
        'page_title': 'Nouvel Élément de Menu',
    }
    return render(request, 'services/restaurant/create_menu_item.html', context)

# services/views.py
@staff_member_required
def edit_menu_item(request, item_id):
    try:
        item = MenuItem.objects.get(id=item_id)
        categories = FoodCategory.objects.all()
        
        if request.method == 'POST':
            # Logique de mise à jour ici
            item.name = request.POST.get('name')
            item.category_id = request.POST.get('category')
            item.price = request.POST.get('price')
            item.description = request.POST.get('description')
            item.available = request.POST.get('available') == 'on'
            item.save()
            
            messages.success(request, "Plat modifié avec succès!")
            return redirect('services:menu_management')
        
        context = {
            'item': item,
            'categories': categories
        }
        return render(request, 'services/restaurant/edit_menu_item.html', context)
        
    except MenuItem.DoesNotExist:
        messages.error(request, "Plat non trouvé")
        return redirect('services:menu_management')

@staff_member_required
def delete_menu_item(request, item_id):
    """Supprimer un élément de menu"""
    item = get_object_or_404(MenuItem, id=item_id)
    
    if request.method == 'POST':
        item_name = item.name
        item.delete()
        messages.success(request, f"'{item_name}' a été supprimé du menu.")
        return redirect('menu_management')
    
    return render(request, 'services/restaurant/delete_menu_item.html', {'item': item})

@staff_member_required
def restaurant_reports(request):
    """Rapports de la restauration"""
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    if not start_date or not end_date:
        end_date = timezone.now().date()
        start_date = end_date - timezone.timedelta(days=30)
    else:
        start_date = timezone.datetime.strptime(start_date, '%Y-%m-%d').date()
        end_date = timezone.datetime.strptime(end_date, '%Y-%m-%d').date()
    
    orders = RoomServiceOrder.objects.filter(
        created_at__date__range=[start_date, end_date],
        status='delivered'
    )
    
    report_data = {
        'total_orders': orders.count(),
        'total_revenue': orders.aggregate(Sum('total_amount'))['total_amount__sum'] or 0,
        'avg_order_value': orders.aggregate(Avg('total_amount'))['total_amount__avg'] or 0,
        'popular_items': OrderItem.objects.filter(
            order__in=orders
        ).values(
            'menu_item__name'
        ).annotate(
            total_quantity=Sum('quantity'),
            total_revenue=Sum('subtotal')
        ).order_by('-total_quantity')[:10],
    }
    
    context = {
        'page_title': 'Rapports Restauration',
        'report_data': report_data,
        'start_date': start_date.strftime('%Y-%m-%d'),
        'end_date': end_date.strftime('%Y-%m-%d'),
    }
    return render(request, 'services/restaurant/reports.html', context)

#==============================================================
# services/views.py
@staff_member_required
def add_room_service_request(request):
    """Ajouter une nouvelle demande de service en chambre"""
    if request.method == 'POST':
        room_number = request.POST.get('room_number')
        guest_name = request.POST.get('guest_name')
        service_type_id = request.POST.get('service_type')
        description = request.POST.get('description')
        priority = request.POST.get('priority', 'medium')
        
        if room_number and guest_name and service_type_id:
            try:
                RoomServiceRequest.objects.create(
                    room_number=room_number,
                    guest_name=guest_name,
                    service_type_id=service_type_id,
                    description=description,
                    priority=priority,
                    status='pending'
                )
                messages.success(request, "Demande de service créée avec succès!")
                return redirect('services:room_service')
            except Exception as e:
                messages.error(request, f"Erreur: {str(e)}")
        else:
            messages.error(request, "Veuillez remplir tous les champs obligatoires")
    
    service_types = ServiceCategory.objects.all()
    return render(request, 'services/room_service/add_request.html', {
        'service_types': service_types,
        'page_title': 'Nouvelle Demande de Service'
    })

@staff_member_required
def add_restaurant_order(request):
    """Ajouter une nouvelle commande restaurant"""
    if request.method == 'POST':
        room_number = request.POST.get('room_number')
        guest_name = request.POST.get('guest_name')
        guest_phone = request.POST.get('guest_phone')
        
        if room_number and guest_name:
            try:
                # Générer un numéro de commande unique
                last_order = RoomServiceOrder.objects.last()
                order_number = f"CMD{timezone.now().strftime('%Y%m%d')}{last_order.id + 1 if last_order else 1}"
                
                order = RoomServiceOrder.objects.create(
                    order_number=order_number,
                    room_number=room_number,
                    guest_name=guest_name,
                    guest_phone=guest_phone,
                    status='received'
                )
                messages.success(request, f"Commande {order_number} créée avec succès!")
                return redirect('services:order_detail', order_id=order.id)
            except Exception as e:
                messages.error(request, f"Erreur: {str(e)}")
        else:
            messages.error(request, "Veuillez remplir tous les champs obligatoires")
    
    return render(request, 'services/restaurant/add_order.html', {
        'page_title': 'Nouvelle Commande'
    })

# services/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import ServiceCategory, FoodCategory
from .forms import ServiceCategoryForm, FoodCategoryForm

@login_required
def service_categories(request):
    categories = ServiceCategory.objects.all()
    return render(request, 'services/service_categories.html', {
        'categories': categories
    })

@login_required
def add_service_category(request):
    if request.method == 'POST':
        form = ServiceCategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Catégorie de service créée avec succès!')
            return redirect('services:service_categories')
    else:
        form = ServiceCategoryForm()
    
    return render(request, 'services/add_service_category.html', {
        'form': form
    })

@login_required
def edit_service_category(request, category_id):
    category = get_object_or_404(ServiceCategory, id=category_id)
    
    if request.method == 'POST':
        form = ServiceCategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, 'Catégorie mise à jour avec succès!')
            return redirect('services:service_categories')
    else:
        form = ServiceCategoryForm(instance=category)
    
    return render(request, 'services/edit_service_category.html', {
        'form': form,
        'category': category
    })

@login_required
def delete_service_category(request, category_id):
    category = get_object_or_404(ServiceCategory, id=category_id)
    
    if request.method == 'POST':
        # Vérifier s'il y a des services associés
        if category.roomservicerequest_set.exists():
            messages.error(request, 'Impossible de supprimer cette catégorie car des services y sont associés.')
        else:
            category.delete()
            messages.success(request, 'Catégorie supprimée avec succès!')
        
        return redirect('services:service_categories')
    
    return render(request, 'services/delete_service_category.html', {
        'category': category
    })

# Catégories de nourriture
@login_required
def food_categories(request):
    categories = FoodCategory.objects.all()
    return render(request, 'services/food_categories.html', {
        'categories': categories
    })

@login_required
def add_food_category(request):
    if request.method == 'POST':
        form = FoodCategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Catégorie de nourriture créée avec succès!')
            return redirect('services:food_categories')
    else:
        form = FoodCategoryForm()
    
    return render(request, 'services/add_food_category.html', {
        'form': form
    })

# services/views.py
@login_required
def food_categories(request):
    categories = FoodCategory.objects.all().order_by('order')
    total_items = MenuItem.objects.count()
    visible_categories = categories.filter(available=True).count()
    
    context = {
        'categories': categories,
        'total_items': total_items,
        'visible_categories': visible_categories,
    }
    return render(request, 'services/food_categories.html', context)


# services/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import FoodCategory
from .forms import FoodCategoryForm

@login_required
def edit_food_category(request, category_id):
    category = get_object_or_404(FoodCategory, id=category_id)
    
    if request.method == 'POST':
        form = FoodCategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, 'Catégorie mise à jour avec succès!')
            return redirect('services:food_categories')
    else:
        form = FoodCategoryForm(instance=category)
    
    return render(request, 'services/edit_food_category.html', {
        'form': form,
        'category': category
    })

@login_required
def delete_food_category(request, category_id):
    category = get_object_or_404(FoodCategory, id=category_id)
    
    if request.method == 'POST':
        # Vérifier s'il y a des articles associés
        if category.menuitem_set.exists():
            messages.error(request, 'Impossible de supprimer cette catégorie car des articles y sont associés.')
        else:
            category.delete()
            messages.success(request, 'Catégorie supprimée avec succès!')
        
        return redirect('services:food_categories')
    
    return render(request, 'services/delete_food_category.html', {
        'category': category
    })

from django.http import JsonResponse
import json

def delete_menu_item_ajax(request):
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        try:
            data = json.loads(request.body)
            item_id = data.get('item_id')
            item = MenuItem.objects.get(id=item_id)
            item_name = item.name
            item.delete()
            
            return JsonResponse({
                'success': True,
                'message': f'Plat "{item_name}" supprimé avec succès'
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            })
        
@staff_member_required
def housekeeping_dashboard(request):
    """Tableau de bord du ménage"""
    today = timezone.now().date()
    
    stats = {
        'total_tasks': HousekeepingTask.objects.count(),
        'pending': HousekeepingTask.objects.filter(status='pending').count(),
        'in_progress': HousekeepingTask.objects.filter(status='in_progress').count(),
        'completed_today': HousekeepingTask.objects.filter(
            completed_at__date=today
        ).count(),
        'urgent': HousekeepingTask.objects.filter(priority='urgent').count(),
    }
    
    context = {
        'stats': stats,
        'urgent_tasks': HousekeepingTask.objects.filter(priority='urgent')[:5],
        'recent_tasks': HousekeepingTask.objects.order_by('-created_at')[:10],
        'page_title': 'Tableau de Bord Ménage'
    }
    return render(request, 'services/housekeeping/dashboard.html', context)

@staff_member_required
def housekeeping_task_list(request):
    """Liste de toutes les tâches"""
    tasks = HousekeepingTask.objects.all()
    return render(request, 'services/housekeeping/task_list.html', {'tasks': tasks})


#=========================================================================================
# services/views.py - AJOUTEZ CES VUES POUR LE CLIENT

# ===== VUES CLIENT =====
@login_required
def restaurant_service(request):
    """Page du service restaurant pour les clients"""
    categories = FoodCategory.objects.filter(available=True).prefetch_related('menuitem_set')
    
    context = {
        'categories': categories,
        'service_type': 'Restaurant',
        'description': 'Commandez vos plats directement dans votre chambre'
    }
    return render(request, 'services/client/restaurant.html', context)

@login_required
def spa_service(request):
    """Page du service spa pour les clients"""
    spa_services = ServiceCategory.objects.filter(name__icontains='spa') | ServiceCategory.objects.filter(name__icontains='bien-être')
    
    context = {
        'spa_services': spa_services,
        'service_type': 'Spa & Bien-être',
        'description': 'Détente et relaxation dans notre espace bien-être'
    }
    return render(request, 'services/client/spa.html', context)

@login_required
def pool_service(request):
    """Page du service piscine pour les clients"""
    context = {
        'service_type': 'Piscine',
        'description': 'Accès illimité à notre piscine chauffée'
    }
    return render(request, 'services/client/pool.html', context)

def wifi_service(request):
    context = {
        'title': 'Wi-Fi Premium',
        'active_service': 'wifi',
        'connected': True  # ou False selon le statut réel
    }
    return render(request, 'services/client/wifi.html', context)

@login_required
def fitness_service(request):
    # Données simulées pour les équipements
    cardio_equipment = [
        {'name': 'Tapis de course', 'available': True, 'status': 'Disponible'},
        {'name': 'Vélo elliptique', 'available': True, 'status': 'Disponible'},
        {'name': 'Vélo stationnaire', 'available': False, 'status': 'Maintenance'},
        {'name': 'Rameur', 'available': True, 'status': 'Disponible'},
        {'name': 'Stepper', 'available': True, 'status': 'Disponible'},
    ]
    
    strength_equipment = [
        {'name': 'Haltères (1-25kg)', 'available': True, 'status': 'Disponible'},
        {'name': 'Barres et poids libres', 'available': True, 'status': 'Disponible'},
        {'name': 'Machine à pectoraux', 'available': True, 'status': 'Disponible'},
        {'name': 'Presse à cuisses', 'available': False, 'status': 'Occupé'},
        {'name': 'Machine à dos', 'available': True, 'status': 'Disponible'},
    ]
    
    functional_equipment = [
        {'name': 'Kettlebells', 'available': True, 'status': 'Disponible'},
        {'name': 'Médicine balls', 'available': True, 'status': 'Disponible'},
        {'name': 'TRX', 'available': True, 'status': 'Disponible'},
        {'name': 'Cordes à sauter', 'available': True, 'status': 'Disponible'},
    ]
    
    stretching_equipment = [
        {'name': 'Tapis de yoga', 'available': True, 'status': 'Disponible'},
        {'name': 'Ballons de stabilité', 'available': True, 'status': 'Disponible'},
        {'name': 'Rouleaux de massage', 'available': True, 'status': 'Disponible'},
    ]
    
    # Cours collectifs
    group_classes = [
        {
            'name': 'Yoga Matinal',
            'icon': 'fa-spa',
            'duration': 60,
            'time': '07:00 - 08:00',
            'days': 'Lun, Mer, Ven',
            'coach': 'Sophie M.',
            'available_spots': 3,
            'max_spots': 15
        },
        {
            'name': 'HIIT Training',
            'icon': 'fa-fire',
            'duration': 45,
            'time': '18:00 - 18:45',
            'days': 'Mar, Jeu',
            'coach': 'Marc D.',
            'available_spots': 8,
            'max_spots': 12
        },
        {
            'name': 'Pilates',
            'icon': 'fa-leaf',
            'duration': 50,
            'time': '17:00 - 17:50',
            'days': 'Lun, Jeu',
            'coach': 'Emma L.',
            'available_spots': 0,
            'max_spots': 10
        },
        {
            'name': 'Cycling',
            'icon': 'fa-bicycle',
            'duration': 45,
            'time': '19:00 - 19:45',
            'days': 'Mar, Ven',
            'coach': 'Thomas R.',
            'available_spots': 5,
            'max_spots': 8
        }
    ]
    
    context = {
        'title': 'Fitness Center',
        'active_service': 'fitness',
        'cardio_equipment': cardio_equipment,
        'strength_equipment': strength_equipment,
        'functional_equipment': functional_equipment,
        'stretching_equipment': stretching_equipment,
        'group_classes': group_classes,
        'today': datetime.now().strftime('%Y-%m-%d')
    }
    return render(request, 'services/client/fitness.html', context)

@login_required
def request_service(request):
    """Formulaire de demande de service pour les clients"""
    service_categories = ServiceCategory.objects.all()
    
    if request.method == 'POST':
        room_number = request.POST.get('room_number')
        service_type_id = request.POST.get('service_type')
        description = request.POST.get('description')
        special_instructions = request.POST.get('special_instructions', '')
        priority = request.POST.get('priority', 'medium')
        estimated_duration = request.POST.get('estimated_duration', 30)
        
        service_type = get_object_or_404(ServiceCategory, id=service_type_id)
        
        # Créer la demande de service
        service_request = RoomServiceRequest(
            room_number=room_number,
            guest_name=request.user.get_full_name() or request.user.username,
            guest_phone=getattr(request.user, 'phone', ''),
            service_type=service_type,
            description=description,
            special_instructions=special_instructions,
            priority=priority,
            estimated_duration=estimated_duration,
            guest=request.user
        )
        service_request.save()
        
        messages.success(request, f'Votre demande de service "{service_type.name}" a été envoyée avec succès!')
        return redirect('services:my_service_requests')
    
    # Pré-remplir les informations utilisateur
    user_room = getattr(request.user, 'room_number', '')
    user_full_name = request.user.get_full_name() or request.user.username
    user_phone = getattr(request.user, 'phone', '')
    
    context = {
        'title': 'Demander un Service',
        'active_service': 'request_service',
        'service_categories': service_categories,
        'user_room': user_room,
        'user_full_name': user_full_name,
        'user_phone': user_phone,
    }
    return render(request, 'services/client/request_service.html', context)


@login_required
def room_service_menu(request):
    """Menu du room service pour les clients"""
    categories = FoodCategory.objects.filter(available=True).prefetch_related(
        'menuitem_set'
    ).filter(menuitem__available=True).distinct()
    
    context = {
        'categories': categories,
    }
    return render(request, 'services/client/room_service_menu.html', context)

@login_required
def room_service_cart(request):
    """Panier du room service pour les clients"""
    cart = request.session.get('room_service_cart', {})
    cart_items = []
    total = 0
    
    for item_id, item_data in cart.items():
        try:
            menu_item = MenuItem.objects.get(id=item_id)
            quantity = item_data['quantity']
            subtotal = menu_item.price * quantity
            total += subtotal
            
            cart_items.append({
                'menu_item': menu_item,
                'quantity': quantity,
                'subtotal': subtotal,
                'special_instructions': item_data.get('special_instructions', '')
            })
        except MenuItem.DoesNotExist:
            continue
    
    context = {
        'cart_items': cart_items,
        'total': total,
    }
    return render(request, 'services/client/room_service_cart.html', context)

@login_required
def room_service_order(request):
    """Passer une commande room service pour les clients"""
    cart = request.session.get('room_service_cart', {})
    
    if not cart:
        messages.error(request, 'Votre panier est vide')
        return redirect('services:room_service_menu')
    
    if request.method == 'POST':
        room_number = request.POST.get('room_number')
        special_requests = request.POST.get('special_requests', '')
        payment_method = request.POST.get('payment_method', 'room_charge')
        
        # Créer la commande
        order = RoomServiceOrder(
            room_number=room_number,
            guest_name=request.user.get_full_name() or request.user.username,
            guest_phone=getattr(request.user, 'phone', ''),
            special_requests=special_requests,
            payment_method=payment_method,
            guest=request.user
        )
        order.save()
        
        # Ajouter les articles de la commande
        total_amount = 0
        for item_id, item_data in cart.items():
            try:
                menu_item = MenuItem.objects.get(id=item_id)
                quantity = item_data['quantity']
                subtotal = menu_item.price * quantity
                total_amount += subtotal
                
                OrderItem.objects.create(
                    order=order,
                    menu_item=menu_item,
                    quantity=quantity,
                    special_instructions=item_data.get('special_instructions', ''),
                    unit_price=menu_item.price
                )
            except MenuItem.DoesNotExist:
                continue
        
        order.total_amount = total_amount
        order.save()
        
        # Vider le panier
        request.session['room_service_cart'] = {}
        request.session.modified = True
        
        messages.success(request, f'Votre commande #{order.order_number} a été passée avec succès!')
        return redirect('services:my_service_requests')
    
    # Calculer le total pour l'affichage
    total = 0
    for item_id, item_data in cart.items():
        try:
            menu_item = MenuItem.objects.get(id=item_id)
            total += menu_item.price * item_data['quantity']
        except MenuItem.DoesNotExist:
            continue
    
    context = {
        'total': total,
    }
    return render(request, 'services/client/room_service_order.html', context)

@login_required
def my_service_requests(request):
    """Afficher les demandes de service de l'utilisateur connecté"""
    # Filtrer par le nom du guest (utilisation de get_full_name() ou username)
    user_full_name = request.user.get_full_name() or request.user.username
    
    service_requests = RoomServiceRequest.objects.filter(
        guest_name=user_full_name
    ).order_by('-created_at')
    
    context = {
        'title': 'Mes Demandes de Service',
        'active_service': 'my_requests',
        'service_requests': service_requests
    }
    return render(request, 'services/client/my_service_requests.html', context)

# services/views.py
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import ensure_csrf_cookie
from .models import MenuItem
import json

@login_required
@require_POST
@ensure_csrf_cookie
def add_to_cart(request):
    """Ajouter un article au panier - VERSION TESTÉE"""
    print("=== VUE ADD_TO_CART APPELÉE ===")
    
    try:
        # Debug: afficher toutes les données reçues
        print("POST data:", dict(request.POST))
        print("Headers:", dict(request.headers))
        
        item_id = request.POST.get('item_id')
        quantity = int(request.POST.get('quantity', 1))
        special_instructions = request.POST.get('special_instructions', '')
        
        if not item_id:
            return JsonResponse({
                'success': False, 
                'error': 'ID d\'article manquant'
            }, status=400)
        
        # Récupérer l'article
        try:
            menu_item = MenuItem.objects.get(id=item_id, available=True)
        except MenuItem.DoesNotExist:
            return JsonResponse({
                'success': False, 
                'error': 'Article non trouvé'
            }, status=404)
        
        # Initialiser le panier
        cart = request.session.get('room_service_cart', {})
        print("Panier avant:", cart)
        
        # Structure des données
        if item_id in cart:
            cart[item_id]['quantity'] += quantity
            message = f'Quantité mise à jour pour {menu_item.name}'
        else:
            cart[item_id] = {
                'name': menu_item.name,
                'price': str(menu_item.price),
                'quantity': quantity,
                'special_instructions': special_instructions,
                'image': menu_item.image.url if menu_item.image else ''
            }
            message = f'{menu_item.name} ajouté au panier'
        
        # Sauvegarder
        request.session['room_service_cart'] = cart
        request.session.modified = True
        
        # Calculer le total
        cart_count = sum(item['quantity'] for item in cart.values())
        
        print("Panier après:", cart)
        print("Total articles:", cart_count)
        print("=== VUE TERMINÉE ===")
        
        return JsonResponse({
            'success': True,
            'cart_count': cart_count,
            'message': message
        })
        
    except Exception as e:
        print("ERREUR:", str(e))
        return JsonResponse({
            'success': False, 
            'error': f'Erreur: {str(e)}'
        }, status=500)
    
    # services/views.py
def test_modal(request):
    """Vue pour tester le modal"""
    return render(request, 'services/test_modal.html')


# services/views.py
def restaurant_simple(request):
    """Version avec données factices pour tester"""
    # Données factices pour tester le modal
    fake_categories = [
        {
            'name': 'Entrées',
            'menuitem_set': {
                'all': [
                    {
                        'id': 1,
                        'name': 'Salade Test',
                        'description': 'Une délicieuse salade',
                        'price': 1500,
                        'image': None
                    },
                    {
                        'id': 2, 
                        'name': 'Soupe Test',
                        'description': 'Soupe du jour',
                        'price': 1200,
                        'image': None
                    }
                ]
            }
        }
    ]
    
    context = {
        'service_type': 'Restaurant',
        'description': 'Commandez vos plats préférés', 
        'categories': fake_categories
    }
    return render(request, 'services/client/restaurant_simple.html', context)

#=========================================================
# services/views.py
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST
from django.utils import timezone
from .models import SpaService, SpaBooking

def spa_service(request):
    """Page principale du service Spa"""
    spa_services = SpaService.objects.filter(available=True)
    
    # Grouper les services par type
    services_by_type = {}
    for service in spa_services:
        if service.service_type not in services_by_type:
            services_by_type[service.service_type] = []
        services_by_type[service.service_type].append(service)
    
    # Date d'aujourd'hui pour le template
    today = timezone.now().date()
    
    context = {
        'service_type': 'Spa & Bien-être',
        'description': 'Détente et relaxation dans notre espace bien-être',
        'services_by_type': services_by_type,
        'today': today,
    }
    return render(request, 'services/client/spa_service.html', context)

@login_required
@require_POST
def book_spa_service(request):
    """Réserver un service Spa (AJAX)"""
    try:
        service_id = request.POST.get('service_id')
        booking_date = request.POST.get('booking_date')
        booking_time = request.POST.get('booking_time')
        special_requests = request.POST.get('special_requests', '')
        
        service = SpaService.objects.get(id=service_id, available=True)
        
        # Créer la réservation
        booking = SpaBooking(
            user=request.user,
            service=service,
            booking_date=booking_date,
            booking_time=booking_time,
            duration=service.duration,
            total_price=service.price,
            special_requests=special_requests
        )
        booking.save()
        
        return JsonResponse({
            'success': True,
            'message': f'Réservation confirmée pour {service.name} le {booking_date} à {booking_time}',
            'booking_id': booking.id
        })
        
    except SpaService.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Service non disponible'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'Erreur: {str(e)}'
        })

@login_required
def my_spa_bookings(request):
    """Voir mes réservations Spa"""
    bookings = SpaBooking.objects.filter(user=request.user).order_by('-booking_date', '-booking_time')
    
    context = {
        'bookings': bookings,
        'service_type': 'Spa & Bien-être',
        'description': 'Mes réservations de spa'
    }
    return render(request, 'services/client/my_spa_bookings.html', context)


# services/views.py
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from .models import SpaService

@login_required
def spa_service_list(request):
    """Affiche la liste des services spa disponibles"""
    # Récupérer tous les services spa actifs
    spa_services = SpaService.objects.filter(available=True).order_by('service_type', 'price')
    
    # Grouper les services par type
    services_by_type = {}
    for service in spa_services:
        service_type = service.service_type
        if service_type not in services_by_type:
            services_by_type[service_type] = []
        services_by_type[service_type].append(service)
    
    context = {
        'services_by_type': services_by_type,
        'today': timezone.now().date(),
    }
    return render(request, 'services/client/spa_service.html', context)

# services/views.py
def pool_service(request):
    context = {
        'title': 'Piscine',
        'active_service': 'pool'
    }
    return render(request, 'services/client/pool.html', context)