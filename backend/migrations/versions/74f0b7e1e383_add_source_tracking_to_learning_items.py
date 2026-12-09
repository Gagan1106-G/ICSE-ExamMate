"""add source tracking to learning items
Revision ID: 74f0b7e1e383
Revises: d7f1a2b3c4d5
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
revision: str = "74f0b7e1e383"
down_revision: Union[str, Sequence[str], None] = "d7f1a2b3c4d5"
branch_labels = None
depends_on = None
SOURCE_COLUMNS = {
    "source_document_id": sa.Integer(),
    "source_processing_run_id": sa.Integer(),
    "source_extracted_question_id": sa.Integer(),
    "source_mapping_id": sa.Integer(),
    "source_syllabus_version_id": sa.Integer(),
    "source_question_number": sa.String(length=50),
    "source_page_number": sa.Integer(),
    "solution_status": sa.String(length=30),
    "review_status": sa.String(length=30),
    "selected_by_student_id": sa.Integer(),
}
FOREIGN_KEYS = {
    "source_document_id": ("documents", "id", "SET NULL"),
    "source_processing_run_id": ("document_processing_runs", "id", "SET NULL"),
    "source_extracted_question_id": ("extracted_questions", "id", "SET NULL"),
    "source_mapping_id": ("question_topic_mappings", "id", "SET NULL"),
    "source_syllabus_version_id": ("syllabus_versions", "id", "SET NULL"),
    "selected_by_student_id": ("students", "id", "SET NULL"),
}
def _add_source_tracking(table_name):
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table(table_name):
        raise RuntimeError(f"Required table is missing: {table_name}")
    existing_columns = {
        column["name"]
        for column in inspector.get_columns(table_name)
    }
    for column_name, column_type in SOURCE_COLUMNS.items():
        if column_name not in existing_columns:
            server_default = None
            if column_name == "solution_status":
                server_default = sa.text("'pending'")
            elif column_name == "review_status":
                server_default = sa.text("'pending_review'")
            op.add_column(
                table_name,
                sa.Column(
                    column_name,
                    column_type,
                    nullable=(
                        column_name not in {"solution_status", "review_status"}
                    ),
                    server_default=server_default,
                ),
            )
    # Reconcile foreign keys without duplicating existing constraints.
    inspector = sa.inspect(bind)
    existing_fk_names = {
        fk.get("name")
        for fk in inspector.get_foreign_keys(table_name)
    }
    for column_name, (target_table, target_column, ondelete) in FOREIGN_KEYS.items():
        constraint_name = f"fk_{table_name}_{column_name}"
        if constraint_name not in existing_fk_names:
            op.create_foreign_key(
                constraint_name,
                table_name,
                target_table,
                [column_name],
                [target_column],
                ondelete=ondelete,
            )
    # Index source references for lookup and review workflows.
    inspector = sa.inspect(bind)
    existing_indexes = {
        index["name"]
        for index in inspector.get_indexes(table_name)
    }
    for column_name in [
        "source_document_id",
        "source_extracted_question_id",
        "source_mapping_id",
    ]:
        index_name = f"ix_{table_name}_{column_name}"
        if index_name not in existing_indexes:
            op.create_index(
                index_name,
                table_name,
                [column_name],
            )
def upgrade() -> None:
    bind = op.get_bind()
    _add_source_tracking("learning_examples")
    _add_source_tracking("practice_questions")
    # Questions may be selected before solutions are generated.
    inspector = sa.inspect(bind)
    example_columns = {
        column["name"]: column
        for column in inspector.get_columns("learning_examples")
    }
    if not example_columns["solution"]["nullable"]:
        op.alter_column(
            "learning_examples",
            "solution",
            existing_type=sa.Text(),
            nullable=True,
        )
    practice_columns = {
        column["name"]: column
        for column in inspector.get_columns("practice_questions")
    }
    if not practice_columns["correct_answer"]["nullable"]:
        op.alter_column(
            "practice_questions",
            "correct_answer",
            existing_type=sa.Text(),
            nullable=True,
        )
    print(
        "Learning source-tracking columns verified/added. "
        "Existing question and mapping records were not modified."
    )
def downgrade() -> None:
    bind = op.get_bind()
    # Refuse to make answer columns non-null if pending items exist.
    for table_name, answer_column in [
        ("learning_examples", "solution"),
        ("practice_questions", "correct_answer"),
    ]:
        count = bind.execute(
            sa.text(
                f"SELECT COUNT(*) FROM {table_name} "
                f"WHERE {answer_column} IS NULL"
            )
        ).scalar_one()
        if count:
            raise RuntimeError(
                f"Cannot downgrade: {table_name}.{answer_column} "
                f"contains {count} NULL values."
            )
    for table_name, answer_column in [
        ("learning_examples", "solution"),
        ("practice_questions", "correct_answer"),
    ]:
        op.alter_column(
            table_name,
            answer_column,
            existing_type=sa.Text(),
            nullable=False,
        )
    for table_name in ["learning_examples", "practice_questions"]:
        inspector = sa.inspect(bind)
        for column_name in [
            "source_document_id",
            "source_extracted_question_id",
            "source_mapping_id",
        ]:
            index_name = f"ix_{table_name}_{column_name}"
            existing_indexes = {
                index["name"]
                for index in inspector.get_indexes(table_name)
            }
            if index_name in existing_indexes:
                op.drop_index(index_name, table_name=table_name)
        inspector = sa.inspect(bind)
        existing_fks = {
            fk.get("name")
            for fk in inspector.get_foreign_keys(table_name)
        }
        for column_name in FOREIGN_KEYS:
            constraint_name = f"fk_{table_name}_{column_name}"
            if constraint_name in existing_fks:
                op.drop_constraint(
                    constraint_name,
                    table_name,
                    type_="foreignkey",
                )
        inspector = sa.inspect(bind)
        existing_columns = {
            column["name"]
            for column in inspector.get_columns(table_name)
        }
        for column_name in reversed(list(SOURCE_COLUMNS.keys())):
            if column_name in existing_columns:
                op.drop_column(table_name, column_name)
