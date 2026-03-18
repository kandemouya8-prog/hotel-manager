from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.db.models import Q
from .models import RoomType, Room
from .forms import RoomTypeForm, RoomForm, RoomSearchForm
from .filters import RoomFilter

# Ajoutez temporairement dans rooms/views.py
from django.contrib.auth.decorators import user_passes_test
from django.http import JsonResponse

from .utils import get_available_rooms, validate_dates, calculate_stay_price

def is_staff(user):
    return user.is_authenticated and user.user_type in ['reception', 'management']

# rooms/views.py
from django.shortcuts import render
from django.utils import timezone
from django.contrib import messages
from django.db.models import Q
from .models import RoomType, Room
from .forms import RoomSearchForm
from .filters import RoomFilter
from django.contrib import messages
from django.utils import timezone
from datetime import datetime
from .utils import get_available_rooms  # Importez votre fonction utilitaire
from django.core.exceptions import ValidationError

def room_list(request):
    form = RoomSearchForm(request.GET or None)
    
    # Dates par défaut
    today = timezone.now().date()
    default_check_in = today
    default_check_out = today + timezone.timedelta(days=1)
    
    # Initialisation
    check_in = default_check_in
    check_out = default_check_out
    search_performed = False
    selected_room_type_id = request.GET.get('room_type')
    
    # Paramètres de filtre
    room_type_filter = None
    guests_filter = None
    
    # Traitement du formulaire
    if form.is_valid():
        room_type_filter = form.cleaned_data.get('room_type')
        guests_filter = form.cleaned_data.get('guests')
        check_in_str = request.GET.get('check_in')
        check_out_str = request.GET.get('check_out')
        
        # Traitement des dates
        if check_in_str and check_out_str:
            try:
                check_in = datetime.strptime(check_in_str, '%Y-%m-%d').date()
                check_out = datetime.strptime(check_out_str, '%Y-%m-%d').date()
                search_performed = True
                
                # Validation des dates
                if check_in < today:
                    messages.error(request, "❌ La date d'arrivée ne peut pas être dans le passé.")
                    check_in = today
                if check_out <= check_in:
                    messages.error(request, "❌ La date de départ doit être après la date d'arrivée.")
                    check_out = check_in + timezone.timedelta(days=1)
                if (check_out - check_in).days > 30:
                    messages.error(request, "❌ La durée maximum du séjour est de 30 jours.")
                    check_out = check_in + timezone.timedelta(days=30)
                
            except ValueError:
                messages.error(request, "❌ Format de date invalide.")
    
    # CORRECTION : Utiliser votre fonction get_available_rooms avec tous les filtres
    try:
        available_rooms = get_available_rooms(
            check_in=check_in,
            check_out=check_out,
            room_type=room_type_filter,
            capacity=guests_filter
        )
    except ValidationError as e:
        messages.error(request, f"❌ {e}")
        available_rooms = Room.objects.filter(status='available', is_active=True)
    
    # Appliquer les filtres d'équipements
    room_filter = RoomFilter(request.GET, queryset=available_rooms)
    
    # Préparer les données pour le template par type de chambre
    final_room_types = []
    
    # Récupérer les types de chambres qui ont des chambres disponibles
    room_types_with_rooms = RoomType.objects.filter(
        is_available=True,
        rooms__in=room_filter.qs
    ).distinct()
    
    for room_type in room_types_with_rooms:
        filtered_rooms = room_filter.qs.filter(room_type=room_type)
        
        if filtered_rooms.exists():
            final_room_types.append({
                'type': room_type,
                'rooms': filtered_rooms
            })
    
    # Trier : type sélectionné en premier
    if selected_room_type_id:
        final_room_types.sort(key=lambda x: x['type'].id != int(selected_room_type_id))
    
    context = {
        'room_types': final_room_types,
        'form': form,
        'filter': room_filter,
        'check_in': check_in.isoformat(),
        'check_out': check_out.isoformat(),
        'today': today.isoformat(),
        'search_performed': search_performed,
        'selected_room_type': selected_room_type_id
    }
    return render(request, 'rooms/room_list.html', context)


# Dans rooms/views.py
def room_detail(request, pk):
    room = get_object_or_404(Room, pk=pk, is_active=True)
    
    # Dates pour le template
    today = timezone.now().date()
    tomorrow = today + timezone.timedelta(days=1)
    
    context = {
        'room': room,
        'today': today.isoformat(),
        'tomorrow': tomorrow.isoformat(),
    }
    return render(request, 'rooms/room_detail.html', context)

