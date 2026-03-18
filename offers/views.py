from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q, Count, Sum, F, ExpressionWrapper, DecimalField, Avg
from django.http import JsonResponse, HttpResponseForbidden
from django.core.paginator import Paginator
from django.views.decorators.http import require_http_methods
from django.db import transaction
from django.core.exceptions import PermissionDenied, ValidationError
from django.views.decorators.csrf import csrf_protect
from django.core.cache import cache
from django.db.models.functions import TruncMonth, TruncDay, TruncDate
from .models import Offer, OfferReservation
from .forms import OfferForm, OfferReservationForm, OfferSearchForm
import decimal
from datetime import timedelta, datetime
import json

def is_admin(user):
    """Vérifie si l'utilisateur est admin/staff"""
    return user.is_staff or user.is_superuser

def is_client(user):
    """Vérifie si l'utilisateur est un client (non staff)"""
    return user.is_authenticated and not (user.is_staff or user.is_superuser)

def clear_dashboard_cache():
    """Efface le cache du dashboard"""
    today = timezone.now().date()
    cache_key = f"admin_dashboard_stats_{today}"
    cache.delete(cache_key)
    
    for i in range(1, 7):
        previous_day = today - timedelta(days=i)
        previous_key = f"admin_dashboard_stats_{previous_day}"
        cache.delete(previous_key)

def clear_visitor_cache():
    """Efface le cache des offres visiteurs"""
    today = timezone.now().date()
    cache_key = f"visitor_offers_{today}"
    cache.delete(cache_key)

# ============================================================================
# VUES POUR L'ADMINISTRATION
# ============================================================================

@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    """
    Dashboard principal de l'administration - VERSION CORRIGÉE
    """
    today = timezone.now().date()
    
    # Statistiques principales avec cache
    cache_key = f"admin_dashboard_stats_{today}"
    stats = cache.get(cache_key)
    
    if not stats:
        stats = {
            'total_offers': Offer.objects.count(),
            'active_offers': Offer.objects.filter(
                status='active', 
                start_date__lte=today, 
                end_date__gte=today
            ).count(),
            'expired_offers': Offer.objects.filter(end_date__lt=today).count(),
            'upcoming_offers': Offer.objects.filter(start_date__gt=today).count(),
            'total_reservations': OfferReservation.objects.count(),
            'pending_reservations': OfferReservation.objects.filter(status='pending').count(),
            'confirmed_reservations': OfferReservation.objects.filter(status='confirmed').count(),
            'cancelled_reservations': OfferReservation.objects.filter(status='cancelled').count(),
            'total_revenue': OfferReservation.objects.aggregate(
                total=Sum('final_price')
            )['total'] or decimal.Decimal('0.00'),
            'total_savings': OfferReservation.objects.aggregate(
                total=Sum('discount_amount')
            )['total'] or decimal.Decimal('0.00'),
        }
        cache.set(cache_key, stats, 300)
    
    # Offres les plus populaires
    popular_offers = Offer.objects.annotate(
        reservation_count=Count('reservations')
    ).order_by('-reservation_count')[:5]
    
    # Réservations récentes
    recent_reservations = OfferReservation.objects.select_related(
        'offer', 'client'
    ).order_by('-created_at')[:10]
    
    # Statistiques des 7 derniers jours pour les diagrammes - CORRECTION
    seven_days_ago = today - timedelta(days=6)  # 7 jours incluant aujourd'hui
    
    # Réservations par jour (pour le diagramme de performance)
    daily_reservations = OfferReservation.objects.filter(
        created_at__date__gte=seven_days_ago,
        created_at__date__lte=today
    ).annotate(
        date=TruncDate('created_at')
    ).values('date').annotate(
        count=Count('id')
    ).order_by('date')
    
    # Préparer les données pour le graphique - CORRECTION
    dates = []
    counts = []
    
    # Créer une liste complète des 7 derniers jours
    for i in range(7):
        current_date = today - timedelta(days=6-i)
        date_str = current_date.strftime('%d/%m')
        dates.append(date_str)
        
        # Trouver le nombre de réservations pour cette date
        count = 0
        for day in daily_reservations:
            if day['date'] == current_date:
                count = day['count']
                break
        counts.append(count)
    
    # Statistiques de statut pour le diagramme circulaire
    status_stats = {
        'pending': OfferReservation.objects.filter(status='pending').count(),
        'confirmed': OfferReservation.objects.filter(status='confirmed').count(),
        'cancelled': OfferReservation.objects.filter(status='cancelled').count(),
        'completed': OfferReservation.objects.filter(status='completed').count(),
    }
    
    context = {
        'stats': stats,
        'popular_offers': popular_offers,
        'recent_reservations': recent_reservations,
        'chart_data': {
            'dates': dates,
            'counts': counts,
        },
        'status_stats': status_stats,
        'today': today,
    }
    return render(request, 'offers/admin/dashboard.html', context)

