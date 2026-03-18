from django.urls import path
from . import views

app_name = 'messaging'

urlpatterns = [
    # Pour les administrateurs
    path('conversations/', views.conversation_list, name='conversation_list'),
    path('conversations/<int:conversation_id>/', views.conversation_detail, name='conversation_detail'),
    path('conversations/<int:conversation_id>/resolve/', views.mark_conversation_resolved, name='mark_conversation_resolved'),
    path('conversations/<int:conversation_id>/assign/', views.assign_conversation, name='assign_conversation'),
    
    # Pour les clients
    path('my-conversations/', views.client_conversations, name='client_conversations'),
    path('my-conversations/<int:conversation_id>/', views.client_conversation_detail, name='client_conversation_detail'),
    path('start-conversation/', views.start_conversation, name='start_conversation'),
    
    # Webhooks et tests
    path('whatsapp/webhook/', views.whatsapp_webhook, name='whatsapp_webhook'),
    path('send-test/', views.send_test_message, name='send_test_message'),
    
    # Templates et statistiques
    path('templates/', views.template_list, name='template_list'),
    path('templates/<int:template_id>/use/', views.use_template, name='use_template'),
    path('stats/', views.get_conversation_stats, name='conversation_stats'),
]