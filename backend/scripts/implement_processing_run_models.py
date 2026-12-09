from pathlib import Path
import shutil
root = Path("app/models")
backup = Path("scripts/model_backups")
backup.mkdir(parents=True, exist_ok=True)
files = [
    "document.py",
    "document_visual_asset.py",
    "document_region.py",
    "extracted_question.py",
]
for name in files:
    source = root / name
    shutil.copy2(source, backup / name)
env = Path("migrations/env.py")
shutil.copy2(env, backup / "env.py")
# 1. Create the processing-run model.
(root / "document_processing_run.py").write_text('''from datetime import datetime, timezone
from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column
from app.database.connection import Base
class DocumentProcessingRun(Base):
    __tablename__ = "document_processing_runs"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    pipeline_version: Mapped[str] = mapped_column(
        String(50), nullable=False
    )
    trigger: Mapped[str] = mapped_column(
        String(30), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending"
    )
    config_json: Mapped[dict | None] = mapped_column(
        JSON, nullable=True
    )
    error_message: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    __table_args__ = (
        Index(
            "ix_processing_run_document_status",
            "document_id",
            "status",
        ),
    )
''', encoding="utf-8")
# 2. Update Document and DocumentPage.
p = root / "document.py"
s = p.read_text(encoding="utf-8")
s = s.replace(
    "from sqlalchemy import DateTime, ForeignKey, Integer, String, Text",
    "from sqlalchemy import DateTime, ForeignKey, Integer, String, Text"
)
anchor = '''    page_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
'''
addition = '''    content_hash: Mapped[str | None] = mapped_column(
        String(64), nullable=True, index=True
    )
    active_processing_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("document_processing_runs.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
'''
assert anchor in s and "content_hash:" not in s
s = s.replace(anchor, anchor + addition)
anchor = '''    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
'''
addition = '''    processing_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("document_processing_runs.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
'''
assert s.count(anchor) == 1
s = s.replace(anchor, anchor + addition)
p.write_text(s, encoding="utf-8")
# 3. Add processing_run_id to the other output models.
targets = [
    ("document_visual_asset.py", "class DocumentVisualAsset"),
    ("document_region.py", "class DocumentRegion"),
    ("extracted_question.py", "class ExtractedQuestion"),
]
for filename, class_name in targets:
    p = root / filename
    s = p.read_text(encoding="utf-8")
    marker = "    document_id: Mapped[int] = mapped_column("
    start = s.index(marker, s.index(class_name))
    end = s.index("\n    )", start) + len("\n    )")
    addition = '''
    processing_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("document_processing_runs.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )'''
    assert "processing_run_id:" not in s
    s = s[:end] + addition + s[end:]
    p.write_text(s, encoding="utf-8")
# 4. Register the new model in Alembic.
p = Path("migrations/env.py")
s = p.read_text(encoding="utf-8")
import_line = "from app.models.document_processing_run import DocumentProcessingRun"
if import_line not in s:
    anchor = "from app.models.extracted_question import ExtractedQuestion"
    assert anchor in s
    s = s.replace(anchor, anchor + "\n" + import_line)
p.write_text(s, encoding="utf-8")
print("PROCESSING-RUN MODEL IMPLEMENTATION COMPLETE")
print("Backups: scripts/model_backups/")
print("Created: app/models/document_processing_run.py")
print("Updated: document, page, visual asset, region, question models")
print("Updated: migrations/env.py")