@login_required
@user_passes_test(is_admin)
def admin_offer_list(request):
    """
    Liste toutes les offres pour l'administration avec pagination et recherche
    """
    offers_list = Offer.objects.all().select_related('created_by').order_by('-priority', '-created_at')
    
    # Recherche
    search_query = request.GET.get('search', '')
    if search_query:
        offers_list = offers_list.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    # Filtrage par statut
    status_filter = request.GET.get('status', '')
    if status_filter:
        offers_list = offers_list.filter(status=status_filter)
    
    # Filtrage par type d'offre
    offer_type_filter = request.GET.get('offer_type', '')
    if offer_type_filter:
        offers_list = offers_list.filter(offer_type=offer_type_filter)
    
    # Filtrage par période
    period_filter = request.GET.get('period', '')
    today = timezone.now().date()
    if period_filter == 'active':
        offers_list = offers_list.filter(status='active', start_date__lte=today, end_date__gte=today)
    elif period_filter == 'expired':
        offers_list = offers_list.filter(end_date__lt=today)
    elif period_filter == 'upcoming':
        offers_list = offers_list.filter(start_date__gt=today)
    
    # Pagination
    paginator = Paginator(offers_list, 12)
    page_number = request.GET.get('page')
    offers = paginator.get_page(page_number)
    
    # Statistiques
    stats = {
        'total': Offer.objects.count(),
        'active': Offer.objects.filter(status='active', start_date__lte=today, end_date__gte=today).count(),
        'expired': Offer.objects.filter(end_date__lt=today).count(),
        'upcoming': Offer.objects.filter(start_date__gt=today).count(),
    }
    
    context = {
        'offers': offers,
        'search_query': search_query,
        'status_filter': status_filter,
        'offer_type_filter': offer_type_filter,
        'period_filter': period_filter,
        'status_choices': Offer.STATUS_CHOICES,
        'offer_type_choices': Offer.OFFER_TYPE_CHOICES,
        'stats': stats,
        'today': today,
    }
    return render(request, 'offers/admin/offer_list.html', context)

@login_required
@user_passes_test(is_admin)
@csrf_protect
def admin_offer_create(request):
    """
    Création d'une nouvelle offre avec validation avancée
    """
    if request.method == 'POST':
        form = OfferForm(request.POST, request.FILES)
        
        if form.is_valid():
            try:
                with transaction.atomic():
                    offer = form.save(commit=False)
                    offer.created_by = request.user
                    
                    # Validation supplémentaire des dates
                    if offer.start_date >= offer.end_date:
                        messages.error(request, 
                            '❌ La date de fin doit être postérieure à la date de début.',
                            extra_tags='danger'
                        )
                        return render(request, 'offers/admin/offer_form.html', {
                            'form': form, 
                            'title': 'Créer une offre',
                            'submit_label': 'Créer l\'offre',
                            'submit_icon': 'plus'
                        })
                    
                    offer.save()
                    
                    # Invalider le cache des statistiques
                    clear_dashboard_cache()
                    clear_visitor_cache()
                    
                    messages.success(request, 
                        f'✅ Offre "{offer.title}" créée avec succès!',
                        extra_tags='success'
                    )
                    return redirect('offers:dashboard_offer_list')
                    
            except Exception as e:
                messages.error(request, 
                    f'❌ Erreur lors de la création: {str(e)}',
                    extra_tags='danger'
                )
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'❌ {field}: {error}', extra_tags='danger')
    else:
        form = OfferForm()
    
    return render(request, 'offers/admin/offer_form.html', {
        'form': form, 
        'title': 'Créer une offre',
        'submit_label': 'Créer l\'offre',
        'submit_icon': 'plus'
    })

