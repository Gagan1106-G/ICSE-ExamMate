"""add paper learning selection registry
Revision ID: 42973d449f7f
Revises: 74f0b7e1e383
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
revision: str = "42973d449f7f"
down_revision: Union[str, Sequence[str], None] = "74f0b7e1e383"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None
TABLE = "paper_learning_selections"
def _create_table():
    op.create_table(
        TABLE,
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "source_document_id",
            sa.Integer(),
            sa.ForeignKey("documents.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "source_processing_run_id",
            sa.Integer(),
            sa.ForeignKey("document_processing_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "source_extracted_question_id",
            sa.Integer(),
            sa.ForeignKey("extracted_questions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "source_mapping_id",
            sa.Integer(),
            sa.ForeignKey("question_topic_mappings.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "source_syllabus_version_id",
            sa.Integer(),
            sa.ForeignKey("syllabus_versions.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "topic_id",
            sa.Integer(),
            sa.ForeignKey("topics.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("purpose", sa.String(30), nullable=False),
        sa.Column(
            "learning_example_id",
            sa.Integer(),
            sa.ForeignKey("learning_examples.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column(
            "practice_question_id",
            sa.Integer(),
            sa.ForeignKey("practice_questions.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column(
            "selected_by_student_id",
            sa.Integer(),
            sa.ForeignKey("students.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint(
            "source_extracted_question_id",
            "topic_id",
            name="uq_paper_selection_question_topic",
        ),
        sa.UniqueConstraint(
            "source_mapping_id",
            name="uq_paper_selection_mapping",
        ),
        sa.UniqueConstraint(
            "learning_example_id",
            name="uq_paper_selection_learning_example",
        ),
        sa.UniqueConstraint(
            "practice_question_id",
            name="uq_paper_selection_practice_question",
        ),
        sa.CheckConstraint(
            "purpose IN ('solved_example', 'practice')",
            name="ck_paper_selection_purpose",
        ),
        sa.CheckConstraint(
            """
            (
                purpose = 'solved_example'
                AND learning_example_id IS NOT NULL
                AND practice_question_id IS NULL
            )
            OR
            (
                purpose = 'practice'
                AND practice_question_id IS NOT NULL
                AND learning_example_id IS NULL
            )
            """,
            name="ck_paper_selection_exactly_one_target",
        ),
    )
def _validate_existing_table(bind):
    inspector = sa.inspect(bind)
    columns = {
        item["name"]
        for item in inspector.get_columns(TABLE)
    }
    expected_columns = {
        "id",
        "source_document_id",
        "source_processing_run_id",
        "source_extracted_question_id",
        "source_mapping_id",
        "source_syllabus_version_id",
        "topic_id",
        "purpose",
        "learning_example_id",
        "practice_question_id",
        "selected_by_student_id",
        "created_at",
    }
    missing_columns = expected_columns - columns
    if missing_columns:
        raise RuntimeError(
            f"Existing {TABLE} is missing columns: "
            f"{sorted(missing_columns)}"
        )
    primary_key = inspector.get_pk_constraint(TABLE)
    if primary_key.get("constrained_columns") != ["id"]:
        raise RuntimeError(
            f"Existing {TABLE} has an unexpected primary key."
        )
    unique_names = {
        item["name"]
        for item in inspector.get_unique_constraints(TABLE)
    }
    expected_unique_names = {
        "uq_paper_selection_question_topic",
        "uq_paper_selection_mapping",
        "uq_paper_selection_learning_example",
        "uq_paper_selection_practice_question",
    }
    missing_unique = expected_unique_names - unique_names
    if missing_unique:
        raise RuntimeError(
            f"Existing {TABLE} is missing unique constraints: "
            f"{sorted(missing_unique)}"
        )
    check_names = {
        item["name"]
        for item in inspector.get_check_constraints(TABLE)
    }
    expected_check_names = {
        "ck_paper_selection_purpose",
        "ck_paper_selection_exactly_one_target",
    }
    missing_checks = expected_check_names - check_names
    if missing_checks:
        raise RuntimeError(
            f"Existing {TABLE} is missing check constraints: "
            f"{sorted(missing_checks)}"
        )
    actual_foreign_keys = set()
    for item in inspector.get_foreign_keys(TABLE):
        actual_foreign_keys.add((
            tuple(item["constrained_columns"]),
            item["referred_table"],
            tuple(item["referred_columns"]),
            (item.get("options") or {}).get("ondelete"),
        ))
    expected_foreign_keys = {
        (("source_document_id",), "documents", ("id",), "CASCADE"),
        (
            ("source_processing_run_id",),
            "document_processing_runs",
            ("id",),
            "CASCADE",
        ),
        (
            ("source_extracted_question_id",),
            "extracted_questions",
            ("id",),
            "CASCADE",
        ),
        (
            ("source_mapping_id",),
            "question_topic_mappings",
            ("id",),
            "CASCADE",
        ),
        (
            ("source_syllabus_version_id",),
            "syllabus_versions",
            ("id",),
            "RESTRICT",
        ),
        (("topic_id",), "topics", ("id",), "CASCADE"),
        (
            ("learning_example_id",),
            "learning_examples",
            ("id",),
            "CASCADE",
        ),
        (
            ("practice_question_id",),
            "practice_questions",
            ("id",),
            "CASCADE",
        ),
        (
            ("selected_by_student_id",),
            "students",
            ("id",),
            "SET NULL",
        ),
    }
    missing_foreign_keys = expected_foreign_keys - actual_foreign_keys
    if missing_foreign_keys:
        raise RuntimeError(
            f"Existing {TABLE} has missing or mismatched foreign keys: "
            f"{sorted(missing_foreign_keys)}"
        )
def _ensure_indexes(bind):
    inspector = sa.inspect(bind)
    existing_indexes = {
        item["name"]
        for item in inspector.get_indexes(TABLE)
    }
    required_indexes = {
        "ix_paper_learning_selections_document": ["source_document_id"],
        "ix_paper_learning_selections_topic": ["topic_id"],
    }
    for name, columns in required_indexes.items():
        if name not in existing_indexes:
            op.create_index(
                name,
                TABLE,
                columns,
                unique=False,
            )
def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if inspector.has_table(TABLE):
        # The application may already have created the table through
        # Base.metadata.create_all(). Validate it before adopting it.
        _validate_existing_table(bind)
        print(f"Existing {TABLE} validated; preserving it.")
    else:
        _create_table()
        print(f"Created {TABLE}.")
    _ensure_indexes(bind)
    print(f"{TABLE} indexes verified.")
def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if inspector.has_table(TABLE):
        op.drop_table(TABLE)
