from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse, HttpResponse
from django.conf import settings
import json
import csv
import xlwt
from datetime import datetime, timedelta
import tempfile
from io import BytesIO

from .models import Payment, PaymentMethod, TransactionLog
from reservations.models import Reservation
from .forms import PaymentMethodForm, OrangeMoneyPaymentForm, WavePaymentForm, CashPaymentForm


from django.utils import timezone
from django.db.models import Count, Sum, Q, Avg
from django.core.paginator import Paginator
from django.template.loader import render_to_string
from django.core.mail import send_mail
from django.utils.html import strip_tags




# =====================================================================
# SERVICE ORANGE MONEY SIMPLIFIÉ (direct dans views.py)
# =====================================================================
import logging
logger = logging.getLogger('payments')

class OrangeMoneyService:
    def _init_(self):
        self.playground_mode = True

    def initiate_payment(self, payment_data):
        """Simuler un paiement Orange Money"""
        logger.info(f"Simulation paiement Orange Money: {payment_data}")
        return {
            'success': True,
            'transaction_id': f"OM_SIM_{payment_data.get('order_id', '')}",
            'status': 'SUCCESS',
            'message': 'Paiement Orange Money simulé avec succès'
        }

    def check_payment_status(self, order_id):
        return {
            'success': True,
            'status': 'SUCCESS',
            'order_id': order_id,
            'message': 'Statut simulé - Paiement réussi'
        }

    def direct_payment(self, payment_data):
        return {
            'success': True,
            'transaction_id': f"OM_DIRECT_{payment_data.get('order_id', '')}",
            'status': 'SUCCESS',
            'message': 'Paiement direct simulé avec succès'
        }



# =====================================================================
# PATCH POUR CORRIGER L'ERREUR OPENSSL DANS REPORTLAB
# =====================================================================

import hashlib
import reportlab.pdfbase.pdfdoc

# Patch pour contourner l'erreur 'usedforsecurity' dans OpenSSL
try:
    original_md5 = reportlab.pdfbase.pdfdoc.md5
    
    def patched_md5(*args, **kwargs):
        # Supprimer l'argument usedforsecurity s'il est présent
        if 'usedforsecurity' in kwargs:
            kwargs.pop('usedforsecurity')
        return original_md5(*args, **kwargs)
    
    reportlab.pdfbase.pdfdoc.md5 = patched_md5
except (AttributeError, ImportError):
    pass

# Import ReportLab après le patch
from reportlab.pdfgen import canvas as reportlab_canvas
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.units import inch

# Autres imports PDF
from weasyprint import HTML
from xhtml2pdf import pisa

# =====================================================================
# FONCTIONS UTILITAIRES
# =====================================================================

def is_staff(user):
    return user.is_staff or user.is_superuser or getattr(user, 'user_type', '') in ['admin', 'manager', 'reception']

def process_orange_money_payment(payment, phone_number, pin_code=None):
    """Traiter un paiement Orange Money via l'API"""
    orange_money = OrangeMoneyService()
    
    payment_data = {
        'amount': int(payment.amount),
        'phone_number': phone_number,
        'order_id': str(payment.payment_id),
        'description': f'Réservation #{payment.reservation.id} - Hôtel Sénégalais'
    }
    
    # Si PIN fourni, utiliser le paiement direct
    if pin_code:
        payment_data['pin_code'] = pin_code
        result = orange_money.direct_payment(payment_data)
    else:
        # Sinon, utiliser le flux de redirection
        result = orange_money.initiate_payment(payment_data)
    
    return result

def simulate_wave_payment(phone_number, pin_code, amount):
    """Simule un paiement Wave - toujours réussi en développement"""
    return True

# =====================================================================
# VUES DE PAIEMENT - CLIENT
# =====================================================================

