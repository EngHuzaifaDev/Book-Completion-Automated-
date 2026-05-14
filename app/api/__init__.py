from fastapi import APIRouter
from app.api.endpoints import auth, users, admin, book_nodes

router = APIRouter(prefix="/api")
router.include_router(auth.router)
router.include_router(users.router)
router.include_router(admin.router)
router.include_router(book_nodes.router)