from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.db.models import Q
from django.http import JsonResponse
from .models import Reservation
from .forms import ReservationForm, ReservationSearchForm, ReservationStatusForm, StaffReservationForm
from .utils import get_available_rooms, calculate_total_price
import datetime

from rooms.utils import get_available_rooms, check_room_availability
from .utils import check_and_update_reservation_statuses, update_reservation_statuses

from datetime import date, datetime, timedelta
from django.utils import timezone
from django.db.models import Q, Sum, Count
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import Reservation
from .forms import ReservationForm


def is_staff(user):
    return user.is_authenticated and user.user_type in ['reception', 'management']

def is_client(user):
    return user.is_authenticated and user.user_type == 'client'

# Vues publiques
def reservation_search(request):
    """
    Recherche de chambres disponibles - Version corrigée
    """
    from rooms.models import Room, RoomType
    from django.utils import timezone
    from django.contrib import messages
    from django.db.models import Q
    from .models import Reservation
    
    room_types = RoomType.objects.filter(is_available=True)
    available_rooms = Room.objects.none()  # Empty queryset par défaut
    
    # Dates par défaut
    today = timezone.now().date()
    tomorrow = today + timezone.timedelta(days=1)
    
    # Récupérer les paramètres
    check_in_str = request.GET.get('check_in')
    check_out_str = request.GET.get('check_out')
    guests = request.GET.get('guests', '2')
    room_type_id = request.GET.get('room_type')
    
    search_performed = False
    
    if check_in_str and check_out_str:
        search_performed = True
        try:
            # Conversion des dates
            check_in = timezone.datetime.strptime(check_in_str, '%Y-%m-%d').date()
            check_out = timezone.datetime.strptime(check_out_str, '%Y-%m-%d').date()
            
            # Validation des dates
            if check_in < today:
                messages.error(request, "❌ La date d'arrivée ne peut pas être dans le passé.")
            elif check_in >= check_out:
                messages.error(request, "❌ La date de départ doit être après la date d'arrivée.")
            elif (check_out - check_in).days > 30:
                messages.error(request, "❌ La durée maximum du séjour est de 30 jours.")
            else:
                # Chercher les chambres disponibles
                available_rooms = Room.objects.filter(
                    status='available',
                    is_active=True,
                    room_type__capacity__gte=int(guests)
                )
                
                # Exclure les chambres avec réservations conflictuelles
                conflicting_ids = Reservation.objects.filter(
                    Q(status='confirmed') | Q(status='checked_in'),
                    Q(check_in__lt=check_out) & Q(check_out__gt=check_in)
                ).values_list('room_id', flat=True)
                
                available_rooms = available_rooms.exclude(id__in=conflicting_ids)
                
                # Filtre par type de chambre
                if room_type_id:
                    available_rooms = available_rooms.filter(room_type_id=room_type_id)
                    
                messages.success(request, f"✅ {available_rooms.count()} chambre(s) disponible(s) pour vos dates.")
                
        except ValueError:
            messages.error(request, "❌ Format de date invalide.")
    
    context = {
        'available_rooms': available_rooms,
        'room_types': room_types,
        'today': today.isoformat(),
        'tomorrow': tomorrow.isoformat(),
        'search_performed': search_performed
    }
    return render(request, 'reservations/reservation_search.html', context)

#========================================================================================================================================================================
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from .models import Reservation
from .forms import ReservationForm
from rooms.models import Room
from .utils import calculate_total_price  # Importez votre fonction utilitaire

def is_client(user):
    return user.is_authenticated and user.user_type == 'client'

@login_required
@user_passes_test(is_client)
def reservation_create(request, room_id):
    """
    Création d'une réservation par un client
    """
    room = get_object_or_404(Room, id=room_id, is_active=True)
    
    # Récupérer les paramètres depuis GET ou POST
    check_in = request.POST.get('check_in') or request.GET.get('check_in')
    check_out = request.POST.get('check_out') or request.GET.get('check_out')
    guests = request.POST.get('number_of_guests') or request.GET.get('guests', 1)
    
    if request.method == 'POST':
        form = ReservationForm(request.POST)
        if form.is_valid():
            try:
                reservation = form.save(commit=False)
                reservation.client = request.user
                reservation.room = room
                reservation.status = 'pending'
                
                # Convertir les dates strings en objets date
                check_in_date = datetime.strptime(check_in, '%Y-%m-%d').date()
                check_out_date = datetime.strptime(check_out, '%Y-%m-%d').date()
                
                # Calculer le prix total
                total_price = calculate_total_price(room, check_in_date, check_out_date)
                reservation.total_price = total_price
                reservation.check_in = check_in_date
                reservation.check_out = check_out_date
                reservation.number_of_guests = int(guests)
                
                reservation.save()
                
                messages.success(request, _('Réservation créée avec succès ! En attente de confirmation.'))
                return redirect('reservations:reservation_confirmation', reservation_id=reservation.id)
                
            except Exception as e:
                messages.error(request, f"Erreur lors de la création: {str(e)}")
                print(f"Erreur: {str(e)}")  # Pour le débogage
    else:
        # Pré-remplir le formulaire
        initial = {
            'special_requests': ''
        }
        form = ReservationForm(initial=initial)
    
    context = {
        'form': form,
        'room': room,
        'check_in': check_in,
        'check_out': check_out,
        'guests': guests,
        'total_price': calculate_total_price(room, check_in, check_out) if check_in and check_out else 0
    }
    return render(request, 'reservations/reservation_form.html', context)


