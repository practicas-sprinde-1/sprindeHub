"""Rename the stored audit username.

Revision ID: 2a6d4c8f1b3e
Revises: 7e1b9a4c2d6f
"""
from alembic import op
import sqlalchemy as sa


revision = "2a6d4c8f1b3e"
down_revision = "7e1b9a4c2d6f"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        "logs",
        "actor_username",
        new_column_name="username",
        existing_type=sa.String(length=64),
        existing_nullable=True,
    )


def downgrade() -> None:
    op.alter_column(
        "logs",
        "username",
        new_column_name="actor_username",
        existing_type=sa.String(length=64),
        existing_nullable=True,
    )
