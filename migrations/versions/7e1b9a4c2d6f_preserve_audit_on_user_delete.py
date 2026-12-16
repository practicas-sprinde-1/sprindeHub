"""Preserve audit records when deleting users.

Revision ID: 7e1b9a4c2d6f
Revises: c5d9f14e8b32
"""
from alembic import op
import sqlalchemy as sa


revision = "7e1b9a4c2d6f"
down_revision = "c5d9f14e8b32"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("logs", sa.Column("actor_username", sa.String(length=64), nullable=True))
    op.execute(sa.text(
        "UPDATE logs JOIN users ON logs.user_id = users.id "
        "SET logs.actor_username = users.username"
    ))

    op.create_foreign_key(
        "fk_user_clients_user_id_users",
        "user_clients", "users", ["user_id"], ["id"],
        ondelete="CASCADE",
    )
    op.drop_constraint("user_clients_ibfk_2", "user_clients", type_="foreignkey")
    op.drop_constraint("logs_ibfk_1", "logs", type_="foreignkey")


def downgrade() -> None:
    # La clave solo se puede restaurar mientras existan los autores de los registros.
    op.create_foreign_key("logs_ibfk_1", "logs", "users", ["user_id"], ["id"])
    op.create_foreign_key("user_clients_ibfk_2", "user_clients", "users", ["user_id"], ["id"])
    op.drop_constraint("fk_user_clients_user_id_users", "user_clients", type_="foreignkey")
    op.drop_column("logs", "actor_username")
