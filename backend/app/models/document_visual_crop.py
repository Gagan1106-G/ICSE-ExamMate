from datetime import datetime, timezone
from sqlalchemy import (
    DateTime, Float, ForeignKey, Index, Integer, JSON,
    String, Text, UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column
from app.database.connection import Base
class DocumentVisualCrop(Base):
    __tablename__ = "document_visual_crops"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE",
                   name="fk_dvc_document_id"),
        nullable=False,
        index=True,
    )
    processing_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("document_processing_runs.id", ondelete="SET NULL",
                   name="fk_dvc_run_id"),
        nullable=True,
        index=True,
    )
    source_region_id: Mapped[int] = mapped_column(
        ForeignKey("document_regions.id", ondelete="CASCADE",
                   name="fk_dvc_region_id"),
        nullable=False,
        index=True,
    )
    source_visual_asset_id: Mapped[int | None] = mapped_column(
        ForeignKey("document_visual_assets.id", ondelete="SET NULL",
                   name="fk_dvc_asset_id"),
        nullable=True,
        index=True,
    )
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    crop_type: Mapped[str] = mapped_column(String(40), nullable=False)
    # PDF-point coordinates: [x0, y0, x1, y1].
    crop_bbox_json: Mapped[list] = mapped_column(
        JSON, nullable=False
    )
    file_path: Mapped[str] = mapped_column(
        String(1000), nullable=False
    )
    mime_type: Mapped[str] = mapped_column(
        String(100), nullable=False
    )
    width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    crop_version: Mapped[str] = mapped_column(
        String(30), nullable=False, default="crop-v1"
    )
    review_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="proposed"
    )
    reviewed_by_student_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "students.id",
            ondelete="SET NULL",
            name="fk_dvc_reviewed_by_student_id",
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
            "source_region_id",
            "crop_version",
            name="uq_dvc_run_region_version",
        ),
        Index(
            "ix_dvc_document_page",
            "document_id",
            "page_number",
        ),
    )