@login_required
@user_passes_test(is_admin)
@csrf_protect
def admin_offer_edit(request, pk):
    """
    Modification d'une offre existante avec validation
    """
    offer = get_object_or_404(Offer, pk=pk)
    
    if request.method == 'POST':
        form = OfferForm(request.POST, request.FILES, instance=offer)
        if form.is_valid():
            try:
                with transaction.atomic():
                    if form.cleaned_data['start_date'] >= form.cleaned_data['end_date']:
                        messages.error(request, 
                            '❌ La date de fin doit être postérieure à la date de début.',
                            extra_tags='danger'
                        )
                        return render(request, 'offers/admin/offer_form.html', {
                            'form': form, 
                            'title': f'Modifier "{offer.title}"',
                            'offer': offer,
                            'submit_label': 'Enregistrer les modifications',
                            'submit_icon': 'save'
                        })
                    
                    form.save()
                    
                    clear_dashboard_cache()
                    clear_visitor_cache()
                    
                    messages.success(request, 
                        f'✅ Offre "{offer.title}" modifiée avec succès!',
                        extra_tags='success'
                    )
                    return redirect('offers:dashboard_offer_list')
                    
            except Exception as e:
                messages.error(request, 
                    f'❌ Erreur lors de la modification: {str(e)}',
                    extra_tags='danger'
                )
        else:
            messages.error(request, 
                '❌ Veuillez corriger les erreurs ci-dessous.',
                extra_tags='danger'
            )
    else:
        form = OfferForm(instance=offer)
    
    return render(request, 'offers/admin/offer_form.html', {
        'form': form, 
        'title': f'Modifier "{offer.title}"',
        'offer': offer,
        'submit_label': 'Enregistrer les modifications',
        'submit_icon': 'save'
    })

@login_required
@user_passes_test(is_admin)
@csrf_protect
def admin_offer_delete(request, pk):
    """
    Suppression d'une offre avec confirmation et validation
    """
    offer = get_object_or_404(Offer, pk=pk)
    
    reservation_count = offer.reservations.count()
    
    if request.method == 'POST':
        try:
            with transaction.atomic():
                offer_title = offer.title
                
                if reservation_count > 0:
                    messages.error(request, 
                        f'❌ Impossible de supprimer cette offre car {reservation_count} réservation(s) y sont associées.',
                        extra_tags='danger'
                    )
                    return redirect('offers:dashboard_offer_list')
                
                offer.delete()
                
                clear_dashboard_cache()
                clear_visitor_cache()
                
                messages.success(request, 
                    f'✅ Offre "{offer_title}" supprimée avec succès!',
                    extra_tags='success'
                )
                return redirect('offers:dashboard_offer_list')
                
        except Exception as e:
            messages.error(request, 
                f'❌ Erreur lors de la suppression: {str(e)}',
                extra_tags='danger'
            )
            return redirect('offers:dashboard_offer_list')
    
    context = {
        'offer': offer,
        'reservation_count': reservation_count,
    }
    return render(request, 'offers/admin/offer_confirm_delete.html', context)

@login_required
@user_passes_test(is_admin)
@csrf_protect
def admin_offer_duplicate(request, pk):
    """
    Duplication d'une offre existante avec gestion des conflits
    """
    original_offer = get_object_or_404(Offer, pk=pk)
    
    if request.method == 'POST':
        try:
            with transaction.atomic():
                new_offer = Offer.objects.get(pk=pk)
                new_offer.pk = None
                new_offer.title = f"{original_offer.title} (Copie)"
                new_offer.status = 'inactive'
                new_offer.created_by = request.user
                new_offer.save()
                
                messages.success(request, 
                    f'✅ Offre "{original_offer.title}" dupliquée avec succès!',
                    extra_tags='success'
                )
                return redirect('offers:dashboard_offer_edit', pk=new_offer.pk)
                
        except Exception as e:
            messages.error(request, 
                f'❌ Erreur lors de la duplication: {str(e)}',
                extra_tags='danger'
            )
            return redirect('offers:dashboard_offer_list')
    
    return render(request, 'offers/admin/offer_confirm_duplicate.html', {'offer': original_offer})

@login_required
@user_passes_test(is_admin)
@require_http_methods(["POST"])
@csrf_protect
def admin_offer_toggle_status(request, pk):
    """
    Activation/désactivation rapide d'une offre avec validation
    """
    offer = get_object_or_404(Offer, pk=pk)
    
    try:
        with transaction.atomic():
            if offer.status == 'active':
                offer.status = 'inactive'
                status_msg = 'désactivée'
                msg_type = 'warning'
            else:
                today = timezone.now().date()
                
                if offer.start_date > today:
                    messages.warning(request, 
                        f'⚠️ Cette offre ne deviendra active qu\'à partir du {offer.start_date}.',
                        extra_tags='warning'
                    )
                
                offer.status = 'active'
                status_msg = 'activée'
                msg_type = 'success'
            
            offer.save()
            
            clear_dashboard_cache()
            clear_visitor_cache()
            
            messages.success(request, 
                f'✅ Offre "{offer.title}" {status_msg} avec succès!',
                extra_tags=msg_type
            )
            
    except Exception as e:
        messages.error(request, 
            f'❌ Erreur lors du changement de statut: {str(e)}',
            extra_tags='danger'
        )
    
    return redirect('offers:dashboard_offer_list')

