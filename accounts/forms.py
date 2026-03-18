from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.utils.translation import gettext_lazy as _
from django.core.exceptions import ValidationError
import re
from .models import CustomUser

class ClientRegistrationForm(UserCreationForm):
    password1 = forms.CharField(
        label=_("Mot de passe"),
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': _('Mot de passe'),
            'minlength': '8'
        }),
        help_text=_("Le mot de passe doit contenir au moins 8 caractères.")
    )
    
    password2 = forms.CharField(
        label=_("Confirmation du mot de passe"),
        widget=forms.PasswordInput(attrs={
            'class': 'form-control', 
            'placeholder': _('Confirmer le mot de passe')
        }),
        help_text=_("Entrez le même mot de passe que précédemment.")
    )
    
    class Meta:
        model = CustomUser
        fields = ['first_name', 'last_name', 'email', 'phone_number', 'password1', 'password2']
        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('Prénom'),
                'required': True
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('Nom'),
                'required': True
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': _('Adresse email'),
                'required': True
            }),
            'phone_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('771234567'),
                'pattern': r'(\+221|00221)?[7][0-9]{8}'
            }),
        }
        labels = {
            'first_name': _('Prénom'),
            'last_name': _('Nom'),
            'email': _('Adresse email'),
            'phone_number': _('Numéro de téléphone'),
        }
        help_texts = {
            'email': _('Une adresse email valide est requise.'),
            'phone_number': _('Format sénégalais: 771234567'),
        }

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if not email:
            raise ValidationError(_("L'adresse email est obligatoire."))
        
        email = email.strip().lower()
        
        # Validation du format email
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, email):
            raise ValidationError(_("Veuillez entrer une adresse email valide."))
        
        if CustomUser.objects.filter(email=email).exists():
            raise ValidationError(_("Cette adresse email est déjà utilisée."))
        
        return email

    def clean_phone_number(self):
        phone_number = self.cleaned_data.get('phone_number')
        
        if phone_number:
            phone_number = phone_number.strip()
            
            # Validation du format de téléphone sénégalais
            phone_pattern = r'^(\+221|00221)?[76][0-9]{8}$'
            if not re.match(phone_pattern, phone_number):
                raise ValidationError(_(
                    "Le numéro de téléphone doit être au format sénégalais valide. "
                    "Exemples: 771234567, +221771234567"
                ))
            
            # Normaliser le format
            if phone_number.startswith('00221'):
                phone_number = phone_number.replace('00221', '+221')
            elif len(phone_number) == 9 and phone_number.startswith(('7', '6')):
                phone_number = f'+221{phone_number}'
            
            if CustomUser.objects.filter(phone_number=phone_number).exists():
                raise ValidationError(_("Ce numéro de téléphone est déjà utilisé."))
        
        return phone_number

    def clean(self):
        cleaned_data = super().clean()
        
        # Validation supplémentaire pour s'assurer que tous les champs requis sont présents
        required_fields = ['first_name', 'last_name', 'email', 'password1', 'password2']
        for field in required_fields:
            if field not in cleaned_data:
                if field == 'first_name':
                    self.add_error(field, _("Le prénom est obligatoire."))
                elif field == 'last_name':
                    self.add_error(field, _("Le nom est obligatoire."))
                elif field == 'email':
                    self.add_error(field, _("L'adresse email est obligatoire."))
        
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.user_type = 'client'
        
        # Générer automatiquement le username à partir de l'email
        base_username = user.email.split('@')[0]
        
        # Nettoyer le username (enlever les caractères spéciaux)
        import re
        base_username = re.sub(r'[^a-zA-Z0-9_]', '', base_username)
        
        # S'assurer que le username n'est pas vide
        if not base_username:
            base_username = 'user'
        
        # Limiter la longueur à 150 caractères (limite Django)
        base_username = base_username[:140]  # On laisse de la place pour les numéros
        
        # Générer un username unique
        user.username = base_username
        counter = 1
        while CustomUser.objects.filter(username=user.username).exists():
            user.username = f"{base_username}{counter}"
            counter += 1
            # Sécurité pour éviter une boucle infinie
            if counter > 1000:
                # Fallback: utiliser un timestamp
                import time
                user.username = f"user{int(time.time())}"
                break
        
        if commit:
            user.save()
        
        return user


class CustomLoginForm(AuthenticationForm):
    username = forms.CharField(
        label=_("Email ou Téléphone"),
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': _('Email ou numéro de téléphone')
        })
    )
    password = forms.CharField(
        label=_("Mot de passe"),
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': _('Mot de passe')
        })
    )


class ProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ['first_name', 'last_name', 'email', 'phone_number']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control'}),
        }
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if CustomUser.objects.filter(email=email).exclude(pk=self.instance.pk).exists():
            raise ValidationError(_("Cette adresse email est déjà utilisée."))
        return email
    
    def clean_phone_number(self):
        phone_number = self.cleaned_data.get('phone_number')
        if phone_number and CustomUser.objects.filter(phone_number=phone_number).exclude(pk=self.instance.pk).exists():
            raise ValidationError(_("Ce numéro de téléphone est déjà utilisé."))
        return phone_number
    

