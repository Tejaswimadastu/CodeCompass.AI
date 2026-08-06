from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel

class GitHubImportRequest(BaseModel):
    github_url: str

class RepositoryScanResult(BaseModel):
    repository: str
    files: int
    folders: int
    python: int
    javascript: int
    java: int
    react: int

class RepositoryOut(BaseModel):
    id: int
    user_id: int
    repository_name: str
    status: str
    total_files: int
    total_folders: int
    python_files: int
    java_files: int
    javascript_files: int
    react_files: int
    created_at: datetime

    class Config:
        from_attributes = True

class FileTreeNode(BaseModel):
    name: str
    path: str
    type: str  # 'file' or 'folder'
    size: Optional[int] = None
    language: Optional[str] = None
    children: Optional[List['FileTreeNode']] = None

FileTreeNode.model_rebuild()

class FunctionMetadata(BaseModel):
    name: str
    start_line: int
    end_line: int
    file_name: str
    docstring: Optional[str] = None

class ClassMetadata(BaseModel):
    name: str
    start_line: int
    end_line: int
    file_name: str
    docstring: Optional[str] = None
    methods: List[FunctionMetadata] = []

class FileMetadata(BaseModel):
    file_name: str
    functions: List[FunctionMetadata] = []
    classes: List[ClassMetadata] = []
    imports: List[str] = []

class DashboardStats(BaseModel):
    total_repositories: int
    total_files: int
    total_folders: int
    total_functions: int
    total_classes: int
    language_breakdown: Dict[str, int]