@login_required
def payment_method_selection(request, reservation_id):
    reservation = get_object_or_404(Reservation, id=reservation_id, client=request.user)
    
    # Vérifications de sécurité
    if reservation.status not in ['pending', 'confirmed']:
        messages.error(request, "Cette réservation ne peut pas être payée.")
        return redirect('reservations:reservation_detail', reservation.id)
    
    if reservation.payments.filter(status='completed').exists():
        messages.warning(request, "Cette réservation a déjà été payée.")
        return redirect('reservations:reservation_detail', reservation.id)
    
    if request.method == 'POST':
        form = PaymentMethodForm(request.POST)
        if form.is_valid():
            method = form.cleaned_data['method']
            
            # Créer un paiement
            payment = Payment.objects.create(
                reservation=reservation,
                user=request.user,
                amount=reservation.total_price,
                method=method,
                status='pending'
            )
            
            # Redirection selon la méthode de paiement
            if method.name == 'orange_money':
                return redirect('payments:orange_money_payment', payment_id=payment.payment_id)
            elif method.name == 'wave':
                return redirect('payments:wave_payment', payment_id=payment.payment_id)
            elif method.name == 'cash':
                return redirect('payments:cash_payment', payment_id=payment.payment_id)
            elif method.name == 'card':
                return redirect('payments:card_payment', payment_id=payment.payment_id)
            else:
                return redirect('payments:orange_money_payment', payment_id=payment.payment_id)
    else:
        form = PaymentMethodForm()
    
    return render(request, 'payments/method_selection.html', {
        'form': form,
        'reservation': reservation,
        'total_amount': reservation.total_price
    })

@login_required
def orange_money_payment(request, payment_id):
    payment = get_object_or_404(Payment, payment_id=payment_id, user=request.user)
    
    if request.method == 'POST':
        form = OrangeMoneyPaymentForm(request.POST)
        if form.is_valid():
            phone_number = form.cleaned_data['phone_number']
            pin_code = form.cleaned_data.get('pin_code')
            
            # Traiter le paiement via l'API Orange Money
            result = process_orange_money_payment(payment, phone_number, pin_code)
            
            if result['success']:
                if 'payment_url' in result:
                    # Redirection vers le portail Orange Money
                    return redirect(result['payment_url'])
                else:
                    # Paiement direct réussi
                    payment.mark_as_paid(
                        transaction_id=result['transaction_id'],
                        operator_reference=f"OM_{payment.payment_id}"
                    )
                    messages.success(request, _("Paiement Orange Money effectué avec succès !"))
                    return redirect('payments:payment_success', payment_id=payment.payment_id)
            else:
                messages.error(request, _(f"Échec du paiement: {result['message']}"))
                return redirect('payments:payment_failed', payment_id=payment.payment_id)
    else:
        form = OrangeMoneyPaymentForm()
    
    return render(request, 'payments/orange_money.html', {
        'form': form,
        'payment': payment
    })

@login_required
def orange_money_callback(request):
    """Callback après paiement Orange Money"""
    try:
        order_id = request.GET.get('order_id')
        status = request.GET.get('status')
        
        if not order_id:
            return redirect('payments:payment_failed')
        
        # Récupérer le paiement
        payment = get_object_or_404(Payment, payment_id=order_id)
        
        if status == 'SUCCESS':
            # Vérifier le statut via l'API
            orange_money = OrangeMoneyService()
            status_result = orange_money.check_payment_status(order_id)
            
            if status_result['success'] and status_result['status'] == 'SUCCESS':
                payment.mark_as_paid(
                    transaction_id=f"OM_{order_id}",
                    operator_reference=f"REF_{order_id}"
                )
                messages.success(request, _("Paiement Orange Money effectué avec succès !"))
                return redirect('payments:payment_success', payment_id=payment.payment_id)
            else:
                messages.error(request, _("Échec de la confirmation du paiement."))
                return redirect('payments:payment_failed', payment_id=payment.payment_id)
        else:
            messages.error(request, _("Paiement annulé ou échoué."))
            return redirect('payments:payment_failed', payment_id=payment.payment_id)
            
    except Exception as e:
        logger.error(f"Erreur callback Orange Money: {str(e)}")
        messages.error(request, _("Erreur lors du traitement du paiement."))
        return redirect('payments:payment_failed')

@login_required
def wave_payment(request, payment_id):
    payment = get_object_or_404(Payment, payment_id=payment_id, user=request.user)
    
    if request.method == 'POST':
        form = WavePaymentForm(request.POST)
        if form.is_valid():
            phone_number = form.cleaned_data['phone_number']
            pin_code = form.cleaned_data['pin_code']
            
            success = simulate_wave_payment(phone_number, pin_code, payment.amount)
            
            if success:
                payment.mark_as_paid(
                    transaction_id=f"WAVE_{payment.payment_id}",
                    operator_reference=f"REF_{payment.payment_id}"
                )
                messages.success(request, _("Paiement Wave effectué avec succès !"))
                return redirect('payments:payment_success', payment_id=payment.payment_id)
            else:
                messages.error(request, _("Échec du paiement. Veuillez réessayer."))
                return redirect('payments:payment_failed', payment_id=payment.payment_id)
    else:
        form = WavePaymentForm()
    
    return render(request, 'payments/wave.html', {
        'form': form,
        'payment': payment
    })

