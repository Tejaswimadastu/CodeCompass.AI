from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import HTTPException, status
from app.models.user import User
from app.schemas.auth import UserRegister, UserLogin
from app.utils.password import hash_password, verify_password
from app.utils.jwt import create_access_token

class AuthService:
    @staticmethod
    def _email_exists(email: str, db: Session) -> bool:
        return db.query(User).filter(func.lower(User.email) == email.lower()).first() is not None

    @staticmethod
    def register_user(user_data: UserRegister, db: Session) -> User:
        email = str(user_data.email).lower()
        if AuthService._email_exists(email, db):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered",
            )

        new_user = User(
            name=user_data.name,
            email=email,
            password_hash=hash_password(user_data.password),
        )
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        return new_user

    @staticmethod
    def authenticate_user(login_data: UserLogin, db: Session) -> dict:
        email = str(login_data.email).lower()
        user = db.query(User).filter(func.lower(User.email) == email).first()
        if not user or not verify_password(login_data.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )
        access_token = create_access_token(data={"sub": str(user.id)})
        return {"access_token": access_token, "token_type": "bearer", "user": user}
