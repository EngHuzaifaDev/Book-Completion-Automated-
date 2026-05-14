import asyncio
from datetime import datetime
from app.core.database import sessions_collection
from app.core.security import create_session_id, get_session_expiry
from app.services.user_service import get_user_by_identifier, verify_password

async def create_session(user_id: str, role: str):
    session_id = create_session_id()
    expires_at = get_session_expiry()
    session_doc = {
        "session_id": session_id,
        "user_id": user_id,
        "role": role,
        "expires_at": expires_at
    }
    await asyncio.to_thread(sessions_collection.insert_one, session_doc)
    return session_id

async def get_session(session_id: str):
    session = await asyncio.to_thread(
        sessions_collection.find_one,
        {"session_id": session_id, "expires_at": {"$gt": datetime.now()}}
    )
    return session

async def delete_session(session_id: str):
    await asyncio.to_thread(sessions_collection.delete_one, {"session_id": session_id})

async def authenticate_user(identifier: str, password: str):
    user = await get_user_by_identifier(identifier)
    if not user:
        return None
    if not verify_password(password, user["hashed_password"]):
        return None
    return user