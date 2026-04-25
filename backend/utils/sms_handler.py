"""
SMS OTP Handler using Twilio
Sends OTP codes via SMS to user phone numbers
"""

import os
from twilio.rest import Client
import logging
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

# Load environment variables from backend/.env when available.
# override=True ensures local .env is used during development.
load_dotenv(override=True)

class SMSHandler:
    def __init__(self):
        # Get Twilio credentials from environment variables
        self.account_sid = os.getenv("TWILIO_ACCOUNT_SID")
        self.auth_token = os.getenv("TWILIO_AUTH_TOKEN")
        self.from_number = os.getenv("TWILIO_PHONE_NUMBER")
        self.use_sms = os.getenv("USE_SMS_OTP", "False").lower() == "true"
        
        # Initialize Twilio client if credentials are provided
        if self.account_sid and self.auth_token:
            try:
                self.client = Client(self.account_sid, self.auth_token)
                logger.info("✅ Twilio SMS handler initialized successfully")
            except Exception as e:
                logger.error(f"❌ Failed to initialize Twilio: {e}")
                self.client = None
        else:
            self.client = None
            logger.warning("⚠️ Twilio credentials not configured. OTP will be sent via console only.")

    def send_otp(self, phone_number, otp_code):
        """
        Send OTP via SMS to the provided phone number
        
        Args:
            phone_number (str): 10-digit Indian phone number
            otp_code (str): 6-digit OTP code
            
        Returns:
            dict: {success: bool, message: str, sms_sid: str or None}
        """
        
        # Console-only OTP delivery mode (no external SMS provider calls)
        logger.info(f"📱 OTP for {phone_number}: {otp_code}")
        return {
            "success": True,
            "message": "OTP logged to console",
            "sms_sid": None
        }


# Create singleton instance
sms_handler = SMSHandler()


def send_otp_sms(phone_number, otp_code):
    """
    Convenience function to send OTP via SMS
    
    Args:
        phone_number (str): 10-digit phone number
        otp_code (str): 6-digit OTP
        
    Returns:
        dict: SMS sending result
    """
    return sms_handler.send_otp(phone_number, otp_code)
