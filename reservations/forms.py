from django import forms
from django.utils.translation import gettext_lazy as _
from django.core.exceptions import ValidationError
import datetime
from .models import Reservation
from accounts.models import CustomUser
from rooms.models import Room


class ReservationForm(forms.ModelForm):
    class Meta:
        model = Reservation
        fields = ['check_in', 'check_out', 'number_of_guests', 'special_requests']
        widgets = {
            'check_in': forms.DateInput(attrs={
                'type': 'date', 
                'class': 'form-control',
                'min': datetime.date.today().isoformat()
            }),
            'check_out': forms.DateInput(attrs={
                'type': 'date', 
                'class': 'form-control',
                'min': (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
            }),
            'number_of_guests': forms.NumberInput(attrs={
                'class': 'form-control', 
                'min': 1,
                'max': 10
            }),
            'special_requests': forms.Textarea(attrs={
                'class': 'form-control', 
                'rows': 3,
                'placeholder': _("Demandes particulières, allergies, etc.")
            }),
        }
        labels = {
            'check_in': _("Date d'arrivée"),
            'check_out': _("Date de départ"),
            'number_of_guests': _("Nombre de personnes"),
            'special_requests': _("Demandes spéciales"),
        }
        help_texts = {
            'check_in': _("Heure d'arrivée: à partir de 14h"),
            'check_out': _("Heure de départ: avant 12h"),
        }

    def __init__(self, *args, **kwargs):
        self.room = kwargs.pop('room', None)
        super().__init__(*args, **kwargs)
        
        if self.room:
            self.fields['number_of_guests'].widget.attrs['max'] = self.room.capacity

    def clean(self):
        cleaned_data = super().clean()
        check_in = cleaned_data.get('check_in')
        check_out = cleaned_data.get('check_out')
        number_of_guests = cleaned_data.get('number_of_guests')

        # Validation des dates
        if check_in and check_out:
            if check_in >= check_out:
                raise ValidationError(_("La date de départ doit être après la date d'arrivée."))
            
            if check_in < datetime.date.today():
                raise ValidationError(_("La date d'arrivée ne peut pas être dans le passé."))
            
            if (check_out - check_in).days > 30:
                raise ValidationError(_("La durée du séjour ne peut pas dépasser 30 jours."))

            # Vérification de disponibilité
            if self.room:
                if not self.check_availability(self.room, check_in, check_out):
                    raise ValidationError(_("La chambre n'est pas disponible pour ces dates."))

        # Validation du nombre de personnes
        if self.room and number_of_guests:
            if number_of_guests > self.room.capacity:
                raise ValidationError(
                    _("Cette chambre ne peut accueillir que %(capacity)s personne(s).") % 
                    {'capacity': self.room.capacity}
                )
            if number_of_guests < 1:
                raise ValidationError(_("Le nombre de personnes doit être au moins 1."))

        return cleaned_data

    def check_availability(self, room, check_in, check_out):
        """Vérifie la disponibilité de la chambre pour les dates données"""
        overlapping = Reservation.objects.filter(
            room=room,
            check_in__lt=check_out,
            check_out__gt=check_in,
            status__in=['confirmed', 'checked_in']
        ).exclude(pk=getattr(self.instance, 'pk', None))
        
        return not overlapping.exists()

    def save(self, commit=True):
        instance = super().save(commit=False)
        if self.room:
            instance.room = self.room
        if commit:
            instance.save()
        return instance


class ReservationSearchForm(forms.Form):
    check_in = forms.DateField(
        label=_("Date d'arrivée"),
        widget=forms.DateInput(attrs={
            'type': 'date', 
            'class': 'form-control'
        }),
        required=True
    )
    check_out = forms.DateField(
        label=_("Date de départ"),
        widget=forms.DateInput(attrs={
            'type': 'date', 
            'class': 'form-control'
        }),
        required=True
    )
    guests = forms.IntegerField(
        label=_("Nombre de personnes"),
        min_value=1,
        initial=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control'
        }),
        required=True
    )

    def clean(self):
        cleaned_data = super().clean()
        check_in = cleaned_data.get('check_in')
        check_out = cleaned_data.get('check_out')
        guests = cleaned_data.get('guests')

        if check_in and check_out:
            if check_in >= check_out:
                raise ValidationError(_("La date de départ doit être après la date d'arrivée."))
            
            if check_in < datetime.date.today():
                raise ValidationError(_("La date d'arrivée ne peut pas être dans le passé."))
            
            if (check_out - check_in).days > 30:
                raise ValidationError(_("La durée du séjour ne peut pas dépasser 30 jours."))

        if guests and guests < 1:
            raise ValidationError(_("Le nombre de personnes doit être au moins 1."))

        return cleaned_data


