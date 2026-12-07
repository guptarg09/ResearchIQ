from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.modules.chunks.models import DocumentChunk


class ChunkRepository:
    """
    Data access layer for document_chunks table.
    Encapsulates all persistence operations for document chunks.
    """

    @staticmethod
    def create_many(
        db: Session,
        chunks: list[DocumentChunk],
    ) -> list[DocumentChunk]:
        """
        Adds a batch of DocumentChunk instances and flushes them to the database.
        Does not commit the transaction; the transaction boundary is owned by the service/workflow layer.
        """
        if not chunks:
            return []

        db.add_all(chunks)
        db.flush()
        return chunks

    @staticmethod
    def delete_by_document_id(
        db: Session,
        document_id: int,
    ) -> int:
        """
        Deletes all existing chunks for a document and flushes to the database.
        Does not commit the transaction; the transaction boundary is owned by the service/workflow layer.
        Returns the number of deleted records.
        """
        result = db.execute(
            delete(DocumentChunk).where(DocumentChunk.document_id == document_id)
        )
        db.flush()
        return result.rowcount or 0

    @staticmethod
    def get_by_document_id(
        db: Session,
        document_id: int,
    ) -> list[DocumentChunk]:
        """
        Retrieves all chunks for a document in strictly ascending chunk_index order.
        """
        statement = (
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document_id)
            .order_by(DocumentChunk.chunk_index.asc())
        )
        return list(db.scalars(statement).all())

    @staticmethod
    def get_by_id(
        db: Session,
        chunk_id: int,
    ) -> DocumentChunk | None:
        """
        Retrieves a single chunk by its primary key ID.
        """
        statement = select(DocumentChunk).where(DocumentChunk.id == chunk_id)
        return db.scalar(statement)

    @staticmethod
    def count_by_document_id(
        db: Session,
        document_id: int,
    ) -> int:
        """
        Returns the count of chunks associated with a document.
        """
        statement = (
            select(func.count())
            .select_from(DocumentChunk)
            .where(DocumentChunk.document_id == document_id)
        )
        return db.scalar(statement) or 0

