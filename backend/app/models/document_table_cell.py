from datetime import datetime, timezone
from sqlalchemy import (
    Boolean, DateTime, Float, ForeignKey,
    Index, Integer, JSON, Text, UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column
from app.database.connection import Base
class DocumentTableCell(Base):
    __tablename__ = "document_table_cells"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    extracted_table_id: Mapped[int] = mapped_column(
        ForeignKey("document_extracted_tables.id", ondelete="CASCADE",
                   name="fk_dtc_table_id"),
        nullable=False,
        index=True,
    )
    # Zero-based row and column positions.
    row_index: Mapped[int] = mapped_column(Integer, nullable=False)
    column_index: Mapped[int] = mapped_column(Integer, nullable=False)
    cell_text: Mapped[str] = mapped_column(
        Text, nullable=False
    )
    is_header: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    # A cell can be reconstructed from more than one source region.
    source_region_ids: Mapped[list] = mapped_column(
        JSON, nullable=False, default=list
    )
    confidence: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    __table_args__ = (
        UniqueConstraint(
            "extracted_table_id",
            "row_index",
            "column_index",
            name="uq_dtc_table_row_column",
        ),
        Index(
            "ix_dtc_table_position",
            "extracted_table_id",
            "row_index",
            "column_index",
        ),
    )
