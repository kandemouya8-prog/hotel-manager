import django_filters
from django.utils.translation import gettext_lazy as _
from .models import Room, RoomType

class RoomFilter(django_filters.FilterSet):
    room_type = django_filters.ModelChoiceFilter(
        queryset=RoomType.objects.filter(is_available=True),
        label=_("Type de chambre")
    )
    
    min_price = django_filters.NumberFilter(
        field_name='room_type__price',
        lookup_expr='gte',
        label=_('Prix minimum (XOF)')
    )
    
    max_price = django_filters.NumberFilter(
        field_name='room_type__price',
        lookup_expr='lte',
        label=_('Prix maximum (XOF)')
    )
    
    has_ac = django_filters.BooleanFilter(
        field_name='room_type__has_ac',
        label=_('Climatisation')
    )
    
    has_tv = django_filters.BooleanFilter(
        field_name='room_type__has_tv',
        label=_('Télévision')
    )
    
    private_bathroom = django_filters.BooleanFilter(
        field_name='room_type__private_bathroom',
        label=_('Salle de bain privée')
    )
    
    ocean_view = django_filters.BooleanFilter(
        field_name='room_type__ocean_view',
        label=_('Vue sur mer')
    )

    class Meta:
        model = Room
        fields = ['room_type', 'floor']