@login_required
@user_passes_test(is_admin)
def admin_offer_analytics(request):
    """
    Analytics détaillés pour les offres avec données enrichies
    """
    today = timezone.now().date()
    
    stats = {
        'total_offers': Offer.objects.count(),
        'active_offers': Offer.objects.filter(status='active', start_date__lte=today, end_date__gte=today).count(),
        'expired_offers': Offer.objects.filter(end_date__lt=today).count(),
        'total_reservations': OfferReservation.objects.count(),
        'confirmed_reservations': OfferReservation.objects.filter(status='confirmed').count(),
        'pending_reservations': OfferReservation.objects.filter(status='pending').count(),
        'total_revenue': OfferReservation.objects.aggregate(
            total=Sum('final_price')
        )['total'] or decimal.Decimal('0.00'),
        'total_savings': OfferReservation.objects.aggregate(
            total=Sum('discount_amount')
        )['total'] or decimal.Decimal('0.00'),
        'avg_discount': OfferReservation.objects.aggregate(
            avg=Avg('discount_amount')
        )['avg'] or decimal.Decimal('0.00'),
    }
    
    popular_offers = Offer.objects.annotate(
        reservation_count=Count('reservations'),
        total_revenue=Sum('reservations__final_price'),
    ).order_by('-reservation_count')[:10]
    
    recent_reservations = OfferReservation.objects.select_related(
        'offer', 'client'
    ).order_by('-created_at')[:15]
    
    offer_type_stats = Offer.objects.values('offer_type').annotate(
        count=Count('id'),
        active_count=Count('id', filter=Q(status='active', start_date__lte=today, end_date__gte=today)),
        total_reservations=Count('reservations'),
        total_revenue=Sum('reservations__final_price')
    ).order_by('-count')
    
    thirty_days_ago = today - timedelta(days=30)
    daily_reservations = OfferReservation.objects.filter(
        created_at__gte=thirty_days_ago
    ).annotate(
        day=TruncDay('created_at')
    ).values('day').annotate(
        count=Count('id'),
        revenue=Sum('final_price')
    ).order_by('day')
    
    context = {
        'stats': stats,
        'popular_offers': popular_offers,
        'recent_reservations': recent_reservations,
        'offer_type_stats': offer_type_stats,
        'daily_reservations': list(daily_reservations),
        'today': today,
        'thirty_days_ago': thirty_days_ago,
    }
    return render(request, 'offers/admin/offer_analytics.html', context)

@login_required
@user_passes_test(is_admin)
def admin_reservation_list(request):
    """
    Liste toutes les réservations pour l'administration
    """
    reservations_list = OfferReservation.objects.select_related(
        'offer', 'client'
    ).order_by('-created_at')
    
    status_filter = request.GET.get('status', '')
    if status_filter:
        reservations_list = reservations_list.filter(status=status_filter)
    
    offer_filter = request.GET.get('offer', '')
    if offer_filter:
        reservations_list = reservations_list.filter(offer_id=offer_filter)
    
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    if date_from:
        reservations_list = reservations_list.filter(check_in__gte=date_from)
    if date_to:
        reservations_list = reservations_list.filter(check_in__lte=date_to)
    
    paginator = Paginator(reservations_list, 15)
    page_number = request.GET.get('page')
    reservations = paginator.get_page(page_number)
    
    offers = Offer.objects.all()
    
    context = {
        'reservations': reservations,
        'status_filter': status_filter,
        'offer_filter': offer_filter,
        'date_from': date_from,
        'date_to': date_to,
        'offers': offers,
        'status_choices': OfferReservation.STATUS_CHOICES,
    }
    return render(request, 'offers/admin/reservation_list.html', context)

@login_required
@user_passes_test(is_admin)
@require_http_methods(["POST"])
@csrf_protect
def admin_reservation_update_status(request, pk):
    """
    Mise à jour du statut d'une réservation
    """
    reservation = get_object_or_404(OfferReservation, pk=pk)
    new_status = request.POST.get('status')
    
    if new_status not in dict(OfferReservation.STATUS_CHOICES):
        messages.error(request, 'Statut invalide.', extra_tags='danger')
        return redirect('offers:dashboard_reservation_list')
    
    try:
        reservation.status = new_status
        reservation.save()
        
        messages.success(request, 
            f'✅ Statut de la réservation #{reservation.id} mis à jour avec succès!',
            extra_tags='success'
        )
    except Exception as e:
        messages.error(request, 
            f'❌ Erreur lors de la mise à jour: {str(e)}',
            extra_tags='danger'
        )
    
    return redirect('offers:dashboard_reservation_list')

