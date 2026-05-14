import uuid
from datetime import datetime, timedelta
from passlib.context import CryptContext
from app.core.config import Settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def create_session_id() -> str:
    return str(uuid.uuid4())

def get_session_expiry() -> datetime:
    return datetime.now() + timedelta(days=Settings.SESSION_EXPIRE_DAYS)