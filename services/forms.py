# services/forms.py
from django import forms
from .models import *

class RoomServiceRequestForm(forms.ModelForm):
    class Meta:
        model = RoomServiceRequest
        fields = ['room_number', 'guest_name', 'service_type', 'description', 'priority']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Décrivez la demande de service...'}),
            'room_number': forms.TextInput(attrs={'placeholder': 'ex: 101'}),
            'guest_name': forms.TextInput(attrs={'placeholder': 'Nom du client'}),
        }

class RoomServiceOrderForm(forms.ModelForm):
    class Meta:
        model = RoomServiceOrder
        fields = ['room_number', 'guest_name', 'guest_phone', 'special_requests', 'payment_method']
        widgets = {
            'special_requests': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Allergies, préférences...'}),
            'guest_phone': forms.TextInput(attrs={'placeholder': '+225...'}),
        }

class MenuItemForm(forms.ModelForm):
    class Meta:
        model = MenuItem
        fields = ['name', 'category', 'description', 'price', 'available', 'preparation_time', 
                 'image', 'ingredients', 'is_vegetarian', 'is_spicy', 'calories']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'ingredients': forms.Textarea(attrs={'rows': 2}),
        }

class ServiceCategoryForm(forms.ModelForm):
    class Meta:
        model = ServiceCategory
        fields = ['name', 'description', 'icon']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'icon': forms.TextInput(attrs={'placeholder': 'fas fa-concierge-bell'}),
        }

# services/forms.py
from django import forms
from .models import ServiceCategory, FoodCategory

class ServiceCategoryForm(forms.ModelForm):
    class Meta:
        model = ServiceCategory
        fields = ['name', 'description', 'icon']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: Service de Chambre'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Description de la catégorie...'
            }),
            'icon': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'fas fa-concierge-bell'
            }),
        }
        labels = {
            'name': 'Nom de la catégorie',
            'description': 'Description',
            'icon': 'Icône FontAwesome',
        }

class FoodCategoryForm(forms.ModelForm):
    class Meta:
        model = FoodCategory
        fields = ['name', 'description', 'available', 'order']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: Entrées, Plats Principaux...'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Description de la catégorie...'
            }),
            'order': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 0
            }),
        }

# services/forms.py
from django import forms
from .models import FoodCategory

class FoodCategoryForm(forms.ModelForm):
    class Meta:
        model = FoodCategory
        fields = ['name', 'description', 'available', 'order']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: Entrées, Plats Principaux...'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Description de la catégorie...'
            }),
        }


from django import forms
from .models import RoomServiceOrder

class RestaurantOrderForm(forms.ModelForm):
    class Meta:
        model = RoomServiceOrder
        fields = ['room_number', 'guest_name', 'guest_phone']
        widgets = {
            'room_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: 101, 205...'
            }),
            'guest_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nom complet du client'
            }),
            'guest_phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Numéro de téléphone'
            }),
        }
        labels = {
            'room_number': 'Numéro de Chambre *',
            'guest_name': 'Nom du Client *',
            'guest_phone': 'Téléphone du Client',
        }