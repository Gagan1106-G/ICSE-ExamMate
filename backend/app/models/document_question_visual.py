from datetime import datetime, timezone
from sqlalchemy import (
    DateTime, Float, ForeignKey, Index, Integer,
    String, Text, UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column
from app.database.connection import Base
class DocumentQuestionVisual(Base):
    __tablename__ = "document_question_visuals"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE",
                   name="fk_dqv_document_id"),
        nullable=False,
        index=True,
    )
    processing_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("document_processing_runs.id", ondelete="SET NULL",
                   name="fk_dqv_run_id"),
        nullable=True,
        index=True,
    )
    extracted_question_id: Mapped[int] = mapped_column(
        ForeignKey("extracted_questions.id", ondelete="CASCADE",
                   name="fk_dqv_question_id"),
        nullable=False,
        index=True,
    )
    source_region_id: Mapped[int] = mapped_column(
        ForeignKey("document_regions.id", ondelete="CASCADE",
                   name="fk_dqv_region_id"),
        nullable=False,
        index=True,
    )
    # Optional because a region may be an annotation rather than a crop.
    visual_crop_id: Mapped[int | None] = mapped_column(
        ForeignKey("document_visual_crops.id", ondelete="SET NULL",
                   name="fk_dqv_crop_id"),
        nullable=True,
        index=True,
    )
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    # Examples: diagram, graph, table_grid_component, graph_annotation.
    role: Mapped[str] = mapped_column(String(40), nullable=False)
    association_method: Mapped[str] = mapped_column(
        String(40), nullable=False, default="manual_review"
    )
    confidence: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )
    review_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="proposed"
    )
    reviewed_by_student_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "students.id",
            ondelete="SET NULL",
            name="fk_dqv_reviewed_by_student_id",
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
    )
    __table_args__ = (
        UniqueConstraint(
            "processing_run_id",
            "extracted_question_id",
            "source_region_id",
            name="uq_dqv_run_question_region",
        ),
        Index(
            "ix_dqv_document_page",
            "document_id",
            "page_number",
        ),
    )
