from pydantic import BaseModel, EmailStr
from typing import Optional

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str

class UserInDB(BaseModel):
    id: str
    username: str
    email: str
    role: str  # "user" or "admin"

class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    role: str