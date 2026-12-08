"""add_chunk_page_number_and_hnsw_index

Revision ID: c2d7816d2353
Revises: 5a335539063f
Create Date: 2026-12-07 23:06:07.201183

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c2d7816d2353'
down_revision: Union[str, Sequence[str], None] = '5a335539063f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('document_chunks', sa.Column('page_number', sa.Integer(), nullable=True))
    if op.get_bind().dialect.name == 'postgresql':
        op.execute('CREATE EXTENSION IF NOT EXISTS vector')
        op.execute(
            'CREATE INDEX IF NOT EXISTS ix_document_chunks_embedding_hnsw '
            'ON document_chunks USING hnsw (embedding vector_cosine_ops)'
        )


def downgrade() -> None:
    """Downgrade schema."""
    if op.get_bind().dialect.name == 'postgresql':
        op.execute('DROP INDEX IF EXISTS ix_document_chunks_embedding_hnsw')
    op.drop_column('document_chunks', 'page_number')