#==========================================================================================================================================================================

# Vues clients
@login_required
@user_passes_test(is_client)
def my_reservations(request):
    """
    Liste des réservations du client connecté
    """
    reservations = Reservation.objects.filter(client=request.user).order_by('-created_at')
    context = {'reservations': reservations}
    return render(request, 'reservations/my_reservations.html', context)

@login_required
@user_passes_test(is_client)
def reservation_create(request, room_id):
    """
    Création d'une réservation par un client
    """
    from rooms.models import Room
    room = get_object_or_404(Room, id=room_id, is_active=True)
    
    if request.method == 'POST':
        form = ReservationForm(request.POST)
        if form.is_valid():
            reservation = form.save(commit=False)
            reservation.client = request.user
            reservation.room = room
            reservation.status = 'pending'
            reservation.save()
            
            messages.success(request, _('Réservation créée avec succès ! En attente de confirmation.'))
            return redirect('reservations:reservation_confirmation', reservation_id=reservation.id)
    else:
        form = ReservationForm(initial={'room': room})
    
    # Calcul du prix
    check_in = request.GET.get('check_in')
    check_out = request.GET.get('check_out')
    total_price = calculate_total_price(room, check_in, check_out) if check_in and check_out else 0
    
    context = {
        'form': form,
        'room': room,
        'total_price': total_price,
        'check_in': check_in,
        'check_out': check_out
    }
    return render(request, 'reservations/reservation_form.html', context)

@login_required
@user_passes_test(is_client)
def reservation_detail(request, reservation_id):
    """
    Détail d'une réservation client
    """
    reservation = get_object_or_404(Reservation, id=reservation_id, client=request.user)
    context = {'reservation': reservation}
    return render(request, 'reservations/reservation_detail.html', context)

@login_required
@user_passes_test(is_client)
def reservation_cancel(request, reservation_id):
    """
    Annulation d'une réservation par le client
    """
    reservation = get_object_or_404(Reservation, id=reservation_id, client=request.user)
    
    if not reservation.can_be_cancelled:
        messages.error(request, _("Cette réservation ne peut pas être annulée."))
        return redirect('reservations:my_reservations')
    
    if request.method == 'POST':
        reservation.status = 'cancelled'
        reservation.save()
        messages.success(request, _('Réservation annulée avec succès.'))
        return redirect('reservations:my_reservations')
    
    context = {'reservation': reservation}
    return render(request, 'reservations/reservation_cancel.html', context)

def reservation_confirmation(request, reservation_id):
    """
    Page de confirmation de réservation
    """
    reservation = get_object_or_404(Reservation, id=reservation_id)
    context = {'reservation': reservation}
    return render(request, 'reservations/reservation_confirmation.html', context)

# Vues staff
@login_required
@user_passes_test(is_staff)
def reservation_dashboard(request):
    """
    Tableau de bord des réservations pour le personnel
    """
    today = timezone.now().date()
    
    # Statistiques
    stats = {
        'total': Reservation.objects.count(),
        'pending': Reservation.objects.filter(status='pending').count(),
        'confirmed': Reservation.objects.filter(status='confirmed').count(),
        'checked_in': Reservation.objects.filter(status='checked_in').count(),
        'today_arrivals': Reservation.objects.filter(check_in=today, status='confirmed').count(),
        'today_departures': Reservation.objects.filter(check_out=today).filter(Q(status='confirmed') | Q(status='checked_in')).count(),
    }
    
    # Réservations à venir
    upcoming_reservations = Reservation.objects.filter(
        check_in__gte=today,
        status__in=['pending', 'confirmed']
    ).order_by('check_in')[:10]
    
    # Réservations du jour
    today_reservations = Reservation.objects.filter(
        Q(check_in=today) | Q(check_out=today),
        status__in=['confirmed', 'checked_in']
    )
    
    context = {
        'stats': stats,
        'upcoming_reservations': upcoming_reservations,
        'today_reservations': today_reservations,
        'today': today
    }
    return render(request, 'reservations/reservation_dashboard.html', context)

import csv
import xlwt
from django.http import HttpResponse
from django.utils import timezone
from django.template.loader import render_to_string
from weasyprint import HTML
import tempfile
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.core.paginator import Paginator

@login_required
@user_passes_test(is_staff)
def reservation_list(request):
    """Liste des réservations avec exports et gestion des statuts"""
    # Mise à jour manuelle des statuts avant d'afficher
    update_reservation_statuses()
    
    reservations = Reservation.objects.all().select_related('client', 'room', 'room__room_type')
    
    # Filtrage par statut
    status_filter = request.GET.get('status')
    if status_filter:
        reservations = reservations.filter(status=status_filter)
    
    # Filtrage par date d'arrivée
    check_in_filter = request.GET.get('check_in')
    if check_in_filter:
        reservations = reservations.filter(check_in=check_in_filter)
    
    # Filtrage par date de départ
    check_out_filter = request.GET.get('check_out')
    if check_out_filter:
        reservations = reservations.filter(check_out=check_out_filter)
    
    # Gestion des exports
    export_format = request.GET.get('export')
    if export_format:
        return export_reservations(reservations, export_format)
    
    # Trier par date de création (les plus récentes d'abord)
    reservations = reservations.order_by('-created_at')
    
    # Pagination
    paginator = Paginator(reservations, 25)  # 25 réservations par page
    page_number = request.GET.get('page')
    reservations_page = paginator.get_page(page_number)
    
    # Statistiques pour les badges
    reservation_stats = {
        'pending': reservations.filter(status='pending').count(),
        'confirmed': reservations.filter(status='confirmed').count(),
        'checked_in': reservations.filter(status='checked_in').count(),
        'checked_out': reservations.filter(status='checked_out').count(),
        'cancelled': reservations.filter(status='cancelled').count(),
        'today_arrivals': reservations.filter(check_in=timezone.now().date()).count(),
    }
    
    context = {
        'reservations': reservations_page,
        'status_filter': status_filter,
        'reservation_stats': reservation_stats,
    }
    return render(request, 'reservations/reservation_list.html', context)