# ============================================================================
# VUES POUR LES VISITEURS (PAS DE LOGIN REQUIS)
# ============================================================================

def visitor_offer_list(request):
    """
    Liste des offres actives pour les visiteurs non connectés
    """
    today = timezone.now().date()
    
    cache_key = f"visitor_offers_{today}"
    offers = cache.get(cache_key)
    
    if not offers:
        offers = Offer.objects.filter(
            status='active',
            start_date__lte=today,
            end_date__gte=today
        ).select_related('created_by').order_by('priority', '-created_at')
        cache.set(cache_key, offers, 300)
    
    offer_type = request.GET.get('offer_type', '')
    if offer_type:
        offers = offers.filter(offer_type=offer_type)
    
    search_query = request.GET.get('search', '')
    if search_query:
        offers = offers.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    context = {
        'offers': offers,
        'offer_type_filter': offer_type,
        'search_query': search_query,
        'offer_type_choices': Offer.OFFER_TYPE_CHOICES,
        'today': today,
    }
    return render(request, 'offers/visitor/offer_list.html', context)

def visitor_offer_detail(request, pk):
    """
    Détail d'une offre pour les visiteurs avec recommandations
    """
    offer = get_object_or_404(Offer, pk=pk)
    today = timezone.now().date()
    
    if offer.status != 'active' or offer.start_date > today or offer.end_date < today:
        messages.warning(request, 
            '⚠️ Cette offre n\'est plus disponible.',
            extra_tags='warning'
        )
        return redirect('offers:offer_list')
    
    days_remaining = (offer.end_date - today).days
    
    similar_offers = Offer.objects.filter(
        status='active',
        start_date__lte=today,
        end_date__gte=today,
        offer_type=offer.offer_type
    ).exclude(pk=offer.pk).order_by('priority', '-created_at')[:3]
    
    reservation_stats = {
        'total_reservations': offer.reservations.count(),
        'confirmed_reservations': offer.reservations.filter(status='confirmed').count(),
    }
    
    context = {
        'offer': offer,
        'today': today,
        'days_remaining': days_remaining,
        'similar_offers': similar_offers,
        'reservation_stats': reservation_stats,
        'is_visitor': not request.user.is_authenticated or is_client(request.user),
    }
    return render(request, 'offers/visitor/offer_detail.html', context)

# ============================================================================
# VUES POUR LES CLIENTS (LOGIN REQUIS)
# ============================================================================

@login_required
@user_passes_test(is_client, login_url='/accounts/login/')
def client_offer_list(request):
    """
    Liste des offres actives pour les clients connectés avec personnalisation
    """
    today = timezone.now().date()
    
    offers = Offer.objects.filter(
        status='active',
        start_date__lte=today,
        end_date__gte=today
    ).select_related('created_by').order_by('priority', '-created_at')
    
    client_reservations = OfferReservation.objects.filter(
        client=request.user,
        offer__in=offers
    ).values_list('offer_id', flat=True)
    
    offer_type = request.GET.get('offer_type', '')
    if offer_type:
        offers = offers.filter(offer_type=offer_type)
    
    client_stats = {
        'total_reservations': OfferReservation.objects.filter(client=request.user).count(),
        'total_savings': OfferReservation.objects.filter(client=request.user).aggregate(
            total=Sum('discount_amount')
        )['total'] or decimal.Decimal('0.00'),
        'upcoming_reservations': OfferReservation.objects.filter(
            client=request.user, 
            check_in__gte=today
        ).count(),
    }
    
    context = {
        'offers': offers,
        'today': today,
        'client_reservations': list(client_reservations),
        'offer_type_filter': offer_type,
        'offer_type_choices': Offer.OFFER_TYPE_CHOICES,
        'client_stats': client_stats,
    }
    return render(request, 'offers/client/offer_list.html', context)

