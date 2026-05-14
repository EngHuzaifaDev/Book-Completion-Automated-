from fastapi import Request, HTTPException, status

async def get_current_user(request: Request):
    user = request.state.user
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated"
        )
    return user

async def get_current_active_user(request: Request):
    user = await get_current_user(request)
    return user

async def get_current_admin_user(request: Request):
    user = await get_current_user(request)
    if user["role"] != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )
    return user