def export_reservations(reservations, format_type):
    """Exporte les réservations dans le format spécifié"""
    if format_type == 'csv':
        return export_reservations_csv(reservations)
    elif format_type == 'excel':
        return export_reservations_excel(reservations)
    elif format_type == 'pdf':
        return export_reservations_pdf(reservations)
    else:
        return HttpResponse("Format non supporté")

def export_reservations_csv(reservations):
    """Exporte les réservations en format CSV"""
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="reservations_{timezone.now().strftime("%Y%m%d_%H%M")}.csv"'
    
    response.write('\ufeff')  # BOM pour Excel
    writer = csv.writer(response, delimiter=';')
    
    # En-têtes
    writer.writerow([
        'ID Réservation', 'Client', 'Email', 'Téléphone', 'Chambre', 
        'Type Chambre', 'Date Arrivée', 'Date Départ', 'Nuits', 
        'Prix/Nuit', 'Montant Total', 'Statut', 'Date Création'
    ])
    
    # Données avec gestion robuste des attributs
    for reservation in reservations:
        try:
            # Gestion du prix avec fallbacks
            try:
                price_per_night = reservation.room.room_type.price_per_night
            except AttributeError:
                try:
                    price_per_night = reservation.room.price_per_night
                except AttributeError:
                    price_per_night = reservation.room.room_type.price  # Autre nom possible
        except AttributeError:
            price_per_night = "N/A"
        
        # Gestion du montant total
        try:
            total_amount = reservation.calculated_total
        except AttributeError:
            total_amount = "N/A"
        
        writer.writerow([
            reservation.id,
            reservation.client.get_full_name(),
            reservation.client.email,
            reservation.client.phone_number,
            f"Chambre {reservation.room.number}",
            reservation.room.room_type.name,
            reservation.check_in.strftime("%d/%m/%Y"),
            reservation.check_out.strftime("%d/%m/%Y"),
            getattr(reservation, 'nights_count', 'N/A'),
            str(price_per_night),
            str(total_amount),
            reservation.get_status_display(),
            reservation.created_at.strftime("%d/%m/%Y %H:%M")
        ])
    
    return response

def export_reservations_excel(reservations):
    response = HttpResponse(content_type='application/ms-excel')
    response['Content-Disposition'] = 'attachment; filename="reservations.xls"'
    
    wb = xlwt.Workbook(encoding='utf-8')
    ws = wb.add_sheet('Réservations')
    
    # Correct style definition using colour_index
    header_style = xlwt.easyxf(
        'font: bold on, colour_index white;'
        'pattern: pattern solid, fore_colour blue;'
        'alignment: horizontal center;'
    )
    
    # Write headers with style
    headers = ['ID', 'Client', 'Chambre', 'Statut']
    for col, header in enumerate(headers):
        ws.write(0, col, header, header_style)
    
    # Write data
    for row, reservation in enumerate(reservations, 1):
        ws.write(row, 0, reservation.id)
        ws.write(row, 1, reservation.client.get_full_name())
        ws.write(row, 2, f"Chambre {reservation.room.number}")
        ws.write(row, 3, reservation.get_status_display())
    
    wb.save(response)
    return response

