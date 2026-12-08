from datetime import datetime
from typing import List, Dict, Any, Literal, Optional
from pydantic import BaseModel, Field

class GitHubImportRequest(BaseModel):
    github_url: str

class SemanticSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    top_k: int = Field(default=5, ge=1, le=20)

class SemanticSearchHit(BaseModel):
    file_name: str
    relative_path: str
    snippet: str
    start_line: int
    end_line: int
    symbol: Optional[str] = None
    kind: str
    description: Optional[str] = None
    score: float

class SemanticSearchResponse(BaseModel):
    repository_id: int
    query: str
    indexed_chunks: int
    reindexed: bool
    message: Optional[str] = None
    answer: str
    results: List[SemanticSearchHit]

class RepositoryChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=12000)

class RepositoryChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=500)
    history: List[RepositoryChatMessage] = Field(default_factory=list, max_length=10)

class RepositoryChatResponse(BaseModel):
    repository_id: int
    answer: str
    sources: List[SemanticSearchHit]

class DocumentationProjectDetails(BaseModel):
    project_title: Optional[str] = Field(default=None, max_length=255)
    student_names: Optional[str] = Field(default=None, max_length=500)
    roll_numbers: Optional[str] = Field(default=None, max_length=300)
    college_name: Optional[str] = Field(default=None, max_length=255)
    department: Optional[str] = Field(default=None, max_length=255)
    guide_name: Optional[str] = Field(default=None, max_length=255)
    academic_year: Optional[str] = Field(default=None, max_length=100)
    abstract: Optional[str] = Field(default=None, max_length=5000)

class DocumentationDraftRequest(BaseModel):
    mode: Literal["built_in", "custom_template"] = "built_in"
    style: Literal["academic", "technical", "final_year"] = "academic"
    template_id: Optional[str] = None
    details: DocumentationProjectDetails = Field(default_factory=DocumentationProjectDetails)

class DocumentationSection(BaseModel):
    id: str
    title: str
    content: str
    status: Literal["completed", "partial", "missing"]
    sources: List[str] = Field(default_factory=list)

class DocumentationDraftUpdate(BaseModel):
    sections: List[DocumentationSection] = Field(..., max_length=150)

class DocumentationDraftResponse(BaseModel):
    draft_id: str
    repository_id: int
    mode: str
    style: str
    title: str
    template_filename: Optional[str] = None
    output_format: Literal["docx", "pdf"] = "docx"
    sections: List[DocumentationSection]
    analysis: Dict[str, Any]
    details: Dict[str, Any]
    missing_information: List[str]
    warnings: List[str]
    finalized: bool = False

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
