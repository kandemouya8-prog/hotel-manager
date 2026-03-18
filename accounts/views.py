from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from django.db.models import Sum, Count, Q
from django.http import JsonResponse, HttpResponse
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.template.loader import render_to_string
from datetime import datetime, timedelta
import re
import csv
import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side
from io import BytesIO
import json

from .forms import ClientRegistrationForm, CustomLoginForm, ProfileUpdateForm, CustomUserCreationForm, CustomUserChangeForm
from .models import CustomUser
from reservations.models import Reservation
from rooms.models import Room
from payments.models import Payment
from reservations.utils import check_and_update_reservation_statuses

# Import des modèles d'offres avec gestion d'erreur
try:
    from offers.models import Offer, OfferReservation
    OFFERS_APP_INSTALLED = True
except ImportError:
    OFFERS_APP_INSTALLED = False

from django.contrib.auth import get_user_model
from django.contrib import messages
from django.shortcuts import render, redirect
import re

User = get_user_model()

# -------------------------
# FONCTIONS UTILITAIRES
# -------------------------
def is_staff(user):
    """Vérifie si l'utilisateur est un membre du personnel (admin, manager, réception)."""
    return user.is_authenticated and (
        user.is_staff or
        user.is_superuser or
        user.user_type in ['admin', 'manager', 'reception']
    )

# -------------------------
# INSCRIPTION
# -------------------------
from django.contrib.auth import get_user_model
from django.contrib import messages
from django.shortcuts import render, redirect
import re

User = get_user_model()

def register_view(request):
    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        phone = request.POST.get('phone', '').strip()
        password = request.POST.get('password', '')
        password_confirm = request.POST.get('password_confirm', '')
        
        # Validation complète
        errors = []
        
        # Validation des champs obligatoires
        if not first_name:
            errors.append("Le prénom est obligatoire.")
        if not last_name:
            errors.append("Le nom est obligatoire.")
        if not email:
            errors.append("L'adresse email est obligatoire.")
        if not phone:
            errors.append("Le numéro de téléphone est obligatoire.")
        if not password:
            errors.append("Le mot de passe est obligatoire.")
        
        # Validation du format email
        if email and not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
            errors.append("L'adresse email n'est pas valide.")
        
        # Validation du format téléphone sénégalais
        if phone and not re.match(r'^(77|78|76|70)[0-9]{7}$', phone):
            errors.append("Le numéro de téléphone doit être un numéro sénégalais valide (ex: 771234567).")
        
        # Validation de la correspondance des mots de passe
        if password and password_confirm and password != password_confirm:
            errors.append("Les mots de passe ne correspondent pas.")
        
        # Validation de la longueur du mot de passe
        if password and len(password) < 8:
            errors.append("Le mot de passe doit contenir au moins 8 caractères.")
        
        # Vérifier si l'email existe déjà
        if email and User.objects.filter(username=email).exists():
            errors.append("Un compte avec cette adresse email existe déjà.")
        
        # Vérifier si le téléphone existe déjà
        if phone and User.objects.filter(phone_number=phone).exists():
            errors.append("Un compte avec ce numéro de téléphone existe déjà.")
        
        # Si erreurs, afficher et garder les données saisies
        if errors:
            for error in errors:
                messages.error(request, error)
            # Retourner les données pour pré-remplir le formulaire
            context = {
                'first_name_value': first_name,
                'last_name_value': last_name,
                'email_value': email,
                'phone_value': phone,
            }
            return render(request, 'accounts/register.html', context)
        
        try:
            # Créer l'utilisateur avec l'email comme username
            user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                phone_number=phone,
                user_type='client'  # Définir automatiquement comme client
            )
            
            messages.success(request, "Compte créé avec succès ! Vous pouvez maintenant vous connecter.")
            return redirect('accounts:login')
            
        except Exception as e:
            messages.error(request, f"Erreur lors de la création du compte: {str(e)}")
            # Retourner les données en cas d'erreur
            context = {
                'first_name_value': first_name,
                'last_name_value': last_name,
                'email_value': email,
                'phone_value': phone,
            }
            return render(request, 'accounts/register.html', context)
    
    # GET request - afficher le formulaire vide
    return render(request, 'accounts/register.html')

# -------------------------
# CONNEXION
# -------------------------
def login_view(request):
    if request.method == 'POST':
        form = CustomLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, 'Connexion réussie !')

            # DEBUG: Afficher le type d'utilisateur pour vérification
            print(f"🔍 DEBUG - User: {user.username}, Type: {user.user_type}, Staff: {user.is_staff}, Superuser: {user.is_superuser}")

            # Redirection selon le type d'utilisateur
            if user.is_superuser:
                print("🔍 Redirection vers admin_dashboard (superuser)")
                return redirect('accounts:admin_dashboard')
            elif user.user_type == 'reception':
                print("🔍 Redirection vers reception_dashboard (réception)")
                return redirect('accounts:reception_dashboard')
            elif user.user_type == 'management':
                print("🔍 Redirection vers admin_dashboard (management)")
                return redirect('accounts:admin_dashboard')
            elif user.user_type == 'client':
                print("🔍 Redirection vers dashboard (client)")
                return redirect('accounts:dashboard')
            else:
                # Redirection par défaut
                print("🔍 Redirection vers dashboard (défaut)")
                return redirect('accounts:dashboard')
                
        else:
            messages.error(request, 'Identifiants invalides.')
    else:
        form = CustomLoginForm()

    return render(request, 'accounts/login.html', {'form': form})

