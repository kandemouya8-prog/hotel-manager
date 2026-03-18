from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.translation import gettext_lazy as _
from .models import CustomUser
from .forms import ClientRegistrationForm

class CustomUserAdmin(UserAdmin):
    add_form = ClientRegistrationForm
    list_display = ['phone_number', 'email', 'first_name', 'last_name', 'user_type', 'is_active', 'date_joined']
    list_filter = ['user_type', 'is_active', 'is_staff', 'date_joined']
    search_fields = ['phone_number', 'email', 'first_name', 'last_name']
    ordering = ['-date_joined']
    
    fieldsets = (
        (None, {'fields': ('phone_number', 'password')}),
        (_('Informations personnelles'), {'fields': ('first_name', 'last_name', 'email')}),
        (_('Type et permissions'), {'fields': ('user_type', 'is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        (_('Dates importantes'), {'fields': ('last_login', 'date_joined')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('phone_number', 'email', 'first_name', 'last_name', 'password1', 'password2', 'user_type'),
        }),
    )
    
    def get_form(self, request, obj=None, **kwargs):
        # Pour les superusers, permettre tous les types d'utilisateurs
        form = super().get_form(request, obj, **kwargs)
        if not request.user.is_superuser:
            if 'user_type' in form.base_fields:
                form.base_fields['user_type'].choices = [
                    ('client', 'Client'),
                    ('reception', 'Personnel de Réception'),
                ]
        return form

admin.site.register(CustomUser, CustomUserAdmin)