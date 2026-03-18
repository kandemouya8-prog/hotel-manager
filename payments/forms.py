from django import forms
from django.utils.translation import gettext_lazy as _
from .models import Payment, PaymentMethod

class PaymentMethodForm(forms.Form):
    method = forms.ModelChoiceField(
        queryset=PaymentMethod.objects.filter(is_active=True),
        widget=forms.RadioSelect,
        label=_("Choisissez votre méthode de paiement"),
        empty_label=None
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['method'].queryset = PaymentMethod.objects.filter(is_active=True)
        self.fields['method'].label_from_instance = lambda obj: obj.get_name_display()

class OrangeMoneyPaymentForm(forms.Form):
    phone_number = forms.CharField(
        max_length=20,
        label=_("Numéro Orange Money"),
        widget=forms.TextInput(attrs={
            'placeholder': '77 123 45 67',
            'pattern': r'(\+221|00221)?[7][0-9]{8}'
        })
    )
    pin_code = forms.CharField(
        max_length=4,
        widget=forms.PasswordInput(attrs={
            'placeholder': '****',
            'maxlength': '4',
            'pattern': r'[0-9]{4}'
        }),
        label=_("Code PIN"),
        help_text=_("Votre code PIN Orange Money (4 chiffres)")
    )

class WavePaymentForm(forms.Form):
    phone_number = forms.CharField(
        max_length=20,
        label=_("Numéro Wave"),
        widget=forms.TextInput(attrs={
            'placeholder': '77 123 45 67',
            'pattern': r'(\+221|00221)?[7][0-9]{8}'
        })
    )
    pin_code = forms.CharField(
        max_length=4,
        widget=forms.PasswordInput(attrs={
            'placeholder': '****',
            'maxlength': '4',
            'pattern': r'[0-9]{4}'
        }),
        label=_("Code PIN Wave"),
        help_text=_("Votre code PIN Wave (4 chiffres)")
    )

class CashPaymentForm(forms.Form):
    agreement = forms.BooleanField(
        required=True,
        label=_("Je m'engage à payer en espèces à mon arrivée à l'hôtel"),
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )