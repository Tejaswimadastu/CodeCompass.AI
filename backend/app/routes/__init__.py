from app.routes.auth import router as auth_router
from app.routes.repository import router as repository_router
from app.routes.dashboard import router as dashboard_router

__all__ = ["auth_router", "repository_router", "dashboard_router"]
