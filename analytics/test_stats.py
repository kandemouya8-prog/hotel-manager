# analytics/test_stats.py
from analytics.models import AnalyticsCalculator
from datetime import datetime, timedelta
from django.utils import timezone
from django.test import TestCase

def test_statistics():
    """Testez le calcul des statistiques"""
    print("=== TEST DES STATISTIQUES ANALYTICS ===")
    
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=30)
    
    print(f"Période de test: {start_date} to {end_date}")
    print("-" * 50)
    
    try:
        # Test revenu
        revenue = AnalyticsCalculator.calculate_revenue(start_date, end_date)
        print(f"✅ Revenu calculé: {revenue} XOF")
    except Exception as e:
        print(f"❌ Erreur calcul revenu: {e}")
    
    try:
        # Test occupation
        occupancy = AnalyticsCalculator.calculate_occupancy_rate(start_date, end_date)
        print(f"✅ Taux d'occupation: {occupancy}%")
    except Exception as e:
        print(f"❌ Erreur calcul occupation: {e}")
    
    try:
        # Test stats réservations
        stats = AnalyticsCalculator.get_booking_stats(start_date, end_date)
        print(f"✅ Stats réservations: {stats}")
    except Exception as e:
        print(f"❌ Erreur stats réservations: {e}")
    
    try:
        # Test temps réel
        real_time = AnalyticsCalculator.get_real_time_stats()
        print(f"✅ Stats temps réel: {real_time}")
    except Exception as e:
        print(f"❌ Erreur stats temps réel: {e}")
    
    try:
        # Test revenu par type
        revenue_by_type = AnalyticsCalculator.get_revenue_by_room_type(start_date, end_date)
        print(f"✅ Revenu par type: {revenue_by_type}")
    except Exception as e:
        print(f"❌ Erreur revenu par type: {e}")
    
    try:
        # Test tendances
        trends = AnalyticsCalculator.get_booking_trends(3)
        print(f"✅ Tendances (3 mois): {len(trends)} périodes")
    except Exception as e:
        print(f"❌ Erreur tendances: {e}")
    
    print("-" * 50)
    print("=== FIN DU TEST ===")

class AnalyticsTestCase(TestCase):
    """Tests unitaires pour l'analytics"""
    
    def test_revenue_calculation(self):
        """Test du calcul de revenu"""
        revenue = AnalyticsCalculator.calculate_revenue(
            timezone.now().date() - timedelta(days=7),
            timezone.now().date()
        )
        self.assertIsNotNone(revenue)
        self.assertGreaterEqual(revenue, 0)
    
    def test_occupancy_calculation(self):
        """Test du calcul d'occupation"""
        occupancy = AnalyticsCalculator.calculate_occupancy_rate(
            timezone.now().date() - timedelta(days=7),
            timezone.now().date()
        )
        self.assertIsNotNone(occupancy)
        self.assertGreaterEqual(occupancy, 0)
        self.assertLessEqual(occupancy, 100)
    
    def test_booking_stats(self):
        """Test des statistiques de réservation"""
        stats = AnalyticsCalculator.get_booking_stats()
        self.assertIsInstance(stats, dict)
        self.assertIn('total_bookings', stats)
        self.assertIn('cancellation_rate', stats)

if __name__ == "__main__":
    test_statistics()