# -------------------------
# DASHBOARD CLIENT / STAFF
# -------------------------
@login_required
def dashboard_view(request):
    user = request.user
    context = {
        'user': user,
        'is_client': user.user_type == 'client',
        'is_staff': user.user_type in ['reception', 'management'],
    }
    
    if user.user_type == 'client':
        reservations = Reservation.objects.filter(client=user)

        unpaid_reservations_count = 0
        for reservation in reservations:
            if reservation.status in ['pending', 'confirmed']:
                if not reservation.payments.filter(status='completed').exists():
                    unpaid_reservations_count += 1
        
        pending_payments_count = Payment.objects.filter(user=user, status='pending').count()
        
        context.update({
            'active_reservations_count': reservations.filter(status__in=['confirmed', 'checked_in']).count(),
            'total_reservations_count': reservations.count(),
            'pending_payments_count': pending_payments_count,
            'loyalty_points': reservations.filter(status='checked_out').count() * 100,
            'unpaid_reservations': unpaid_reservations_count,
        })
    
    elif user.user_type in ['reception', 'management']:
        today = timezone.now().date()
        
        today_payments = Payment.objects.filter(paid_at__date=today, status='completed')
        monthly_revenue = Payment.objects.filter(
            paid_at__month=today.month,
            paid_at__year=today.year,
            status='completed'
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        context.update({
            'available_rooms_count': Room.objects.filter(status='available', is_active=True).count(),
            'today_arrivals_count': Reservation.objects.filter(check_in=today, status='confirmed').count(),
            'today_departures_count': Reservation.objects.filter(check_out=today, status__in=['confirmed', 'checked_in']).count(),
            'cleaning_rooms_count': Room.objects.filter(status='maintenance').count(),
            'today_revenue': sum(p.amount for p in today_payments),
            'monthly_revenue': monthly_revenue,
            'pending_payments_count': Payment.objects.filter(status='pending').count(),
        })
    
    return render(request, 'accounts/dashboard.html', context)

# -------------------------
# PROFIL UTILISATEUR
# -------------------------
@login_required
def profile_view(request):
    """Permet à l'utilisateur de mettre à jour son profil."""
    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, _('Profil mis à jour avec succès !'))
            return redirect('hotel_accounts:profile')
        else:
            messages.error(request, _('Veuillez corriger les erreurs.'))
    else:
        form = ProfileUpdateForm(instance=request.user)
    
    return render(request, 'accounts/profile.html', {'form': form})

