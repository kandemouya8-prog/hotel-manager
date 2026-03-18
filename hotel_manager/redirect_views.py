from django.shortcuts import redirect
from django.contrib.auth.decorators import login_required

@login_required
def smart_admin_redirect(request):
    """
    Redirection intelligente selon le type d'utilisateur
    """
    user = request.user
    
    # Debug
    print(f"Redirection pour: {user.username}")
    print(f"User type: {getattr(user, 'user_type', 'Non défini')}")
    print(f"is_staff: {user.is_staff}")
    print(f"is_superuser: {user.is_superuser}")
    
    # Si l'utilisateur est un admin/manager/staff → hotel_admin
    if (hasattr(user, 'user_type') and user.user_type in ['admin', 'manager', 'staff']):
        return redirect('hotel_admin:dashboard')
    
    # Si c'est un superuser ou staff sans user_type défini → hotel_admin
    elif user.is_staff or user.is_superuser:
        return redirect('hotel_admin:dashboard')
    
    # Sinon → admin Django (ou page d'erreur)
    else:
        # Rediriger vers l'admin Django original
        from django.contrib import admin
        return redirect('django_admin:index')