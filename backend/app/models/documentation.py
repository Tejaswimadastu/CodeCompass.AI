import datetime

from sqlalchemy import Column, DateTime, ForeignKey, JSON, String

from app.database import Base


class DocumentationTemplate(Base):
    __tablename__ = "documentation_templates"

    id = Column(String(36), primary_key=True)
    user_id = Column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    repository_id = Column(ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(1000), nullable=False)
    outline = Column(JSON, nullable=False, default=list)
    tables = Column(JSON, nullable=False, default=list)
    header_footer = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)


class DocumentationDraft(Base):
    __tablename__ = "documentation_drafts"

    id = Column(String(36), primary_key=True)
    user_id = Column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    repository_id = Column(ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False, index=True)
    template_id = Column(ForeignKey("documentation_templates.id", ondelete="SET NULL"), nullable=True)
    mode = Column(String(32), nullable=False)
    style = Column(String(64), nullable=False)
    title = Column(String(255), nullable=False)
    sections = Column(JSON, nullable=False, default=list)
    analysis = Column(JSON, nullable=False, default=dict)
    details = Column(JSON, nullable=False, default=dict)
    missing_information = Column(JSON, nullable=False, default=list)
    warnings = Column(JSON, nullable=False, default=list)
    document_path = Column(String(1000), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow, nullable=False)