# -------------------------
# DASHBOARD ADMIN CORRIGÉ - VERSION FINALE
# -------------------------
@login_required
@user_passes_test(lambda u: u.is_superuser or u.user_type == 'management')
def admin_dashboard(request):
    """Tableau de bord admin optimisé avec calculs précis de disponibilité"""
    print(f"🔍 admin_dashboard appelé - User: {request.user.username}, Type: {request.user.user_type}")
    
    # Mettre à jour les statuts des réservations
    check_and_update_reservation_statuses(request)
    
    today = timezone.now().date()
    current_time = timezone.now()
    
    print(f"=== DÉBUT admin_dashboard - {today} ===")
    
    # Contexte par défaut
    context = {
        'current_time': current_time.strftime('%H:%M:%S'),
        'today_date': today.strftime('%d/%m/%Y'),
        'today': today,
        'offers_app_installed': OFFERS_APP_INSTALLED,
    }
    
    try:
        # Import des modèles
        from rooms.models import Room
        from reservations.models import Reservation
        from payments.models import Payment
        from accounts.models import CustomUser
        
        print("✅ Modèles importés avec succès")
        
        # === CALCUL PRÉCIS DE LA DISPONIBILITÉ DES CHAMBRES ===
        def get_room_stats():
            """Statistiques des chambres avec calcul PRÉCIS de disponibilité"""
            total_rooms = Room.objects.filter(is_active=True).count()
            
            # 1. Chambres OCCUPÉES aujourd'hui (checked_in)
            occupied_rooms_ids = Reservation.objects.filter(
                status='checked_in',
                check_in__lte=today,
                check_out__gte=today
            ).values_list('room_id', flat=True).distinct()
            occupied_count = len(occupied_rooms_ids)
            
            # 2. Chambres RÉSERVÉES pour aujourd'hui (confirmed avec check_in aujourd'hui)
            reserved_rooms_ids = Reservation.objects.filter(
                status='confirmed',
                check_in=today
            ).exclude(room_id__in=occupied_rooms_ids).values_list('room_id', flat=True).distinct()
            reserved_count = len(reserved_rooms_ids)
            
            # 3. Chambres INDISPONIBLES (maintenance, cleaning, etc.)
            unavailable_rooms = Room.objects.filter(
                is_active=True
            ).exclude(status='available')
            unavailable_count = unavailable_rooms.count()
            
            # 4. Calcul FINAL des chambres DISPONIBLES
            # TOTAL - (OCCUPÉES + RÉSERVÉES + INDISPONIBLES)
            available_count = total_rooms - occupied_count - reserved_count - unavailable_count
            available_count = max(0, available_count)  # Éviter les valeurs négatives
            
            # Statistiques par statut pour l'affichage détaillé
            cleaning_count = Room.objects.filter(status='cleaning', is_active=True).count()
            maintenance_count = Room.objects.filter(status='maintenance', is_active=True).count()
            
            # Taux d'occupation RÉEL (basé sur les chambres occupées)
            occupancy_rate = round((occupied_count / total_rooms * 100), 1) if total_rooms > 0 else 0
            
            return {
                'total_rooms': total_rooms,
                'available_rooms_count': available_count,
                'occupied_rooms_count': occupied_count,
                'reserved_rooms_count': reserved_count,
                'unavailable_rooms_count': unavailable_count,
                'cleaning_rooms_count': cleaning_count,
                'maintenance_rooms_count': maintenance_count,
                'occupancy_rate': occupancy_rate,
                'occupied_rooms_ids': list(occupied_rooms_ids),
                'reserved_rooms_ids': list(reserved_rooms_ids),
            }
        
        def get_reservation_stats():
            """Statistiques des réservations optimisées"""
            status_counts = Reservation.objects.aggregate(
                total=Count('id'),
                pending=Count('id', filter=Q(status='pending')),
                confirmed=Count('id', filter=Q(status='confirmed')),
                checked_in=Count('id', filter=Q(status='checked_in')),
                checked_out=Count('id', filter=Q(status='checked_out')),
                cancelled=Count('id', filter=Q(status='cancelled')),
                today_arrivals=Count('id', filter=Q(check_in=today, status__in=['confirmed', 'checked_in'])),
                today_departures=Count('id', filter=Q(check_out=today, status__in=['checked_in', 'confirmed'])),
            )
            
            return status_counts
        
        def get_financial_stats():
            """Statistiques financières optimisées"""
            # Revenus du mois en cours
            month_start = today.replace(day=1)
            revenue_stats = Payment.objects.filter(
                status='completed'
            ).aggregate(
                today_revenue=Sum('amount', filter=Q(created_at__date=today)),
                monthly_revenue=Sum('amount', filter=Q(created_at__date__gte=month_start)),
                pending_payments_total=Sum('amount', filter=Q(status='pending')),
                pending_payments_count=Count('id', filter=Q(status='pending')),
            )
            
            return {
                'today_revenue': revenue_stats['today_revenue'] or 0,
                'monthly_revenue': revenue_stats['monthly_revenue'] or 0,
                'pending_payments_amount': revenue_stats['pending_payments_total'] or 0,
                'pending_payments_count': revenue_stats['pending_payments_count'] or 0,
            }
        
        def get_chart_data():
            """Données OPTIMISÉES pour les graphiques - 7 derniers jours avec cache"""
            chart_labels = []
            chart_revenues = []
            chart_occupancy = []
            chart_reservations = []
            
            # Utiliser une seule requête pour toutes les dates
            dates = [today - timedelta(days=i) for i in range(6, -1, -1)]
            
            # Requête OPTIMISÉE pour les revenus
            revenue_data = Payment.objects.filter(
                created_at__date__in=dates,
                status='completed'
            ).values('created_at__date').annotate(
                daily_revenue=Sum('amount')
            ).order_by('created_at__date')
            
            revenue_dict = {item['created_at__date']: float(item['daily_revenue'] or 0) for item in revenue_data}
            
            # Requête OPTIMISÉE pour l'occupation
            total_rooms = Room.objects.filter(is_active=True).count()
            
            # Une seule requête pour toutes les dates d'occupation
            occupancy_data = {}
            for date in dates:
                occupied_count = Reservation.objects.filter(
                    status='checked_in',
                    check_in__lte=date,
                    check_out__gte=date
                ).values('room').distinct().count()
                
                daily_occupancy = round((occupied_count / total_rooms * 100), 1) if total_rooms > 0 else 0
                occupancy_data[date] = daily_occupancy
            
            # Requête OPTIMISÉE pour les nouvelles réservations
            reservation_data = Reservation.objects.filter(
                created_at__date__in=dates
            ).values('created_at__date').annotate(
                daily_count=Count('id')
            ).order_by('created_at__date')
            
            reservation_dict = {item['created_at__date']: item['daily_count'] for item in reservation_data}
            
            # Construction des listes finales
            for date in dates:
                chart_labels.append(date.strftime('%d/%m'))
                chart_revenues.append(revenue_dict.get(date, 0.0))
                chart_occupancy.append(occupancy_data.get(date, 0.0))
                chart_reservations.append(reservation_dict.get(date, 0))
            
            return {
                'chart_labels': chart_labels,
                'chart_revenues': chart_revenues,
                'chart_occupancy': chart_occupancy,
                'chart_reservations': chart_reservations,
            }
        
        # Exécution des requêtes
        room_stats = get_room_stats()
        reservation_stats = get_reservation_stats()
        financial_stats = get_financial_stats()
        chart_data = get_chart_data()
        
        # === CALCULS AVANCÉS ===
        total_rooms = room_stats['total_rooms']
        occupied_count = room_stats['occupied_rooms_count']
        today_revenue = financial_stats['today_revenue']
        
        # Revenue par chambre disponible (RevPAR)
        revpar = round((today_revenue / total_rooms), 2) if total_rooms > 0 else 0
        
        # Revenue par chambre occupée (ADR)
        adr = round((today_revenue / occupied_count), 2) if occupied_count > 0 else 0
        
        print(f"✅ Chambres - Total: {total_rooms}, Occupées: {occupied_count}, Disponibles: {room_stats['available_rooms_count']}")
        print(f"✅ Réservations - Total: {reservation_stats['total']}")
        print(f"✅ Revenus - Aujourd'hui: {today_revenue}")
        
        # === KPI CARDS ===
        kpis = [
            {
                'label': 'Revenus Mensuels',
                'value': financial_stats['monthly_revenue'],
                'value_display': '{:,.0f} XOF'.format(financial_stats['monthly_revenue']),
                'icon': 'fas fa-money-bill-wave',
                'class': 'bg-gradient-primary',
                'trend': 'up' if financial_stats['monthly_revenue'] > 0 else 'stable',
            },
            {
                'label': 'Taux d\'Occupation',
                'value': room_stats['occupancy_rate'],
                'value_display': '{}%'.format(room_stats['occupancy_rate']),
                'icon': 'fas fa-chart-pie',
                'class': 'bg-gradient-success',
                'trend': 'up' if room_stats['occupancy_rate'] > 50 else 'stable',
            },
            {
                'label': 'Chambres Disponibles',
                'value': room_stats['available_rooms_count'],
                'value_display': '{} / {}'.format(room_stats['available_rooms_count'], total_rooms),
                'icon': 'fas fa-bed',
                'class': 'bg-gradient-info',
                'trend': 'up' if room_stats['available_rooms_count'] > total_rooms/2 else 'down',
            },
            {
                'label': 'Réservations Actives',
                'value': reservation_stats['confirmed'] + reservation_stats['checked_in'],
                'value_display': '{}'.format(reservation_stats['confirmed'] + reservation_stats['checked_in']),
                'icon': 'fas fa-book-open',
                'class': 'bg-gradient-warning',
                'trend': 'up' if (reservation_stats['confirmed'] + reservation_stats['checked_in']) > 0 else 'stable',
            },
        ]
        
        # === MINI STATS ===
        mini_stats = [
            {
                'bg_class': 'bg-primary', 
                'icon': 'fas fa-users', 
                'value': CustomUser.objects.filter(is_staff=False, is_superuser=False).count(), 
                'label': 'Clients',
                'trend': 'up'
            },
            {
                'bg_class': 'bg-success', 
                'icon': 'fas fa-bed', 
                'value': room_stats['cleaning_rooms_count'], 
                'label': 'Chambres à Nettoyer',
                'trend': 'down' if room_stats['cleaning_rooms_count'] == 0 else 'up'
            },
            {
                'bg_class': 'bg-warning', 
                'icon': 'fas fa-money-check-alt', 
                'value': financial_stats['pending_payments_count'], 
                'label': 'Paiements en Attente',
                'trend': 'down' if financial_stats['pending_payments_count'] == 0 else 'up'
            },
            {
                'bg_class': 'bg-info', 
                'icon': 'fas fa-calendar-check', 
                'value': reservation_stats['today_arrivals'], 
                'label': 'Arrivées Aujourd\'hui',
                'trend': 'up' if reservation_stats['today_arrivals'] > 0 else 'stable'
            },
        ]
        
        # === DONNÉES TEMPS RÉEL - CORRECTIONS CRITIQUES ===
        
        # 1. MOUVEMENTS DU JOUR - COMBINÉ (Arrivées + Départs)
        today_arrivals = Reservation.objects.filter(
            check_in=today,
            status__in=['confirmed', 'checked_in']
        ).select_related('client', 'room', 'room__room_type').order_by('check_in')
        
        today_departures = Reservation.objects.filter(
            check_out=today,
            status__in=['checked_in', 'confirmed']
        ).select_related('client', 'room', 'room__room_type').order_by('check_out')
        
        # CRÉATION DE today_reservations COMBINÉ
        today_reservations = []
        for arrival in today_arrivals:
            arrival.is_check_in_today = True
            today_reservations.append(arrival)
        
        for departure in today_departures:
            departure.is_check_in_today = False
            today_reservations.append(departure)
        
        # Trier par date/heure
        today_reservations.sort(key=lambda x: x.check_in if x.is_check_in_today else x.check_out)
        
        # 2. RÉSERVATIONS EN ATTENTE - Toutes les réservations pending (pas seulement urgentes)
        pending_reservations = Reservation.objects.filter(
            status='pending'
        ).select_related('client', 'room', 'room__room_type').order_by('-created_at')[:10]
        
        # 3. RÉSERVATIONS EN ATTENTE URGENTES (plus de 2 heures)
        urgent_time = timezone.now() - timedelta(hours=2)
        urgent_pending_reservations = Reservation.objects.filter(
            status='pending',
            created_at__lte=urgent_time
        ).select_related('client', 'room', 'room__room_type')[:5]
        
        # 4. SÉJOURS EN COURS
        current_stays = Reservation.objects.filter(
            status='checked_in'
        ).select_related('client', 'room', 'room__room_type').order_by('check_out')[:10]
        
        # 5. CHAMBRES NÉCESSITANT ATTENTION
        rooms_needing_attention = Room.objects.filter(
            status__in=['cleaning', 'maintenance']
        ).select_related('room_type')[:5]
        
        # 6. RÉSERVATIONS RÉCENTES (7 derniers jours)
        recent_reservations = Reservation.objects.filter(
            created_at__date__gte=today - timedelta(days=7)
        ).select_related('client', 'room', 'room__room_type').order_by('-created_at')[:5]
        
        # === MISE À JOUR DU CONTEXTE COMPLET AVEC TOUTES LES DONNÉES ===
        context.update({
            # Statistiques principales
            **room_stats,
            **financial_stats,
            'reservation_stats': reservation_stats,
            
            # KPIs et indicateurs
            'kpis': kpis,
            'mini_stats': mini_stats,
            'revpar': revpar,
            'adr': adr,
            
            # Données pour graphiques
            **chart_data,
            
            # DONNÉES TEMPS RÉEL CORRIGÉES - MOUVEMENTS DU JOUR
            'today_reservations': today_reservations[:10],  # LIMIT À 10 POUR LE TEMPLATE
            'today_reservations_count': len(today_reservations),
            'today_arrivals': today_arrivals,
            'today_departures': today_departures,
            
            # RÉSERVATIONS EN ATTENTE (toutes + urgentes)
            'pending_reservations': pending_reservations,
            'pending_reservations_count': pending_reservations.count(),
            'urgent_pending_reservations': urgent_pending_reservations,
            'urgent_pending_reservations_count': urgent_pending_reservations.count(),
            
            # Autres données temps réel
            'current_stays': current_stays,
            'recent_reservations': recent_reservations,
            'rooms_needing_attention': rooms_needing_attention,
            
            # Quick Actions
            'quick_actions': [
                {'url': 'hotel_reservations:reservation_list', 'bg_class': 'bg-primary', 'icon': 'fas fa-book', 'label': 'Réservations', 'notification_count': reservation_stats['pending']},
                {'url': 'hotel_rooms:room_list', 'bg_class': 'bg-success', 'icon': 'fas fa-bed', 'label': 'Chambres', 'notification_count': room_stats['cleaning_rooms_count']},
                {'url': 'hotel_payments:payment_list', 'bg_class': 'bg-warning', 'icon': 'fas fa-money-bill', 'label': 'Paiements', 'notification_count': financial_stats['pending_payments_count']},
                {'url': 'hotel_accounts:user_list', 'bg_class': 'bg-info', 'icon': 'fas fa-users', 'label': 'Utilisateurs', 'notification_count': 0},
            ],
        })
        
        # === STATISTIQUES DES OFFRES (si installé) ===
        if OFFERS_APP_INSTALLED:
            try:
                from offers.models import Offer, OfferReservation
                
                offer_stats = [
                    {'bg_class': 'bg-primary', 'icon': 'fas fa-tags', 'value': Offer.objects.count(), 'label': 'Total Offres'},
                    {'bg_class': 'bg-success', 'icon': 'fas fa-check-circle', 'value': Offer.objects.filter(status='active', start_date__lte=timezone.now(), end_date__gte=timezone.now()).count(), 'label': 'Offres Actives'},
                    {'bg_class': 'bg-warning', 'icon': 'fas fa-book', 'value': OfferReservation.objects.count(), 'label': 'Réservations Offres'},
                    {'bg_class': 'bg-danger', 'icon': 'fas fa-exclamation-circle', 'value': OfferReservation.objects.filter(status='pending').count(), 'label': 'Offres en Attente'},
                ]
                
                context.update({
                    'offer_stats': offer_stats,
                    'recent_offers': Offer.objects.all().order_by('-created_at')[:5],
                })
            except Exception as e:
                print(f"⚠️ Erreur dans les statistiques des offres: {e}")
        
        print("✅ Contexte mis à jour avec données CORRIGÉES")
        print(f"📊 Mouvements du jour - Total: {len(today_reservations)}, Arrivées: {today_arrivals.count()}, Départs: {today_departures.count()}")
        print(f"📋 Réservations en attente - Total: {pending_reservations.count()}, Urgentes: {urgent_pending_reservations.count()}")
        print(f"=== PERFORMANCE ===")
        print(f"Temps d'exécution: {(timezone.now() - current_time).total_seconds():.2f}s")
        
    except Exception as e:
        print(f"❌ ERREUR dans admin_dashboard: {str(e)}")
        import traceback
        traceback.print_exc()
        
        # Données de secours avec graphiques par défaut
        context.update({
            'error': True,
            'error_message': str(e),
            'demo_data': True,
            'reservation_stats': {
                'total': 12, 'pending': 2, 'confirmed': 4, 'checked_in': 3, 
                'checked_out': 2, 'cancelled': 1, 'today_arrivals': 2, 'today_departures': 1
            },
            'total_rooms': 25,
            'available_rooms_count': 15,
            'occupied_rooms_count': 8,
            'reserved_rooms_count': 2,
            'today_revenue': 285000,
            'monthly_revenue': 4250000,
            'occupancy_rate': 32.0,
            'cleaning_rooms_count': 3,
            'maintenance_rooms_count': 2,
            'pending_payments_count': 1,
            
            # Données par défaut pour les graphiques
            'chart_labels': ['01/11', '02/11', '03/11', '04/11', '05/11', '06/11', '07/11'],
            'chart_revenues': [250000, 180000, 320000, 285000, 410000, 380000, 295000],
            'chart_occupancy': [28.0, 20.0, 36.0, 32.0, 44.0, 40.0, 32.0],
            'chart_reservations': [3, 2, 5, 4, 6, 5, 4],
            
            # Données de secours pour les sections critiques
            'today_reservations': [],
            'today_arrivals': [],
            'today_departures': [],
            'pending_reservations': [],
            'urgent_pending_reservations': [],
            'current_stays': [],
        })
    
    print(f"=== FIN admin_dashboard ===")
    return render(request, 'accounts/admin_dashboard.html', context)