def roomtype_list(request):
    """Liste des types de chambres"""
    room_types = RoomType.objects.filter(is_available=True)
    context = {'room_types': room_types}
    return render(request, 'rooms/roomtype_list.html', context)

def roomtype_detail(request, pk):
    """Détail d'un type de chambre"""
    room_type = get_object_or_404(RoomType, pk=pk, is_available=True)
    rooms = Room.objects.filter(room_type=room_type, is_active=True)
    context = {
        'room_type': room_type,
        'rooms': rooms,
        'equipments': room_type.get_equipments()
    }
    return render(request, 'rooms/roomtype_detail.html', context)

# Vues staff seulement
@user_passes_test(is_staff)
def room_create(request):
    """Créer une nouvelle chambre"""
    if request.method == 'POST':
        form = RoomForm(request.POST, request.FILES)
        if form.is_valid():
            room = form.save()
            messages.success(request, _('Chambre créée avec succès !'))
            return redirect('rooms:room_detail', pk=room.pk)
    else:
        form = RoomForm()
    
    context = {'form': form, 'title': _('Créer une chambre')}
    return render(request, 'rooms/room_form.html', context)

@user_passes_test(is_staff)
def room_edit(request, pk):
    """Modifier une chambre"""
    room = get_object_or_404(Room, pk=pk)
    
    if request.method == 'POST':
        form = RoomForm(request.POST, request.FILES, instance=room)
        if form.is_valid():
            form.save()
            messages.success(request, _('Chambre modifiée avec succès !'))
            return redirect('rooms:room_detail', pk=room.pk)
    else:
        form = RoomForm(instance=room)
    
    context = {'form': form, 'title': _('Modifier la chambre'), 'room': room}
    return render(request, 'rooms/room_form.html', context)

from django.db.models import Count, Q
from collections import defaultdict

@user_passes_test(is_staff)
def room_dashboard(request):
    """Tableau de bord de gestion des chambres - Groupé par type"""
    
    # Récupérer tous les types de chambres avec des statistiques
    room_types = RoomType.objects.annotate(
        total_rooms=Count('rooms'),
        available_rooms=Count('rooms', filter=Q(rooms__status='available')),
        occupied_rooms=Count('rooms', filter=Q(rooms__status='occupied')),
        cleaning_rooms=Count('rooms', filter=Q(rooms__status='cleaning')),
        maintenance_rooms=Count('rooms', filter=Q(rooms__status='maintenance'))
    ).order_by('name')
    
    # Récupérer toutes les chambres avec les relations nécessaires
    rooms = Room.objects.select_related('room_type').prefetch_related('equipments').order_by('room_type', 'number')
    
    # Grouper les chambres par type pour l'affichage
    rooms_by_type = defaultdict(list)
    for room in rooms:
        rooms_by_type[room.room_type].append(room)
    
    # Statistiques globales
    total_rooms = rooms.count()
    available_rooms = rooms.filter(status='available').count()
    occupied_rooms = rooms.filter(status='occupied').count()
    maintenance_rooms = rooms.filter(status='maintenance').count()
    cleaning_rooms = rooms.filter(status='cleaning').count()
    
    # Pourcentage d'occupation
    occupancy_rate = (occupied_rooms / total_rooms * 100) if total_rooms > 0 else 0
    
    context = {
        'rooms_by_type': dict(rooms_by_type),
        'room_types': room_types,
        'total_rooms': total_rooms,
        'available_rooms': available_rooms,
        'occupied_rooms': occupied_rooms,
        'maintenance_rooms': maintenance_rooms,
        'cleaning_rooms': cleaning_rooms,
        'occupancy_rate': round(occupancy_rate, 1),
        'total_room_types': room_types.count(),
    }
    
    return render(request, 'rooms/room_dashboard.html', context)

@user_passes_test(lambda u: u.user_type in ['reception', 'management'])
def debug_test(request):
    return JsonResponse({
        'user': request.user.username,
        'user_type': request.user.user_type,
        'is_staff': request.user.is_staff,
        'is_authenticated': request.user.is_authenticated,
        'has_perm': request.user.has_perm('rooms.add_room')
    })


from django.shortcuts import render
from django.views.generic import TemplateView
from .models import Room, RoomType

