from pathlib import Path

from pydantic_settings import BaseSettings

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://postgres:codecompassai2026@db.zpklduwzxpenubcetgge.supabase.co:5432/postgres"
    JWT_SECRET: str = "codecompasssecretkey2026supersecurejwtsecretkey"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    UPLOAD_DIR: str = "uploads"
    SEMANTIC_INDEX_DIR: str = "semantic_indexes"
    DOCUMENTATION_DIR: str = "documentation_data"
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o-mini"

    class Config:
        env_file = (
            str(PROJECT_ROOT / ".env"),
            str(PROJECT_ROOT / "backend" / ".env"),
        )
        extra = "ignore"

settings = Settings()
