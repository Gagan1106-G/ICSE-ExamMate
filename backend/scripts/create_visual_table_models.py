from pathlib import Path
from datetime import datetime
models = {
"document_visual_crop.py": '''from datetime import datetime, timezone
from sqlalchemy import (
    DateTime, Float, ForeignKey, Index, Integer, JSON,
    String, UniqueConstraint,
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
''',
"document_question_visual.py": '''from datetime import datetime, timezone
from sqlalchemy import (
    DateTime, Float, ForeignKey, Index, Integer,
    String, UniqueConstraint,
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
''',
"document_extracted_table.py": '''from datetime import datetime, timezone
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
''',
"document_table_cell.py": '''from datetime import datetime, timezone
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
''',
}
model_dir = Path("app/models")
env_path = Path("migrations/env.py")
for filename in models:
    path = model_dir / filename
    if path.exists():
        raise SystemExit(
            f"{path} already exists. No files changed; inspect it first."
        )
env_source = env_path.read_text(encoding="utf-8-sig")
anchor = "from app.models.document_processing_run import DocumentProcessingRun"
if env_source.count(anchor) != 1:
    raise SystemExit(
        "Could not locate the expected model import in migrations/env.py. "
        "No model files created."
    )
new_imports = """from app.models.document_visual_crop import DocumentVisualCrop
from app.models.document_question_visual import DocumentQuestionVisual
from app.models.document_extracted_table import DocumentExtractedTable
from app.models.document_table_cell import DocumentTableCell"""
backup = env_path.with_name(
    f"env.py.backup_pre_visual_tables_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
)
# Create the model files.
for filename, content in models.items():
    (model_dir / filename).write_text(content, encoding="utf-8")
backup.write_text(env_source, encoding="utf-8")
env_path.write_text(
    env_source.replace(anchor, anchor + "\n" + new_imports, 1),
    encoding="utf-8",
)
print("Created four model files:")
for filename in models:
    print(" ", model_dir / filename)
print("Migration environment imports updated.")
print("Migration environment backup:", backup)
print("No migration generated or applied.")
print("No database rows or active question runs changed.")