@login_required
@user_passes_test(is_client, login_url='/accounts/login/')
@csrf_protect
def client_offer_detail(request, pk):
    """
    Détail d'une offre avec formulaire de réservation pour les clients
    """
    offer = get_object_or_404(Offer, pk=pk)
    today = timezone.now().date()
    
    if offer.status != 'active' or offer.start_date > today or offer.end_date < today:
        messages.error(request, 
            '❌ Cette offre n\'est plus disponible.',
            extra_tags='danger'
        )
        return redirect('offers:client_offer_list')
    
    if offer.max_uses_per_client > 0:
        client_uses = OfferReservation.objects.filter(
            offer=offer,
            client=request.user
        ).count()
        
        if client_uses >= offer.max_uses_per_client:
            messages.warning(request, 
                f'⚠️ Vous avez déjà utilisé cette offre le nombre maximum de fois ({offer.max_uses_per_client}).',
                extra_tags='warning'
            )
            return redirect('offers:client_offer_list')
    
    if request.method == 'POST':
        form = OfferReservationForm(request.POST, offer=offer, user=request.user)
        if form.is_valid():
            try:
                with transaction.atomic():
                    reservation = form.save(commit=False)
                    reservation.offer = offer
                    reservation.client = request.user
                    
                    check_in = reservation.check_in
                    check_out = reservation.check_out
                    stay_duration = (check_out - check_in).days
                    
                    validation_errors = []
                    
                    if offer.min_stay_days and stay_duration < offer.min_stay_days:
                        validation_errors.append(
                            f'Cette offre requiert un séjour minimum de {offer.min_stay_days} nuit(s).'
                        )
                    
                    if offer.max_stay_days and stay_duration > offer.max_stay_days:
                        validation_errors.append(
                            f'Cette offre est limitée à {offer.max_stay_days} nuit(s) maximum.'
                        )
                    
                    if offer.advance_booking_days > 0:
                        days_in_advance = (check_in - today).days
                        if days_in_advance < offer.advance_booking_days:
                            validation_errors.append(
                                f'Cette offre doit être réservée au moins {offer.advance_booking_days} jour(s) à l\'avance.'
                            )
                    
                    if validation_errors:
                        for error in validation_errors:
                            messages.error(request, f'❌ {error}', extra_tags='danger')
                    else:
                        try:
                            base_price_per_night_xof = decimal.Decimal('100000.00')
                            base_price = (base_price_per_night_xof * stay_duration).quantize(decimal.Decimal('0.01'))
                            
                            if offer.discount_type == 'percentage':
                                discount_amount = (base_price * offer.discount_value / 100).quantize(decimal.Decimal('0.01'))
                            else:
                                discount_amount = offer.discount_value.quantize(decimal.Decimal('0.01'))
                            
                            final_price = (base_price - discount_amount).quantize(decimal.Decimal('0.01'))
                            
                            if base_price <= 0 or final_price <= 0:
                                raise ValidationError("Calcul de prix invalide")
                            
                            reservation.total_price = base_price
                            reservation.discount_amount = discount_amount
                            reservation.final_price = final_price
                            reservation.status = 'pending'
                            
                            reservation.save()
                            
                            total_xof = reservation.get_total_price_display_xof()
                            discount_xof = reservation.get_discount_amount_display_xof()
                            final_xof = reservation.get_final_price_display_xof()
                            
                            messages.success(request, 
                                f'✅ Réservation créée avec succès! Prix final: {final_xof} (Économie: {discount_xof})',
                                extra_tags='success'
                            )
                            return redirect('offers:client_reservation_list')
                            
                        except (ValueError, TypeError, decimal.InvalidOperation) as e:
                            messages.error(request, 
                                f'❌ Erreur de calcul des prix: {str(e)}',
                                extra_tags='danger'
                            )
                            
            except ValidationError as e:
                messages.error(request, 
                    f'❌ Erreur de validation: {str(e)}',
                    extra_tags='danger'
                )
            except Exception as e:
                messages.error(request, 
                    f'❌ Erreur lors de la création de la réservation: {str(e)}',
                    extra_tags='danger'
                )
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'❌ {field}: {error}', extra_tags='danger')
    else:
        form = OfferReservationForm(offer=offer, user=request.user)
    
    min_check_in = today
    if offer.advance_booking_days > 0:
        min_check_in = today + timedelta(days=offer.advance_booking_days)
    
    min_check_out = min_check_in + timedelta(days=offer.min_stay_days or 1)
    max_check_in = offer.end_date - timedelta(days=offer.min_stay_days or 1)
    
    first_available_date = today + timedelta(days=offer.advance_booking_days) if offer.advance_booking_days > 0 else today
    
    context = {
        'offer': offer,
        'form': form,
        'today': today,
        'min_check_in': min_check_in,
        'min_check_out': min_check_out,
        'max_check_in': max_check_in,
        'days_remaining': (offer.end_date - today).days,
        'first_available_date': first_available_date,
        'advance_booking_days': offer.advance_booking_days,
    }
    return render(request, 'offers/client/offer_detail.html', context)

