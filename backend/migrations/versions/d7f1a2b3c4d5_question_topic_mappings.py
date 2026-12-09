"""add question topic mappings
Revision ID: d7f1a2b3c4d5
Revises: b92c6e4a13f7
Create Date: 2026-12-05
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
revision: str = "d7f1a2b3c4d5"
down_revision: Union[str, Sequence[str], None] = "b92c6e4a13f7"
branch_labels = None
depends_on = None
def upgrade() -> None:
    # FastAPI may have created this table through Base.metadata.create_all().
    # Reconcile its schema instead of attempting to create it again.
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if inspector.has_table("question_topic_mappings"):
        table_name = "question_topic_mappings"
        required_columns = {
            "id",
            "document_id",
            "processing_run_id",
            "extracted_question_id",
            "syllabus_version_id",
            "topic_id",
            "mapping_kind",
            "classification_method",
            "confidence",
            "evidence_text",
            "inherited_from_mapping_id",
            "review_status",
            "reviewed_by_student_id",
            "reviewed_at",
            "review_note",
            "created_at",
        }
        actual_columns = {
            column["name"]
            for column in inspector.get_columns(table_name)
        }
        missing_columns = required_columns - actual_columns
        if missing_columns:
            raise RuntimeError(
                "Existing question_topic_mappings table is incomplete. "
                f"Missing columns: {sorted(missing_columns)}. "
                "No automatic destructive repair was attempted."
            )
        unique_names = {
            item["name"]
            for item in inspector.get_unique_constraints(table_name)
        }
        if "uq_qtm_run_question_version_topic" not in unique_names:
            raise RuntimeError(
                "Expected unique constraint is missing. "
                "Manual schema reconciliation is required."
            )
        index_names = {
            item["name"]
            for item in inspector.get_indexes(table_name)
        }
        required_indexes = {
            "ix_qtm_document_run_version_review",
            "ix_qtm_topic_version",
            "ix_question_topic_mappings_document_id",
            "ix_question_topic_mappings_processing_run_id",
            "ix_question_topic_mappings_extracted_question_id",
            "ix_question_topic_mappings_syllabus_version_id",
            "ix_question_topic_mappings_topic_id",
            "ix_question_topic_mappings_inherited_from_mapping_id",
        }
        missing_indexes = required_indexes - index_names
        if missing_indexes:
            raise RuntimeError(
                "Expected indexes are missing: "
                f"{sorted(missing_indexes)}. "
                "No automatic destructive repair was attempted."
            )
        actual_fks = {
            (
                tuple(fk.get("constrained_columns") or ()),
                fk.get("referred_table"),
                tuple(fk.get("referred_columns") or ()),
            )
            for fk in inspector.get_foreign_keys(table_name)
        }
        required_fks = {
            (("document_id",), "documents", ("id",)),
            (("processing_run_id",), "document_processing_runs", ("id",)),
            (("extracted_question_id",), "extracted_questions", ("id",)),
            (("syllabus_version_id",), "syllabus_versions", ("id",)),
            (("topic_id",), "topics", ("id",)),
            (("reviewed_by_student_id",), "students", ("id",)),
            (("inherited_from_mapping_id",), table_name, ("id",)),
        }
        missing_fks = required_fks - actual_fks
        if missing_fks:
            raise RuntimeError(
                "Expected foreign keys are missing: "
                f"{sorted(missing_fks)}. "
                "No automatic destructive repair was attempted."
            )
        # Align missing DB-level defaults with the intended migration.
        op.alter_column(
            table_name,
            "review_status",
            existing_type=sa.String(length=30),
            existing_nullable=False,
            server_default=sa.text("'proposed'"),
        )
        op.alter_column(
            table_name,
            "created_at",
            existing_type=sa.DateTime(timezone=True),
            existing_nullable=False,
            server_default=sa.func.now(),
        )
        print(
            "Existing question_topic_mappings table verified "
            "and reconciled. No records were deleted."
        )
        return
    op.create_table(
        "question_topic_mappings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "document_id",
            sa.Integer(),
            sa.ForeignKey("documents.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "processing_run_id",
            sa.Integer(),
            sa.ForeignKey(
                "document_processing_runs.id",
                ondelete="CASCADE",
            ),
            nullable=False,
        ),
        sa.Column(
            "extracted_question_id",
            sa.Integer(),
            sa.ForeignKey(
                "extracted_questions.id",
                ondelete="CASCADE",
            ),
            nullable=False,
        ),
        sa.Column(
            "syllabus_version_id",
            sa.Integer(),
            sa.ForeignKey(
                "syllabus_versions.id",
                ondelete="CASCADE",
            ),
            nullable=False,
        ),
        sa.Column(
            "topic_id",
            sa.Integer(),
            sa.ForeignKey("topics.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("mapping_kind", sa.String(20), nullable=False),
        sa.Column(
            "classification_method",
            sa.String(40),
            nullable=False,
        ),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("evidence_text", sa.Text(), nullable=True),
        sa.Column(
            "inherited_from_mapping_id",
            sa.Integer(),
            nullable=True,
        ),
        sa.Column(
            "review_status",
            sa.String(30),
            nullable=False,
            server_default="proposed",
        ),
        sa.Column(
            "reviewed_by_student_id",
            sa.Integer(),
            sa.ForeignKey(
                "students.id",
                ondelete="SET NULL",
            ),
            nullable=True,
        ),
        sa.Column(
            "reviewed_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column("review_note", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(
            ["inherited_from_mapping_id"],
            ["question_topic_mappings.id"],
            name="fk_qtm_inherited_from",
            ondelete="SET NULL",
        ),
        sa.UniqueConstraint(
            "processing_run_id",
            "extracted_question_id",
            "syllabus_version_id",
            "topic_id",
            name="uq_qtm_run_question_version_topic",
        ),
    )
    op.create_index(
        "ix_question_topic_mappings_document_id",
        "question_topic_mappings",
        ["document_id"],
    )
    op.create_index(
        "ix_question_topic_mappings_processing_run_id",
        "question_topic_mappings",
        ["processing_run_id"],
    )
    op.create_index(
        "ix_question_topic_mappings_extracted_question_id",
        "question_topic_mappings",
        ["extracted_question_id"],
    )
    op.create_index(
        "ix_question_topic_mappings_syllabus_version_id",
        "question_topic_mappings",
        ["syllabus_version_id"],
    )
    op.create_index(
        "ix_question_topic_mappings_topic_id",
        "question_topic_mappings",
        ["topic_id"],
    )
    op.create_index(
        "ix_question_topic_mappings_inherited_from_mapping_id",
        "question_topic_mappings",
        ["inherited_from_mapping_id"],
    )
    op.create_index(
        "ix_qtm_document_run_version_review",
        "question_topic_mappings",
        [
            "document_id",
            "processing_run_id",
            "syllabus_version_id",
            "review_status",
        ],
    )
    op.create_index(
        "ix_qtm_topic_version",
        "question_topic_mappings",
        ["topic_id", "syllabus_version_id"],
    )
def downgrade() -> None:
    op.drop_index(
        "ix_qtm_topic_version",
        table_name="question_topic_mappings",
    )
    op.drop_index(
        "ix_qtm_document_run_version_review",
        table_name="question_topic_mappings",
    )
    for index_name in [
        "ix_question_topic_mappings_inherited_from_mapping_id",
        "ix_question_topic_mappings_topic_id",
        "ix_question_topic_mappings_syllabus_version_id",
        "ix_question_topic_mappings_extracted_question_id",
        "ix_question_topic_mappings_processing_run_id",
        "ix_question_topic_mappings_document_id",
    ]:
        op.drop_index(
            index_name,
            table_name="question_topic_mappings",
        )
    op.drop_table("question_topic_mappings")
