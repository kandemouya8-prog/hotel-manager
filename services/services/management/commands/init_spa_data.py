# services/management/commands/init_spa_data.py
from django.core.management.base import BaseCommand
from services.models import SpaServiceCategory, SpaService, SpaAvailability

class Command(BaseCommand):
    help = 'Initialise les données par défaut pour le spa'
    
    def handle(self, *args, **options):
        self.stdout.write('Initialisation des données Spa...')
        
        # Création des catégories
        categories_data = [
            {
                'name': 'Massages Relaxants',
                'description': 'Détente profonde et relaxation musculaire',
                'icon': 'fas fa-hands',
                'color': '#10B981',
                'display_order': 1
            },
            {
                'name': 'Soins du Visage',
                'description': 'Rajeunissement et purification de la peau',
                'icon': 'fas fa-user-circle',
                'color': '#3B82F6',
                'display_order': 2
            },
            {
                'name': 'Soins du Corps',
                'description': 'Rituels de beauté et de bien-être corporel',
                'icon': 'fas fa-user',
                'color': '#8B5CF6',
                'display_order': 3
            },
            {
                'name': 'Espace Détente',
                'description': 'Moments de pure évasion',
                'icon': 'fas fa-couch',
                'color': '#F59E0B',
                'display_order': 4
            },
        ]
        
        for cat_data in categories_data:
            category, created = SpaServiceCategory.objects.get_or_create(
                name=cat_data['name'],
                defaults=cat_data
            )
            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'✅ Catégorie créée: {category.name}')
                )
        
        # Services par défaut
        services_data = [
            {
                'name': 'Massage Suédois Relaxant',
                'category': 'Massages Relaxants',
                'service_type': 'massage',
                'price': 25000,
                'duration': 60,
                'short_description': 'Détente musculaire profonde',
                'description': 'Un massage classique aux mouvements fluides pour détendre les muscles et apaiser l\'esprit. Parfait pour évacuer le stress et les tensions.',
                'includes': '• Consultation préalable• Huiles essentielles bio• Musique d\'ambiance• Serviettes chaudes• Thé à la menthe offert',
                'benefits': '• Réduction du stress• Amélioration de la circulation• Soulagement des tensions• Meilleur sommeil• Équilibre énergétique',
                'preparation_info': 'Éviter de manger 2 heures avant le massage. Prévoir tenue confortable.',
                'is_featured': True,
                'display_order': 1
            },
            {
                'name': 'Massage aux Pierres Chaudes',
                'category': 'Massages Relaxants',
                'service_type': 'massage',
                'price': 35000,
                'duration': 90,
                'short_description': 'Expérience unique avec pierres volcaniques',
                'description': 'Expérience sensorielle unique utilisant des pierres volcaniques chaudes pour une détente musculaire profonde et une circulation optimisée.',
                'includes': '• Pierres volcaniques naturelles• Huiles aromatiques premium• Ambiance sonore relaxante• Boisson détox offerte',
                'benefits': '• Détente musculaire profonde• Élimination des toxines• Amélioration du sommeil• Réduction des douleurs• Revitalisation',
                'is_popular': True,
                'display_order': 2
            },
            # Ajouter d'autres services...
        ]
        
        for service_data in services_data:
            category_name = service_data.pop('category')
            category = SpaServiceCategory.objects.get(name=category_name)
            
            service, created = SpaService.objects.get_or_create(
                name=service_data['name'],
                category=category,
                defaults=service_data
            )
            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'✅ Service créé: {service.name}')
                )
        
        # Configuration des disponibilités
        for day in range(1, 8):
            SpaAvailability.objects.get_or_create(
                day_of_week=day,
                defaults={
                    'opening_time': '09:00',
                    'closing_time': '20:00',
                    'is_closed': day == 7  # Fermé le dimanche
                }
            )
        
        self.stdout.write(
            self.style.SUCCESS('🎉 Configuration Spa terminée avec succès!')
        )