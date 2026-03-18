from django.contrib import admin
from django.utils.html import format_html
from .models import Offer, OfferReservation

@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):
    list_display = [
        'title', 'offer_type', 'discount_display', 'status', 
        'start_date', 'end_date', 'days_remaining_display', 'reservation_count_display',
        'is_featured', 'priority', 'created_at'
    ]
    list_filter = ['offer_type', 'status', 'is_featured', 'created_at']
    search_fields = ['title', 'description']
    readonly_fields = ['created_at', 'updated_at', 'views_count_display', 'current_uses_display', 'conversion_rate_display']
    fieldsets = [
        ('Informations générales', {
            'fields': [
                'title', 'description', 'short_description', 'offer_type',
                'image', 'is_featured', 'is_exclusive'
            ]
        }),
        ('Réduction', {
            'fields': [
                'discount_type', 'discount_value'
            ]
        }),
        ('Dates', {
            'fields': [
                'start_date', 'end_date'
            ]
        }),
        ('Conditions', {
            'fields': [
                'min_stay_days', 'max_stay_days', 'advance_booking_days'
            ]
        }),
        ('Limitations', {
            'fields': [
                'max_uses_per_client', 'max_total_uses', 'current_uses'
            ]
        }),
        ('Configuration', {
            'fields': [
                'priority', 'status', 'requires_code', 'promo_code'
            ]
        }),
        ('Statistiques', {
            'fields': [
                'views_count', 'current_uses_display', 'conversion_rate_display', 'created_at', 'updated_at'
            ]
        }),
    ]
    
    def discount_display(self, obj):
        if obj.discount_type == 'percentage':
            return f"-{obj.discount_value}%"
        else:
            return f"-{obj.get_discount_value_display_xof()}"
    discount_display.short_description = 'Réduction'
    
    def days_remaining_display(self, obj):
        return obj.days_remaining()
    days_remaining_display.short_description = 'Jours restants'
    
    def reservation_count_display(self, obj):
        return obj.reservations.count()
    reservation_count_display.short_description = 'Réservations'
    
    def views_count_display(self, obj):
        return obj.views_count
    views_count_display.short_description = 'Nombre de vues'
    
    def current_uses_display(self, obj):
        return f"{obj.current_uses} / {obj.max_total_uses if obj.max_total_uses else 'Illimité'}"
    current_uses_display.short_description = 'Utilisations actuelles'
    
    def conversion_rate_display(self, obj):
        return f"{obj.conversion_rate}%"
    conversion_rate_display.short_description = 'Taux de conversion'

@admin.register(OfferReservation)
class OfferReservationAdmin(admin.ModelAdmin):
    list_display = [
        'reservation_code', 'offer', 'guest_name', 'status',
        'check_in', 'check_out', 'nights_display', 'final_price_display',
        'created_at'
    ]
    list_filter = ['status', 'offer__offer_type', 'created_at']
    search_fields = ['reservation_code', 'guest_name', 'guest_email']
    readonly_fields = ['created_at', 'updated_at', 'reservation_code', 'nights_display', 'total_guests_display']
    fieldsets = [
        ('Réservation', {
            'fields': [
                'reservation_code', 'offer', 'client', 'status'
            ]
        }),
        ('Dates', {
            'fields': [
                'check_in', 'check_out', 'nights_display'
            ]
        }),
        ('Voyageurs', {
            'fields': [
                'number_of_guests', 'number_of_children', 'total_guests_display'
            ]
        }),
        ('Informations client', {
            'fields': [
                'guest_name', 'guest_email', 'guest_phone', 'guest_address'
            ]
        }),
        ('Prix', {
            'fields': [
                'total_price', 'discount_amount', 'final_price'
            ]
        }),
        ('Autres', {
            'fields': [
                'special_requests', 'notes'
            ]
        }),
        ('Suivi', {
            'fields': [
                'confirmation_sent', 'reminder_sent', 'created_at', 'updated_at'
            ]
        }),
    ]
    
    def final_price_display(self, obj):
        return obj.get_final_price_display_xof()
    final_price_display.short_description = 'Prix final'
    
    def nights_display(self, obj):
        return obj.nights
    nights_display.short_description = 'Nuits'
    
    def total_guests_display(self, obj):
        return obj.total_guests
    total_guests_display.short_description = 'Total voyageurs'