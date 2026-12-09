import sys
import importlib
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
# Register the project's SQLAlchemy models.
MODULES = [
    "app.models.student",
    "app.models.document",
    "app.models.document_processing_run",
    "app.models.document_visual_asset",
    "app.models.document_region",
    "app.models.extracted_question",
    "app.models.document_visual_crop",
    "app.models.document_question_visual",
    "app.models.document_extracted_table",
    "app.models.document_table_cell",
]
for module in MODULES:
    importlib.import_module(module)
from sqlalchemy import select
from app.database.connection import Base, SessionLocal
TABLE_NAMES = [
    "document_question_visuals",
    "document_extracted_tables",
    "document_table_cells",
]
def show_table(db, name):
    table = Base.metadata.tables.get(name)
    if table is None:
        print(f"\nMISSING TABLE MODEL: {name}")
        return
    print("\n" + "=" * 75)
    print("TABLE:", name)
    print("COLUMNS:")
    for column in table.columns:
        print(
            f"  {column.name}: {column.type}, "
            f"nullable={column.nullable}"
        )
    rows = db.execute(select(table)).mappings().all()
    # Keep the inspection focused on Document 7.
    if "document_id" in table.c:
        rows = [
            row for row in rows
            if row["document_id"] == 7
        ]
    # Association and table-cell rows may identify the document
    # through their parent table. Print all if there is no document_id.
    print(f"\nDOCUMENT 7 / AVAILABLE ROW COUNT: {len(rows)}")
    for row in rows:
        print(dict(row))
def main():
    db = SessionLocal()
    try:
        print("\nDOCUMENT 7 — ASSOCIATION/TABLE SCHEMA INSPECTION")
        print("=" * 75)
        print("READ ONLY — no records or files will be changed.")
        for name in TABLE_NAMES:
            show_table(db, name)
        print("\n" + "=" * 75)
        print("INSPECTION COMPLETE")
    finally:
        db.close()
if __name__ == "__main__":
    main()
