from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.repository import (
    DocumentationDraftRequest,
    DocumentationDraftResponse,
    DocumentationDraftUpdate,
)
from app.services.documentation_service import DocumentationService, MAX_TEMPLATE_BYTES
from app.utils.jwt import get_current_user


router = APIRouter(prefix="/api/documentation", tags=["Project Documentation"])


@router.post("/upload-template")
async def upload_documentation_template(
    repository_id: int = Form(...),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = await file.read(MAX_TEMPLATE_BYTES + 1)
    if len(data) > MAX_TEMPLATE_BYTES:
        raise HTTPException(status_code=413, detail="DOCX templates must be 10 MB or smaller.")
    return DocumentationService.upload_template(
        repository_id,
        current_user.id,
        file.filename or "",
        data,
        db,
    )


@router.post("/analyze/{repository_id}")
def analyze_repository_for_documentation(
    repository_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return DocumentationService.analyze(repository_id, current_user.id, db)


@router.post("/generate-draft/{repository_id}", response_model=DocumentationDraftResponse)
def generate_documentation_draft(
    repository_id: int,
    payload: DocumentationDraftRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return DocumentationService.generate_draft(
        repository_id,
        current_user.id,
        payload.mode,
        payload.style,
        payload.template_id,
        payload.details.model_dump(exclude_none=True),
        db,
    )


@router.get("/draft/{draft_id}", response_model=DocumentationDraftResponse)
def get_documentation_draft(
    draft_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return DocumentationService.get_draft(draft_id, current_user.id, db)


@router.put("/draft/{draft_id}", response_model=DocumentationDraftResponse)
def update_documentation_draft(
    draft_id: str,
    payload: DocumentationDraftUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return DocumentationService.update_draft(
        draft_id,
        current_user.id,
        [section.model_dump() for section in payload.sections],
        db,
    )


@router.post("/draft/{draft_id}/regenerate/{section_id}", response_model=DocumentationDraftResponse)
def regenerate_documentation_section(
    draft_id: str,
    section_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return DocumentationService.regenerate_section(
        draft_id,
        section_id,
        current_user.id,
        db,
    )


@router.post("/finalize/{draft_id}")
def finalize_documentation(
    draft_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return DocumentationService.finalize(draft_id, current_user.id, db)


@router.get("/download/{document_id}")
def download_documentation(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    path, filename = DocumentationService.get_download(document_id, current_user.id, db)
    return FileResponse(
        path,
        media_type=(
            "application/pdf"
            if path.suffix.casefold() == ".pdf"
            else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        ),
        filename=filename,
    )
