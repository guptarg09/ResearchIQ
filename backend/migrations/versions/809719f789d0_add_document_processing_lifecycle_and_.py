"""add_document_processing_lifecycle_and_error_fields

Revision ID: 809719f789d0
Revises: 0a164dc7a4cc
Create Date: 2026-11-01 23:57:54.027317

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '809719f789d0'
down_revision: Union[str, Sequence[str], None] = '0a164dc7a4cc'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('documents', sa.Column('error_message', sa.Text(), nullable=True))
    op.add_column(
        'documents',
        sa.Column('processing_attempts', sa.Integer(), nullable=False, server_default=sa.text('0')),
    )
    op.add_column('documents', sa.Column('last_processed_at', sa.DateTime(), nullable=True))

    # Explicitly migrate legacy status values
    op.execute("UPDATE documents SET status = 'completed' WHERE status = 'processed'")


def downgrade() -> None:
    """Downgrade schema."""
    # Revert status values back to legacy 'processed'
    op.execute("UPDATE documents SET status = 'processed' WHERE status = 'completed'")

    op.drop_column('documents', 'last_processed_at')
    op.drop_column('documents', 'processing_attempts')
    op.drop_column('documents', 'error_message')
