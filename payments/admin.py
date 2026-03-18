from django.contrib import admin
from .models import PaymentMethod, Payment, Refund, TransactionLog

@admin.register(PaymentMethod)
class PaymentMethodAdmin(admin.ModelAdmin):
    list_display = ['name', 'is_active', 'commission_rate']
    list_editable = ['is_active', 'commission_rate']
    list_filter = ['is_active']

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['payment_id', 'user', 'reservation', 'amount', 'method', 'status', 'created_at']
    list_filter = ['status', 'method', 'created_at']
    search_fields = ['payment_id', 'user__email', 'reservation__id']
    readonly_fields = ['payment_id', 'created_at', 'updated_at', 'paid_at']

@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    list_display = ['refund_id', 'payment', 'amount', 'status', 'created_at']
    list_filter = ['status', 'created_at']

@admin.register(TransactionLog)
class TransactionLogAdmin(admin.ModelAdmin):
    list_display = ['payment', 'action', 'status', 'created_at']
    list_filter = ['action', 'status', 'created_at']
    readonly_fields = ['created_at']