#===========================
#Reception
#===========================

@login_required
def reception_dashboard(request):
    """Tableau de bord spécifique pour le personnel de réception"""
    print(f"🔍 reception_dashboard appelé - User: {request.user.username}, Type: {request.user.user_type}")
    
    # Vérification que c'est bien un personnel de réception
    if not is_reception_staff(request.user):
        print(f"🔍 ACCÈS REFUSÉ - Redirection vers dashboard")
        messages.error(request, "Accès réservé au personnel de réception.")
        return redirect('accounts:dashboard')
    
    # Logique spécifique au personnel de réception
    today = timezone.now().date()
    
    # Import des modèles
    from rooms.models import Room
    from reservations.models import Reservation
    
    # Arrivées du jour
    today_arrivals = Reservation.objects.filter(
        check_in=today,
        status__in=['confirmed', 'checked_in']
    ).select_related('client', 'room', 'room__room_type').order_by('check_in')
    
    # Départs du jour
    today_departures = Reservation.objects.filter(
        check_out=today,
        status__in=['checked_in', 'confirmed']
    ).select_related('client', 'room', 'room__room_type').order_by('check_out')
    
    # Séjours en cours
    current_stays = Reservation.objects.filter(
        status='checked_in'
    ).select_related('client', 'room', 'room__room_type').order_by('check_out')[:10]
    
    # Statistiques des chambres
    total_rooms = Room.objects.filter(is_active=True).count()
    available_rooms_count = Room.objects.filter(status='available', is_active=True).count()
    cleaning_rooms_count = Room.objects.filter(status='cleaning', is_active=True).count()
    
    context = {
        'page_title': 'Dashboard Réception',
        'user': request.user,
        'today': today,
        'today_arrivals': today_arrivals,
        'today_departures': today_departures,
        'current_stays': current_stays,
        'total_rooms': total_rooms,
        'available_rooms_count': available_rooms_count,
        'cleaning_rooms_count': cleaning_rooms_count,
        'reservation_stats': {
            'today_arrivals': today_arrivals.count(),
            'today_departures': today_departures.count(),
            'checked_in': current_stays.count(),
        },
    }
    
    return render(request, 'accounts/reception_dashboard.html', context)

