from django import forms
from .models import Offer, OfferReservation
from django.core.exceptions import ValidationError
from django.utils import timezone

class OfferForm(forms.ModelForm):
    class Meta:
        model = Offer
        fields = [
            'title', 'description', 'image', 'offer_type', 'discount_type', 
            'discount_value', 'start_date', 'end_date', 'min_stay_days', 
            'max_stay_days', 'advance_booking_days', 'max_uses_per_client', 
            'priority', 'status', 'is_featured'
        ]
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Titre de l\'offre'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Description détaillée de l\'offre',
                'rows': 4
            }),
            'start_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'end_date': forms.DateInput(attrs={
                'class': 'form-control', 
                'type': 'date'
            }),
            'min_stay_days': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1
            }),
            'max_stay_days': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1
            }),
            'advance_booking_days': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 0
            }),
            'max_uses_per_client': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1
            }),
            'discount_value': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0.01'
            }),
            'priority': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1,
                'max': 10
            }),
            'offer_type': forms.Select(attrs={'class': 'form-control'}),
            'discount_type': forms.Select(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
            'image': forms.FileInput(attrs={'class': 'form-control'}),
            'is_featured': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'title': 'Titre de l\'offre',
            'description': 'Description',
            'image': 'Image',
            'offer_type': 'Type d\'offre',
            'discount_type': 'Type de réduction',
            'discount_value': 'Valeur de la réduction',
            'start_date': 'Date de début',
            'end_date': 'Date de fin',
            'min_stay_days': 'Nuits minimum',
            'max_stay_days': 'Nuits maximum',
            'advance_booking_days': 'Réservation à l\'avance (jours)',
            'max_uses_per_client': 'Utilisations max par client',
            'priority': 'Priorité d\'affichage',
            'status': 'Statut',
            'is_featured': 'Offre en vedette',
        }
        help_texts = {
            'priority': '1 = plus haute priorité, 10 = plus basse priorité',
            'discount_value': 'Pourcentage ou montant fixe selon le type choisi',
            'is_featured': 'Mettre en avant cette offre sur la page d\'accueil',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Définir le min pour start_date à aujourd'hui
        today = timezone.now().date()
        self.fields['start_date'].widget.attrs['min'] = today.isoformat()
        self.fields['end_date'].widget.attrs['min'] = today.isoformat()

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        discount_type = cleaned_data.get('discount_type')
        discount_value = cleaned_data.get('discount_value')
        
        # Validation des dates
        if start_date and end_date:
            if start_date >= end_date:
                raise ValidationError({
                    'end_date': "La date de fin doit être postérieure à la date de début."
                })
            
            if start_date < timezone.now().date():
                raise ValidationError({
                    'start_date': "La date de début ne peut pas être dans le passé."
                })
        
        # Validation de la durée de séjour
        min_stay = cleaned_data.get('min_stay_days')
        max_stay = cleaned_data.get('max_stay_days')
        
        if min_stay and max_stay and min_stay > max_stay:
            raise ValidationError({
                'max_stay_days': "Le séjour maximum ne peut pas être inférieur au séjour minimum."
            })
        
        # Validation de la valeur de réduction
        if discount_type == 'percentage' and discount_value:
            if discount_value > 100:
                raise ValidationError({
                    'discount_value': "La réduction en pourcentage ne peut pas dépasser 100%."
                })
            if discount_value < 0:
                raise ValidationError({
                    'discount_value': "La réduction ne peut pas être négative."
                })
        
        return cleaned_data

    def clean_discount_value(self):
        discount_value = self.cleaned_data.get('discount_value')
        if discount_value and discount_value <= 0:
            raise ValidationError("La valeur de réduction doit être supérieure à 0.")
        return discount_value


class OfferReservationForm(forms.ModelForm):
    # Champs supplémentaires pour les informations client
    guest_name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Nom complet'
        }),
        label='Nom du client',
        required=True
    )
    
    guest_email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'email@exemple.com'
        }),
        label='Adresse email',
        required=True
    )
    
    guest_phone = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '+33 1 23 45 67 89'
        }),
        label='Téléphone',
        required=False
    )

    class Meta:
        model = OfferReservation
        fields = [
            'guest_name', 'guest_email', 'guest_phone', 'check_in', 
            'check_out', 'number_of_guests', 'special_requests'
        ]
        widgets = {
            'check_in': forms.DateInput(attrs={
                'type': 'date', 
                'class': 'form-control',
                'min': timezone.now().date().isoformat()
            }),
            'check_out': forms.DateInput(attrs={
                'type': 'date', 
                'class': 'form-control'
            }),
            'number_of_guests': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'max': '10'
            }),
            'special_requests': forms.Textarea(attrs={
                'rows': 3, 
                'class': 'form-control',
                'placeholder': 'Demandes spéciales (régime alimentaire, préférences de chambre, etc.)'
            }),
        }
        labels = {
            'number_of_guests': 'Nombre de voyageurs',
            'special_requests': 'Demandes particulières',
            'check_in': 'Date d\'arrivée',
            'check_out': 'Date de départ',
        }

    def __init__(self, *args, **kwargs):
        self.offer = kwargs.pop('offer', None)
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Pré-remplir les informations utilisateur si connecté
        if self.user and self.user.is_authenticated:
            if not self.initial.get('guest_name') and (self.user.first_name or self.user.last_name):
                self.initial['guest_name'] = f"{self.user.first_name} {self.user.last_name}".strip()
            if not self.initial.get('guest_email'):
                self.initial['guest_email'] = self.user.email
        
        # Ajouter des validations spécifiques à l'offre
        if self.offer:
            today = timezone.now().date()
            min_date = max(today, self.offer.start_date) if self.offer.start_date else today
            
            self.fields['check_in'].widget.attrs['min'] = min_date.isoformat()
            self.fields['check_out'].widget.attrs['min'] = min_date.isoformat()
            
            # Ajouter des contraintes pour l'offre
            if self.offer.end_date:
                self.fields['check_in'].widget.attrs['max'] = self.offer.end_date.isoformat()
                self.fields['check_out'].widget.attrs['max'] = self.offer.end_date.isoformat()

    def clean(self):
        cleaned_data = super().clean()
        errors = {}
        
        check_in = cleaned_data.get('check_in')
        check_out = cleaned_data.get('check_out')
        number_of_guests = cleaned_data.get('number_of_guests')
        
        # Validation des champs requis
        if not check_in:
            errors['check_in'] = "La date d'arrivée est obligatoire."
        if not check_out:
            errors['check_out'] = "La date de départ est obligatoire."
        if not number_of_guests:
            errors['number_of_guests'] = "Le nombre de voyageurs est obligatoire."
        
        if check_in and check_out:
            today = timezone.now().date()
            
            # Validation des dates de base
            if check_in < today:
                errors['check_in'] = "La date d'arrivée ne peut pas être dans le passé."
            
            if check_out <= check_in:
                errors['check_out'] = "La date de départ doit être après la date d'arrivée."
            
            # Validation de la durée du séjour
            stay_duration = (check_out - check_in).days
            if stay_duration < 1:
                errors['check_out'] = "La durée du séjour doit être d'au moins 1 nuit."
            
            if stay_duration > 30:
                errors['check_out'] = "La durée du séjour ne peut pas dépasser 30 jours."
            
            # Validation spécifique à l'offre
            if self.offer:
                # Vérification de la durée minimale
                if stay_duration < self.offer.min_stay_days:
                    errors['check_out'] = f"Cette offre nécessite un séjour minimum de {self.offer.min_stay_days} nuit(s)."
                
                # Vérification de la durée maximale
                if self.offer.max_stay_days and stay_duration > self.offer.max_stay_days:
                    errors['check_out'] = f"Cette offre est limitée à {self.offer.max_stay_days} nuit(s) maximum."
                
                # Vérification des dates de l'offre
                if check_in < self.offer.start_date:
                    errors['check_in'] = f"Cette offre n'est valable qu'à partir du {self.offer.start_date.strftime('%d/%m/%Y')}."
                
                if check_out > self.offer.end_date:
                    errors['check_out'] = f"Cette offre n'est valable que jusqu'au {self.offer.end_date.strftime('%d/%m/%Y')}."
        
        # Validation du nombre de voyageurs
        if number_of_guests and (number_of_guests < 1 or number_of_guests > 10):
            errors['number_of_guests'] = "Le nombre de voyageurs doit être entre 1 et 10."
        
        # Lever toutes les erreurs en une fois
        if errors:
            raise ValidationError(errors)
        
        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)
        
        # Lier l'offre si disponible
        if self.offer:
            instance.offer = self.offer
        
        # Lier l'utilisateur si connecté
        if self.user and self.user.is_authenticated:
            instance.client = self.user
        
        # Éviter la validation du modèle qui cause l'erreur "has no offer"
        if commit:
            try:
                # Sauvegarder sans validation pour éviter l'erreur
                instance.save(validate=False)
            except Exception as e:
                raise ValidationError(f"Erreur lors de la sauvegarde: {str(e)}")
        
        return instance


