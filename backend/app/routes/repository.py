from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, UploadFile, File, Query, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.repository import (
    RepositoryOut,
    RepositoryScanResult,
    FileTreeNode,
    FileMetadata,
    GitHubImportRequest,
    RepositoryChatRequest,
    RepositoryChatResponse,
    SemanticSearchRequest,
    SemanticSearchResponse,
)
from app.services.repository_service import RepositoryService
from app.services.repository_chat_service import RepositoryChatService
from app.services.documentation_service import DocumentationService
from app.services.semantic_search_service import SemanticSearchService
from app.utils.jwt import get_current_user
from app.models.user import User
from app.models.repository import Repository

router = APIRouter(prefix="/api/repository", tags=["Repository Intelligence"])

@router.post("/upload", status_code=201)
def upload_repository(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Module 2 & 3: Upload ZIP file, extract, scan files & parse Python AST metadata.
    Returns Repository Name, Upload Status, and Repository ID.
    """
    repo = RepositoryService.upload_and_extract_repository(file, current_user, db)
    return {
        "repository_name": repo.repository_name,
        "status": repo.status,
        "repository_id": repo.id,
        "total_files": repo.total_files,
        "total_folders": repo.total_folders
    }

@router.post("/github", status_code=201)
def import_github_repository(
    payload: GitHubImportRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Import public GitHub repository by URL, download, extract, scan & parse AST metadata.
    """
    repo = RepositoryService.upload_github_repository(payload.github_url, current_user, db)
    return {
        "repository_name": repo.repository_name,
        "status": repo.status,
        "repository_id": repo.id,
        "total_files": repo.total_files,
        "total_folders": repo.total_folders
    }

@router.get("/list", response_model=List[RepositoryOut])
def list_repositories(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Fetch all repositories belonging to the current authenticated user."""
    return db.query(Repository).filter(Repository.user_id == current_user.id).order_by(Repository.created_at.desc()).all()

@router.get("/files")
def get_files_query(
    id: int = Query(..., description="Repository ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Module 5: Repository Explorer API (using query parameter GET /api/repository/files?id=...).
    """
    return RepositoryService.get_file_tree(id, current_user.id, db)

@router.get("/{id}/files")
def get_files_path(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Module 5: Repository Explorer API (using path parameter GET /api/repository/{id}/files).
    """
    return RepositoryService.get_file_tree(id, current_user.id, db)

@router.get("/{id}/scan", response_model=RepositoryScanResult)
def scan_repository_api(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Module 4: Repository Scanner output returning file/folder breakdown.
    """
    repo = db.query(Repository).filter(Repository.id == id, Repository.user_id == current_user.id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")
    return {
        "repository": repo.repository_name,
        "files": repo.total_files,
        "folders": repo.total_folders,
        "python": repo.python_files,
        "javascript": repo.javascript_files,
        "java": repo.java_files,
        "react": repo.react_files
    }

@router.get("/{id}/metadata")
def get_python_metadata(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Module 6: Python AST Metadata Extraction (Functions, Classes, Start/End Line, Docstrings, Imports).
    """
    repo = db.query(Repository).filter(Repository.id == id, Repository.user_id == current_user.id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")
    return {
        "repository_id": repo.id,
        "repository_name": repo.repository_name,
        "ast_metadata": repo.ast_metadata or []
    }

@router.post("/{id}/semantic-index")
def index_repository_for_semantic_search(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Build or reuse the repository's local semantic vector index."""
    return SemanticSearchService.index_repository(id, current_user.id, db)

@router.post("/{id}/semantic-search", response_model=SemanticSearchResponse)
def semantic_search_repository(
    id: int,
    payload: SemanticSearchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Search repository code using local sentence-transformer embeddings."""
    return SemanticSearchService.search_repository(
        id,
        current_user.id,
        payload.query,
        payload.top_k,
        db,
    )

@router.post("/{id}/chat", response_model=RepositoryChatResponse)
def chat_about_repository(
    id: int,
    payload: RepositoryChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Answer conversational questions using retrieved repository context."""
    return RepositoryChatService.chat_repository(
        id,
        current_user.id,
        payload.message,
        [turn.model_dump() for turn in payload.history],
        db,
    )

@router.get("/{id}/file-content")
def get_file_content(
    id: int,
    path: str = Query(..., description="Relative file path within repository"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Fetch raw text content of a specific file inside the repository."""
    return RepositoryService.get_file_content(id, path, current_user.id, db)

@router.get("/{id}", response_model=RepositoryOut)
def get_repository_details(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Fetch detailed record for a specific repository."""
    repo = db.query(Repository).filter(Repository.id == id, Repository.user_id == current_user.id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")
    return repo

@router.delete("/{id}")
def delete_repository(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete repository record and extracted directory."""
    repo = db.query(Repository).filter(Repository.id == id, Repository.user_id == current_user.id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")
    
    SemanticSearchService.remove_repository_index(repo.id)
    DocumentationService.remove_repository_documents(repo.id, current_user.id, db)
    db.delete(repo)
    db.commit()
    return {"message": f"Repository '{repo.repository_name}' successfully deleted"}
