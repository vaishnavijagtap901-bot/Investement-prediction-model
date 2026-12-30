import os
from dotenv import load_dotenv
load_dotenv()

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'change-this-secret-before-deployment')
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///finai_dev.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WHATSAPP_TOKEN = os.getenv('WHATSAPP_TOKEN', '')
    WHATSAPP_PHONE_NUMBER_ID = os.getenv('WHATSAPP_PHONE_NUMBER_ID', '')
    WHATSAPP_API_VERSION = os.getenv('WHATSAPP_API_VERSION', 'v22.0')
    WHATSAPP_TEMPLATE_NAME = os.getenv('WHATSAPP_TEMPLATE_NAME', 'finai_compliance_reminder')
    WHATSAPP_TEMPLATE_LANGUAGE = os.getenv('WHATSAPP_TEMPLATE_LANGUAGE', 'en')
    CA_WHATSAPP_NUMBERS = os.getenv('CA_WHATSAPP_NUMBERS', '')
