from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.repository import DashboardStats
from app.services.repository_service import RepositoryService
from app.utils.jwt import get_current_user
from app.models.user import User

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])

@router.get("/stats", response_model=DashboardStats)
def get_dashboard_statistics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Module 7: Dashboard API returning aggregate counts across all uploaded repositories.
    """
    return RepositoryService.get_dashboard_stats(current_user.id, db)
