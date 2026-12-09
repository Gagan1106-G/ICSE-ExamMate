from pathlib import Path
import shutil
ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "app" / "models"
def backup(path):
    backup_path = path.with_suffix(path.suffix + ".pre_review.bak")
    if not backup_path.exists():
        shutil.copy2(path, backup_path)
def update_model(filename, constraint_name):
    path = MODELS / filename
    source = path.read_text(encoding="utf-8")
    if "reviewed_by_student_id" in source:
        print(f"Already updated: {filename}")
        return
    if filename in {
        "document_visual_crop.py",
        "document_question_visual.py",
    }:
        old_import = "    String, UniqueConstraint,\n)"
        new_import = "    String, Text, UniqueConstraint,\n)"
        if old_import not in source:
            raise RuntimeError(f"Import anchor not found: {filename}")
        source = source.replace(old_import, new_import, 1)
    anchor = "    created_at: Mapped[datetime] = mapped_column(\n"
    if source.count(anchor) != 1:
        raise RuntimeError(f"created_at anchor mismatch: {filename}")
    fields = f'''    reviewed_by_student_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "students.id",
            ondelete="SET NULL",
            name="{constraint_name}",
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
'''
    backup(path)
    source = source.replace(anchor, fields + anchor, 1)
    path.write_text(source, encoding="utf-8")
    print(f"Updated model: {filename}")
update_model(
    "document_visual_crop.py",
    "fk_dvc_reviewed_by_student_id",
)
update_model(
    "document_question_visual.py",
    "fk_dqv_reviewed_by_student_id",
)
update_model(
    "document_extracted_table.py",
    "fk_det_reviewed_by_student_id",
)
# Create request schema.
schema_dir = ROOT / "app" / "schemas"
schema_dir.mkdir(exist_ok=True)
schema_path = schema_dir / "document_review.py"
schema_source = '''from typing import Literal
from pydantic import BaseModel, Field
class ReviewDecision(BaseModel):
    decision: Literal["approved", "rejected"]
    note: str | None = Field(default=None, max_length=2000)
'''
if not schema_path.exists():
    schema_path.write_text(schema_source, encoding="utf-8")
    print("Created schema: document_review.py")
else:
    print("Schema already exists; left unchanged.")
# Create migration.
migration_path = (
    ROOT
    / "migrations"
    / "versions"
    / "b92c6e4a13f7_add_document_review_metadata.py"
)
migration_source = '''"""add document review metadata
Revision ID: b92c6e4a13f7
Revises: ac74a82dacad
Create Date: 2026-12-05
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
revision: str = "b92c6e4a13f7"
down_revision: Union[str, Sequence[str], None] = "ac74a82dacad"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None
REVIEW_TABLES = {
    "document_visual_crops": "fk_dvc_reviewed_by_student_id",
    "document_question_visuals": "fk_dqv_reviewed_by_student_id",
    "document_extracted_tables": "fk_det_reviewed_by_student_id",
}
def upgrade() -> None:
    for table_name, fk_name in REVIEW_TABLES.items():
        op.add_column(
            table_name,
            sa.Column("reviewed_by_student_id", sa.Integer(), nullable=True),
        )
        op.add_column(
            table_name,
            sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        )
        op.add_column(
            table_name,
            sa.Column("review_note", sa.Text(), nullable=True),
        )
        op.create_foreign_key(
            fk_name,
            table_name,
            "students",
            ["reviewed_by_student_id"],
            ["id"],
            ondelete="SET NULL",
        )
def downgrade() -> None:
    for table_name, fk_name in reversed(list(REVIEW_TABLES.items())):
        op.drop_constraint(
            fk_name,
            table_name,
            type_="foreignkey",
        )
        op.drop_column(table_name, "review_note")
        op.drop_column(table_name, "reviewed_at")
        op.drop_column(table_name, "reviewed_by_student_id")
'''
if migration_path.exists():
    raise RuntimeError(
        f"Migration already exists; inspect it manually: {migration_path}"
    )
migration_path.write_text(migration_source, encoding="utf-8")
print("Created migration:", migration_path.name)
# Register the new API router in main.py.
main_path = ROOT / "app" / "main.py"
main_source = main_path.read_text(encoding="utf-8")
import_anchor = (
    "from app.api.document_regions import router as document_regions_router\n"
)
import_line = (
    "from app.api.document_review import router as document_review_router\n"
)
include_anchor = "app.include_router(document_regions_router)\n"
include_line = "app.include_router(document_review_router)\n"
if import_line not in main_source:
    if import_anchor not in main_source:
        raise RuntimeError("main.py router import anchor not found")
    backup(main_path)
    main_source = main_source.replace(
        import_anchor,
        import_anchor + import_line,
        1,
    )
if include_line not in main_source:
    if include_anchor not in main_source:
        raise RuntimeError("main.py router registration anchor not found")
    main_source = main_source.replace(
        include_anchor,
        include_anchor + include_line,
        1,
    )
main_path.write_text(main_source, encoding="utf-8")
print("Registered document review router in main.py")
print("\nREVIEW MODEL INSTALLATION COMPLETE.")