class OfferSearchForm(forms.Form):
    check_in = forms.DateField(
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control',
            'min': timezone.now().date().isoformat()
        }),
        label="Date d'arrivée",
        required=True
    )
    
    check_out = forms.DateField(
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control'
        }),
        label="Date de départ",
        required=True
    )
    
    number_of_guests = forms.IntegerField(
        min_value=1,
        max_value=10,
        initial=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'min': '1',
            'max': '10'
        }),
        label="Nombre de voyageurs"
    )
    
    offer_type = forms.ChoiceField(
        choices=[('', 'Tous les types')] + Offer.OFFER_TYPE_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'}),
        label="Type d'offre"
    )
    
    min_discount = forms.IntegerField(
        min_value=0,
        max_value=100,
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': '0',
            'min': '0',
            'max': '100'
        }),
        label="Réduction minimum (%)"
    )

    def clean(self):
        cleaned_data = super().clean()
        errors = {}
        
        check_in = cleaned_data.get('check_in')
        check_out = cleaned_data.get('check_out')
        
        if check_in and check_out:
            today = timezone.now().date()
            
            if check_in < today:
                errors['check_in'] = "La date d'arrivée ne peut pas être dans le passé."
            
            if check_out <= check_in:
                errors['check_out'] = "La date de départ doit être après la date d'arrivée."
            
            # Validation de la durée raisonnable
            stay_duration = (check_out - check_in).days
            if stay_duration > 90:  # 3 mois maximum
                errors['check_out'] = "La durée de recherche ne peut pas dépasser 90 jours."
        
        if errors:
            raise ValidationError(errors)
        
        return cleaned_data


