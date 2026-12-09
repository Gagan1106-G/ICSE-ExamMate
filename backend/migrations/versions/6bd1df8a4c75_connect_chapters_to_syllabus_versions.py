
"""connect chapters to syllabus versions

Revision ID: 6bd1df8a4c75
Revises: d0b00221af9c
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "6bd1df8a4c75"
down_revision: Union[str, Sequence[str], None] = "d0b00221af9c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Connect chapters to syllabus versions."""

    op.add_column(
        "chapters",
        sa.Column(
            "syllabus_version_id",
            sa.Integer(),
            nullable=False
        )
    )

    op.drop_index(
        "ix_chapters_subject_id",
        table_name="chapters"
    )

    op.drop_constraint(
        "uq_chapter_subject_number",
        "chapters",
        type_="unique"
    )

    op.drop_constraint(
        "chapters_subject_id_fkey",
        "chapters",
        type_="foreignkey"
    )

    op.create_index(
        "ix_chapters_syllabus_version_id",
        "chapters",
        ["syllabus_version_id"],
        unique=False
    )

    op.create_unique_constraint(
        "uq_chapter_syllabus_number",
        "chapters",
        ["syllabus_version_id", "chapter_number"]
    )

    op.create_foreign_key(
        "fk_chapters_syllabus_version_id_syllabus_versions",
        "chapters",
        "syllabus_versions",
        ["syllabus_version_id"],
        ["id"],
        ondelete="CASCADE"
    )

    op.drop_column("chapters", "subject_id")


def downgrade() -> None:
    """Restore the original subject-based chapter structure."""

    op.add_column(
        "chapters",
        sa.Column(
            "subject_id",
            sa.Integer(),
            nullable=True
        )
    )

    # Recover the subject from the associated syllabus version.
    op.execute(
        """
        UPDATE chapters
        SET subject_id = syllabus_versions.subject_id
        FROM syllabus_versions
        WHERE chapters.syllabus_version_id = syllabus_versions.id
        """
    )

    op.alter_column(
        "chapters",
        "subject_id",
        existing_type=sa.Integer(),
        nullable=False
    )

    op.drop_constraint(
        "fk_chapters_syllabus_version_id_syllabus_versions",
        "chapters",
        type_="foreignkey"
    )

    op.drop_constraint(
        "uq_chapter_syllabus_number",
        "chapters",
        type_="unique"
    )

    op.drop_index(
        "ix_chapters_syllabus_version_id",
        table_name="chapters"
    )

    op.create_foreign_key(
        "chapters_subject_id_fkey",
        "chapters",
        "subjects",
        ["subject_id"],
        ["id"],
        ondelete="CASCADE"
    )

    op.create_unique_constraint(
        "uq_chapter_subject_number",
        "chapters",
        ["subject_id", "chapter_number"]
    )

    op.create_index(
        "ix_chapters_subject_id",
        "chapters",
        ["subject_id"],
        unique=False
    )

    op.drop_column("chapters", "syllabus_version_id")
