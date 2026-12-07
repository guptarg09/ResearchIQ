import os
from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_db_user, get_db
from app.modules.documents.schemas import (
    DocumentDetailResponse,
    DocumentNotesSchema,
    DocumentResponse,
    DocumentSummarySchema,
)
from app.modules.documents.service import DocumentService
from app.modules.users.models import User

router = APIRouter(
    tags=["Documents"],
)


@router.post(
    "/projects/{project_id}/documents/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a document to a project",
)
async def upload_document(
    project_id: int,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_db_user),
    db: Session = Depends(get_db),
):
    """
    Uploads a research document (PDF, TXT, MD) to the specified project.
    Validates user ownership of the project, saves the file, persists a 'pending'
    record, and schedules background text extraction and normalization.
    """
    return await DocumentService.upload_document(
        db=db,
        project_id=project_id,
        owner_id=current_user.id,
        file=file,
        background_tasks=background_tasks,
    )


@router.post(
    "/documents/{document_id}/retry",
    response_model=DocumentResponse,
    summary="Retry document processing",
)
def retry_document(
    document_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_db_user),
    db: Session = Depends(get_db),
):
    """
    Manually re-triggers background text extraction for a failed document
    if the maximum retry limit has not been exceeded.
    """
    return DocumentService.retry_document_processing(
        db=db,
        document_id=document_id,
        owner_id=current_user.id,
        background_tasks=background_tasks,
    )


@router.get(
    "/projects/{project_id}/documents/",
    response_model=list[DocumentResponse],
    summary="List all documents in a project",
)
def list_documents(
    project_id: int,
    skip: int = Query(0, ge=0, description="Number of documents to skip"),
    limit: int = Query(100, ge=1, le=100, description="Max documents to return"),
    current_user: User = Depends(get_current_db_user),
    db: Session = Depends(get_db),
):
    """
    Retrieves all documents associated with a project owned by the user.
    """
    return DocumentService.list_documents(
        db=db,
        project_id=project_id,
        owner_id=current_user.id,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/documents/{document_id}",
    response_model=DocumentDetailResponse,
    summary="Get document details including extracted text",
)
def get_document(
    document_id: int,
    current_user: User = Depends(get_current_db_user),
    db: Session = Depends(get_db),
):
    """
    Retrieves detailed information and extracted text content for a document owned by the user.
    """
    return DocumentService.get_document(
        db=db,
        document_id=document_id,
        owner_id=current_user.id,
    )


@router.get(
    "/documents/{document_id}/summary",
    response_model=DocumentSummarySchema,
    summary="Get structured document summary",
)
def get_document_summary(
    document_id: int,
    current_user: User = Depends(get_current_db_user),
    db: Session = Depends(get_db),
):
    """
    Retrieves the structured executive summary for an uploaded document.
    """
    return DocumentService.get_document_summary(
        db=db,
        document_id=document_id,
        owner_id=current_user.id,
    )


@router.get(
    "/documents/{document_id}/notes",
    response_model=DocumentNotesSchema,
    summary="Get structured short study notes",
)
def get_document_notes(
    document_id: int,
    current_user: User = Depends(get_current_db_user),
    db: Session = Depends(get_db),
):
    """
    Retrieves the structured short study notes and conceptual definitions for an uploaded document.
    """
    return DocumentService.get_document_notes(
        db=db,
        document_id=document_id,
        owner_id=current_user.id,
    )


@router.get(
    "/documents/{document_id}/download",
    summary="Download original document file",
)
def download_document(
    document_id: int,
    current_user: User = Depends(get_current_db_user),
    db: Session = Depends(get_db),
):
    """
    Streams the raw uploaded file for download.
    Original file remains downloadable even if text extraction failed.
    """
    document = DocumentService.get_document(
        db=db,
        document_id=document_id,
        owner_id=current_user.id,
    )

    if not document.file_path or not os.path.exists(document.file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found on server",
        )

    return FileResponse(
        path=document.file_path,
        filename=document.filename,
        media_type=document.file_type,
    )


@router.delete(
    "/documents/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a document",
)
def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_db_user),
    db: Session = Depends(get_db),
):
    """
    Permanently deletes a document and removes its file from storage.
    """
    DocumentService.delete_document(
        db=db,
        document_id=document_id,
        owner_id=current_user.id,
    )
    return None
