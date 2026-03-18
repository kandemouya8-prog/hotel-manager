from django import forms
from django.utils.translation import gettext_lazy as _
from .models import RoomType, Room

class RoomTypeForm(forms.ModelForm):
    class Meta:
        model = RoomType
        fields = '__all__'
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'capacity': forms.NumberInput(attrs={'class': 'form-control'}),
            'size': forms.TextInput(attrs={'class': 'form-control'}),
            'image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }
        labels = {
            'name': _('Nom du type'),
            'price': _('Prix par nuit (XOF)'),
            'capacity': _('Capacité (personnes)'),
        }

class RoomForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = '__all__'
        widgets = {
            'number': forms.TextInput(attrs={'class': 'form-control'}),
            'room_type': forms.Select(attrs={'class': 'form-control'}),
            'floor': forms.NumberInput(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
            'image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'special_features': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }
        labels = {
            'number': _('Numéro de chambre'),
            'room_type': _('Type de chambre'),
        }

from django import forms
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

class RoomSearchForm(forms.Form):
    check_in = forms.DateField(
        label=_("Date d'arrivée"),
        widget=forms.DateInput(attrs={
            'type': 'date', 
            'class': 'form-control',
            'min': timezone.now().date().isoformat()
        }),
        initial=timezone.now().date()
    )
    
    check_out = forms.DateField(
        label=_("Date de départ"),
        widget=forms.DateInput(attrs={
            'type': 'date', 
            'class': 'form-control',
            'min': (timezone.now().date() + timezone.timedelta(days=1)).isoformat()
        }),
        initial=timezone.now().date() + timezone.timedelta(days=1)
    )
    
    guests = forms.IntegerField(
        label=_("Nombre de personnes"),
        min_value=1,
        initial=2,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    
    room_type = forms.ModelChoiceField(
        queryset=RoomType.objects.filter(is_available=True),
        required=False,
        label=_("Type de chambre"),
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    def clean(self):
        cleaned_data = super().clean()
        check_in = cleaned_data.get('check_in')
        check_out = cleaned_data.get('check_out')
        
        if check_in and check_out:
            today = timezone.now().date()
            
            if check_in < today:
                raise ValidationError(_("La date d'arrivée ne peut pas être dans le passé."))
            
            if check_in >= check_out:
                raise ValidationError(_("La date de départ doit être après la date d'arrivée."))
            
            if (check_out - check_in).days > 30:
                raise ValidationError(_("La durée maximum du séjour est de 30 jours."))
        
        return cleaned_data