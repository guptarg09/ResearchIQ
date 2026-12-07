from datetime import datetime, timezone
import logging

from sqlalchemy import select, update
from sqlalchemy.orm import Session, defer

from app.modules.documents.models import Document

logger = logging.getLogger(__name__)

MAX_PROCESSING_RETRIES = 3


class DocumentRepository:
    """
    Data access layer for documents table.
    Ensures every query respects tenant isolation (owner_id).
    """

    @staticmethod
    def create(
        db: Session,
        *,
        project_id: int,
        owner_id: int,
        filename: str,
        file_type: str,
        file_size: int,
        file_path: str,
        extracted_text: str | None = None,
        page_count: int | None = None,
        status: str = "pending",
        error_message: str | None = None,
        processing_attempts: int = 0,
    ) -> Document:
        document = Document(
            project_id=project_id,
            owner_id=owner_id,
            filename=filename,
            file_type=file_type,
            file_size=file_size,
            file_path=file_path,
            extracted_text=extracted_text,
            page_count=page_count,
            status=status,
            error_message=error_message,
            processing_attempts=processing_attempts,
        )

        db.add(document)
        db.commit()
        db.refresh(document)

        return document

    @staticmethod
    def get_by_id(
        db: Session,
        document_id: int,
        owner_id: int,
    ) -> Document | None:
        statement = select(Document).where(
            Document.id == document_id,
            Document.owner_id == owner_id,
        )
        return db.scalar(statement)

    @staticmethod
    def get_by_id_internal(
        db: Session,
        document_id: int,
    ) -> Document | None:
        """
        Internal retrieval for background tasks that operate across projects/owners.
        """
        statement = select(Document).where(Document.id == document_id)
        return db.scalar(statement)

    @staticmethod
    def get_by_project(
        db: Session,
        project_id: int,
        owner_id: int,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Document]:
        statement = (
            select(Document)
            .options(defer(Document.extracted_text))
            .where(
                Document.project_id == project_id,
                Document.owner_id == owner_id,
            )
            .offset(skip)
            .limit(limit)
            .order_by(Document.created_at.desc())
        )
        return list(db.scalars(statement).all())

    @staticmethod
    def get_file_paths_by_project(
        db: Session,
        project_id: int,
        owner_id: int,
    ) -> list[str]:
        """
        Returns all non-null file_path values for documents belonging to the
        specified project and owner.
        """
        statement = select(Document.file_path).where(
            Document.project_id == project_id,
            Document.owner_id == owner_id,
            Document.file_path.is_not(None),
        )
        return list(db.scalars(statement).all())

    @staticmethod
    def claim_for_processing(
        db: Session,
        document_id: int,
        force: bool = False,
    ) -> Document | None:
        """
        Atomically claim a document for processing to prevent duplicate or
        concurrent executions.
        
        Only claims documents in 'pending' or 'failed' status with
        processing_attempts < MAX_PROCESSING_RETRIES, unless force=True.
        """
        doc = db.scalar(select(Document).where(Document.id == document_id).with_for_update())
        if not doc:
            return None

        # Check eligibility
        if not force:
            if doc.status == "processing":
                logger.info("Document %d is already being processed; skipping duplicate claim.", document_id)
                return None
            if doc.status == "completed":
                logger.info("Document %d is already completed; skipping claim.", document_id)
                return None
            if doc.processing_attempts >= MAX_PROCESSING_RETRIES:
                logger.warning(
                    "Document %d has reached max retry attempts (%d); skipping claim.",
                    document_id,
                    doc.processing_attempts,
                )
                return None

        doc.status = "processing"
        doc.processing_attempts += 1
        doc.last_processed_at = datetime.now(timezone.utc)
        doc.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(doc)
        return doc

    @staticmethod
    def update_processing_success(
        db: Session,
        document_id: int,
        *,
        extracted_text: str,
        page_count: int | None,
        summary: dict | None = None,
        structured_notes: dict | None = None,
    ) -> Document | None:
        """
        Marks document processing as completed and flushes changes to the session.
        Does NOT commit; transaction boundary is owned by the workflow/service layer.
        """
        doc = db.scalar(select(Document).where(Document.id == document_id))
        if not doc:
            return None

        doc.status = "completed"
        doc.extracted_text = extracted_text
        doc.page_count = page_count
        doc.summary = summary
        doc.structured_notes = structured_notes
        doc.error_message = None
        doc.updated_at = datetime.now(timezone.utc)
        db.flush()
        return doc

    @staticmethod
    def update_processing_failure(
        db: Session,
        document_id: int,
        *,
        error_message: str,
    ) -> Document | None:
        """
        Marks document processing as failed and records the failure message.
        Preserves original document file.
        """
        doc = db.scalar(select(Document).where(Document.id == document_id))
        if not doc:
            return None

        doc.status = "failed"
        doc.error_message = error_message
        doc.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(doc)
        return doc

    @staticmethod
    def reset_for_retry(db: Session, document: Document) -> Document:
        """
        Resets document state to 'pending' for a retry attempt.
        Clears the previous error message and commits the transaction.
        """
        document.status = "pending"
        document.error_message = None
        document.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(document)
        return document

    @staticmethod
    def delete(db: Session, document: Document) -> None:
        db.delete(document)
        db.commit()
