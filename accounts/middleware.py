from django.shortcuts import redirect
from django.utils.deprecation import MiddlewareMixin

class LoginRedirectMiddleware(MiddlewareMixin):
    """Middleware pour rediriger les utilisateurs après login selon leur type"""
    
    def process_response(self, request, response):
        # Vérifier si l'utilisateur vient de se connecter
        if (request.user.is_authenticated and 
            request.path == '/accounts/login/' and 
            response.status_code == 200):
            
            # Rediriger selon le type d'utilisateur
            if request.user.user_type in ['admin', 'manager', 'staff']:
                return redirect('hotel_admin:dashboard')
            elif request.user.user_type == 'client':
                return redirect('accounts:dashboard')
        
        return response