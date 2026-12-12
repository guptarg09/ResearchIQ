import logging
import os
from pathlib import Path
from typing import Any
import uuid
from fastapi import BackgroundTasks, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import SessionLocal
from app.modules.documents.models import Document
from app.modules.documents.processors import (
    is_supported_file,
    is_valid_pdf_signature,
    process_document_content,
)
from app.modules.documents.processors.metadata import get_file_type
from app.modules.documents.repository import DocumentRepository, MAX_PROCESSING_RETRIES
from app.modules.projects import service as project_service
from app.modules.chunks.service import ChunkService
from app.ai import SummarizationService, NotesService

logger = logging.getLogger(__name__)

# Base storage directory for uploaded files (backend/storage/documents)
STORAGE_DIR = Path(__file__).resolve().parents[3] / "storage" / "documents"


class DocumentService:
    """
    Business logic layer for managing research documents.
    Handles storage, background ingestion lifecycle, ownership validation, and persistence.
    """

    @classmethod
    def get_storage_path(cls, project_id: int) -> Path:
        target_dir = STORAGE_DIR / str(project_id)
        target_dir.mkdir(parents=True, exist_ok=True)
        return target_dir

    @classmethod
    async def upload_document(
        cls,
        db: Session,
        *,
        project_id: int,
        owner_id: int,
        file: UploadFile,
        background_tasks: BackgroundTasks | None = None,
    ) -> Document:
        # 1. Verify project exists and belongs to the authenticated user
        project = project_service.get_project_by_id(
            db=db,
            project_id=project_id,
            owner_id=owner_id,
        )
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found",
            )

        filename = (file.filename or "uploaded_file").replace("\x00", "")
        if not is_supported_file(filename):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file format for '{filename}'. Allowed formats: .pdf, .txt, .md",
            )

        # 2. Read file content with bounded chunk streaming and size limit enforcement
        max_size = settings.MAX_UPLOAD_SIZE_BYTES
        chunks: list[bytes] = []
        total_size = 0
        chunk_size = 64 * 1024  # 64 KB

        while True:
            chunk = await file.read(chunk_size)
            if not chunk:
                break
            total_size += len(chunk)
            if total_size > max_size:
                max_mb = max_size // (1024 * 1024)
                raise HTTPException(
                    status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                    detail=f"File exceeds maximum permitted size of {max_mb} MB",
                )
            chunks.append(chunk)

        file_bytes = b"".join(chunks)
        if not file_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is empty",
            )

        # 3. Validate PDF magic signature if file has .pdf extension
        ext = Path(filename).suffix.lower()
        if ext == ".pdf" and not is_valid_pdf_signature(file_bytes):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid PDF file '{filename}': Missing standard %PDF- header signature",
            )

        # 4. Save physical file to storage directory
        project_dir = cls.get_storage_path(project_id)
        unique_prefix = uuid.uuid4().hex[:10]
        safe_name = f"{unique_prefix}_{Path(filename).name}"
        saved_file_path = project_dir / safe_name

        try:
            with open(saved_file_path, "wb") as f:
                f.write(file_bytes)
        except OSError as exc:
            logger.error("Failed to write document file to disk at %s: %s", saved_file_path, exc)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to store uploaded file on server",
            ) from exc

        file_type = get_file_type(filename, file.content_type)

        # 5. Persist Document record in DB with 'pending' status
        try:
            document = DocumentRepository.create(
                db=db,
                project_id=project_id,
                owner_id=owner_id,
                filename=filename,
                file_type=file_type,
                file_size=len(file_bytes),
                file_path=str(saved_file_path),
                extracted_text=None,
                page_count=None,
                status="pending",
                error_message=None,
                processing_attempts=0,
            )
        except Exception:
            # Clean up written file if database commit fails
            if saved_file_path.exists():
                try:
                    saved_file_path.unlink()
                except OSError as exc:
                    logger.warning("Failed to delete orphaned file after DB failure: %s — %s", saved_file_path, exc)
            raise

        # 6. Dispatch background processing task (after DB transaction is committed)
        if background_tasks is not None:
            background_tasks.add_task(
                cls.process_document_task,
                document_id=document.id,
                project_id=project_id,
            )

        return document

    @classmethod
    def process_document_task(
        cls,
        document_id: int,
        project_id: int | None = None,
        force: bool = False,
        embedding_service: Any = None,
        llm_client: Any = None,
    ) -> Document | None:
        """
        Background task worker to extract, normalize, chunk, embed, and persist document content.
        Runs in an independent database session (SessionLocal) outside the request lifecycle.
        """
        session: Session = SessionLocal()
        try:
            # =========================================================================
            # Phase A — Claim (Atomic claim committed immediately for concurrency isolation)
            # =========================================================================
            doc = DocumentRepository.claim_for_processing(session, document_id, force=force)
            if not doc:
                logger.info("Task skipped: Document %d could not be claimed for processing.", document_id)
                return None

            file_path_str = doc.file_path
            filename = doc.filename
            content_type = doc.file_type

            # =========================================================================
            # Phase B — Prepare (No DB transaction held during heavy file I/O, parsing & inference)
            # =========================================================================
            # 1. Verify stored file exists on disk
            if not file_path_str or not os.path.exists(file_path_str):
                err = "Original physical file is missing from storage"
                logger.error("Processing failed for document %d: %s at %s", document_id, err, file_path_str)
                session.rollback()
                return DocumentRepository.update_processing_failure(
                    session,
                    document_id,
                    error_message=err,
                )

            # 2. Read file bytes from disk
            try:
                with open(file_path_str, "rb") as f:
                    file_bytes = f.read()
            except OSError as exc:
                err = f"Failed to read file from storage: {exc}"
                logger.error("Disk read error for document %d: %s", document_id, exc)
                session.rollback()
                return DocumentRepository.update_processing_failure(
                    session,
                    document_id,
                    error_message="Failed to read file from storage",
                )

            # 3. Process and normalize content
            result = process_document_content(
                file_bytes=file_bytes,
                filename=filename,
                content_type=content_type,
            )

            if not result.is_success:
                logger.warning(
                    "Document %d processing failed: %s",
                    document_id,
                    result.error_message,
                )
                session.rollback()
                return DocumentRepository.update_processing_failure(
                    session,
                    document_id,
                    error_message=result.error_message or "Text extraction failed",
                )

            # 4. Canonical Single-Pass Chunking & Embedding Generation (Outside DB Transaction)
            chunk_data_list = ChunkService.prepare_chunks(result.text, page_spans=result.page_spans)
            embeddings: list[list[float]] | None = None
            active_embedding_model: str | None = None

            if chunk_data_list:
                try:
                    from app.ai.exceptions import AIProviderError

                    if embedding_service is None:
                        from app.ai.embeddings import get_embedding_service
                        active_embedding_service = get_embedding_service()
                    else:
                        active_embedding_service = embedding_service

                    active_embedding_model = (
                        getattr(active_embedding_service, "model_name", None)
                        or settings.EMBEDDING_MODEL
                    )
                    chunk_texts = [c.content for c in chunk_data_list]
                    embeddings = active_embedding_service.embed_texts(chunk_texts)

                    if len(embeddings) != len(chunk_data_list):
                        raise ValueError(
                            f"Embedding count ({len(embeddings)}) does not match chunk count ({len(chunk_data_list)})"
                        )
                except AIProviderError as emb_exc:
                    logger.warning(
                        "Cloud/AI provider error during embedding for document %d (%s): %s",
                        document_id,
                        type(emb_exc).__name__,
                        emb_exc.safe_message,
                    )
                    session.rollback()
                    return DocumentRepository.update_processing_failure(
                        session,
                        document_id,
                        error_message=emb_exc.safe_message,
                    )
                except Exception as emb_exc:
                    logger.exception(
                        "Embedding generation failed for document %d: %s",
                        document_id,
                        emb_exc,
                    )
                    session.rollback()
                    return DocumentRepository.update_processing_failure(
                        session,
                        document_id,
                        error_message="Embedding generation failed",
                    )

            # 5. AI Summarization & Structured Short Notes (Outside DB Transaction)
            summary_data: dict[str, Any] | None = None
            notes_data: dict[str, Any] | None = None

            if result.text:
                from app.ai.exceptions import AIProviderError

                try:
                    summary_obj = SummarizationService.generate_summary(
                        text=result.text,
                        title_hint=filename,
                        llm_client=llm_client,
                    )
                    summary_data = summary_obj.model_dump()
                except AIProviderError as sum_err:
                    logger.warning(
                        "AI summary skipped for document %d (%s): %s",
                        document_id,
                        type(sum_err).__name__,
                        sum_err.safe_message,
                    )
                except Exception as sum_exc:
                    logger.warning(
                        "Summarization generation failed for document %d (%s)",
                        document_id,
                        type(sum_exc).__name__,
                    )

                try:
                    notes_obj = NotesService.generate_notes(
                        text=result.text,
                        title_hint=filename,
                        llm_client=llm_client,
                    )
                    notes_data = notes_obj.model_dump()
                except AIProviderError as notes_err:
                    logger.warning(
                        "AI notes skipped for document %d (%s): %s",
                        document_id,
                        type(notes_err).__name__,
                        notes_err.safe_message,
                    )
                except Exception as notes_exc:
                    logger.warning(
                        "Notes generation failed for document %d (%s)",
                        document_id,
                        type(notes_exc).__name__,
                    )

            # =========================================================================
            # Phase C — Final Database Transaction (Chunks + Embeddings + Summary + Notes committed atomically)
            # =========================================================================
            try:
                # 1. Staged chunk replacement with embeddings (generate, delete old, insert new; all uncommitted)
                try:
                    chunks = ChunkService.create_chunks_for_document(
                        session,
                        document_id=document_id,
                        chunk_data_list=chunk_data_list,
                        embeddings=embeddings,
                        embedding_model=active_embedding_model,
                    )
                except Exception as chunk_exc:
                    logger.exception(
                        "Chunk persistence failed for document %d: %s",
                        document_id,
                        chunk_exc,
                    )
                    raise RuntimeError("Document chunking failed") from chunk_exc

                # 2. Update document metadata and status to 'completed' (flushed, uncommitted)
                doc_completed = DocumentRepository.update_processing_success(
                    session,
                    document_id,
                    extracted_text=result.text,
                    page_count=result.page_count,
                    summary=summary_data,
                    structured_notes=notes_data,
                )

                # 3. Commit the entire transaction atomically
                session.flush()
                session.commit()
                if doc_completed:
                    session.refresh(doc_completed)

                logger.info(
                    "Document %d successfully processed and committed (%d chars, %d chunks, summary=%s, notes=%s)",
                    document_id,
                    len(result.text),
                    len(chunks),
                    bool(summary_data),
                    bool(notes_data),
                )
                return doc_completed

            except Exception as phase_c_exc:
                logger.exception(
                    "Final transaction failed for document %d; rolling back: %s",
                    document_id,
                    phase_c_exc,
                )
                # Rollback guarantees that old chunks are restored and partial chunks/status are dropped
                session.rollback()

                # Phase D — Record failure in a separate, clean transaction
                err_msg = (
                    "Document chunking failed"
                    if "chunk" in str(phase_c_exc).lower()
                    else "Document processing failed during persistence"
                )
                return DocumentRepository.update_processing_failure(
                    session,
                    document_id,
                    error_message=err_msg,
                )

        except Exception as exc:
            logger.exception("Unexpected error processing document %d: %s", document_id, exc)
            session.rollback()
            try:
                return DocumentRepository.update_processing_failure(
                    session,
                    document_id,
                    error_message="An unexpected error occurred during processing",
                )
            except Exception:
                session.rollback()
                return None
        finally:
            session.close()

    @classmethod
    def retry_document_processing(
        cls,
        db: Session,
        *,
        document_id: int,
        owner_id: int,
        background_tasks: BackgroundTasks | None = None,
    ) -> Document:
        """
        Manually re-triggers processing for a failed document if under the retry limit.
        """
        document = cls.get_document(db=db, document_id=document_id, owner_id=owner_id)

        if document.status == "processing":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Document is currently being processed",
            )

        if document.processing_attempts >= MAX_PROCESSING_RETRIES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Maximum processing attempts ({MAX_PROCESSING_RETRIES}) reached for this document",
            )

        document = DocumentRepository.reset_for_retry(db=db, document=document)

        if background_tasks is not None:
            background_tasks.add_task(
                cls.process_document_task,
                document_id=document.id,
                project_id=document.project_id,
            )

        return document

    @classmethod
    def get_document(
        cls,
        db: Session,
        *,
        document_id: int,
        owner_id: int,
    ) -> Document:
        document = DocumentRepository.get_by_id(
            db=db,
            document_id=document_id,
            owner_id=owner_id,
        )
        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found",
            )
        return document

    @classmethod
    def get_document_summary(
        cls,
        db: Session,
        *,
        document_id: int,
        owner_id: int,
    ) -> dict[str, Any]:
        document = cls.get_document(db=db, document_id=document_id, owner_id=owner_id)
        if not document.summary:
            if document.status == "processing":
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Document is still processing. Summary is not yet available.",
                )
            if document.status == "failed":
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Document processing failed: {document.error_message or 'Unknown error'}",
                )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Summary not found for this document",
            )
        return document.summary

    @classmethod
    def get_document_notes(
        cls,
        db: Session,
        *,
        document_id: int,
        owner_id: int,
    ) -> dict[str, Any]:
        document = cls.get_document(db=db, document_id=document_id, owner_id=owner_id)
        if not document.structured_notes:
            if document.status == "processing":
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Document is still processing. Notes are not yet available.",
                )
            if document.status == "failed":
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Document processing failed: {document.error_message or 'Unknown error'}",
                )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Structured notes not found for this document",
            )
        return document.structured_notes

    @classmethod
    def list_documents(
        cls,
        db: Session,
        *,
        project_id: int,
        owner_id: int,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Document]:
        project = project_service.get_project_by_id(
            db=db,
            project_id=project_id,
            owner_id=owner_id,
        )
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found",
            )

        return DocumentRepository.get_by_project(
            db=db,
            project_id=project_id,
            owner_id=owner_id,
            skip=skip,
            limit=limit,
        )

    @classmethod
    def delete_document(
        cls,
        db: Session,
        *,
        document_id: int,
        owner_id: int,
    ) -> None:
        document = cls.get_document(db=db, document_id=document_id, owner_id=owner_id)
        file_path_to_delete = document.file_path

        # Delete database record first
        DocumentRepository.delete(db=db, document=document)

        # Delete local file only after database record is successfully deleted
        if file_path_to_delete and os.path.exists(file_path_to_delete):
            try:
                os.remove(file_path_to_delete)
            except OSError as exc:
                logger.warning(
                    "Failed to delete document file after DB record removed "
                    "(document_id=%d): %s — %s",
                    document_id,
                    file_path_to_delete,
                    exc,
                )
