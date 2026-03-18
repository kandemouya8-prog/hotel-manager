import logging
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException
import requests
import json

logger = logging.getLogger(__name__)

class NotificationService:
    @staticmethod
    def send_email_confirmation(reservation):
        """Envoyer un email de confirmation"""
        try:
            subject = f"Confirmation de réservation - {settings.HOTEL_NAME}"
            
            context = {
                'reservation': reservation,
                'client': reservation.client,
                'room': reservation.room,
                'hotel': {
                    'name': settings.HOTEL_NAME,
                    'address': settings.HOTEL_ADDRESS,
                    'phone': settings.HOTEL_PHONE,
                    'email': settings.HOTEL_EMAIL,
                }
            }
            
            html_message = render_to_string('emails/confirmation_reservation.html', context)
            plain_message = render_to_string('emails/confirmation_reservation.txt', context)
            
            send_mail(
                subject=subject,
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[reservation.client.email],
                html_message=html_message,
                fail_silently=False
            )
            
            logger.info(f"✅ Email de confirmation envoyé à {reservation.client.email}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Erreur envoi email: {e}")
            return False

    @staticmethod
    def send_sms_confirmation(reservation):
        """Envoyer un SMS de confirmation via Twilio"""
        try:
            # Vérifier la configuration Twilio
            if not all([settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN, settings.TWILIO_PHONE_NUMBER]):
                logger.warning("⚠️ Configuration Twilio manquante pour SMS")
                return False
            
            # Nettoyer le numéro de téléphone
            phone_number = getattr(reservation.client, 'phone_number', '')
            if not phone_number:
                logger.warning("⚠️ Numéro de téléphone du client manquant")
                return False
                
            if not phone_number.startswith('+'):
                phone_number = '+' + phone_number
            
            client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
            
            message_body = (
                f"✅ Confirmation réservation #{reservation.id}\n"
                f"Hôtel: {settings.HOTEL_NAME}\n"
                f"Chambre: {reservation.room.number}\n"
                f"Arrivée: {reservation.check_in.strftime('%d/%m/%Y')}\n"
                f"Merci de votre confiance!"
            )
            
            message = client.messages.create(
                body=message_body,
                from_=settings.TWILIO_PHONE_NUMBER,
                to=phone_number
            )
            
            logger.info(f"✅ SMS envoyé: {message.sid} à {phone_number}")
            return True
            
        except TwilioRestException as e:
            logger.error(f"❌ Erreur Twilio SMS: {e}")
            return False
        except Exception as e:
            logger.error(f"❌ Erreur inattendue SMS: {e}")
            return False

    @staticmethod
    def send_whatsapp_confirmation(reservation):
        """Envoyer un message WhatsApp via Twilio"""
        try:
            if not all([settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN, settings.TWILIO_WHATSAPP_NUMBER]):
                logger.warning("⚠️ Configuration Twilio manquante pour WhatsApp")
                return False
            
            # Nettoyer le numéro de téléphone
            phone_number = getattr(reservation.client, 'phone_number', '')
            if not phone_number:
                logger.warning("⚠️ Numéro de téléphone du client manquant")
                return False
                
            if not phone_number.startswith('+'):
                phone_number = '+' + phone_number
            
            whatsapp_to = f"whatsapp:{phone_number}"
            
            client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
            
            message_body = (
                "✅ *CONFIRMATION DE RÉSERVATION*\n\n"
                f"*Référence:* #{reservation.id}\n"
                f"*Hôtel:* {settings.HOTEL_NAME}\n"
                f"*Chambre:* {reservation.room.number}\n"
                f"*Arrivée:* {reservation.check_in.strftime('%d/%m/%Y')}\n"
                f"*Départ:* {reservation.check_out.strftime('%d/%m/%Y')}\n"
                f"*Personnes:* {reservation.number_of_guests}\n\n"
                f"Nous avons hâte de vous accueillir !\n\n"
                f"Pour toute question: {settings.HOTEL_PHONE}"
            )
            
            message = client.messages.create(
                body=message_body,
                from_=settings.TWILIO_WHATSAPP_NUMBER,
                to=whatsapp_to
            )
            
            logger.info(f"✅ WhatsApp envoyé: {message.sid} à {whatsapp_to}")
            return True
            
        except TwilioRestException as e:
            logger.error(f"❌ Erreur Twilio WhatsApp: {e}")
            return False
        except Exception as e:
            logger.error(f"❌ Erreur inattendue WhatsApp: {e}")
            return False

    @classmethod
    def send_reservation_confirmation(cls, reservation):
        """Envoyer toutes les confirmations de réservation"""
        logger.info(f"🚀 Début envoi des confirmations pour réservation #{reservation.id}")
        
        results = {
            'email': cls.send_email_confirmation(reservation),
            'sms': cls.send_sms_confirmation(reservation),
            'whatsapp': cls.send_whatsapp_confirmation(reservation)
        }
        
        # Log des résultats
        success_count = sum(results.values())
        logger.info(f"📊 Résultats envoi confirmation #{reservation.id}: "
                   f"Email: {'✅' if results['email'] else '❌'}, "
                   f"SMS: {'✅' if results['sms'] else '❌'}, "
                   f"WhatsApp: {'✅' if results['whatsapp'] else '❌'}")
        
        return results

    @classmethod
    def send_reservation_reminder(cls, reservation):
        """Envoyer un rappel avant l'arrivée"""
        try:
            # Implémentez la logique de rappel ici
            logger.info(f"📅 Envoi rappel pour réservation #{reservation.id}")
            return True
        except Exception as e:
            logger.error(f"Erreur envoi rappel: {e}")
            return False