@login_required
def cash_payment(request, payment_id):
    payment = get_object_or_404(Payment, payment_id=payment_id, user=request.user)
    
    if request.method == 'POST':
        form = CashPaymentForm(request.POST)
        if form.is_valid():
            payment.mark_as_paid()
            messages.success(request, _(
                "Votre réservation est confirmée ! "
                "Vous paierez en espèces à votre arrivée à l'hôtel."
            ))
            return redirect('payments:payment_success', payment_id=payment.payment_id)
    else:
        form = CashPaymentForm()
    
    return render(request, 'payments/cash.html', {
        'form': form,
        'payment': payment
    })

@login_required
def card_payment(request, payment_id):
    payment = get_object_or_404(Payment, payment_id=payment_id, user=request.user)
    
    if request.method == 'POST':
        try:
            payment.mark_as_paid(
                transaction_id=f"CARD_{payment.payment_id}",
                operator_reference=f"REF_{payment.payment_id}"
            )
            messages.success(request, _("Paiement par carte effectué avec succès !"))
            return redirect('payments:payment_success', payment_id=payment.payment_id)
            
        except Exception as e:
            messages.error(request, _("Erreur lors du traitement du paiement."))
            return redirect('payments:payment_failed', payment_id=payment.payment_id)
    
    else:
        return render(request, 'payments/card.html', {
            'payment': payment
        })

@login_required
def payment_success(request, payment_id):
    payment = get_object_or_404(Payment, payment_id=payment_id, user=request.user)
    
    # Envoyer un email de confirmation
    subject = f'Confirmation de paiement - Réservation #{payment.reservation.id}'
    html_message = render_to_string('payments/emails/payment_success.html', {
        'user': request.user,
        'payment': payment
    })
    plain_message = strip_tags(html_message)
    
    send_mail(
        subject,
        plain_message,
        'noreply@hotelsenegalais.sn',
        [request.user.email],
        html_message=html_message
    )
    
    return render(request, 'payments/success.html', {'payment': payment})

@login_required
def payment_failed(request, payment_id):
    payment = get_object_or_404(Payment, payment_id=payment_id, user=request.user)
    return render(request, 'payments/failed.html', {'payment': payment})

# =====================================================================
# VUES CLIENT - HISTORIQUE ET GESTION
# =====================================================================

@login_required
def payment_history_client(request):
    """Vue pour les clients - seulement leurs paiements"""
    payments = Payment.objects.filter(
        user=request.user
    ).select_related(
        'reservation', 
        'reservation__room',
        'method'
    ).order_by('-created_at')
    
    context = {
        'payments': payments,
    }
    return render(request, 'payments/history.html', context)

@login_required
def payment_detail(request, payment_id):
    """Détails d'un paiement spécifique"""
    payment = get_object_or_404(
        Payment.objects.select_related(
            'reservation', 
            'reservation__client', 
            'reservation__room'
        ),
        id=payment_id
    )
    
    # Vérifier que l'utilisateur a le droit de voir ce paiement
    if payment.reservation.client != request.user and not request.user.is_staff:
        from django.http import HttpResponseForbidden
        return HttpResponseForbidden("Vous n'avez pas accès à ce paiement")
    
    context = {
        'payment': payment,
    }
    return render(request, 'payments/payment_detail.html', context)