class HomeView(TemplateView):
    template_name = 'rooms/home.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Chambres disponibles
        context['available_rooms'] = Room.objects.filter(
            status='available', 
            is_active=True
        )[:50]  # Limiter à 50 chambres
        
        # Statistiques pour affichage
        context['total_rooms'] = Room.objects.filter(is_active=True).count()
        context['available_count'] = Room.objects.filter(status='available', is_active=True).count()
        
        return context
    
#=======================================================================================================

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Q, Count
from .models import Room, RoomType
from .forms import RoomForm, RoomTypeForm

def is_staff_user(user):
    """Vérifie si l'utilisateur fait partie du staff"""
    return user.is_authenticated and (user.is_staff or user.is_superuser)

# =============================================================================
# VUES ADMINISTRATION - CHAMBRES
# =============================================================================

@login_required
@user_passes_test(is_staff_user)
def room_dashboard(request):
    """Tableau de bord administration des chambres"""
    rooms = Room.objects.all().select_related('room_type').order_by('floor', 'number')
    room_types = RoomType.objects.all().annotate(room_count=Count('rooms'))
    
    # Statistiques détaillées
    stats = {
        'total_rooms': rooms.count(),
        'available_rooms': rooms.filter(status='available').count(),
        'occupied_rooms': rooms.filter(status='occupied').count(),
        'maintenance_rooms': rooms.filter(status='maintenance').count(),
        'cleaning_rooms': rooms.filter(status='cleaning').count(),
        'active_rooms': rooms.filter(is_active=True).count(),
        'inactive_rooms': rooms.filter(is_active=False).count(),
    }
    
    # Chambres nécessitant attention
    rooms_needing_attention = rooms.filter(
        Q(status='maintenance') | Q(status='cleaning')
    )[:10]
    
    # Réservations actuelles pour les chambres occupées
    from reservations.models import Reservation
    today = timezone.now().date()
    current_reservations = Reservation.objects.filter(
        status='checked_in',
        check_out__gte=today
    ).select_related('room', 'client')[:10]
    
    context = {
        'rooms': rooms,
        'room_types': room_types,
        'stats': stats,
        'rooms_needing_attention': rooms_needing_attention,
        'current_reservations': current_reservations,
        'active_tab': 'rooms'
    }
    return render(request, 'rooms/admin/room_dashboard.html', context)

@login_required
@user_passes_test(is_staff_user)
def room_create(request):
    """Créer une nouvelle chambre"""
    if request.method == 'POST':
        form = RoomForm(request.POST, request.FILES)
        if form.is_valid():
            room = form.save()
            messages.success(request, f'✅ Chambre {room.number} créée avec succès !')
            return redirect('rooms:room_admin_detail', pk=room.pk)
        else:
            messages.error(request, '❌ Veuillez corriger les erreurs ci-dessous.')
    else:
        form = RoomForm()
    
    context = {
        'form': form,
        'title': 'Créer une nouvelle chambre',
        'action_url': 'rooms:room_create'
    }
    return render(request, 'rooms/admin/room_form.html', context)

@login_required
@user_passes_test(is_staff_user)
def room_edit(request, pk):
    """Modifier une chambre existante"""
    room = get_object_or_404(Room, pk=pk)
    
    if request.method == 'POST':
        form = RoomForm(request.POST, request.FILES, instance=room)
        if form.is_valid():
            room = form.save()
            messages.success(request, f'✅ Chambre {room.number} modifiée avec succès !')
            return redirect('rooms:room_admin_detail', pk=room.pk)
        else:
            messages.error(request, '❌ Veuillez corriger les erreurs ci-dessous.')
    else:
        form = RoomForm(instance=room)
    
    context = {
        'form': form,
        'title': f'Modifier la chambre {room.number}',
        'room': room,
        'action_url': 'rooms:room_edit'
    }
    return render(request, 'rooms/admin/room_form.html', context)

@login_required
@user_passes_test(is_staff_user)
def room_admin_detail(request, pk):
    """Détail d'une chambre pour l'administration"""
    room = get_object_or_404(Room, pk=pk)
    
    # Réservations associées
    from reservations.models import Reservation
    reservations = Reservation.objects.filter(room=room).select_related('client').order_by('-check_in')[:10]
    
    # Historique des statuts (simplifié)
    status_history = [
        {'date': room.created_at, 'status': 'Création', 'notes': 'Chambre créée'}
    ]
    
    context = {
        'room': room,
        'reservations': reservations,
        'status_history': status_history,
        'today': timezone.now().date()
    }
    return render(request, 'rooms/admin/room_detail.html', context)

