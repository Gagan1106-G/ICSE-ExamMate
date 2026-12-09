from datetime import datetime
from sqlalchemy import String, Integer, Text, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from app.database.connection import Base
class LearningExample(Base):
    __tablename__ = "learning_examples"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    topic_id: Mapped[int] = mapped_column(
        ForeignKey("topics.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    subtopic_id: Mapped[int | None] = mapped_column(
        ForeignKey("subtopics.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )
    title: Mapped[str] = mapped_column(String(250), nullable=False)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    solution: Mapped[str | None] = mapped_column(Text, nullable=True)
    difficulty: Mapped[str] = mapped_column(
        String(20),
        default="medium",
        nullable=False
    )
    display_order: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False
    )
    # Original question-paper provenance
    source_document_id: Mapped[int | None] = mapped_column(
        ForeignKey("documents.id", ondelete="SET NULL"),
        nullable=True
    )
    source_processing_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("document_processing_runs.id", ondelete="SET NULL"),
        nullable=True
    )
    source_extracted_question_id: Mapped[int | None] = mapped_column(
        ForeignKey("extracted_questions.id", ondelete="SET NULL"),
        nullable=True
    )
    source_mapping_id: Mapped[int | None] = mapped_column(
        ForeignKey("question_topic_mappings.id", ondelete="SET NULL"),
        nullable=True
    )
    source_syllabus_version_id: Mapped[int | None] = mapped_column(
        ForeignKey("syllabus_versions.id", ondelete="SET NULL"),
        nullable=True
    )
    source_question_number: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )
    source_page_number: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )
    solution_status: Mapped[str] = mapped_column(
        String(30),
        default="pending",
        server_default="pending",
        nullable=False
    )
    review_status: Mapped[str] = mapped_column(
        String(30),
        default="pending_review",
        server_default="pending_review",
        nullable=False
    )
    solution_prepared_by_student_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "students.id",
            ondelete="SET NULL",
            name="fk_solution_prepared_by",
        ),
        nullable=True,
    )
    solution_prepared_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    reviewed_by_student_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "students.id",
            ondelete="SET NULL",
            name="fk_solution_reviewed_by",
        ),
        nullable=True,
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    review_note: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    selected_by_student_id: Mapped[int | None] = mapped_column(
        ForeignKey("students.id", ondelete="SET NULL"),
        nullable=True
    )