# -------------------------
# DECONNEXION
# -------------------------
def logout_view(request):
    """Déconnecte l'utilisateur et redirige vers la page de connexion."""
    logout(request)
    messages.success(request, _("Vous êtes déconnecté avec succès."))
    return redirect('hotel_accounts:login')

# -------------------------
# GESTION DES UTILISATEURS (STAFF)
# -------------------------
@login_required
@user_passes_test(is_staff)
def user_list_view(request):
    """Affiche la liste des utilisateurs avec filtres et exportation."""
    export_type = request.GET.get('export')
    if export_type in ['pdf', 'excel', 'csv']:
        return export_users(request, export_type)
    
    users = CustomUser.objects.all().select_related().order_by('-date_joined')
    role_filter = request.GET.get('role')
    is_active_filter = request.GET.get('is_active')
    search_query = request.GET.get('search')
    
    if role_filter == 'client':
        users = users.filter(is_staff=False, is_superuser=False)
    elif role_filter == 'staff':
        users = users.filter(is_staff=True, is_superuser=False)
    elif role_filter == 'admin':
        users = users.filter(is_superuser=True)
    
    if is_active_filter == 'true':
        users = users.filter(is_active=True)
    elif is_active_filter == 'false':
        users = users.filter(is_active=False)
    
    if search_query:
        users = users.filter(
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(phone_number__icontains=search_query)
        )
    
    total_users = CustomUser.objects.count()
    clients_count = CustomUser.objects.filter(is_staff=False, is_superuser=False).count()
    staff_count = CustomUser.objects.filter(is_staff=True, is_superuser=False).count()
    admins_count = CustomUser.objects.filter(is_superuser=True).count()
    
    paginator = Paginator(users, 25)
    page = request.GET.get('page')
    try:
        users_paginated = paginator.page(page)
    except PageNotAnInteger:
        users_paginated = paginator.page(1)
    except EmptyPage:
        users_paginated = paginator.page(paginator.num_pages)
    
    context = {
        'users': users_paginated,
        'total_users': total_users,
        'clients_count': clients_count,
        'staff_count': staff_count,
        'admins_count': admins_count,
        'is_paginated': users_paginated.has_other_pages(),
        'page_obj': users_paginated,
    }
    return render(request, 'accounts/user_list.html', context)

