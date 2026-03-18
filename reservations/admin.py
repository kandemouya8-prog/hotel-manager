from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import Reservation, ReservationNote

class ReservationNoteInline(admin.TabularInline):
    model = ReservationNote
    extra = 1
    readonly_fields = ['author', 'created_at']
    
    def save_model(self, request, obj, form, change):
        if not obj.author:
            obj.author = request.user
        super().save_model(request, obj, form, change)

class ReservationAdmin(admin.ModelAdmin):
    list_display = ['id', 'client', 'room', 'check_in', 'check_out', 'status', 'total_price', 'created_at']
    list_filter = ['status', 'check_in', 'check_out', 'room__room_type']
    search_fields = ['client__username', 'client__email', 'room__number']
    readonly_fields = ['created_at', 'updated_at', 'total_price', 'duree_sejour']
    list_editable = ['status']
    inlines = [ReservationNoteInline]
    
    fieldsets = (
        (None, {
            'fields': ('client', 'room', 'status')
        }),
        (_('Dates et Détails'), {
            'fields': ('check_in', 'check_out', 'number_of_guests', 'special_requests')
        }),
        (_('Calculs'), {
            'fields': ('total_price', 'duree_sejour'),
            'classes': ('collapse',)
        }),
        (_('Métadonnées'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def room_number(self, obj):
        return obj.room.number  # ← Changé ici
    room_number.short_description = 'Numéro de chambre'

    def total_price(self, obj):
        return f"{obj.total_price} XOF"
    total_price.short_description = _('Prix total')

class ReservationNoteAdmin(admin.ModelAdmin):
    list_display = ['reservation', 'author', 'created_at', 'is_internal']
    list_filter = ['is_internal', 'created_at']
    search_fields = ['reservation__id', 'note']

admin.site.register(Reservation, ReservationAdmin)
admin.site.register(ReservationNote, ReservationNoteAdmin)