import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    MONGO_URI = os.getenv("MONGO_URI", "mongodb://root:root@mongodb:27017/?authSource=admin")
    DB_NAME = os.getenv("DB_NAME", "fastapi_python")
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-me")
    SESSION_EXPIRE_DAYS = 7
    ADMIN_SIGNUP_TOKEN = os.getenv("ADMIN_SIGNUP_TOKEN", "create_admin_once")  # optional extra safety
    DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")  
    DEEPSEEK_URL = os.getenv("DEEPSEEK_URL", "https://api.deepseek.com")  
    MODEL_VERSION = os.getenv("MODEL_VERSION", "deepseek-chat")  
    SMTP_EMAIL = os.getenv("SMTP_EMAIL", "hajihuzaifa9612@gmail.com")  
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")  
    RESEND_API_KEY = os.getenv("RESEND_API_KEY", "")  

settings = Settings()