class ReservationStatusForm(forms.ModelForm):
    class Meta:
        model = Reservation
        fields = ['status']
        widgets = {
            'status': forms.Select(attrs={
                'class': 'form-control'
            })
        }
        labels = {
            'status': _("Statut de la réservation")
        }


class StaffReservationForm(forms.ModelForm):
    class Meta:
        model = Reservation
        fields = [
            'client', 'room', 'check_in', 'check_out', 
            'number_of_guests', 'status', 'special_requests'
        ]
        widgets = {
            'check_in': forms.DateInput(attrs={
                'type': 'date', 
                'class': 'form-control'
            }),
            'check_out': forms.DateInput(attrs={
                'type': 'date', 
                'class': 'form-control'
            }),
            'number_of_guests': forms.NumberInput(attrs={
                'class': 'form-control', 
                'min': 1
            }),
            'special_requests': forms.Textarea(attrs={
                'class': 'form-control', 
                'rows': 3
            }),
            'client': forms.Select(attrs={
                'class': 'form-control'
            }),
            'room': forms.Select(attrs={
                'class': 'form-control'
            }),
            'status': forms.Select(attrs={
                'class': 'form-control'
            }),
        }
        labels = {
            'client': _("Client"),
            'room': _("Chambre"),
            'check_in': _("Date d'arrivée"),
            'check_out': _("Date de départ"),
            'number_of_guests': _("Nombre de personnes"),
            'status': _("Statut"),
            'special_requests': _("Demandes spéciales"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filtrer les utilisateurs actifs non-staff pour les clients
        self.fields['client'].queryset = CustomUser.objects.filter(
            is_staff=False, 
            is_active=True
        )
        # Filtrer les chambres actives
        self.fields['room'].queryset = Room.objects.filter(is_active=True)


class ReservationAdminForm(forms.ModelForm):
    class Meta:
        model = Reservation
        fields = [
            'client', 'room', 'check_in', 'check_out', 
            'number_of_guests', 'status', 'special_requests', 'total_price'
        ]
        widgets = {
            'check_in': forms.DateInput(attrs={'type': 'date'}),
            'check_out': forms.DateInput(attrs={'type': 'date'}),
            'special_requests': forms.Textarea(attrs={'rows': 3}),
            'total_price': forms.NumberInput(attrs={'step': '0.01'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Personnalisations spécifiques à l'admin
        self.fields['client'].queryset = CustomUser.objects.filter(
            is_staff=False, 
            is_active=True
        )
        self.fields['room'].queryset = Room.objects.filter(is_active=True)
        self.fields['status'].initial = 'confirmed'
        
    def clean(self):
        cleaned_data = super().clean()
        check_in = cleaned_data.get('check_in')
        check_out = cleaned_data.get('check_out')
        room = cleaned_data.get('room')
        
        if check_in and check_out and room:
            if check_in >= check_out:
                raise ValidationError(_("La date de départ doit être après la date d'arrivée."))
            
            # Vérification de disponibilité
            overlapping = Reservation.objects.filter(
                room=room,
                check_in__lt=check_out,
                check_out__gt=check_in,
                status__in=['confirmed', 'checked_in']
            ).exclude(pk=self.instance.pk if self.instance else None)
            
            if overlapping.exists():
                raise ValidationError(_("La chambre n'est pas disponible pour ces dates."))
        
        return cleaned_data