@login_required
@user_passes_test(is_staff_user)
def room_delete(request, pk):
    """Supprimer une chambre"""
    room = get_object_or_404(Room, pk=pk)
    
    if request.method == 'POST':
        room_number = room.number
        room.delete()
        messages.success(request, f'✅ Chambre {room_number} supprimée avec succès !')
        return redirect('rooms:room_dashboard')
    
    context = {'room': room}
    return render(request, 'rooms/admin/room_confirm_delete.html', context)

@login_required
@user_passes_test(is_staff_user)
def room_update_status(request, pk):
    """Mettre à jour le statut d'une chambre via AJAX"""
    room = get_object_or_404(Room, pk=pk)
    
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        new_status = request.POST.get('status')
        
        if new_status in dict(Room.STATUT_CHAMBRE).keys():
            room.status = new_status
            room.save()
            
            return JsonResponse({
                'success': True,
                'message': f'Statut de la chambre {room.number} mis à jour',
                'new_status': room.get_status_display(),
                'status_class': room.status
            })
        
        return JsonResponse({'success': False, 'error': 'Statut invalide'})
    
    return JsonResponse({'success': False, 'error': 'Méthode non autorisée'})

# =============================================================================
# VUES ADMINISTRATION - TYPES DE CHAMBRES
# =============================================================================

@login_required
@user_passes_test(is_staff_user)
def roomtype_admin_list(request):
    """Liste des types de chambres pour l'administration"""
    room_types = RoomType.objects.all().annotate(
        room_count=Count('rooms'),
        available_rooms_count=Count('rooms', filter=Q(rooms__status='available')),
        occupied_rooms_count=Count('rooms', filter=Q(rooms__status='occupied'))
    ).order_by('name')
    
    context = {
        'room_types': room_types,
        'active_tab': 'room_types'
    }
    return render(request, 'rooms/admin/roomtype_list.html', context)

@login_required
@user_passes_test(is_staff_user)
def roomtype_create(request):
    """Créer un nouveau type de chambre"""
    if request.method == 'POST':
        form = RoomTypeForm(request.POST, request.FILES)
        if form.is_valid():
            room_type = form.save()
            messages.success(request, f'✅ Type de chambre "{room_type.name}" créé avec succès !')
            return redirect('rooms:roomtype_admin_list')
        else:
            messages.error(request, '❌ Veuillez corriger les erreurs ci-dessous.')
    else:
        form = RoomTypeForm()
    
    context = {
        'form': form,
        'title': 'Créer un nouveau type de chambre',
        'action_url': 'rooms:roomtype_create'
    }
    return render(request, 'rooms/admin/roomtype_form.html', context)

@login_required
@user_passes_test(is_staff_user)
def roomtype_edit(request, pk):
    """Modifier un type de chambre existant"""
    room_type = get_object_or_404(RoomType, pk=pk)
    
    if request.method == 'POST':
        form = RoomTypeForm(request.POST, request.FILES, instance=room_type)
        if form.is_valid():
            room_type = form.save()
            messages.success(request, f'✅ Type de chambre "{room_type.name}" modifié avec succès !')
            return redirect('rooms:roomtype_admin_list')
        else:
            messages.error(request, '❌ Veuillez corriger les erreurs ci-dessous.')
    else:
        form = RoomTypeForm(instance=room_type)
    
    context = {
        'form': form,
        'title': f'Modifier le type de chambre "{room_type.name}"',
        'room_type': room_type,
        'action_url': 'rooms:roomtype_edit'
    }
    return render(request, 'rooms/admin/roomtype_form.html', context)

@login_required
@user_passes_test(is_staff_user)
def roomtype_delete(request, pk):
    """Supprimer un type de chambre"""
    room_type = get_object_or_404(RoomType, pk=pk)
    
    # Vérifier s'il y a des chambres associées
    if room_type.rooms.exists():
        messages.error(request, '❌ Impossible de supprimer ce type de chambre : des chambres y sont associées.')
        return redirect('rooms:roomtype_admin_list')
    
    if request.method == 'POST':
        room_type_name = room_type.name
        room_type.delete()
        messages.success(request, f'✅ Type de chambre "{room_type_name}" supprimé avec succès !')
        return redirect('rooms:roomtype_admin_list')
    
    context = {'room_type': room_type}
    return render(request, 'rooms/admin/roomtype_confirm_delete.html', context)


#====================================================================================================

