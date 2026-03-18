from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import RoomType, Room

class RoomTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'price', 'capacity', 'is_available', 'created_at']
    list_filter = ['is_available', 'has_ac', 'has_tv', 'private_bathroom']
    search_fields = ['name', 'description']
    list_editable = ['price', 'is_available']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        (None, {
            'fields': ('name', 'description', 'price', 'capacity', 'size', 'image')
        }),
        (_('Équipements'), {
            'fields': ('has_ac', 'has_tv', 'has_wifi', 'has_minibar', 
                      'has_safe', 'private_bathroom', 'balcony', 'ocean_view'),
            'classes': ('collapse',)
        }),
        (_('Disponibilité'), {
            'fields': ('is_available',)
        }),
        (_('Métadonnées'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

class RoomAdmin(admin.ModelAdmin):
    list_display = ['number', 'room_type', 'floor', 'status', 'is_active']
    list_filter = ['status', 'is_active', 'floor', 'room_type']
    search_fields = ['number', 'description']
    list_editable = ['status', 'is_active']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        (None, {
            'fields': ('number', 'room_type', 'floor', 'status')
        }),
        (_('Images et Description'), {
            'fields': ('image', 'description', 'special_features')
        }),
        (_('Statut'), {
            'fields': ('is_active',)
        }),
        (_('Métadonnées'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

admin.site.register(RoomType, RoomTypeAdmin)
admin.site.register(Room, RoomAdmin)