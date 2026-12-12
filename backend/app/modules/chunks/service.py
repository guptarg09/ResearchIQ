import logging

from sqlalchemy.orm import Session

from app.modules.chunks.chunkers import DEFAULT_CHUNK_OVERLAP, DEFAULT_CHUNK_SIZE, RecursiveTextSplitter
from app.modules.chunks.chunkers.recursive import ChunkData
from app.modules.chunks.models import DocumentChunk
from app.modules.chunks.repository import ChunkRepository

logger = logging.getLogger(__name__)


class ChunkService:
    """
    Business logic layer for segmenting document text and managing chunk lifecycles.
    """

    @classmethod
    def prepare_chunks(
        cls,
        text: str,
        chunk_size: int = DEFAULT_CHUNK_SIZE,
        chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
        page_spans: list[tuple[int, int, int]] | None = None,
    ) -> list[ChunkData]:
        """
        Canonical chunk-preparation operation. Segments normalized text into bounded chunks
        in memory using RecursiveTextSplitter. Does not interact with the database.
        """
        if not text or not text.strip():
            return []

        splitter = RecursiveTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
        return splitter.create_chunks(text, page_spans=page_spans)

    @classmethod
    def persist_chunks_for_document(
        cls,
        db: Session,
        *,
        document_id: int,
        chunk_data_list: list[ChunkData],
        embeddings: list[list[float]] | None = None,
        embedding_model: str | None = None,
    ) -> list[DocumentChunk]:
        """
        Stages prepared chunks and their corresponding embeddings for persistence within
        the caller's active database transaction.
        Purges any pre-existing chunks for the document before inserting replacement chunks.
        Does not commit the transaction; the transaction boundary is owned by the caller.
        """
        if embeddings is not None and len(embeddings) != len(chunk_data_list):
            raise ValueError(
                f"Embedding count ({len(embeddings)}) does not match chunk count ({len(chunk_data_list)})"
            )
        if embeddings is not None and not (embedding_model and embedding_model.strip()):
            raise ValueError(
                "embedding_model must be specified whenever persisting chunk embeddings."
            )

        if not chunk_data_list:
            logger.warning(
                "No chunk data provided for document %d; purging stale chunks if any",
                document_id,
            )
            ChunkRepository.delete_by_document_id(db, document_id)
            return []

        # 1. Instantiate chunk entities with exact positional embeddings
        entities = [
            DocumentChunk(
                document_id=document_id,
                chunk_index=chunk_data.chunk_index,
                content=chunk_data.content,
                character_count=chunk_data.character_count,
                page_number=chunk_data.page_number,
                chunk_metadata=chunk_data.metadata,
                embedding=embeddings[idx] if embeddings is not None else None,
                embedding_model=embedding_model if embeddings is not None else None,
            )
            for idx, chunk_data in enumerate(chunk_data_list)
        ]

        # 2. Delete existing chunks within the active transaction
        deleted_count = ChunkRepository.delete_by_document_id(db, document_id)
        if deleted_count > 0:
            logger.info(
                "Cleaned up %d existing chunks for document %d prior to re-chunking",
                deleted_count,
                document_id,
            )

        # 3. Stage replacement chunks (flushed, uncommitted)
        persisted = ChunkRepository.create_many(db, entities)
        logger.info(
            "Staged %d chunks with %s for document %d",
            len(persisted),
            "embeddings" if embeddings is not None else "no embeddings",
            document_id,
        )
        return persisted

    @classmethod
    def create_chunks_for_document(
        cls,
        db: Session,
        *,
        document_id: int,
        text: str | None = None,
        chunk_data_list: list[ChunkData] | None = None,
        chunk_size: int = DEFAULT_CHUNK_SIZE,
        chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
        embeddings: list[list[float]] | None = None,
        embedding_model: str | None = None,
    ) -> list[DocumentChunk]:
        """
        Public chunking API. If chunk_data_list is provided, stages those chunks directly.
        Otherwise, segments normalized text and stages chunks for the given document.
        Maintains backward compatibility with all existing test monkeypatches and callers.
        """
        if chunk_data_list is None:
            if text is None:
                return []
            chunk_data_list = cls.prepare_chunks(
                text=text,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
            )

        return cls.persist_chunks_for_document(
            db,
            document_id=document_id,
            chunk_data_list=chunk_data_list,
            embeddings=embeddings,
            embedding_model=embedding_model,
        )

    @classmethod
    def get_chunks_for_document(
        cls,
        db: Session,
        *,
        document_id: int,
    ) -> list[DocumentChunk]:
        """
        Retrieves all chunks belonging to a document ordered by chunk_index.
        """
        return ChunkRepository.get_by_document_id(db, document_id)

    @classmethod
    def delete_chunks_for_document(
        cls,
        db: Session,
        *,
        document_id: int,
    ) -> int:
        """
        Explicitly removes all chunks for a document.
        """
        return ChunkRepository.delete_by_document_id(db, document_id)

