# from django.shortcuts import redirect
# from django.utils.deprecation import MiddlewareMixin

# class AdminRedirectMiddleware(MiddlewareMixin):
#     """
#     Middleware qui intercepte les accès à /admin/ et redirige vers hotel-admin
#     """
    
#     def process_request(self, request):
#         # Vérifier si la requête est pour /admin/ et l'utilisateur est connecté
#         if (request.path.startswith('/admin/') and 
#             not request.path.startswith('/admin/login/') and
#             request.user.is_authenticated):
            
#             # Vérifier si l'utilisateur doit être redirigé
#             user = request.user
#             should_redirect = (
#                 (hasattr(user, 'user_type') and user.user_type in ['admin', 'manager', 'staff']) or
#                 user.is_staff or 
#                 user.is_superuser
#             )
            
#             if should_redirect and not request.path.startswith('/admin/logout/'):
#                 # Construire l'URL de redirection équivalente dans hotel-admin
#                 if request.path == '/admin/' or request.path == '/admin':
#                     return redirect('hotel_admin:dashboard')
#                 else:
#                     # Pour les autres URLs admin, on pourrait faire une mapping
#                     # Pour l'instant, rediriger vers le dashboard
#                     return redirect('hotel_admin:dashboard')
        
#         return None