@login_required
@user_passes_test(is_staff)
def user_create_view(request):
    """Crée un nouvel utilisateur (réservé au personnel)."""
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f'✅ Utilisateur {user.get_full_name()} créé avec succès !')
            return redirect('hotel_accounts:user_list')
        else:
            messages.error(request, _('Veuillez corriger les erreurs dans le formulaire.'))
    else:
        form = CustomUserCreationForm()
    
    return render(request, 'accounts/user_form.html', {'form': form})

@login_required
@user_passes_test(is_staff)
def user_edit_view(request, pk):
    """Modifie un utilisateur existant (réservé au personnel)."""
    user = get_object_or_404(CustomUser, pk=pk)
    if request.method == 'POST':
        form = CustomUserChangeForm(request.POST, instance=user)
        if form.is_valid():
            user = form.save()
            messages.success(request, f'✅ Utilisateur {user.get_full_name()} modifié avec succès !')
            return redirect('hotel_accounts:user_detail', pk=user.pk)
        else:
            messages.error(request, _('Veuillez corriger les erreurs dans le formulaire.'))
    else:
        form = CustomUserChangeForm(instance=user)
    
    return render(request, 'accounts/user_form.html', {'form': form, 'user': user})

@login_required
@user_passes_test(is_staff)
def user_detail_view(request, pk):
    """Affiche les détails d'un utilisateur (réservé au personnel)."""
    user = get_object_or_404(CustomUser, pk=pk)
    return render(request, 'accounts/user_detail.html', {'user': user})

@login_required
@user_passes_test(is_staff)
def user_delete_view(request, pk):
    """Supprime un utilisateur (réservé au personnel)."""
    user = get_object_or_404(CustomUser, pk=pk)
    if user == request.user:
        messages.error(request, _('❌ Vous ne pouvez pas supprimer votre propre compte.'))
        return redirect('hotel_accounts:user_list')
    
    if request.method == 'POST':
        try:
            user_name = user.get_full_name()
            user.delete()
            messages.success(request, f'✅ Utilisateur {user_name} supprimé avec succès !')
            return redirect('hotel_accounts:user_list')
        except Exception as e:
            messages.error(request, f'❌ Erreur lors de la suppression : {str(e)}')
            return redirect('hotel_accounts:user_detail', pk=user.pk)
    
    return render(request, 'accounts/user_confirm_delete.html', {'user': user})

