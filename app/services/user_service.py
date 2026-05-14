import asyncio
from bson import ObjectId
from app.core.database import users_collection
from app.core.security import hash_password, verify_password
from app.schemas.user import UserInDB

async def create_user(username: str, email: str, password: str, role: str = "user"):
    hashed = hash_password(password)
    user_doc = {
        "username": username,
        "email": email,
        "hashed_password": hashed,
        "role": role
    }
    result = await asyncio.to_thread(users_collection.insert_one, user_doc)
    return str(result.inserted_id)

async def get_user_by_identifier(identifier: str):
    # identifier can be email or username
    user = await asyncio.to_thread(
        users_collection.find_one,
        {"$or": [{"email": identifier}, {"username": identifier}]}
    )
    if user:
        return user
    return None

async def get_user_by_id(user_id: str):
    user = await asyncio.to_thread(
        users_collection.find_one,
        {"_id": ObjectId(user_id)}
    )
    return user

async def user_exists_email(email: str) -> bool:
    count = await asyncio.to_thread(users_collection.count_documents, {"email": email})
    return count > 0

async def user_exists_username(username: str) -> bool:
    count = await asyncio.to_thread(users_collection.count_documents, {"username": username})
    return count > 0

async def count_admins() -> int:
    return await asyncio.to_thread(users_collection.count_documents, {"role": "admin"})