def export_reservations_pdf(reservations):
    """Export PDF des réservations"""
    html_string = render_to_string('reservations/export_pdf.html', {
        'reservations': reservations,
        'export_date': timezone.now(),
        'total_count': reservations.count(),
        'total_revenue': sum(r.calculated_total for r in reservations if hasattr(r, 'calculated_total') and r.calculated_total)
    })
    
    # Créer un fichier HTML temporaire
    with tempfile.NamedTemporaryFile(suffix='.html', delete=False, mode='w', encoding='utf-8') as html_file:
        html_file.write(html_string)
        html_file_path = html_file.name
    
    try:
        # Générer le PDF :cite[1]
        html = HTML(filename=html_file_path)
        pdf_file = html.write_pdf()
    finally:
        # Nettoyer le fichier temporaire
        import os
        os.unlink(html_file_path)
    
    response = HttpResponse(pdf_file, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="reservations_{timezone.now().strftime("%Y%m%d_%H%M")}.pdf"'
    
    return response

def update_reservation_statuses():
    """Fonction utilitaire pour mettre à jour les statuts"""
    from django.utils import timezone
    today = timezone.now().date()
    
    # Check-in automatique
    Reservation.objects.filter(
        status='confirmed',
        check_in__lte=today
    ).update(status='checked_in')
    
    # Check-out automatique  
    Reservation.objects.filter(
        status='checked_in',
        check_out__lt=today
    ).update(status='checked_out')

# Vues pour les actions de réservation
@login_required
@user_passes_test(is_staff)
def reservation_confirm(request, reservation_id):
    """Confirmer une réservation"""
    reservation = get_object_or_404(Reservation, id=reservation_id)
    if request.method == 'POST':
        reservation.status = 'confirmed'
        reservation.save()
        messages.success(request, f'Réservation #{reservation.id} confirmée avec succès.')
    return redirect('reservations:reservation_list')

@login_required
@user_passes_test(is_staff)
def reservation_cancel(request, reservation_id):
    """Annuler une réservation"""
    reservation = get_object_or_404(Reservation, id=reservation_id)
    if request.method == 'POST':
        reservation.status = 'cancelled'
        reservation.save()
        messages.success(request, f'Réservation #{reservation.id} annulée.')
    return redirect('reservations:reservation_list')

@login_required
@user_passes_test(is_staff)
def reservation_checkin(request, reservation_id):
    """Check-in manuel"""
    reservation = get_object_or_404(Reservation, id=reservation_id)
    if request.method == 'POST':
        reservation.status = 'checked_in'
        reservation.save()
        messages.success(request, f'Check-in effectué pour la réservation #{reservation.id}.')
    return redirect('reservations:reservation_list')

@login_required
@user_passes_test(is_staff)
def reservation_checkout(request, reservation_id):
    """Check-out manuel"""
    reservation = get_object_or_404(Reservation, id=reservation_id)
    if request.method == 'POST':
        reservation.status = 'checked_out'
        reservation.save()
        messages.success(request, f'Check-out effectué pour la réservation #{reservation.id}.')
    return redirect('reservations:reservation_list')


# Vérifier si l'utilisateur est réceptionniste
def is_reception(user):
    return user.is_authenticated and user.user_type == 'reception'

@login_required
@user_passes_test(is_reception)
def reservation_create_reception(request):
    """Créer une réservation depuis l'interface réception"""
    if request.method == 'POST':
        form = ReservationForm(request.POST)
        if form.is_valid():
            reservation = form.save(commit=False)
            reservation.created_by = request.user
            reservation.save()
            messages.success(request, f'Réservation créée avec succès pour {reservation.client.get_full_name()}')
            return redirect('reservations:reservation_list_reception')
    else:
        form = ReservationForm()
    
    context = {
        'form': form,
        'title': 'Nouvelle Réservation - Réception'
    }
    return render(request, 'reservations/reservation_create_reception.html', context)

@login_required
@user_passes_test(is_reception)
def reservation_list_reception(request):
    """Liste des réservations pour la réception"""
    reservations = Reservation.objects.all().order_by('-created_at')
    
    # Filtres possibles
    status_filter = request.GET.get('status')
    if status_filter:
        reservations = reservations.filter(status=status_filter)
    
    context = {
        'reservations': reservations,
        'title': 'Gestion des Réservations - Réception'
    }
    return render(request, 'reservations/reservation_list_reception.html', context)





#=======================================================================================================
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from datetime import datetime
from accounts.models import CustomUser
from rooms.models import Room

@login_required
def reservation_edit(request, reservation_id):
    """Modifier une réservation - VERSION CORRIGÉE"""
    reservation = get_object_or_404(Reservation, id=reservation_id)
    
    # Vérifier les permissions
    if not request.user.is_staff:
        messages.error(request, "Vous n'avez pas la permission de modifier cette réservation.")
        return redirect('accounts:dashboard')
    
    # Préparer les données pour le template
    clients = CustomUser.objects.filter(is_staff=False, is_superuser=False)
    available_rooms = Room.objects.filter(is_active=True)
    
    if request.method == 'POST':
        try:
            # Récupérer les données du formulaire
            client_id = request.POST.get('client')
            room_id = request.POST.get('room')
            check_in_str = request.POST.get('check_in')
            check_out_str = request.POST.get('check_out')
            adults = request.POST.get('adults')
            children = request.POST.get('children')
            status = request.POST.get('status')
            special_requests = request.POST.get('special_requests')
            
            # Convertir les dates en objets date
            check_in = datetime.strptime(check_in_str, '%Y-%m-%d').date() if check_in_str else None
            check_out = datetime.strptime(check_out_str, '%Y-%m-%d').date() if check_out_str else None
            
            # Validation des dates
            if check_in and check_out and check_out <= check_in:
                messages.error(request, "La date de départ doit être après la date d'arrivée.")
                return render(request, 'reservations/reservation_edit.html', {
                    'reservation': reservation,
                    'clients': clients,
                    'available_rooms': available_rooms,
                    'today': timezone.now().date(),
                })
            
            # Mettre à jour la réservation
            reservation.client = CustomUser.objects.get(id=client_id)
            reservation.room = Room.objects.get(id=room_id)
            reservation.check_in = check_in
            reservation.check_out = check_out
            reservation.adults = int(adults)
            reservation.children = int(children) if children else 0
            reservation.status = status
            reservation.special_requests = special_requests
            
            # Calculer le prix total CORRECTEMENT
            if check_in and check_out and reservation.room:
                num_nights = (check_out - check_in).days
                if num_nights <= 0:
                    num_nights = 1
                
                # Utiliser le prix depuis RoomType
                room_price = reservation.room.room_type.price
                reservation.total_price = num_nights * room_price
            
            reservation.save()
            
            messages.success(request, f'Réservation #{reservation.id} modifiée avec succès.')
            return redirect('reservations:reservation_detail_staff', reservation_id=reservation.id)
            
        except Exception as e:
            messages.error(request, f'Erreur lors de la modification : {str(e)}')
    
    context = {
        'reservation': reservation,
        'clients': clients,
        'available_rooms': available_rooms,
        'today': timezone.now().date(),
    }
    
    return render(request, 'reservations/reservation_edit.html', context)

#==========================================================================================================

@login_required
@user_passes_test(is_staff)
def reservation_detail_staff(request, reservation_id):
    """
    Détail d'une réservation pour le personnel
    """
    check_and_update_reservation_statuses(request)
    reservation = get_object_or_404(Reservation, id=reservation_id)
    context = {'reservation': reservation}
    return render(request, 'reservations/reservation_detail_staff.html', context)

# API endpoints
@login_required
def check_availability_api(request):
    """
    API pour vérifier la disponibilité d'une chambre
    """
    room_id = request.GET.get('room_id')
    check_in = request.GET.get('check_in')
    check_out = request.GET.get('check_out')
    
    if not all([room_id, check_in, check_out]):
        return JsonResponse({'error': 'Paramètres manquants'}, status=400)
    
    from rooms.models import Room
    room = get_object_or_404(Room, id=room_id)
    
    is_available = check_room_availability(room, check_in, check_out)
    
    return JsonResponse({
        'available': is_available,
        'room': room.number,
        'room_type': room.room_type.name
    })

#================================================
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from .models import Reservation

def handle_reservation_action(request, reservation, success_message, error_message, success_status):
    """Fonction utilitaire pour gérer les actions de réservation"""
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.content_type == 'application/json':
        # Requête AJAX - retourner JSON
        try:
            reservation.status = success_status
            if success_status == 'checked_in':
                reservation.checked_in_at = timezone.now()
            elif success_status == 'checked_out':
                reservation.checked_out_at = timezone.now()
            reservation.save()
            
            return JsonResponse({
                'success': True,
                'message': success_message,
                'reservation_id': reservation.id,
                'new_status': reservation.status,
                'status_display': reservation.get_status_display()
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'{error_message}: {str(e)}'
            }, status=400)
    else:
        # Requête normale - utiliser messages et rediriger
        try:
            reservation.status = success_status
            if success_status == 'checked_in':
                reservation.checked_in_at = timezone.now()
            elif success_status == 'checked_out':
                reservation.checked_out_at = timezone.now()
            reservation.save()
            messages.success(request, success_message)
        except Exception as e:
            messages.error(request, f'{error_message}: {str(e)}')
        
        return redirect('reservations:reservation_detail_staff', reservation_id=reservation.id)

@login_required
@require_http_methods(["POST"])
def reservation_confirm(request, reservation_id):
    """Confirmer une réservation"""
    reservation = get_object_or_404(Reservation, id=reservation_id)
    
    if reservation.status == 'pending':
        return handle_reservation_action(
            request, 
            reservation,
            f'Réservation #{reservation.id} confirmée avec succès.',
            'Cette réservation ne peut pas être confirmée',
            'confirmed'
        )
    else:
        error_msg = 'Cette réservation ne peut pas être confirmée.'
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': error_msg}, status=400)
        else:
            messages.error(request, error_msg)
            return redirect('reservations:reservation_detail_staff', reservation_id=reservation.id)

@login_required
@require_http_methods(["POST"])
def reservation_checkin(request, reservation_id):
    """Check-in d'un client"""
    reservation = get_object_or_404(Reservation, id=reservation_id)
    
    if reservation.status == 'confirmed':
        return handle_reservation_action(
            request, 
            reservation,
            f'Check-in effectué pour la réservation #{reservation.id}.',
            'Check-in impossible',
            'checked_in'
        )
    else:
        error_msg = 'Check-in impossible. Réservation non confirmée.'
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': error_msg}, status=400)
        else:
            messages.error(request, error_msg)
            return redirect('reservations:reservation_detail_staff', reservation_id=reservation.id)

@login_required
@require_http_methods(["POST"])
def reservation_checkout(request, reservation_id):
    """Check-out d'un client"""
    reservation = get_object_or_404(Reservation, id=reservation_id)
    
    if reservation.status == 'checked_in':
        return handle_reservation_action(
            request, 
            reservation,
            f'Check-out effectué pour la réservation #{reservation.id}.',
            'Check-out impossible',
            'checked_out'
        )
    else:
        error_msg = 'Check-out impossible. Client non check-in.'
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': error_msg}, status=400)
        else:
            messages.error(request, error_msg)
            return redirect('reservations:reservation_detail_staff', reservation_id=reservation.id)

@login_required
@require_http_methods(["POST"])
def reservation_cancel(request, reservation_id):
    """Annuler une réservation"""
    reservation = get_object_or_404(Reservation, id=reservation_id)
    
    if reservation.status in ['pending', 'confirmed']:
        return handle_reservation_action(
            request, 
            reservation,
            f'Réservation #{reservation.id} annulée.',
            'Annulation impossible',
            'cancelled'
        )
    else:
        error_msg = 'Annulation impossible pour ce statut.'
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': error_msg}, status=400)
        else:
            messages.error(request, error_msg)
            return redirect('reservations:reservation_detail_staff', reservation_id=reservation.id)

@login_required
@require_http_methods(["POST"])
def reservation_delete(request, reservation_id):
    """Supprimer une réservation (seulement si annulée ou terminée)"""
    reservation = get_object_or_404(Reservation, id=reservation_id)
    
    if reservation.status in ['cancelled', 'checked_out']:
        reservation_id_str = str(reservation.id)
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            # Requête AJAX
            try:
                reservation.delete()
                return JsonResponse({
                    'success': True,
                    'message': f'Réservation #{reservation_id_str} supprimée définitivement.',
                    'deleted_id': reservation_id_str
                })
            except Exception as e:
                return JsonResponse({
                    'success': False,
                    'message': f'Erreur lors de la suppression: {str(e)}'
                }, status=400)
        else:
            # Requête normale
            reservation.delete()
            messages.info(request, f'Réservation #{reservation_id_str} supprimée définitivement.')
            return redirect('reservations:reservation_list')
    else:
        error_msg = 'Suppression impossible. La réservation doit être annulée ou terminée.'
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': error_msg}, status=400)
        else:
            messages.error(request, error_msg)
            return redirect('reservations:reservation_detail_staff', reservation_id=reservation.id)

#======================================================================================================
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render, redirect
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q
from .forms import ReservationAdminForm
from accounts.models import CustomUser
from rooms.models import Room
from .models import Reservation

@login_required
@user_passes_test(lambda u: u.is_staff)
def reservation_create_admin(request):
    """Vue pour créer une réservation en tant qu'administrateur"""
    
    # Récupération des clients (utilisateurs non-staff)
    clients = CustomUser.objects.filter(is_staff=False, is_active=True)
    
    # Récupération des chambres DISPONIBLES (non occupées)
    available_rooms = get_available_rooms()
    
    if request.method == 'POST':
        form = ReservationAdminForm(request.POST)
        if form.is_valid():
            reservation = form.save(commit=False)
            reservation.created_by = request.user
            reservation.save()
            messages.success(request, "Réservation créée avec succès !")
            return redirect('reservations:reservation_detail_staff', reservation_id=reservation.id)
    else:
        form = ReservationAdminForm()
    
    context = {
        'form': form,
        'clients': clients,
        'available_rooms': available_rooms,
    }
    
    return render(request, 'reservations/reservation_create_admin.html', context)

def get_available_rooms():
    """
    Retourne les chambres qui ne sont pas actuellement occupées
    (statuts 'checked_in' ou 'confirmed' pendant les dates actuelles)
    """
    # Chambres actives de base
    available_rooms = Room.objects.filter(is_active=True)
    
    # Exclure les chambres avec des réservations actives
    today = timezone.now().date()
    
    # Réservations actives (en séjour ou confirmées pour aujourd'hui/futur)
    active_reservations = Reservation.objects.filter(
        Q(status='checked_in') |  # En séjour actuellement
        Q(status='confirmed', check_in__lte=today, check_out__gt=today)  # Confirmées et en cours
    ).exclude(status__in=['checked_out', 'cancelled'])
    
    # Récupérer les IDs des chambres occupées
    occupied_room_ids = active_reservations.values_list('room_id', flat=True)
    
    # Exclure les chambres occupées
    available_rooms = available_rooms.exclude(id__in=occupied_room_ids)
    
    return available_rooms



from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import Reservation
#from ..accounts.views import is_reception_staff, reception_required
from accounts.views import is_reception_staff, reception_required

@login_required
@reception_required
def reservation_create_reception(request):
    """Création de réservation - Version Réception"""
    if request.method == 'POST':
        form = ReservationForm(request.POST)
        if form.is_valid():
            reservation = form.save(commit=False)
            # Logique spécifique réception
            reservation.save()
            messages.success(request, 'Réservation créée avec succès.')
            return redirect('reservations:reservation_list_reception')
    else:
        form = ReservationForm()
    
    context = {
        'form': form,
        'page_title': 'Nouvelle Réservation - Réception'
    }
    return render(request, 'reservations/reservation_create_reception.html', context)

@login_required
@reception_required
def reservation_list_reception(request):
    """Liste des réservations - Version Réception"""
    reservations = Reservation.objects.all().select_related('client', 'room', 'room__room_type')
    
    # Filtres spécifiques réception
    status = request.GET.get('status')
    if status:
        reservations = reservations.filter(status=status)
    
    arrival_today = request.GET.get('arrival_today')
    if arrival_today:
        from django.utils import timezone
        reservations = reservations.filter(check_in=timezone.now().date())
    
    context = {
        'reservations': reservations,
        'page_title': 'Liste des Réservations - Réception'
    }
    return render(request, 'reservations/reservation_list_reception.html', context)



from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import redirect



# Fonctions de permission
def is_reception_staff(user):
    """Vérifie si l'utilisateur est du personnel de réception"""
    return getattr(user, 'user_type', '') == 'reception'

def is_admin_user(user):
    """Vérifie si l'utilisateur a les droits d'administration"""
    return (user.is_staff or user.is_superuser or 
            getattr(user, 'user_type', '') in ['management', 'admin'])

def reception_or_admin_required(view_func):
    """Décorateur pour les vues accessibles à la réception et aux admins"""
    def _wrapped_view(request, *args, **kwargs):
        if not (is_reception_staff(request.user) or is_admin_user(request.user)):
            messages.error(request, "Accès non autorisé.")
            return redirect('accounts:dashboard')
        return view_func(request, *args, **kwargs)
    return _wrapped_view 

from django.utils import timezone
from datetime import datetime

@login_required
def reservation_create_reception(request):
    """Création de réservation - Version Réception avec gestion des dates"""
    # Récupérer les clients
    clients = CustomUser.objects.filter(user_type='client', is_active=True)
    
    # Récupérer TOUTES les chambres actives (le filtrage par date se fera en JavaScript)
    available_rooms = Room.objects.filter(
        is_active=True
    ).select_related('room_type').order_by('number')
    
    if request.method == 'POST':
        form = ReservationForm(request.POST)
        if form.is_valid():
            try:
                reservation = form.save()
                messages.success(request, 
                    f'Réservation #{reservation.id} créée avec succès pour {reservation.client.get_full_name()}!'
                )
                return redirect('reservations:reservation_list_reception')
            except Exception as e:
                messages.error(request, f'Erreur lors de la création: {str(e)}')
    else:
        form = ReservationForm()
        # Définir des dates par défaut
        today = timezone.now().date()
        tomorrow = today + timezone.timedelta(days=1)
        form.initial = {
            'check_in': today,
            'check_out': tomorrow
        }
    
    context = {
        'form': form,
        'clients': clients,
        'available_rooms': available_rooms,
        'today': timezone.now().date(),
        'page_title': 'Nouvelle Réservation - Réception'
    }
    return render(request, 'reservations/reservation_create_reception.html', context)


from django.utils import timezone

@login_required
def checkin_list(request):
    """Liste des arrivées du jour pour le check-in"""
    today = timezone.now().date()
    
    arrivals = Reservation.objects.filter(
        check_in=today,
        status__in=['confirmed', 'checked_in']
    ).select_related('client', 'room', 'room__room_type').order_by('check_in')
    
    checked_in_count = arrivals.filter(status='checked_in').count()
    pending_count = arrivals.filter(status='confirmed').count()
    
    context = {
        'arrivals': arrivals,
        'today': today,
        'checked_in_count': checked_in_count,
        'pending_count': pending_count,
        'page_title': 'Arrivées du jour - Check-in'
    }
    return render(request, 'reservations/checkin_list.html', context)

@login_required
def checkout_list(request):
    """Liste des départs du jour pour le check-out"""
    today = timezone.now().date()
    
    departures = Reservation.objects.filter(
        check_out=today,
        status__in=['checked_in']
    ).select_related('client', 'room', 'room__room_type').order_by('check_out')
    
    context = {
        'departures': departures,
        'today': today,
        'page_title': 'Départs du jour - Check-out'
    }
    return render(request, 'reservations/checkout_list.html', context)

@login_required
def checkin_reservation(request, pk):
    """Effectuer le check-in d'une réservation"""
    reservation = get_object_or_404(Reservation, pk=pk)
    
    if request.method == 'POST':
        reservation.status = 'checked_in'
        reservation.checked_in_at = timezone.now()
        reservation.save()
        
        # Mettre à jour le statut de la chambre
        reservation.room.status = 'occupied'
        reservation.room.save()
        
        return redirect('reservations:checkin_list')
    
    context = {
        'reservation': reservation,
        'page_title': f'Check-in - {reservation.client.get_full_name()}'
    }
    return render(request, 'reservations/checkin_confirm.html', context)

@login_required
def checkout_reservation(request, pk):
    """Effectuer le check-out d'une réservation"""
    reservation = get_object_or_404(Reservation, pk=pk)
    
    if request.method == 'POST':
        reservation.status = 'checked_out'
        reservation.checked_out_at = timezone.now()
        reservation.save()
        
        # Mettre à jour le statut de la chambre (à nettoyer)
        reservation.room.status = 'cleaning'
        reservation.room.save()
        
        return redirect('reservations:checkout_list')
    
    context = { 
        'reservation': reservation,
        'page_title': f'Check-out - {reservation.client.get_full_name()}'
    }
    return render(request, 'reservations/checkout_confirm.html', context)


@login_required
def reception_reservation_detail(request, pk):
    """
    Vue détaillée de réservation SPÉCIALISÉE pour le réceptionniste
    Focus sur les opérations quotidiennes et la gestion client
    """
    try:
        reservation = get_object_or_404(Reservation, pk=pk)
        
        # Vérification des droits réceptionniste
        if not (request.user.user_type == 'reception' or request.user.is_staff):
            messages.error(request, "Accès réservé au personnel de réception")
            return redirect('accounts:reception_dashboard')
        
        # Calcul des données spécifiques réception
        reception_data = calculate_reception_data(reservation)
        
        # Services en cours pour cette réservation
        current_services = RoomServiceRequest.objects.filter(
            room_number=reservation.room.number,
            status__in=['pending', 'in_progress']
        ).order_by('-created_at')[:5]
        
        # Paiements récents
        recent_payments = reservation.payments.all().order_by('-created_at')[:5]
        
        # Séjours similaires (même client)
        client_stays = Reservation.objects.filter(
            client=reservation.client
        ).exclude(id=reservation.id).order_by('-check_in')[:3]
        
        context = {
            'reservation': reservation,
            'title': f'Réservation #{reservation.id} - Réception',
            'current_services': current_services,
            'recent_payments': recent_payments,
            'client_stays': client_stays,
            **reception_data
        }
        
        return render(request, 'reservations/reception_reservation_detail.html', context)
        
    except Exception as e:
        print(f"Erreur détail réception: {e}")
        messages.error(request, "Erreur lors du chargement des détails de la réservation")
        return redirect('reservations:reception_reservation_list')

def calculate_reception_data(reservation):
    """Calcule les données spécifiques pour la réception"""
    try:
        # Données financières
        total_paid = reservation.payments.filter(status='completed').aggregate(
            total=Sum('amount')
        )['total'] or 0
        
        remaining_balance = max(0, reservation.total_amount - total_paid)
        
        # Statut de la chambre
        room_status = reservation.room.status
        room_cleaning_urgent = (room_status == 'cleaning' and 
                               reservation.status == 'checked_out')
        
        # Jours restants
        today = timezone.now().date()
        if reservation.status == 'checked_in':
            nights_remaining = (reservation.check_out - today).days
        else:
            nights_remaining = 0
        
        # Prochain check-in/check-out
        today_arrivals = Reservation.objects.filter(
            check_in=today, 
            status='confirmed'
        ).count()
        
        today_departures = Reservation.objects.filter(
            check_out=today,
            status='checked_in'
        ).count()
        
        return {
            'total_paid': total_paid,
            'remaining_balance': remaining_balance,
            'room_status': room_status,
            'room_cleaning_urgent': room_cleaning_urgent,
            'nights_remaining': nights_remaining,
            'today_arrivals': today_arrivals,
            'today_departures': today_departures,
        }
        
    except Exception as e:
        print(f"Erreur calcul données réception: {e}")
        return {
            'total_paid': 0,
            'remaining_balance': reservation.total_amount,
            'room_status': 'unknown',
            'room_cleaning_urgent': False,
            'nights_remaining': 0,
            'today_arrivals': 0,
            'today_departures': 0,
        }

@login_required
def reception_reservation_detail(request, pk):
    """
    Vue détaillée d'une réservation pour le réceptionniste
    """
    try:
        reservation = get_object_or_404(Reservation, pk=pk)
        
        # Vérification des droits réceptionniste
        if not (request.user.user_type == 'reception' or request.user.is_staff):
            messages.error(request, "Accès réservé au personnel de réception")
            return redirect('accounts:reception_dashboard')
        
        # Calcul des données financières
        total_paid = reservation.payments.filter(status='completed').aggregate(
            total=Sum('amount')
        )['total'] or 0
        
        remaining_balance = max(0, reservation.total_amount - total_paid)
        
        # Services en cours
        current_services = RoomServiceRequest.objects.filter(
            room_number=reservation.room.number,
            status__in=['pending', 'in_progress']
        ).order_by('-created_at')[:5]
        
        context = {
            'reservation': reservation,
            'title': f'Réservation #{reservation.id} - Réception',
            'total_paid': total_paid,
            'remaining_balance': remaining_balance,
            'current_services': current_services,
        }
        
        return render(request, 'reservations/reception_reservation_detail.html', context)
        
    except Exception as e:
        print(f"Erreur détail réception: {e}")
        messages.error(request, "Erreur lors du chargement des détails de la réservation")
        return redirect('reservations:reception_reservation_list')
@login_required
def reception_reservation_list(request):
    """
    Liste des réservations optimisée pour la réception
    """
    # Vérification des droits réceptionniste
    if not (request.user.user_type == 'reception' or request.user.is_staff):
        messages.error(request, "Accès réservé au personnel de réception")
        return redirect('accounts:reception_dashboard')
    
    today = timezone.now().date()
    
    # Filtres pour la réception
    arrivals_today = Reservation.objects.filter(
        check_in=today,
        status__in=['confirmed', 'checked_in']
    ).select_related('client', 'room', 'room__room_type').order_by('check_in')
    
    departures_today = Reservation.objects.filter(
        check_out=today,
        status__in=['checked_in', 'confirmed']
    ).select_related('client', 'room', 'room__room_type').order_by('check_out')
    
    current_stays = Reservation.objects.filter(
        status='checked_in'
    ).select_related('client', 'room', 'room__room_type').order_by('check_out')
    
    pending_reservations = Reservation.objects.filter(
        status='pending'
    ).select_related('client', 'room', 'room__room_type').order_by('-created_at')
    
    # Toutes les réservations pour l'onglet général
    all_reservations = Reservation.objects.all().select_related(
        'client', 'room', 'room__room_type'
    ).order_by('-created_at')
    
    context = {
        'title': 'Réservations - Réception',
        'arrivals_today': arrivals_today,
        'departures_today': departures_today,
        'current_stays': current_stays,
        'pending_reservations': pending_reservations,
        'all_reservations': all_reservations,
        'today': today,
    }
    
    return render(request, 'reservations/reservation_list_reception.html', context)


@login_required
def payment_create(request, reservation_id):
    """Créer un paiement pour une réservation"""
    reservation = get_object_or_404(Reservation, id=reservation_id)
    
    if request.method == 'POST':
        # Traitement du formulaire de paiement
        # ... votre logique de création de paiement ...
        
        messages.success(request, 'Paiement créé avec succès!')
        return redirect('hotel_payments:payment_list')
    
    context = {
        'reservation': reservation,
        'title': 'Créer un Paiement'
    }
    return render(request, 'payments/payment_form.html', context)

@login_required
@user_passes_test(lambda u: u.user_type == 'reception' or u.is_staff)
def add_reception_note(request, pk):
    reservation = get_object_or_404(Reservation, pk=pk)
    
    if request.method == 'POST':
        reception_notes = request.POST.get('reception_notes', '')
        reservation.reception_notes = reception_notes
        reservation.save()
        
        messages.success(request, 'Notes de réception enregistrées avec succès!')
    
    return redirect('reservations:reservation_detail_staff', pk=reservation.id)
