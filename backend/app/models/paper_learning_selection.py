from datetime import datetime
from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Index,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column
from app.database.connection import Base
class PaperLearningSelection(Base):
    __tablename__ = "paper_learning_selections"
    __table_args__ = (
        Index("ix_paper_learning_selections_document", "source_document_id"),
        Index("ix_paper_learning_selections_topic", "topic_id"),
        UniqueConstraint(
            "source_extracted_question_id",
            "topic_id",
            name="uq_paper_selection_question_topic",
        ),
        UniqueConstraint(
            "source_mapping_id",
            name="uq_paper_selection_mapping",
        ),
        UniqueConstraint(
            "learning_example_id",
            name="uq_paper_selection_learning_example",
        ),
        UniqueConstraint(
            "practice_question_id",
            name="uq_paper_selection_practice_question",
        ),
        CheckConstraint(
            "purpose IN ('solved_example', 'practice')",
            name="ck_paper_selection_purpose",
        ),
        CheckConstraint(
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
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
    )
    source_processing_run_id: Mapped[int] = mapped_column(
        ForeignKey("document_processing_runs.id", ondelete="CASCADE"),
        nullable=False,
    )
    source_extracted_question_id: Mapped[int] = mapped_column(
        ForeignKey("extracted_questions.id", ondelete="CASCADE"),
        nullable=False,
    )
    source_mapping_id: Mapped[int] = mapped_column(
        ForeignKey("question_topic_mappings.id", ondelete="CASCADE"),
        nullable=False,
    )
    source_syllabus_version_id: Mapped[int] = mapped_column(
        ForeignKey("syllabus_versions.id", ondelete="RESTRICT"),
        nullable=False,
    )
    topic_id: Mapped[int] = mapped_column(
        ForeignKey("topics.id", ondelete="CASCADE"),
        nullable=False,
    )
    purpose: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )
    learning_example_id: Mapped[int | None] = mapped_column(
        ForeignKey("learning_examples.id", ondelete="CASCADE"),
        nullable=True,
    )
    practice_question_id: Mapped[int | None] = mapped_column(
        ForeignKey("practice_questions.id", ondelete="CASCADE"),
        nullable=True,
    )
    selected_by_student_id: Mapped[int | None] = mapped_column(
        ForeignKey("students.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
