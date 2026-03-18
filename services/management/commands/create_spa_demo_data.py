# services/management/commands/create_spa_demo_data.py
from django.core.management.base import BaseCommand
from services.models import SpaService

class Command(BaseCommand):
    help = 'Crée des données de démonstration pour les services spa'

    def handle(self, *args, **options):
        services_data = [
            {
                'name': 'Massage Suédois Relaxant',
                'service_type': 'massage',
                'description': 'Un massage classique aux mouvements fluides pour détendre les muscles et apaiser l\'esprit. Parfait pour évacuer le stress et les tensions.',
                'price': 25000,
                'duration': 60,
                'includes': 'Huiles essentielles bio • Musique d\'ambiance • Serviettes chaudes • Thé à la menthe offert',
                'benefits': 'Réduction du stress • Amélioration de la circulation • Soulagement des tensions',
            },
            {
                'name': 'Massage aux Pierres Chaudes',
                'service_type': 'massage',
                'description': 'Expérience sensorielle unique utilisant des pierres volcaniques chaudes pour une détente musculaire profonde.',
                'price': 35000,
                'duration': 90,
                'includes': 'Pierres volcaniques naturelles • Huiles aromatiques premium • Boisson détox offerte',
                'benefits': 'Détente musculaire profonde • Élimination des toxines • Amélioration du sommeil',
            },
            {
                'name': 'Soin Hydratant du Visage',
                'service_type': 'soin_visage',
                'description': 'Nettoyage en profondeur et hydratation intense pour un teint radieux et une peau repulpée.',
                'price': 20000,
                'duration': 45,
                'includes': 'Diagnostic de la peau • Nettoyage profond • Masque hydratant • Protection SPF',
                'benefits': 'Peau hydratée et repulpée • Teint uniforme • Réduction des impuretés',
            },
            {
                'name': 'Enveloppement Corporel Detox',
                'service_type': 'soin_corps',
                'description': 'Rituel de purification avec des algues marines pour éliminer les toxines et raffermir la peau.',
                'price': 30000,
                'duration': 75,
                'includes': 'Gommage corporel • Enveloppement aux algues • Modelage relaxant',
                'benefits': 'Élimination des toxines • Peau raffermie • Silhouette affinée',
            },
            {
                'name': 'Session de Hammam',
                'service_type': 'detente',
                'description': 'Voyage sensoriel dans notre hammam traditionnel pour une purification complète du corps et de l\'esprit.',
                'price': 15000,
                'duration': 60,
                'includes': 'Accès hammam • Gommage au savon noir • Thé à la menthe',
                'benefits': 'Purification profonde • Détente totale • Peau revitalisée',
            },
            {
                'name': 'Soin Manucure et Pedicure',
                'service_type': 'esthetique',
                'description': 'Pause beauté complète pour des mains et pieds soignés et revitalisés.',
                'price': 12000,
                'duration': 60,
                'includes': 'Soin complet mains et pieds • Gommage • Massage • Vernis',
                'benefits': 'Mains et pieds soignés • Peau douce • Détente instantanée',
            },
        ]

        for service_data in services_data:
            service, created = SpaService.objects.get_or_create(
                name=service_data['name'],
                defaults=service_data
            )
            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'✅ Service créé: {service.name}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'⚠️ Service existe déjà: {service.name}')
                )

        self.stdout.write(
            self.style.SUCCESS('🎉 Données de démonstration spa créées avec succès!')
        )