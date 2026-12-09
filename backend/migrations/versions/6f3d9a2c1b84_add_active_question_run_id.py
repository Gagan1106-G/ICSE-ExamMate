"""add active question extraction run pointer
Revision ID: 6f3d9a2c1b84
Revises: 19a21d650ade
Create Date: 2026-12-05
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
revision: str = "6f3d9a2c1b84"
down_revision: Union[str, Sequence[str], None] = "19a21d650ade"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None
def upgrade() -> None:
    op.add_column(
        "documents",
        sa.Column("active_question_run_id", sa.Integer(), nullable=True),
    )
    op.create_index(
        "ix_documents_active_question_run_id",
        "documents",
        ["active_question_run_id"],
        unique=False,
    )
    op.create_foreign_key(
        "fk_docs_active_question_run",
        "documents",
        "document_processing_runs",
        ["active_question_run_id"],
        ["id"],
        ondelete="SET NULL",
    )
    # Preserve the currently visible question extraction for each
    # document that already has questions attached to its active
    # document-processing run.
    connection = op.get_bind()
    connection.execute(
        sa.text("""
            UPDATE documents AS d
            SET active_question_run_id = d.active_processing_run_id
            WHERE d.active_processing_run_id IS NOT NULL
              AND EXISTS (
                  SELECT 1
                  FROM extracted_questions AS q
                  WHERE q.document_id = d.id
                    AND q.processing_run_id = d.active_processing_run_id
              )
        """)
    )
def downgrade() -> None:
    op.drop_constraint(
        "fk_docs_active_question_run",
        "documents",
        type_="foreignkey",
    )
    op.drop_index(
        "ix_documents_active_question_run_id",
        table_name="documents",
    )
    op.drop_column(
        "documents",
        "active_question_run_id",
    )
