
# Hotel Manager

Un système complet de gestion d'hôtel développé avec Django, permettant de gérer les réservations, les chambres, les clients, les paiements et bien plus encore.

## Fonctionnalités

### Gestion des Chambres
- **Types de chambres** : Suite, Standard, Deluxe avec équipements détaillés (climatisation, TV, Wi-Fi, minibar, etc.)
- **Gestion des disponibilités** : Suivi en temps réel des chambres disponibles
- **Images des chambres** : Upload d'images représentatives pour chaque type

### Réservations
- **Système de réservation complet** : Création, confirmation, check-in/check-out
- **Statuts de réservation** : En attente, Confirmée, En séjour, Terminée, Annulée
- **Calcul automatique des prix** : Basé sur le type de chambre et la durée
- **Demandes spéciales** : Possibilité d'ajouter des notes spécifiques

### Gestion des Clients
- **Modèle utilisateur personnalisé** : Authentification par téléphone ou email
- **Profils clients** : Informations détaillées sur les clients
- **Historique des réservations** : Suivi complet des séjours passés

### Paiements
- **Système de paiement intégré** : Gestion des factures et paiements
- **Notifications de paiement** : Middleware pour les notifications automatiques
- **Exports PDF** : Génération de factures avec WeasyPrint

### Services Additionnels
- **Services hôteliers** : Spa, restauration, etc.
- **Offres spéciales** : Gestion des promotions et offres
- **Messagerie** : Communication interne et avec les clients
- **Notifications** : Système de notifications push
- **Avis et commentaires** : Collecte des retours clients
- **Analytics** : Tableaux de bord et statistiques

### Administration
- **Panel d'administration Django** : Interface complète pour la gestion
- **Exports Excel** : Export des données avec xlwt
- **Filtres avancés** : Recherche et filtrage des données

## Technologies Utilisées

- **Backend** : Django 4.0+
- **Base de données** : SQLite (développement) / PostgreSQL (production)
- **Frontend** : HTML5, CSS3, Bootstrap 5 (via Crispy Forms)
- **Authentification** : Backend personnalisé (téléphone/email)
- **Génération PDF** : WeasyPrint
- **Exports Excel** : xlwt
- **Filtres** : Django Filters
- **Formulaires** : Django Crispy Forms avec Bootstrap 5

## Prérequis

- Python 3.8+
- Django 4.0+
- Pilotes de base de données appropriés

## Installation

1. **Cloner le repository** :
   ```bash
   git clone <url-du-repo>
   cd hotel_manager
   ```

2. **Créer un environnement virtuel** :
   ```bash
   python -m venv venv
   source venv/bin/activate  # Sur Windows : venv\Scripts\activate
   ```

3. **Installer les dépendances** :
   ```bash
   pip install -r requirements.txt
   ```

4. **Configurer la base de données** :
   ```bash
   python manage.py migrate
   ```

5. **Créer un superutilisateur** :
   ```bash
   python manage.py createsuperuser
   ```

6. **Lancer le serveur de développement** :
   ```bash
   python manage.py runserver
   ```

7. **Accéder à l'application** :
   - Site principal : http://localhost:8000
   - Administration : http://localhost:8000/admin

## Structure du Projet

```
hotel_manager/
├── manage.py
├── requirements.txt
├── hotel_manager/          # Configuration principale
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── accounts/               # Gestion des utilisateurs
├── rooms/                  # Gestion des chambres
├── reservations/           # Système de réservations
├── payments/               # Gestion des paiements
├── notifications/          # Notifications système
├── reviews/                # Avis clients
├── analytics/              # Statistiques et analyses
├── hotel_admin/            # Administration hôtel
├── services/               # Services hôteliers
├── offers/                 # Offres et promotions
├── messaging/              # Messagerie
├── static/                 # Fichiers statiques
├── media/                  # Fichiers médias uploadés
└── templates/              # Templates HTML
```

## Utilisation

### Pour les Clients
- Inscription et connexion
- Recherche et réservation de chambres
- Gestion des réservations personnelles
- Consultation des services et offres

### Pour l'Administration
- Gestion des chambres et types
- Validation des réservations
- Gestion des paiements
- Consultation des statistiques
- Export des données

## Configuration

### Variables d'Environnement
Créer un fichier `.env` à la racine du projet :

```env
SECRET_KEY=votre-cle-secrete
DEBUG=True
DATABASE_URL=sqlite:///db.sqlite3
```

### Base de Données
Par défaut, utilise SQLite. Pour PostgreSQL :

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'hotel_manager',
        'USER': 'postgres',
        'PASSWORD': 'mouyakande',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

## Tests

```bash
python manage.py test
```

## Déploiement

### Configuration Production
- Désactiver DEBUG
- Configurer ALLOWED_HOSTS
- Utiliser un serveur WSGI (Gunicorn)
- Configurer un reverse proxy (Nginx)
- Sécuriser les variables d'environnement

### Commandes de Déploiement
```bash
pip install gunicorn
gunicorn hotel_manager.wsgi:application --bind 0.0.0.0:8000
```

## Contribution

1. Forker le projet
2. Créer une branche feature (`git checkout -b feature/nouvelle-fonctionnalite`)
3. Commiter les changements (`git commit -am 'Ajout nouvelle fonctionnalité'`)
4. Pousser vers la branche (`git push origin feature/nouvelle-fonctionnalite`)
5. Créer une Pull Request

## Licence

Ce projet est sous licence MIT. Voir le fichier `LICENSE` pour plus de détails.

## Support

Pour toute question ou problème, veuillez créer une issue sur GitHub ou contacter l'équipe de développement.

## Auteurs

- [Votre nom] - Développement initial
