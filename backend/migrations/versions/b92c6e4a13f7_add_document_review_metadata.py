"""add document review metadata
Revision ID: b92c6e4a13f7
Revises: ac74a82dacad
Create Date: 2026-12-05
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
revision: str = "b92c6e4a13f7"
down_revision: Union[str, Sequence[str], None] = "ac74a82dacad"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None
REVIEW_TABLES = {
    "document_visual_crops": "fk_dvc_reviewed_by_student_id",
    "document_question_visuals": "fk_dqv_reviewed_by_student_id",
    "document_extracted_tables": "fk_det_reviewed_by_student_id",
}
def upgrade() -> None:
    for table_name, fk_name in REVIEW_TABLES.items():
        op.add_column(
            table_name,
            sa.Column("reviewed_by_student_id", sa.Integer(), nullable=True),
        )
        op.add_column(
            table_name,
            sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        )
        op.add_column(
            table_name,
            sa.Column("review_note", sa.Text(), nullable=True),
        )
        op.create_foreign_key(
            fk_name,
            table_name,
            "students",
            ["reviewed_by_student_id"],
            ["id"],
            ondelete="SET NULL",
        )
def downgrade() -> None:
    for table_name, fk_name in reversed(list(REVIEW_TABLES.items())):
        op.drop_constraint(
            fk_name,
            table_name,
            type_="foreignkey",
        )
        op.drop_column(table_name, "review_note")
        op.drop_column(table_name, "reviewed_at")
        op.drop_column(table_name, "reviewed_by_student_id")
