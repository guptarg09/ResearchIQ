from typing import Protocol


class EmbeddingService(Protocol):
    """Protocol defining the embedding service contract for dependency injection."""

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Generates normalized dense embeddings for a list of text strings."""
        ...

    def embed_query(self, query: str) -> list[float]:
        """Generates a normalized dense embedding for a single query string."""
        ...
