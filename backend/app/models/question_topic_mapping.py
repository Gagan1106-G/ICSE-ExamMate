from datetime import datetime, timezone
from sqlalchemy import (
    func, text,
    DateTime, Float, ForeignKey, Index, String, Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column
from app.database.connection import Base
class QuestionTopicMapping(Base):
    __tablename__ = "question_topic_mappings"
    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    processing_run_id: Mapped[int] = mapped_column(
        ForeignKey(
            "document_processing_runs.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )
    extracted_question_id: Mapped[int] = mapped_column(
        ForeignKey("extracted_questions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    syllabus_version_id: Mapped[int] = mapped_column(
        ForeignKey("syllabus_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    topic_id: Mapped[int] = mapped_column(
        ForeignKey("topics.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # direct / inherited
    mapping_kind: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )
    # curated_proposal / parent_inheritance / manual_review
    classification_method: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
    )
    confidence: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )
    evidence_text: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    inherited_from_mapping_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "question_topic_mappings.id",
            ondelete="SET NULL",
            name="fk_qtm_inherited_from",
        ),
        nullable=True,
        index=True,
    )
    # proposed / approved / rejected
    review_status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="proposed",
        server_default=text("'proposed'"),
    )
    reviewed_by_student_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "students.id",
            ondelete="SET NULL",
            name="fk_qtm_reviewed_by",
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
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
    __table_args__ = (
        UniqueConstraint(
            "processing_run_id",
            "extracted_question_id",
            "syllabus_version_id",
            "topic_id",
            name="uq_qtm_run_question_version_topic",
        ),
        Index(
            "ix_qtm_document_run_version_review",
            "document_id",
            "processing_run_id",
            "syllabus_version_id",
            "review_status",
        ),
        Index(
            "ix_qtm_topic_version",
            "topic_id",
            "syllabus_version_id",
        ),
    )
