"""allow unknown marks for paper practice questions"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
revision: str = "abb3d358555c"
down_revision: Union[str, Sequence[str], None] = "42973d449f7f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None
def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {
        item["name"]: item
        for item in inspector.get_columns("practice_questions")
    }
    if "marks" not in columns or "question_type" not in columns:
        raise RuntimeError(
            "practice_questions is missing expected columns."
        )
    marks = columns["marks"]
    if not marks["nullable"]:
        op.alter_column(
            "practice_questions",
            "marks",
            existing_type=sa.Integer(),
            nullable=True,
        )
    question_type = columns["question_type"]
    current_length = getattr(question_type["type"], "length", None)
    if current_length is not None and current_length < 40:
        op.alter_column(
            "practice_questions",
            "question_type",
            existing_type=question_type["type"],
            type_=sa.String(length=40),
            existing_nullable=question_type["nullable"],
        )
def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    with bind.connect() as conn:
        null_marks = conn.execute(
            sa.text(
                "SELECT COUNT(*) FROM practice_questions "
                "WHERE marks IS NULL"
            )
        ).scalar_one()
        long_types = conn.execute(
            sa.text(
                "SELECT COUNT(*) FROM practice_questions "
                "WHERE LENGTH(question_type) > 30"
            )
        ).scalar_one()
    if null_marks:
        raise RuntimeError(
            "Cannot downgrade: practice questions contain NULL marks."
        )
    if long_types:
        raise RuntimeError(
            "Cannot downgrade: question_type values exceed 30 characters."
        )
    columns = {
        item["name"]: item
        for item in inspector.get_columns("practice_questions")
    }
    question_type = columns["question_type"]
    current_length = getattr(question_type["type"], "length", None)
    if current_length is not None and current_length > 30:
        op.alter_column(
            "practice_questions",
            "question_type",
            existing_type=question_type["type"],
            type_=sa.String(length=30),
            existing_nullable=question_type["nullable"],
        )
    marks = columns["marks"]
    if marks["nullable"]:
        op.alter_column(
            "practice_questions",
            "marks",
            existing_type=sa.Integer(),
            nullable=False,
        )
