from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.database.connection import Base
class Document(Base):
    __tablename__ = "documents"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    storage_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    file_type: Mapped[str] = mapped_column(String(20), nullable=False)
    document_type: Mapped[str] = mapped_column(String(30), nullable=False, default="unclassified")
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="processing")
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    page_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    content_hash: Mapped[str | None] = mapped_column(
        String(64), nullable=True, index=True
    )
    active_processing_run_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "document_processing_runs.id",
            ondelete="SET NULL",
            name="fk_docs_active_run",
            use_alter=True,
        ),
        nullable=True,
        index=True,
    )
    # Separate pointer for question extraction versions.
    # It must not replace active_processing_run_id because
    # pages, visual assets and regions belong to that run.
    active_question_run_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "document_processing_runs.id",
            ondelete="SET NULL",
            name="fk_docs_active_question_run",
            use_alter=True,
        ),
        nullable=True,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
class DocumentPage(Base):
    __tablename__ = "document_pages"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    processing_run_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "document_processing_runs.id",
            ondelete="SET NULL",
            name="fk_dp_run_id",
        ),
        nullable=True,
        index=True,
    )
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    extracted_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    extraction_method: Mapped[str] = mapped_column(String(30), nullable=False)
    character_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