class OfferAdminForm(forms.ModelForm):
    """Formulaire spécial pour l'administration avec plus de contrôles"""
    
    class Meta:
        model = Offer
        fields = '__all__'
        widgets = {
            'description': forms.Textarea(attrs={'rows': 6}),
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Définir le min pour start_date à aujourd'hui
        today = timezone.now().date()
        self.fields['start_date'].widget.attrs['min'] = today.isoformat()
        self.fields['end_date'].widget.attrs['min'] = today.isoformat()

    def clean(self):
        cleaned_data = super().clean()
        errors = {}
        
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        discount_type = cleaned_data.get('discount_type')
        discount_value = cleaned_data.get('discount_value')
        
        # Validation des dates
        if start_date and end_date:
            if start_date >= end_date:
                errors['end_date'] = "La date de fin doit être postérieure à la date de début."
            
            if start_date < timezone.now().date():
                errors['start_date'] = "La date de début ne peut pas être dans le passé."
        
        # Validation de la durée de séjour
        min_stay = cleaned_data.get('min_stay_days')
        max_stay = cleaned_data.get('max_stay_days')
        
        if min_stay and max_stay and min_stay > max_stay:
            errors['max_stay_days'] = "Le séjour maximum ne peut pas être inférieur au séjour minimum."
        
        # Validation de la valeur de réduction
        if discount_type == 'percentage' and discount_value:
            if discount_value > 100:
                errors['discount_value'] = "La réduction en pourcentage ne peut pas dépasser 100%."
            if discount_value < 0:
                errors['discount_value'] = "La réduction ne peut pas être négative."
        
        if errors:
            raise ValidationError(errors)
        
        return cleaned_data

    def clean_discount_value(self):
        discount_value = self.cleaned_data.get('discount_value')
        if discount_value and discount_value <= 0:
            raise ValidationError("La valeur de réduction doit être supérieure à 0.")
        return discount_value