@login_required
@user_passes_test(is_client, login_url='/accounts/login/')
def client_reservation_list(request):
    """
    Liste des réservations du client avec filtres
    """
    reservations = OfferReservation.objects.filter(
        client=request.user
    ).select_related('offer').order_by('-created_at')
    
    status_filter = request.GET.get('status', '')
    if status_filter:
        reservations = reservations.filter(status=status_filter)
    
    client_stats = {
        'total_reservations': reservations.count(),
        'total_savings': reservations.aggregate(
            total_savings=Sum('discount_amount')
        )['total_savings'] or decimal.Decimal('0.00'),
        'upcoming_reservations': reservations.filter(
            check_in__gte=timezone.now().date()
        ).exclude(status='cancelled').count(),
        'pending_reservations': reservations.filter(status='pending').count(),
        'total_spent': reservations.aggregate(
            total=Sum('final_price')
        )['total'] or decimal.Decimal('0.00'),
    }
    
    context = {
        'reservations': reservations,
        'client_stats': client_stats,
        'status_filter': status_filter,
        'status_choices': OfferReservation.STATUS_CHOICES,
        'today': timezone.now().date(),
    }
    return render(request, 'offers/client/reservation_list.html', context)

@login_required
@user_passes_test(is_client, login_url='/accounts/login/')
@require_http_methods(["POST"])
@csrf_protect
def client_reservation_cancel(request, pk):
    """
    Annulation d'une réservation par le client avec validation
    """
    reservation = get_object_or_404(OfferReservation, pk=pk, client=request.user)
    
    try:
        time_until_checkin = (reservation.check_in - timezone.now().date()).days
        
        if time_until_checkin < 1:
            messages.error(request, 
                '❌ Impossible d\'annuler : moins de 24h avant l\'arrivée.',
                extra_tags='danger'
            )
        elif reservation.status == 'cancelled':
            messages.warning(request, 
                '⚠️ Cette réservation est déjà annulée.',
                extra_tags='warning'
            )
        elif reservation.status == 'completed':
            messages.error(request, 
                '❌ Impossible d\'annuler une réservation déjà terminée.',
                extra_tags='danger'
            )
        else:
            reservation.status = 'cancelled'
            reservation.save()
            
            messages.success(request, 
                '✅ Réservation annulée avec succès!',
                extra_tags='success'
            )
                
    except Exception as e:
        messages.error(request, 
            f'❌ Erreur lors de l\'annulation: {str(e)}',
            extra_tags='danger'
        )
    
    return redirect('offers:client_reservation_list')

# ============================================================================
# VUES API/AJAX
# ============================================================================

@login_required
@require_http_methods(["GET"])
def api_offer_stats(request):
    """
    API pour les statistiques des offres (admin seulement)
    """
    if not is_admin(request.user):
        return JsonResponse({'error': 'Accès non autorisé'}, status=403)
    
    today = timezone.now().date()
    stats = {
        'total_offers': Offer.objects.count(),
        'active_offers': Offer.objects.filter(status='active', start_date__lte=today, end_date__gte=today).count(),
        'expired_offers': Offer.objects.filter(end_date__lt=today).count(),
        'upcoming_offers': Offer.objects.filter(start_date__gt=today).count(),
        'total_reservations': OfferReservation.objects.count(),
        'reservations_today': OfferReservation.objects.filter(created_at__date=today).count(),
        'reservations_this_week': OfferReservation.objects.filter(
            created_at__gte=today - timedelta(days=7)
        ).count(),
        'total_revenue': float(OfferReservation.objects.aggregate(
            total=Sum('final_price')
        )['total'] or 0),
    }
    
    return JsonResponse(stats)

@require_http_methods(["GET"])
def api_offer_calendar(request, pk=None):
    """
    API pour les disponibilités d'une offre (calendrier)
    """
    if pk:
        offer = get_object_or_404(Offer, pk=pk)
        
        booked_dates = OfferReservation.objects.filter(
            offer=offer,
            status__in=['pending', 'confirmed']
        ).values_list('check_in', 'check_out')
        
        blackout_dates = []
        for check_in, check_out in booked_dates:
            current_date = check_in
            while current_date < check_out:
                blackout_dates.append(current_date.isoformat())
                current_date += timedelta(days=1)
        
        availability = {
            'offer_id': offer.id,
            'offer_title': offer.title,
            'available_dates': [],
            'blackout_dates': blackout_dates,
            'min_stay': offer.min_stay_days,
            'max_stay': offer.max_stay_days,
            'advance_booking': offer.advance_booking_days,
        }
        return JsonResponse(availability)
    else:
        return JsonResponse({'error': 'ID d\'offre requis'}, status=400)

