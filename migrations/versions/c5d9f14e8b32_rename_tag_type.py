"""Rename tags.device_type to tags.tag_type.

Revision ID: c5d9f14e8b32
Revises: b4c8e03d7a21
"""
from alembic import op
import sqlalchemy as sa


revision = "c5d9f14e8b32"
down_revision = "b4c8e03d7a21"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        "tags",
        "device_type",
        new_column_name="tag_type",
        existing_type=sa.String(length=50),
        existing_nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        "tags",
        "tag_type",
        new_column_name="device_type",
        existing_type=sa.String(length=50),
        existing_nullable=False,
    )