@login_required
@user_passes_test(is_staff)
def user_toggle_active(request, pk):
    """Active ou désactive un utilisateur (réservé au personnel)."""
    user = get_object_or_404(CustomUser, pk=pk)
    if user == request.user:
        messages.error(request, _("❌ Vous ne pouvez pas désactiver votre propre compte."))
        return redirect('hotel_accounts:user_detail', pk=user.pk)
    
    user.is_active = not user.is_active
    user.save()
    action = _("activé") if user.is_active else _("désactivé")
    messages.success(request, f"✅ Utilisateur {user.get_full_name()} {action} avec succès.")
    return redirect('hotel_accounts:user_detail', pk=user.pk)

# -------------------------
# FONCTIONS D'EXPORT
# -------------------------
def export_users(request, export_type):
    """Exporte la liste des utilisateurs dans différents formats."""
    users = CustomUser.objects.all().select_related().order_by('-date_joined')
    role_filter = request.GET.get('role')
    is_active_filter = request.GET.get('is_active')
    search_query = request.GET.get('search')
    
    if role_filter == 'client':
        users = users.filter(is_staff=False, is_superuser=False)
    elif role_filter == 'staff':
        users = users.filter(is_staff=True, is_superuser=False)
    elif role_filter == 'admin':
        users = users.filter(is_superuser=True)
    
    if is_active_filter == 'true':
        users = users.filter(is_active=True)
    elif is_active_filter == 'false':
        users = users.filter(is_active=False)
    
    if search_query:
        users = users.filter(
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(phone_number__icontains=search_query)
        )
    
    timestamp = timezone.now().strftime("%Y%m%d_%H%M%S")
    
    if export_type == 'csv':
        return export_users_csv(users, timestamp)
    elif export_type == 'excel':
        return export_users_excel(users, timestamp)
    elif export_type == 'pdf':
        return export_users_pdf(request, users, timestamp)
    else:
        return HttpResponse(_("Format d'export non supporté"), status=400)

def export_users_csv(users, timestamp):
    """Exporte la liste des utilisateurs en CSV."""
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="utilisateurs_{timestamp}.csv"'
    response.write('\ufeff')
    writer = csv.writer(response, delimiter=';')
    writer.writerow([
        'Nom Complet', 'Email', 'Téléphone', 'Type Utilisateur', 
        'Rôle Système', 'Statut', 'Date Inscription', 'Dernière Connexion'
    ])
    for user in users:
        writer.writerow([
            user.get_full_name(),
            user.email,
            user.phone_number or 'Non renseigné',
            user.get_user_type_display(),
            'Administrateur' if user.is_superuser else 'Personnel' if user.is_staff else 'Client',
            'Actif' if user.is_active else 'Inactif',
            user.date_joined.strftime('%d/%m/%Y %H:%M'),
            user.last_login.strftime('%d/%m/%Y %H:%M') if user.last_login else 'Jamais'
        ])
    return response

def export_users_excel(users, timestamp):
    """Exporte la liste des utilisateurs en Excel avec openpyxl."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Utilisateurs"
    
    # En-têtes
    headers = [
        'Nom Complet', 'Email', 'Téléphone', 'Type Utilisateur', 
        'Rôle Système', 'Statut', 'Date Inscription', 'Dernière Connexion'
    ]
    ws.append(headers)
    
    # Style pour les en-têtes
    header_font = Font(bold=True)
    header_alignment = Alignment(horizontal='center', vertical='center')
    border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'), bottom=Side(style='thin'))
    
    for cell in ws[1]:
        cell.font = header_font
        cell.alignment = header_alignment
        cell.border = border
    
    # Données
    for user in users:
        ws.append([
            user.get_full_name(),
            user.email,
            user.phone_number or 'Non renseigné',
            user.get_user_type_display(),
            'Administrateur' if user.is_superuser else 'Personnel' if user.is_staff else 'Client',
            'Actif' if user.is_active else 'Inactif',
            user.date_joined.strftime('%d/%m/%Y %H:%M'),
            user.last_login.strftime('%d/%m/%Y %H:%M') if user.last_login else 'Jamais'
        ])
    
    # Ajuster la largeur des colonnes
    for col in ws.columns:
        max_length = 0
        column = col[0].column_letter
        for cell in col:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = (max_length + 2) * 1.2
        ws.column_dimensions[column].width = adjusted_width
    
    # Sauvegarde dans un buffer
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="utilisateurs_{timestamp}.xlsx"'
    response.write(buffer.getvalue())
    return response

def export_users_pdf(request, users, timestamp):
    """Exporte la liste des utilisateurs en PDF avec WeasyPrint."""
    try:
        from weasyprint import HTML, CSS
        context = {
            'users': users,
            'export_date': timezone.now().strftime('%d/%m/%Y à %H:%M'),
            'total_users': users.count(),
        }
        html_string = render_to_string('accounts/export/users_pdf.html', context)
        css = CSS(string='''
            @page { margin: 1cm; }
            table { width: 100%; border-collapse: collapse; }
            th, td { border: 1px solid black; padding: 8px; text-align: left; }
            th { background-color: #f2f2f2; font-weight: bold; }
            h1 { text-align: center; }
        ''')
        html = HTML(string=html_string, base_url=request.build_absolute_uri('/'))
        result = html.write_pdf(stylesheets=[css])
        response = HttpResponse(result, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="utilisateurs_{timestamp}.pdf"'
        return response
    except ImportError:
        return HttpResponse(
            _("L'export PDF n'est pas disponible. Installez WeasyPrint: pip install weasyprint"),
            status=501
        )
    except Exception as e:
        print(f"Erreur PDF: {str(e)}")
        return HttpResponse(
            f"Erreur lors de la génération du PDF: {str(e)}",
            status=500
        )

# -------------------------
# API POUR DASHBOARD
# -------------------------
@login_required
@user_passes_test(is_staff)
def admin_api(request):
    """Fournit des données en temps réel pour le tableau de bord admin."""
    today = timezone.now().date()
    try:
        data = {
            'monthly_revenue': float(Payment.objects.filter(
                created_at__date__gte=today.replace(day=1),
                status='completed'
            ).aggregate(total=Sum('amount'))['total'] or 0),
            'occupancy_rate': round((Reservation.objects.filter(
                status='checked_in'
            ).values('room').distinct().count() / Room.objects.count() * 100), 1) 
            if Room.objects.count() > 0 else 0,
            'current_guests': Reservation.objects.filter(status='checked_in').count(),
            'available_rooms': Room.objects.filter(status='available').count(),
            'today_revenue': float(Payment.objects.filter(
                created_at__date=today,
                status='completed'
            ).aggregate(total=Sum('amount'))['total'] or 0),
            'today_arrivals': Reservation.objects.filter(
                check_in=today,
                status__in=['confirmed', 'checked_in']
            ).count(),
            'today_departures': Reservation.objects.filter(
                check_out=today,
                status__in=['checked_in', 'confirmed']
            ).count(),
            'payment_methods_stats': list(Payment.objects.filter(
                status='completed'
            ).values('method__name').annotate(
                count=Count('id'),
                total_amount=Sum('amount')
            ).order_by('-total_amount')),
        }
        return JsonResponse(data)
    except Exception as e:
        print(f"Erreur dans admin_api: {e}")
        return JsonResponse({'error': str(e)}, status=500)


# === FONCTIONS DE VÉRIFICATION DES PERMISSIONS ===
def is_admin_user(user):
    """Vérifie si l'utilisateur a les droits d'administration"""
    return (user.is_staff or user.is_superuser or 
            getattr(user, 'user_type', '') in ['management', 'admin'])

from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.contrib import messages

def is_reception_staff(user):
    """Vérifie si l'utilisateur est du personnel de réception"""
    return getattr(user, 'user_type', '') == 'reception'

