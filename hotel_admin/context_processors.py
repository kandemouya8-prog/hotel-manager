def admin_stats(request):
    if request.user.is_authenticated and hasattr(request.user, 'user_type'):
        return {
            'user_is_admin': request.user.user_type in ['admin', 'manager', 'receptionist']
        }
    return {}