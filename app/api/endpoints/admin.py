from fastapi import APIRouter, Depends, HTTPException, status
from app.api.deps import get_current_admin_user
from app.services.user_service import count_admins, create_user

router = APIRouter(prefix="/admin", tags=["admin"])

# One-time admin signup endpoint (only works if no admin exists yet)
@router.post("/setup-admin")
async def setup_admin(username: str, email: str, password: str):
    admin_count = await count_admins()
    if admin_count > 0:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin already exists. This endpoint can only be used once."
        )
    # Create the first and only admin
    user_id = await create_user(username, email, password, role="admin")
    return {"message": "Admin account created successfully", "user_id": user_id}

# Example protected admin dashboard
@router.get("/dashboard")
async def admin_dashboard(admin=Depends(get_current_admin_user)):
    return {"message": f"Welcome Admin {admin['username']}!"}