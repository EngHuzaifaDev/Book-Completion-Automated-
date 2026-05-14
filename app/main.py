from fastapi import FastAPI
from app.api import router as v1_router
from app.middlewares.auth_middleware import AuthMiddleware

app = FastAPI(title="FastAPI Session Auth Example")

# Add global auth middleware
app.add_middleware(AuthMiddleware)

# Include versioned API router
app.include_router(v1_router)

@app.get("/")
async def root():
    return {"message": "FastAPI with session auth is running"}