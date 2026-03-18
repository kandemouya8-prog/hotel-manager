from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    path('method/<int:reservation_id>/', views.payment_method_selection, name='payment_method'),
    path('orange-money/<uuid:payment_id>/', views.orange_money_payment, name='orange_money_payment'),
    path('wave/<uuid:payment_id>/', views.wave_payment, name='wave_payment'),
    path('cash/<uuid:payment_id>/', views.cash_payment, name='cash_payment'),
    path('card/<uuid:payment_id>/', views.card_payment, name='card_payment'),
    path('success/<uuid:payment_id>/', views.payment_success, name='payment_success'),
    path('failed/<uuid:payment_id>/', views.payment_failed, name='payment_failed'),
    #path('history/', views.payment_history, name='payment_history'),
    
    # Webhooks
    path('webhook/orange-money/', views.orange_money_webhook, name='orange_money_webhook'),
    path('webhook/wave/', views.wave_webhook, name='wave_webhook'),

    path('', views.payment_history, name='payment_history'),
    path('export/', views.export_payments, name='export_payments'),
    # path('<int:payment_id>/detail/', views.payment_detail, name='payment_detail'),
    # path('<int:payment_id>/mark-completed/', views.mark_completed, name='mark_completed'),
    
    #path('my-payments/', views.payment_history_client, name='my_payments'),

    # URL pour les détails d'un paiement
    path('<int:payment_id>/', views.payment_detail, name='payment_detail'),
    
    # Ou avec un chemin plus explicite
    path('<int:payment_id>/detail/', views.payment_detail, name='payment_detail'),
    #path('my-payments/', views.payment_history_client, name='my_payments'),

    path('my-payments/', views.payment_history_client, name='my_payments'),
    path('<int:payment_id>/', views.payment_detail, name='payment_detail'),
    path('<int:payment_id>/download-invoice/', views.download_invoice, name='download_invoice'),
    path('<int:payment_id>/delete/', views.delete_payment, name='delete_payment'),
    # payments/urls.py
    path('<int:payment_id>/telecharger-facture/', views.download_invoice, name='download_invoice'),
    
    path('<int:payment_id>/mark-completed/', views.mark_completed, name='mark_completed'),

    path('my-payments/', views.payment_history_client, name='client_payment_history'),

    path('payments/<int:payment_id>/detail/', views.payment_detail, name='payment_detail'),
    path('payments/<int:payment_id>/download-receipt/', views.download_receipt, name='download_receipt'),
    

    path('admin/payment/<int:payment_id>/detail/', views.payment_detail_admin, name='payment_detail_admin'),
    
    # Assurez-vous que ces URLs existent également pour les boutons d'action
    path('payment/<int:payment_id>/download-receipt/', 
         views.download_receipt, 
         name='download_receipt'),
    path('payment/<int:payment_id>/mark-completed/', 
         views.mark_completed, 
         name='mark_completed'),
    path('payment/<int:payment_id>/create-refund/', views.create_refund, name='create_refund'),

    path('export-report/', views.export_report, name='export_report'),

    # URL pour les détails admin
    path('admin/payment/<int:payment_id>/', views.payment_detail_admin, name='payment_detail_admin'),

    
]