from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from app.services.auth_service import get_session
from app.services.user_service import get_user_by_id

class AuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        session_id = request.cookies.get("session_id")
        request.state.user = None  # default

        if session_id:
            session = await get_session(session_id)
            if session:
                user = await get_user_by_id(session["user_id"])
                if user:
                    request.state.user = {
                        "id": str(user["_id"]),
                        "username": user["username"],
                        "email": user["email"],
                        "role": user["role"]
                    }
        response = await call_next(request)
        return response