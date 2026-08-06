import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.database import Base

class Repository(Base):
    __tablename__ = "repositories"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    repository_name = Column(String(255), nullable=False)
    status = Column(String(50), default="uploaded")  # uploaded, extracted, scanned
    extracted_path = Column(String(500), nullable=True)
    total_files = Column(Integer, default=0)
    total_folders = Column(Integer, default=0)
    python_files = Column(Integer, default=0)
    java_files = Column(Integer, default=0)
    javascript_files = Column(Integer, default=0)
    react_files = Column(Integer, default=0)
    ast_metadata = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User", back_populates="repositories")
