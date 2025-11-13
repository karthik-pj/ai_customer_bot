# import os
# from dotenv import load_dotenv

# load_dotenv()

# class Config:
#     GROQ_API_KEY = os.getenv('GROQ_API_KEY')
#     QDRANT_URL = os.getenv('QDRANT_URL')
#     QDRANT_API_KEY = os.getenv('QDRANT_API_KEY')
#     COLLECTION_NAME = os.getenv('QDRANT_COLLECTION_NAME')
    
    
#     SMTP_SERVER = os.getenv('SMTP_SERVER')
#     SMTP_PORT = int(os.getenv('SMTP_PORT'))
    
#     IMAP_SERVER = os.getenv('IMAP_SERVER')
#     IMAP_PORT = int(os.getenv('IMAP_PORT'))
    
#     SENDER_EMAIL = os.getenv('SENDER_EMAIL')
#     SENDER_PASSWORD = os.getenv('SENDER_PASSWORD')
    
#     YOUR_EMAIL = os.getenv('SENDER_EMAIL')  
#     YOUR_APP_PASSWORD = os.getenv('SENDER_PASSWORD') 
    
#     # Model configurations
#     EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
#     GROQ_MODEL = "llama-3.1-8b-instant"
    
#     # File upload configurations
#     UPLOAD_FOLDER = 'uploads'
#     MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
#     ALLOWED_EXTENSIONS = {'pdf', 'docx', 'txt', 'doc'}
    
#     # Chunking configurations
#     CHUNK_SIZE = 1000
#     CHUNK_OVERLAP = 100
    
#     # Twilio WhatsApp
#     TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID')
#     TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
#     TWILIO_WHATSAPP_NUMBER = "whatsapp:+14155238886"
    
#     # WhatsApp Bot specific
#     MAX_RESPONSE_LENGTH = 1600  # WhatsApp message limit
#     CONVERSATION_TIMEOUT = 3600  # 1 hour in seconds
    
#     SIMILARITY_THRESHOLD = 0.5  # Lower from 0.7 to 0.5
#     MIN_CONTEXT_RESULTS = 1

import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # API Keys
    GROQ_API_KEY = os.getenv('GROQ_API_KEY')
    QDRANT_URL = os.getenv('QDRANT_URL')
    QDRANT_API_KEY = os.getenv('QDRANT_API_KEY')
    COLLECTION_NAME = os.getenv('QDRANT_COLLECTION_NAME')
    
    # Email Configuration
    SMTP_SERVER = os.getenv('SMTP_SERVER')
    SMTP_PORT = int(os.getenv('SMTP_PORT', 587))
    
    IMAP_SERVER = os.getenv('IMAP_SERVER')
    IMAP_PORT = int(os.getenv('IMAP_PORT', 993))
    
    SENDER_EMAIL = os.getenv('SENDER_EMAIL')
    SENDER_PASSWORD = os.getenv('SENDER_PASSWORD')
    
    YOUR_EMAIL = os.getenv('SENDER_EMAIL')  
    YOUR_APP_PASSWORD = os.getenv('SENDER_PASSWORD') 
    
    # Admin credentials from environment
    ADMIN_EMAIL = os.getenv('EMAIL_ADDRESS')
    ADMIN_PASSWORD = os.getenv('EMAIL_PASSWORD')
    
    # Model configurations
    EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
    GROQ_MODEL = "llama-3.1-8b-instant"
    
    # File upload configurations
    UPLOAD_FOLDER = 'uploads'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    ALLOWED_EXTENSIONS = {'pdf', 'docx', 'txt', 'doc'}
    
    # Chunking configurations
    CHUNK_SIZE = 1000
    CHUNK_OVERLAP = 100
    
    # Twilio WhatsApp
    TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID')
    TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
    TWILIO_WHATSAPP_NUMBER = "whatsapp:+14155238886"
    
    # WhatsApp Bot specific
    MAX_RESPONSE_LENGTH = 1600  # WhatsApp message limit
    CONVERSATION_TIMEOUT = 3600  # 1 hour in seconds
    
    SIMILARITY_THRESHOLD = 0.5  # Lower from 0.7 to 0.5
    MIN_CONTEXT_RESULTS = 1
    
    # Database for users
    DATABASE_URL = 'users.db'
    
    # Secret key for sessions
    SECRET_KEY = os.getenv('SECRET_KEY', 'your-secret-key-here')