"""add supabase user identity

Revision ID: 064e8f10a9af
Revises: 55a74566852c
Create Date: 2026-10-04 18:42:34.024364

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "064e8f10a9af"
down_revision: Union[str, Sequence[str], None] = "55a74566852c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.add_column(
        "users",
        sa.Column(
            "supabase_user_id",
            sa.UUID(),
            nullable=True,
        ),
    )

    op.add_column(
        "users",
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=True,
        ),
    )

    op.execute(
        """
        UPDATE users
        SET
            supabase_user_id = '1732aa10-5e7d-4e89-be77-82c81adc7739',
            created_at = CURRENT_TIMESTAMP
        WHERE email = 'test@gmail.com'
        """
    )

    op.execute(
        """
        DELETE FROM users
        WHERE supabase_user_id IS NULL
        """
    )

    op.alter_column(
        "users",
        "supabase_user_id",
        nullable=False,
    )

    op.alter_column(
        "users",
        "created_at",
        nullable=False,
    )

    op.create_index(
        op.f("ix_users_supabase_user_id"),
        "users",
        ["supabase_user_id"],
        unique=True,
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_index(
        op.f("ix_users_supabase_user_id"),
        table_name="users",
    )

    op.drop_column(
        "users",
        "created_at",
    )

    op.drop_column(
        "users",
        "supabase_user_id",
    )

    