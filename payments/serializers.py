# payments/serializers.py
from rest_framework import serializers
from .models import Payment, PaymentMethod, Refund

class PaymentMethodSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentMethod
        fields = ['id', 'name', 'is_active', 'description', 'commission_rate']

class PaymentSerializer(serializers.ModelSerializer):
    method_display = serializers.CharField(source='get_method_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    reservation_reference = serializers.CharField(source='reservation.__str__', read_only=True)
    
    class Meta:
        model = Payment
        fields = [
            'payment_id', 'reservation', 'user', 'amount', 'currency',
            'method', 'method_display', 'status', 'status_display',
            'transaction_id', 'operator_reference', 'created_at',
            'updated_at', 'paid_at', 'is_paid', 'reservation_reference'
        ]
        read_only_fields = ['payment_id', 'created_at', 'updated_at', 'is_paid']

class RefundSerializer(serializers.ModelSerializer):
    class Meta:
        model = Refund
        fields = '__all__'