@login_required
def download_invoice(request, payment_id):
    """Télécharger la facture en PDF"""
    payment = get_object_or_404(
        Payment.objects.select_related(
            'reservation', 
            'reservation__room',
            'method'
        ),
        id=payment_id
    )
    
    # Vérifier les permissions
    if payment.user != request.user:
        messages.error(request, "Vous n'avez pas accès à cette facture.")
        return redirect('payments:my_payments')
    
    # Vérifier que le paiement est complété
    if payment.status != 'completed':
        messages.warning(request, "La facture n'est disponible que pour les paiements complétés.")
        return redirect('payments:payment_detail', payment_id=payment_id)
    
    # Générer le PDF
    html_string = render_to_string('payments/invoice_pdf.html', {
        'payment': payment,
        'hotel_name': 'Hôtel Sénégalais',
        'hotel_address': 'Dakar, Sénégal',
        'hotel_phone': '+221 77 394 15 73',
        'hotel_email': 'contact@hotelsenegalais.sn',
    })
    
    # Créer le PDF
    html = HTML(string=html_string)
    pdf_file = html.write_pdf()
    
    # Préparer la réponse
    response = HttpResponse(pdf_file, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="facture_{payment.id}_{payment.created_at.strftime("%Y%m%d")}.pdf"'
    
    return response

@login_required
def download_receipt(request, payment_id):
    """Télécharger le reçu en PDF"""
    payment = get_object_or_404(
        Payment.objects.select_related(
            'reservation', 
            'reservation__client', 
            'reservation__room'
        ), 
        id=payment_id
    )
    
    # Rendu du template HTML
    html_string = render_to_string('payments/partials/receipt_template.html', {
        'payment': payment
    })
    
    # Création du PDF
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="receipt_{payment.id}.pdf"'
    
    # Conversion HTML en PDF
    pisa_status = pisa.CreatePDF(html_string, dest=response)
    
    if pisa_status.err:
        return HttpResponse('Erreur lors de la génération du PDF')
    
    return response

@login_required
def delete_payment(request, payment_id):
    """Supprimer un paiement"""
    if request.method == 'POST':
        payment = get_object_or_404(Payment, id=payment_id)
        
        # Vérifier les permissions
        if payment.user != request.user:
            messages.error(request, "Vous n'avez pas la permission de supprimer ce paiement.")
            return redirect('payments:my_payments')
        
        # Vérifier que le paiement peut être supprimé
        if payment.status not in ['pending', 'failed']:
            messages.error(request, "Seuls les paiements en attente ou échoués peuvent être supprimés.")
            return redirect('payments:my_payments')
        
        # Supprimer le paiement
        payment_id_str = str(payment.payment_id)
        payment.delete()
        
        messages.success(request, f"Le paiement #{payment_id_str} a été supprimé avec succès.")
        return redirect('payments:my_payments')
    
    return redirect('payments:my_payments')

# =====================================================================
# VUES ADMIN - HISTORIQUE ET GESTION
# =====================================================================

@login_required
@user_passes_test(is_staff)
def payment_history(request):
    """Vue ADMIN seulement - Historique complet des paiements"""
    
    # Base queryset avec optimisations
    payments = Payment.objects.all().select_related(
        'reservation', 
        'reservation__client', 
        'reservation__room'
    ).order_by('-created_at')
    
    # Filtres
    status = request.GET.get('status')
    if status:
        payments = payments.filter(status=status)
    
    period = request.GET.get('period')
    if period == 'today':
        today = timezone.now().date()
        payments = payments.filter(created_at__date=today)
    
    # Export des données
    export_format = request.GET.get('export')
    if export_format:
        return export_payments(request, payments, export_format)
    
    # Statistiques
    total_revenue = Payment.objects.filter(status='completed').aggregate(
        total=Sum('amount')
    )['total'] or 0
    
    now = timezone.now()
    monthly_revenue = Payment.objects.filter(
        status='completed',
        created_at__year=now.year,
        created_at__month=now.month
    ).aggregate(total=Sum('amount'))['total'] or 0
    
    pending_payments_count = Payment.objects.filter(status='pending').count()
    pending_amount = Payment.objects.filter(status='pending').aggregate(
        total=Sum('amount')
    )['total'] or 0
    
    today_start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
    today_payments_count = Payment.objects.filter(
        created_at__gte=today_start,
        status='completed'
    ).count()
    today_revenue = Payment.objects.filter(
        created_at__gte=today_start,
        status='completed'
    ).aggregate(total=Sum('amount'))['total'] or 0
    
    # Statistiques par méthode de paiement
    payment_methods_stats = Payment.objects.filter(
        status='completed'
    ).values('method').annotate(
        count=Count('id'),
        total_amount=Sum('amount')
    ).order_by('-total_amount')

    for method_stat in payment_methods_stats:
        method_stat['percentage'] = round(
            (method_stat['total_amount'] / total_revenue * 100) if total_revenue > 0 else 0, 
            1
        )
    
    # Dernières transactions
    seven_days_ago = timezone.now() - timedelta(days=7)
    recent_payments = Payment.objects.select_related(
        'reservation', 
        'reservation__client'
    ).filter(
        created_at__gte=seven_days_ago
    ).order_by('-created_at')[:10]
    
    # Comptages pour les filtres
    total_payments = Payment.objects.count()
    completed_count = Payment.objects.filter(status='completed').count()
    failed_count = Payment.objects.filter(status='failed').count()
    
    # Pagination
    paginator = Paginator(payments, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'payments': page_obj,
        'total_revenue': total_revenue,
        'monthly_revenue': monthly_revenue,
        'pending_payments_count': pending_payments_count,
        'pending_amount': pending_amount,
        'today_payments_count': today_payments_count,
        'today_revenue': today_revenue,
        'current_month': now.strftime("%B %Y"),
        'payment_methods_stats': payment_methods_stats,
        'recent_payments': recent_payments,
        'total_payments': total_payments,
        'completed_count': completed_count,
        'failed_count': failed_count,
    }
    
    return render(request, 'payments/payment_history.html', context)

@login_required
@user_passes_test(is_staff)
def payment_list(request):
    """
    Display a list of all payments with filtering and pagination.
    """
    payments = Payment.objects.all().select_related('user', 'reservation').order_by('-created_at')
    
    # Filtering
    status = request.GET.get('status')
    search_query = request.GET.get('search')
    
    if status:
        payments = payments.filter(status=status)
    
    if search_query:
        payments = payments.filter(
            Q(user_username_icontains=search_query) |
            Q(user_first_name_icontains=search_query) |
            Q(user_last_name_icontains=search_query) |
            Q(reservation_id_icontains=search_query)
        )
    
    # Pagination
    paginator = Paginator(payments, 25)
    page = request.GET.get('page')
    try:
        payments_paginated = paginator.page(page)
    except Exception:
        payments_paginated = paginator.page(1)
    
    context = {
        'payments': payments_paginated,
        'total_payments': payments.count(),
        'pending_payments': payments.filter(status='pending').count(),
        'completed_payments': payments.filter(status='completed').count(),
        'total_amount': payments.filter(status='completed').aggregate(total=Sum('amount'))['total'] or 0,
        'status_choices': Payment.STATUS_CHOICES,
    }
    
    return render(request, 'payments/payment_list.html', context)

@login_required
@user_passes_test(is_staff)
def payment_detail_admin(request, payment_id):
    """
    Vue détaillée du paiement pour l'administration
    Accès réservé au personnel administrateur
    """
    payment = get_object_or_404(
        Payment.objects.select_related(
            'reservation', 
            'reservation__client', 
            'reservation__room',
            'user'
        ), 
        id=payment_id
    )
    
    return render(request, 'payments/partials/admin_payment_detail.html', {'payment': payment})

@login_required
@user_passes_test(is_staff)
def mark_completed(request, payment_id):
    """Marquer un paiement comme complété (admin seulement)"""
    if request.method == 'POST':
        payment = get_object_or_404(Payment, id=payment_id)
        payment.status = 'completed'
        payment.save()
        messages.success(request, f"Le paiement #{payment.id} a été marqué comme complété.")
        return redirect('payments:payment_detail_admin', payment_id=payment.id)
    
    return redirect('payments:payment_list')

@login_required
@user_passes_test(is_staff)
def create_refund(request, payment_id):
    """
    View to handle refund creation for a completed payment.
    Access is restricted to admin staff only.
    """
    payment = get_object_or_404(Payment, id=payment_id)
    messages.success(request, f"Fonction de remboursement appelée pour le paiement #{payment.id}. (Logique métier à implémenter)")
    return redirect('payments:payment_detail_admin', payment_id=payment.id)

# =====================================================================
# FONCTIONS D'EXPORT
# =====================================================================

def export_payments(request, payments, format_type):
    """Exporte les paiements dans le format spécifié"""
    if format_type == 'csv':
        return export_payments_csv(request, payments)
    elif format_type == 'excel':
        return export_payments_excel(request, payments)
    elif format_type == 'pdf':
        return export_payments_pdf_simple(request, payments)
    else:
        return HttpResponse("Format non supporté")

def export_payments_csv(request, payments):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="paiements_{timezone.now().strftime("%Y%m%d_%H%M")}.csv"'
    
    writer = csv.writer(response, delimiter=';')
    writer.writerow([
        'ID', 'Transaction ID', 'Réservation', 'Client', 'Email', 'Chambre',
        'Montant (XOF)', 'Méthode', 'Statut', 'Date création'
    ])
    
    for payment in payments:
        writer.writerow([
            payment.id,
            payment.transaction_id or 'N/A',
            payment.reservation.id,
            payment.reservation.client.get_full_name(),
            payment.reservation.client.email,
            f"Chambre {payment.reservation.room.number}",
            payment.amount,
            payment.method.name if payment.method else 'N/A',
            payment.get_status_display(),
            payment.created_at.strftime("%d/%m/%Y %H:%M")
        ])
    
    return response

def export_payments_excel(request, payments):
    response = HttpResponse(content_type='application/ms-excel')
    response['Content-Disposition'] = f'attachment; filename="paiements_{timezone.now().strftime("%Y%m%d_%H%M")}.xls"'
    
    wb = xlwt.Workbook(encoding='utf-8')
    ws = wb.add_sheet('Paiements')
    
    header_style = xlwt.XFStyle()
    header_style.font.bold = True
    
    columns = ['ID', 'Transaction ID', 'Réservation', 'Client', 'Email', 'Chambre',
               'Montant (XOF)', 'Méthode', 'Statut', 'Date création']
    
    for col, column in enumerate(columns):
        ws.write(0, col, column, header_style)
    
    for row, payment in enumerate(payments, 1):
        ws.write(row, 0, payment.id)
        ws.write(row, 1, payment.transaction_id or 'N/A')
        ws.write(row, 2, payment.reservation.id)
        ws.write(row, 3, payment.reservation.client.get_full_name())
        ws.write(row, 4, payment.reservation.client.email)
        ws.write(row, 5, f"Chambre {payment.reservation.room.number}")
        ws.write(row, 6, float(payment.amount))
        ws.write(row, 7, payment.method.name if payment.method else 'N/A')
        ws.write(row, 8, payment.status)
        ws.write(row, 9, payment.created_at.strftime("%d/%m/%Y %H:%M"))
    
    wb.save(response)
    return response

def export_payments_pdf_simple(request, payments):
    """Version simplifiée de l'export PDF pour éviter l'erreur OpenSSL"""
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="paiements_{timezone.now().strftime("%Y%m%d_%H%M")}.pdf"'
    
    buffer = BytesIO()
    
    # Appliquer le patch avant de créer le canvas
    try:
        import reportlab.pdfbase.pdfdoc
        original_md5 = reportlab.pdfbase.pdfdoc.md5
        
        def patched_md5(*args, **kwargs):
            if 'usedforsecurity' in kwargs:
                kwargs.pop('usedforsecurity')
            return original_md5(*args, **kwargs)
        
        reportlab.pdfbase.pdfdoc.md5 = patched_md5
    except (AttributeError, ImportError):
        pass
    
    p = reportlab_canvas.Canvas(buffer, pagesize=letter)
    
    # En-tête
    p.setFont("Helvetica-Bold", 16)
    p.drawString(100, 750, "LISTE DES PAIEMENTS")
    
    p.setFont("Helvetica", 10)
    p.drawString(100, 730, f"Export généré le : {timezone.now().strftime('%d/%m/%Y à %H:%M')}")
    
    # Résumé
    total_amount = sum(payment.amount for payment in payments)
    p.drawString(100, 710, f"Total: {len(payments)} paiement(s) - Montant total: {total_amount} XOF")
    
    # Entêtes de colonnes
    y_position = 680
    p.setFont("Helvetica-Bold", 8)
    p.drawString(50, y_position, "ID")
    p.drawString(80, y_position, "Client")
    p.drawString(200, y_position, "Chambre")
    p.drawString(250, y_position, "Montant")
    p.drawString(320, y_position, "Méthode")
    p.drawString(380, y_position, "Statut")
    p.drawString(430, y_position, "Date")
    
    # Ligne de séparation
    p.line(50, y_position-5, 550, y_position-5)
    
    # Données
    p.setFont("Helvetica", 8)
    y_position -= 20
    
    for payment in payments:
        if y_position < 50:  # Nouvelle page si nécessaire
            p.showPage()
            y_position = 750
            # Répéter les entêtes sur la nouvelle page
            p.setFont("Helvetica-Bold", 8)
            p.drawString(50, y_position, "ID")
            p.drawString(80, y_position, "Client")
            p.drawString(200, y_position, "Chambre")
            p.drawString(250, y_position, "Montant")
            p.drawString(320, y_position, "Méthode")
            p.drawString(380, y_position, "Statut")
            p.drawString(430, y_position, "Date")
            p.line(50, y_position-5, 550, y_position-5)
            y_position -= 20
            p.setFont("Helvetica", 8)
        
        # Données du paiement
        p.drawString(50, y_position, str(payment.id))
        p.drawString(80, y_position, payment.reservation.client.get_full_name()[:20])
        p.drawString(200, y_position, f"Ch {getattr(payment.reservation.room, 'number', 'N/A')}")
        p.drawString(250, y_position, f"{payment.amount} XOF")
        p.drawString(320, y_position, getattr(payment.method, 'name', 'N/A')[:12])
        p.drawString(380, y_position, payment.get_status_display()[:10])
        p.drawString(430, y_position, payment.created_at.strftime("%d/%m/%Y"))
        
        y_position -= 15
    
    # Finaliser le PDF
    p.showPage()
    p.save()
    
    pdf = buffer.getvalue()
    buffer.close()
    response.write(pdf)
    
    return response

# =====================================================================
# RAPPORTS ET WEBHOOKS
# =====================================================================

@login_required
@user_passes_test(is_staff)
def export_report(request):
    """Vue pour exporter les rapports dans différents formats"""
    export_format = request.GET.get('export', 'pdf')
    report_type = request.GET.get('report_type', 'financial')
    period = request.GET.get('period', 'week')
    
    # Récupérer les dates
    start_date, end_date = get_date_range(period, request)
    
    # Filtrer les paiements selon la période
    payments = Payment.objects.filter(created_at__range=[start_date, end_date])
    
    # Générer les données du rapport selon le type
    report_data = generate_report_data(report_type, payments, request)
    
    # Générer le rapport dans le format demandé
    if export_format == 'pdf':
        return generate_pdf_report_simple(report_data, report_type, period)
    elif export_format == 'excel':
        return generate_excel_report(report_data, report_type, period)
    elif export_format == 'csv':
        return generate_csv_report(report_data, report_type, period)
    elif export_format == 'html':
        return generate_html_report(report_data, report_type, period)
    else:
        return HttpResponse("Format non supporté")

def get_date_range(period, request):
    """Déterminer la plage de dates selon la période"""
    end_date = timezone.now()
    
    if period == 'today':
        start_date = end_date.replace(hour=0, minute=0, second=0, microsecond=0)
    elif period == 'week':
        start_date = end_date - timedelta(days=7)
    elif period == 'month':
        start_date = end_date - timedelta(days=30)
    elif period == 'quarter':
        start_date = end_date - timedelta(days=90)
    elif period == 'year':
        start_date = end_date - timedelta(days=365)
    elif period == 'custom':
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')
        if start_date_str and end_date_str:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
        else:
            start_date = end_date - timedelta(days=7)
    else:
        start_date = end_date - timedelta(days=7)
    
    return start_date, end_date

def generate_report_data(report_type, payments, request):
    """Générer les données spécifiques au type de rapport"""
    data = {
        'report_type': report_type,
        'period': request.GET.get('period', 'week'),
        'total_payments': payments.count(),
        'total_revenue': payments.filter(status='completed').aggregate(Sum('amount'))['amount__sum'] or 0,
    }
    
    if report_type == 'financial':
        data.update(generate_financial_data(payments))
    elif report_type == 'payment_methods':
        data.update(generate_payment_methods_data(payments))
    
    return data

def generate_financial_data(payments):
    """Données pour le rapport financier"""
    completed_payments = payments.filter(status='completed')
    pending_payments = payments.filter(status='pending')
    
    return {
        'completed_count': completed_payments.count(),
        'completed_amount': completed_payments.aggregate(Sum('amount'))['amount__sum'] or 0,
        'pending_count': pending_payments.count(),
        'pending_amount': pending_payments.aggregate(Sum('amount'))['amount__sum'] or 0,
        'failed_count': payments.filter(status='failed').count(),
        'average_amount': completed_payments.aggregate(Avg('amount'))['amount__avg'] or 0,
    }

def generate_payment_methods_data(payments):
    """Données pour le rapport des méthodes de paiement"""
    completed_payments = payments.filter(status='completed')
    methods_data = completed_payments.values('method__name').annotate(
        count=Count('id'),
        total=Sum('amount')
    )
    
    return {
        'payment_methods': methods_data
    }

def generate_pdf_report_simple(data, report_type, period):
    """Générer un rapport PDF simplifié"""
    buffer = BytesIO()
    
    # Appliquer le patch avant de créer le canvas
    try:
        import reportlab.pdfbase.pdfdoc
        original_md5 = reportlab.pdfbase.pdfdoc.md5
        
        def patched_md5(*args, **kwargs):
            if 'usedforsecurity' in kwargs:
                kwargs.pop('usedforsecurity')
            return original_md5(*args, **kwargs)
        
        reportlab.pdfbase.pdfdoc.md5 = patched_md5
    except (AttributeError, ImportError):
        pass
    
    p = reportlab_canvas.Canvas(buffer, pagesize=letter)
    
    # En-tête
    p.setFont("Helvetica-Bold", 16)
    p.drawString(100, 750, f"RAPPORT {report_type.upper()}")
    
    p.setFont("Helvetica", 10)
    p.drawString(100, 730, f"Période: {period}")
    p.drawString(100, 715, f"Généré le: {timezone.now().strftime('%d/%m/%Y à %H:%M')}")
    
    y_position = 680
    
    # Données du rapport
    p.setFont("Helvetica-Bold", 12)
    p.drawString(100, y_position, "Résumé:")
    y_position -= 30
    
    p.setFont("Helvetica", 10)
    p.drawString(100, y_position, f"Total des paiements: {data['total_payments']}")
    y_position -= 20
    p.drawString(100, y_position, f"Revenu total: {data['total_revenue']} XOF")
    y_position -= 20
    
    if report_type == 'financial':
        p.drawString(100, y_position, f"Paiements complétés: {data.get('completed_count', 0)}")
        y_position -= 20
        p.drawString(100, y_position, f"Montant complété: {data.get('completed_amount', 0)} XOF")
        y_position -= 20
        p.drawString(100, y_position, f"Paiements en attente: {data.get('pending_count', 0)}")
    
    p.showPage()
    p.save()
    
    pdf = buffer.getvalue()
    buffer.close()
    
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="rapport_{report_type}{timezone.now().strftime("%Y%m%d%H%M")}.pdf"'
    response.write(pdf)
    
    return response

def generate_csv_report(data, report_type, period):
    """Générer un rapport CSV"""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="rapport_{report_type}{timezone.now().strftime("%Y%m%d%H%M")}.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Rapport', report_type])
    writer.writerow(['Période', period])
    writer.writerow(['Généré le', timezone.now().strftime("%d/%m/%Y %H:%M")])
    writer.writerow([])
    
    if report_type == 'financial':
        writer.writerow(['Total des paiements', data['total_payments']])
        writer.writerow(['Revenu total', f"{data['total_revenue']} XOF"])
        writer.writerow(['Paiements complétés', data.get('completed_count', 0)])
        writer.writerow(['Montant complété', f"{data.get('completed_amount', 0)} XOF"])
    
    return response

def generate_excel_report(data, report_type, period):
    """Générer un rapport Excel"""
    response = HttpResponse(content_type='application/vnd.ms-excel')
    response['Content-Disposition'] = f'attachment; filename="rapport_{report_type}{timezone.now().strftime("%Y%m%d%H%M")}.xls"'
    
    wb = xlwt.Workbook(encoding='utf-8')
    ws = wb.add_sheet('Rapport')
    
    # Écrire les en-têtes
    ws.write(0, 0, 'Rapport')
    ws.write(0, 1, report_type)
    ws.write(1, 0, 'Période')
    ws.write(1, 1, period)
    ws.write(2, 0, 'Généré le')
    ws.write(2, 1, timezone.now().strftime("%d/%m/%Y %H:%M"))
    
    # Écrire les données
    if report_type == 'financial':
        ws.write(4, 0, 'Total des paiements')
        ws.write(4, 1, data['total_payments'])
        ws.write(5, 0, 'Revenu total')
        ws.write(5, 1, f"{data['total_revenue']} XOF")
    
    wb.save(response)
    return response

def generate_html_report(data, report_type, period):
    """Générer un rapport HTML"""
    html_content = render_to_string(f'payments/reports/{report_type}_report.html', {
        'data': data,
        'generated_at': timezone.now(),
        'period': period
    })
    
    response = HttpResponse(html_content, content_type='text/html')
    response['Content-Disposition'] = f'attachment; filename="rapport_{report_type}{timezone.now().strftime("%Y%m%d%H%M")}.html"'
    
    return response

# =====================================================================
# WEBHOOKS
# =====================================================================

@csrf_exempt
def orange_money_webhook(request):
    """Webhook pour les notifications Orange Money"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            logger.info(f"Webhook Orange Money reçu: {data}")
            
            # Traiter la notification
            order_id = data.get('order_id')
            status = data.get('status')
            
            if order_id and status == 'SUCCESS':
                payment = get_object_or_404(Payment, payment_id=order_id)
                payment.mark_as_paid(
                    transaction_id=data.get('transaction_id', f"OM_{order_id}"),
                    operator_reference=data.get('reference', f"REF_{order_id}")
                )
                logger.info(f"Paiement {order_id} confirmé via webhook")
            
            return JsonResponse({'status': 'success'})
            
        except Exception as e:
            logger.error(f"Erreur webhook Orange Money: {str(e)}")
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'}, status=405)

@csrf_exempt
def wave_webhook(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            return JsonResponse({'status': 'success'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed'})