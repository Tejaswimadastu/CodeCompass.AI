import os
import socket
import logging
from urllib.parse import urlparse
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings

logger = logging.getLogger("uvicorn.error")

def is_host_reachable(url: str) -> bool:
    """Fast socket check to see if remote DB host DNS is reachable."""
    try:
        parsed = urlparse(url)
        host = parsed.hostname
        port = parsed.port or 5432
        if not host:
            return False
        # 1.5 second socket timeout check
        sock = socket.create_connection((host, port), timeout=1.5)
        sock.close()
        return True
    except Exception:
        return False

def get_engine():
    db_url = settings.DATABASE_URL
    
    if db_url.startswith("sqlite"):
        return create_engine(db_url, connect_args={"check_same_thread": False})
    
    # Check if host is reachable
    if is_host_reachable(db_url):
        try:
            return create_engine(db_url, pool_pre_ping=True, pool_size=5, max_overflow=10)
        except Exception as e:
            logger.warning(f"Could not connect to PostgreSQL: {e}")

    logger.info("Using local SQLite database engine: sqlite:///./codecompass.db")
    return create_engine("sqlite:///./codecompass.db", connect_args={"check_same_thread": False})

engine = get_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
