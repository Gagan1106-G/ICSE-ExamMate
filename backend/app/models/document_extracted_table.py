from datetime import datetime, timezone
from sqlalchemy import (
    DateTime, Float, ForeignKey, Index, Integer,
    JSON, String, Text, UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column
from app.database.connection import Base
class DocumentExtractedTable(Base):
    __tablename__ = "document_extracted_tables"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE",
                   name="fk_det_document_id"),
        nullable=False,
        index=True,
    )
    processing_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("document_processing_runs.id", ondelete="SET NULL",
                   name="fk_det_run_id"),
        nullable=True,
        index=True,
    )
    extracted_question_id: Mapped[int] = mapped_column(
        ForeignKey("extracted_questions.id", ondelete="CASCADE",
                   name="fk_det_question_id"),
        nullable=False,
        index=True,
    )
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    table_key: Mapped[str] = mapped_column(
        String(80), nullable=False
    )
    table_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )
    title: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )
    row_count: Mapped[int] = mapped_column(Integer, nullable=False)
    column_count: Mapped[int] = mapped_column(Integer, nullable=False)
    # Region IDs that contributed to reconstructing this table.
    source_region_ids: Mapped[list] = mapped_column(
        JSON, nullable=False, default=list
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
            name="fk_det_reviewed_by_student_id",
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
            "table_key",
            name="uq_det_run_question_key",
        ),
        Index(
            "ix_det_document_page",
            "document_id",
            "page_number",
        ),
    )