def reception_required(view_func):
    """Décorateur pour les vues réservées à la réception - CORRIGÉ"""
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if not is_reception_staff(request.user):
            messages.error(request, "Accès réservé au personnel de réception.")
            return redirect('accounts:dashboard')
        # Appeler la vue originale et RETOURNER sa réponse
        return view_func(request, *args, **kwargs)
    return _wrapped_view

def admin_or_reception_required(view_func):
    """Décorateur pour les vues accessibles aux admins et réception"""
    def _wrapped_view(request, *args, **kwargs):
        if not (is_admin_user(request.user) or is_reception_staff(request.user)):
            from django.contrib import messages
            from django.shortcuts import redirect
            messages.error(request, "Accès non autorisé.")
            return redirect('accounts:dashboard')
        return view_func(request, *args, **kwargs)
    return _wrapped_view

@login_required
def reception_dashboard(request):
    """Tableau de bord spécifique pour le personnel de réception"""
    print(f"🔍 reception_dashboard appelé - User: {request.user.username}, Type: {request.user.user_type}")
    
    # Vérification que c'est bien un personnel de réception
    if not is_reception_staff(request.user):
        print(f"🔍 ACCÈS REFUSÉ - Redirection vers dashboard")
        messages.error(request, "Accès réservé au personnel de réception.")
        return redirect('accounts:dashboard')
    
    # Logique spécifique au personnel de réception
    today = timezone.now().date()
    
    # Import des modèles
    from rooms.models import Room
    from reservations.models import Reservation
    
    # Arrivées du jour
    today_arrivals = Reservation.objects.filter(
        check_in=today,
        status__in=['confirmed', 'checked_in']
    ).select_related('client', 'room', 'room__room_type').order_by('check_in')
    
    # Départs du jour
    today_departures = Reservation.objects.filter(
        check_out=today,
        status__in=['checked_in', 'confirmed']
    ).select_related('client', 'room', 'room__room_type').order_by('check_out')
    
    # Séjours en cours
    current_stays = Reservation.objects.filter(
        status='checked_in'
    ).select_related('client', 'room', 'room__room_type').order_by('check_out')[:10]
    
    # Statistiques des chambres
    total_rooms = Room.objects.filter(is_active=True).count()
    available_rooms_count = Room.objects.filter(status='available', is_active=True).count()
    cleaning_rooms_count = Room.objects.filter(status='cleaning', is_active=True).count()
    
    context = {
        'page_title': 'Dashboard Réception',
        'user': request.user,
        'today': today,
        'today_arrivals': today_arrivals,
        'today_departures': today_departures,
        'current_stays': current_stays,
        'total_rooms': total_rooms,
        'available_rooms_count': available_rooms_count,
        'cleaning_rooms_count': cleaning_rooms_count,
        'reservation_stats': {
            'today_arrivals': today_arrivals.count(),
            'today_departures': today_departures.count(),
            'checked_in': current_stays.count(),
        },
    }
    
    return render(request, 'accounts/reception_dashboard.html', context)



# -------------------------
# ALIAS POUR COMPATIBILITÉ
# -------------------------
@login_required
def user_list(request):
    """Liste des utilisateurs avec restrictions pour la réception"""
    if is_reception_staff(request.user):
        # La réception voit seulement les clients en lecture seule
        users = CustomUser.objects.filter(user_type='client')
        template = 'accounts/user_list_reception.html'
    else:
        # Les admins voient tous les utilisateurs
        users = CustomUser.objects.all()
        template = 'accounts/user_list.html'
    
    # Filtrage par type d'utilisateur
    user_type = request.GET.get('user_type')
    if user_type:
        users = users.filter(user_type=user_type)
    
    context = {
        'users': users,
        'page_title': 'Gestion des Utilisateurs'
    }
    
    return render(request, template, context)