@login_required
@require_http_methods(["POST"])
@csrf_protect
def api_calculate_price(request, pk):
    """
    API pour calculer le prix en temps réel
    """
    offer = get_object_or_404(Offer, pk=pk)
    
    try:
        data = json.loads(request.body)
        check_in = datetime.strptime(data['check_in'], '%Y-%m-%d').date()
        check_out = datetime.strptime(data['check_out'], '%Y-%m-%d').date()
        guests = int(data.get('guests', 1))
        
        today = timezone.now().date()
        if check_in < today:
            return JsonResponse({'error': 'La date d\'arrivée ne peut pas être dans le passé.'}, status=400)
        
        if check_out <= check_in:
            return JsonResponse({'error': 'La date de départ doit être après la date d\'arrivée.'}, status=400)
        
        stay_duration = (check_out - check_in).days
        
        if offer.min_stay_days and stay_duration < offer.min_stay_days:
            return JsonResponse({
                'error': f'Séjour minimum requis: {offer.min_stay_days} nuit(s)'
            }, status=400)
        
        if offer.max_stay_days and stay_duration > offer.max_stay_days:
            return JsonResponse({
                'error': f'Séjour maximum autorisé: {offer.max_stay_days} nuit(s)'
            }, status=400)
        
        if offer.advance_booking_days > 0:
            days_in_advance = (check_in - today).days
            if days_in_advance < offer.advance_booking_days:
                return JsonResponse({
                    'error': f'Réservation requise {offer.advance_booking_days} jour(s) à l\'avance'
                }, status=400)
        
        base_price_per_night_xof = decimal.Decimal('100000.00')
        base_price = (base_price_per_night_xof * stay_duration).quantize(decimal.Decimal('0.01'))
        
        if offer.discount_type == 'percentage':
            discount_amount = (base_price * offer.discount_value / 100).quantize(decimal.Decimal('0.01'))
        else:
            discount_amount = offer.discount_value.quantize(decimal.Decimal('0.01'))
        
        final_price = (base_price - discount_amount).quantize(decimal.Decimal('0.01'))
        
        return JsonResponse({
            'success': True,
            'calculation': {
                'nights': stay_duration,
                'base_price': float(base_price),
                'discount_amount': float(discount_amount),
                'final_price': float(final_price),
                'base_price_per_night': float(base_price_per_night_xof),
                'savings_percentage': float((discount_amount / base_price) * 100) if base_price > 0 else 0,
            }
        })
        
    except (KeyError, ValueError, json.JSONDecodeError) as e:
        return JsonResponse({'error': 'Données invalides.'}, status=400)
    except Exception as e:
        return JsonResponse({'error': 'Erreur lors du calcul.'}, status=500)

# ============================================================================
# VUES UTILITAIRES
# ============================================================================

def offer_feed(request):
    """
    Flux des offres actives (peut être utilisé pour RSS ou API publique)
    """
    today = timezone.now().date()
    offers = Offer.objects.filter(
        status='active',
        start_date__lte=today,
        end_date__gte=today
    ).order_by('priority', '-created_at')[:20]
    
    context = {
        'offers': offers,
        'last_updated': timezone.now(),
    }
    
    format = request.GET.get('format', 'html')
    if format == 'json':
        offers_data = []
        for offer in offers:
            offers_data.append({
                'id': offer.id,
                'title': offer.title,
                'description': offer.description,
                'offer_type': offer.offer_type,
                'discount_type': offer.discount_type,
                'discount_value': float(offer.discount_value),
                'start_date': offer.start_date.isoformat(),
                'end_date': offer.end_date.isoformat(),
                'days_remaining': offer.days_remaining(),
                'image_url': offer.image.url if offer.image else None,
            })
        return JsonResponse({'offers': offers_data, 'last_updated': timezone.now().isoformat()})
    elif format == 'xml':
        from django.template.loader import render_to_string
        from django.http import HttpResponse
        xml_content = render_to_string('offers/feed.xml', context)
        return HttpResponse(xml_content, content_type='application/xml')
    
    return render(request, 'offers/feed.html', context)

def health_check(request):
    """
    Endpoint de santé pour monitoring
    """
    try:
        offer_count = Offer.objects.count()
        reservation_count = OfferReservation.objects.count()
        
        return JsonResponse({
            'status': 'healthy',
            'timestamp': timezone.now().isoformat(),
            'database': 'connected',
            'offers_count': offer_count,
            'reservations_count': reservation_count,
        })
    except Exception as e:
        return JsonResponse({
            'status': 'unhealthy',
            'timestamp': timezone.now().isoformat(),
            'error': str(e)
        }, status=500)