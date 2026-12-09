"""Add explicit subject assignment to uploaded documents.

Revision ID: c81f2e7a91d4
Revises: b33d1608529d
Create Date: 2026-12-08
"""
from alembic import op
import sqlalchemy as sa

revision = "c81f2e7a91d4"
down_revision = "b33d1608529d"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("documents", sa.Column("subject_id", sa.Integer(), nullable=True))
    op.add_column("documents", sa.Column("subject_classification_source", sa.String(length=30), server_default="unclassified", nullable=False))
    op.create_foreign_key("fk_documents_subject_id", "documents", "subjects", ["subject_id"], ["id"], ondelete="SET NULL")
    op.create_index("ix_documents_subject_id", "documents", ["subject_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_documents_subject_id", table_name="documents")
    op.drop_constraint("fk_documents_subject_id", "documents", type_="foreignkey")
    op.drop_column("documents", "subject_classification_source")
    op.drop_column("documents", "subject_id")
