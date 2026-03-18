from django.contrib import admin
from .models import Conversation, Message, MessageTemplate

@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ['id', 'get_user_display', 'subject', 'conversation_type', 'status', 'created_at', 'assigned_to']
    list_filter = ['conversation_type', 'status', 'created_at', 'assigned_to']
    search_fields = ['user__phone_number', 'user__telephone', 'user__first_name', 'user__last_name', 'subject']
    readonly_fields = ['created_at', 'updated_at']
    list_per_page = 20
    
    def get_user_display(self, obj):
        return obj.get_user_display_name()
    get_user_display.short_description = 'Utilisateur'
    
    fieldsets = (
        ('Informations de base', {
            'fields': ('user', 'subject', 'conversation_type', 'status')
        }),
        ('Assignation', {
            'fields': ('assigned_to',)
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ['id', 'conversation', 'get_sender_display', 'content_preview', 'timestamp', 'is_from_user', 'read']
    list_filter = ['timestamp', 'is_from_user', 'read']
    search_fields = ['content', 'conversation__user__phone_number', 'conversation__user__telephone']
    readonly_fields = ['timestamp']
    list_per_page = 30
    
    def get_sender_display(self, obj):
        return obj.sender.get_full_name() or obj.sender.username
    get_sender_display.short_description = 'Expéditeur'
    
    def content_preview(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    content_preview.short_description = 'Contenu'

@admin.register(MessageTemplate)
class MessageTemplateAdmin(admin.ModelAdmin):
    list_display = ['name', 'template_type', 'active', 'created_at']
    list_filter = ['template_type', 'active', 'created_at']
    search_fields = ['name', 'content_fr', 'content_en']
    list_editable = ['active']
    
    fieldsets = (
        ('Informations du template', {
            'fields': ('name', 'template_type', 'active')
        }),
        ('Contenu', {
            'fields': ('content_fr', 'content_en', 'variables')
        }),
    )