#=====================================================================================
from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from django.utils.translation import gettext_lazy as _
from .models import CustomUser

class CustomUserCreationForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = ('first_name', 'last_name', 'email', 'phone_number', 'user_type', 'is_staff', 'is_active', 'is_superuser')
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Rendre certains champs obligatoires
        self.fields['first_name'].required = True
        self.fields['last_name'].required = True
        self.fields['email'].required = True
        self.fields['phone_number'].required = True
        self.fields['user_type'].required = True
        
        # Masquer le champ is_superuser pour les non-superusers
        if not self.instance.is_superuser and not kwargs.get('initial', {}).get('is_superuser'):
            self.fields['is_superuser'].widget = forms.HiddenInput()
        
        # Ajuster les choix de user_type si nécessaire
        if not self.instance.is_superuser:
            self.fields['user_type'].choices = [
                ('client', 'Client'),
                ('reception', 'Personnel de Réception'),
                ('management', 'Direction'),
            ]

    def clean_email(self):
        """Valider que l'email est unique"""
        email = self.cleaned_data.get('email')
        if CustomUser.objects.filter(email=email).exists():
            raise forms.ValidationError("Un utilisateur avec cet email existe déjà.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        
        # Générer un username unique à partir de l'email
        user.username = self.cleaned_data['email']  # Utiliser l'email comme username
        
        # Synchronisation automatique des permissions basées sur user_type
        if user.user_type == 'client':
            user.is_staff = False
            user.is_superuser = False
        elif user.user_type == 'reception':
            user.is_staff = True
            user.is_superuser = False
        elif user.user_type == 'management':
            user.is_staff = True
            user.is_superuser = True
        
        if commit:
            user.save()
        return user

class CustomUserChangeForm(UserChangeForm):
    class Meta:
        model = CustomUser
        fields = ('first_name', 'last_name', 'email', 'phone_number', 'user_type', 'is_staff', 'is_active', 'is_superuser')
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Rendre certains champs obligatoires
        self.fields['first_name'].required = True
        self.fields['last_name'].required = True
        self.fields['email'].required = True
        self.fields['phone_number'].required = True
        self.fields['user_type'].required = True
        
        # Masquer le champ password qui n'est pas nécessaire ici
        if 'password' in self.fields:
            self.fields['password'].widget = forms.HiddenInput()
            self.fields['password'].required = False
        
        # Masquer le champ is_superuser pour les non-superusers
        user = kwargs.get('instance')
        if user and not user.is_superuser:
            self.fields['is_superuser'].widget = forms.HiddenInput()
        
        # Ajuster les choix de user_type si nécessaire
        if user and not user.is_superuser:
            self.fields['user_type'].choices = [
                ('client', 'Client'),
                ('reception', 'Personnel de Réception'),
                ('management', 'Direction'),
            ]

    def save(self, commit=True):
        user = super().save(commit=False)
        
        # Synchronisation automatique des permissions basées sur user_type
        if user.user_type == 'client':
            user.is_staff = False
            user.is_superuser = False
        elif user.user_type == 'reception':
            user.is_staff = True
            user.is_superuser = False
        elif user.user_type == 'management':
            user.is_staff = True
            user.is_superuser = True
        
        if commit:
            user.save()
        return user

# Formulaire pour la création de client (inscription publique)
class ClientRegistrationForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = ('first_name', 'last_name', 'email', 'phone_number', 'password1', 'password2')
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # S'assurer que l'utilisateur est défini comme client
        self.instance.user_type = 'client'
        
        # Rendre tous les champs obligatoires
        self.fields['first_name'].required = True
        self.fields['last_name'].required = True
        self.fields['email'].required = True
        self.fields['phone_number'].required = True
        
    def save(self, commit=True):
        user = super().save(commit=False)
        user.user_type = 'client'
        user.is_staff = False
        user.is_superuser = False
        if commit:
            user.save()
        return user

# Formulaire simplifié pour la modification rapide
class CustomUserQuickEditForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ('first_name', 'last_name', 'email', 'phone_number', 'user_type', 'is_active')
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Rendre certains champs obligatoires
        self.fields['first_name'].required = True
        self.fields['last_name'].required = True
        self.fields['email'].required = True
        self.fields['phone_number'].required = True
        self.fields['user_type'].required = True

# Formulaire pour le changement de mot de passe
class CustomPasswordChangeForm(forms.Form):
    new_password1 = forms.CharField(
        label=_("Nouveau mot de passe"),
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        strip=False,
    )
    new_password2 = forms.CharField(
        label=_("Confirmation du nouveau mot de passe"),
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        strip=False,
    )
    
    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
    
    def clean_new_password2(self):
        password1 = self.cleaned_data.get('new_password1')
        password2 = self.cleaned_data.get('new_password2')
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError(_("Les deux mots de passe ne correspondent pas."))
        return password2
    
    def save(self, commit=True):
        password = self.cleaned_data["new_password1"]
        self.user.set_password(password)
        if commit:
            self.user.save()
        return self.user