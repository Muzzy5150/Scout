"""
Configuration management for the chatbot
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Configuration class for chatbot settings"""
    
    # Twilio Configuration
    TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID')
    TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
    TWILIO_API_KEY_SID = os.getenv('TWILIO_API_KEY_SID')
    TWILIO_API_KEY_SECRET = os.getenv('TWILIO_API_KEY_SECRET')
    TWILIO_WHATSAPP_NUMBER = os.getenv('TWILIO_WHATSAPP_NUMBER')  # Format: whatsapp:+14155238886
    
    # OpenAI Configuration
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
    
    # Recipient Configuration
    TO_NUMBER = os.getenv('TO_NUMBER')  # Number to send search results to
    
    # Scraper Configuration
    SCRAPER_HOSTPORT = os.getenv('SCRAPER_HOSTPORT')
    SCRAPER_ENDPOINT = os.getenv('SCRAPER_ENDPOINT') or (
        f"http://{SCRAPER_HOSTPORT}/filter_search_and_scrape/"
        if SCRAPER_HOSTPORT else
        'http://localhost:8000/filter_search_and_scrape/'
    )
    MAX_RESULTS_PER_REGION = int(os.getenv('MAX_RESULTS_PER_REGION', 3))
    
    # MongoDB Configuration (appointments DB - chatbot writes here)
    MONGODB_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
    MONGODB_DATABASE = os.getenv('MONGODB_DATABASE', 'car_appointments')
    MONGODB_COLLECTION = os.getenv('MONGODB_COLLECTION', 'appointments')
    
    # MongoDB Listings Configuration (scraper DB - chatbot reads from here)
    LISTINGS_DB = os.getenv('LISTINGS_DB', 'car_dealership')
    LISTINGS_COLLECTION = os.getenv('LISTINGS_COLLECTION', 'listings')
    
    # Calling Agent Configuration
    CALLING_AGENT_HOSTPORT = os.getenv('CALLING_AGENT_HOSTPORT')
    CALLING_AGENT_URL = os.getenv('CALLING_AGENT_URL') or (
        f"http://{CALLING_AGENT_HOSTPORT}"
        if CALLING_AGENT_HOSTPORT else
        'http://localhost:5002'
    )

    # Seller outreach / reply notification configuration
    TWILIO_PHONE_NUMBER = os.getenv('TWILIO_PHONE_NUMBER')
    SENDGRID_API_KEY = os.getenv('SENDGRID_API_KEY')
    SENDGRID_FROM_EMAIL = os.getenv('SENDGRID_FROM_EMAIL')
    SENDGRID_INBOUND_DOMAIN = os.getenv('SENDGRID_INBOUND_DOMAIN')
    BUYER_NOTIFY_EMAIL = os.getenv('BUYER_NOTIFY_EMAIL')
    BUYER_NOTIFY_PHONE = os.getenv('BUYER_NOTIFY_PHONE') or os.getenv('TO_NUMBER')
    
    # Flask Configuration
    FLASK_PORT = int(os.getenv('CHATBOT_PORT', 5001))
    
    # Monitoring Configuration
    POLLING_INTERVAL = int(os.getenv('POLLING_INTERVAL', 10))  # seconds
    
    @classmethod
    def validate(cls):
        """Validate required configuration"""
        errors = []
        
        has_api_key = cls.TWILIO_API_KEY_SID and cls.TWILIO_API_KEY_SECRET
        if not cls.TWILIO_ACCOUNT_SID or not (cls.TWILIO_AUTH_TOKEN or has_api_key):
            errors.append("Twilio credentials not configured!")
        
        if not cls.TWILIO_WHATSAPP_NUMBER:
            errors.append("Twilio WhatsApp number not configured!")
        
        if not cls.OPENAI_API_KEY:
            errors.append("OpenAI API key not configured!")
        
        if not cls.TO_NUMBER:
            errors.append("TO_NUMBER not configured!")
        
        return errors
