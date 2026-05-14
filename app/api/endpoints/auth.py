from fastapi import APIRouter, Response, HTTPException, Request
from app.schemas.user import UserCreate, UserResponse
from app.schemas.auth import LoginRequest
from app.services.user_service import create_user, user_exists_email, user_exists_username, count_admins
from app.services.auth_service import authenticate_user, create_session, delete_session


router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/signup", response_model=UserResponse)
async def signup(user_data: UserCreate):
    # Check if email or username already used
    if await user_exists_email(user_data.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    if await user_exists_username(user_data.username):
        raise HTTPException(status_code=400, detail="Username already taken")
    
    # determine role: if no admin exists, first user becomes admin
    admin_count = await count_admins()
    role = "admin" if admin_count == 0 else "user"
    
    user_id = await create_user(
        username=user_data.username,
        email=user_data.email,
        password=user_data.password,
        role=role
    )
    return UserResponse(
        id=user_id,
        username=user_data.username,
        email=user_data.email,
        role=role
    )

@router.post("/login")
async def login(response: Response, login_data: LoginRequest):
    user = await authenticate_user(login_data.identifier, login_data.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    session_id = await create_session(str(user["_id"]), user["role"])
    response.set_cookie(
        key="session_id",
        value=session_id,
        httponly=True,
        max_age=7*24*3600,  # 7 days
        samesite="lax"
    )
    return {"message": "Logged in successfully"}


@router.post("/logout")
async def logout(request: Request, response: Response):
    session_id = request.cookies.get("session_id")
    if session_id:
        await delete_session(session_id)
    response.delete_cookie("session_id")
    return {"message": "Logged out"}