"""
WhatsApp messaging client using Twilio
"""

import logging
from twilio.rest import Client

logger = logging.getLogger(__name__)


class WhatsAppClient:
    """Handle WhatsApp messaging via Twilio"""
    
    def __init__(self, account_sid, auth_token, whatsapp_number):
        """
        Initialize Twilio WhatsApp client
        
        Args:
            account_sid: Twilio account SID
            auth_token: Twilio auth token
            whatsapp_number: Twilio WhatsApp number (format: whatsapp:+14155238886)
        """
        self.client = Client(account_sid, auth_token)
        self.whatsapp_number = whatsapp_number
    
    def send_message(self, to_phone, message):
        """
        Send WhatsApp message via Twilio
        
        Args:
            to_phone: Recipient phone number (format: +1234567890)
            message: Message text
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Format phone number for WhatsApp
            if not to_phone.startswith('whatsapp:'):
                to_whatsapp = f"whatsapp:{to_phone}"
            else:
                to_whatsapp = to_phone
            
            # Send text message only
            logger.info(f"Sending WhatsApp message to {to_whatsapp}")
            message_obj = self.client.messages.create(
                body=message,
                from_=self.whatsapp_number,
                to=to_whatsapp
            )
            
            logger.info(f"Message sent successfully! SID: {message_obj.sid}")
            return True
            
        except Exception as e:
            logger.error(f"Error sending WhatsApp message: {str(e)}")
            return False
