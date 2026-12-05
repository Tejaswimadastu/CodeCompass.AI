from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.auth import UserRegister, UserLogin, UserOut, Token
from app.services.auth_service import AuthService
from app.utils.jwt import get_current_user
from app.models.user import User

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

@router.post("/register", response_model=UserOut, status_code=201)
def register(user_data: UserRegister, db: Session = Depends(get_db)):
    """Create a user account."""
    return AuthService.register_user(user_data, db)

@router.post("/login", response_model=Token)
def login(login_data: UserLogin, db: Session = Depends(get_db)):
    """Authenticate a user and return a JWT."""
    return AuthService.authenticate_user(login_data, db)

@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    """Fetch currently logged-in user profile."""
    return current_user
