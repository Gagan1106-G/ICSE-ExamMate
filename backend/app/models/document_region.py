from datetime import datetime, timezone
from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text
)
from sqlalchemy.orm import Mapped, mapped_column
from app.database.connection import Base
class DocumentRegion(Base):
    __tablename__ = "document_regions"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    processing_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("document_processing_runs.id", ondelete="SET NULL", name="fk_dr_run_id"),
        nullable=True,
        index=True,
    )
    visual_asset_id: Mapped[int | None] = mapped_column(
        ForeignKey("document_visual_assets.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    region_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )
    source_type: Mapped[str] = mapped_column(
        String(40),
        nullable=False
    )
    x0: Mapped[float] = mapped_column(Float, nullable=False)
    y0: Mapped[float] = mapped_column(Float, nullable=False)
    x1: Mapped[float] = mapped_column(Float, nullable=False)
    y1: Mapped[float] = mapped_column(Float, nullable=False)
    page_width: Mapped[float] = mapped_column(Float, nullable=False)
    page_height: Mapped[float] = mapped_column(Float, nullable=False)
    extracted_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default=""
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
