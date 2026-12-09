import sys
from pathlib import Path
from sqlalchemy import inspect as sqlalchemy_inspect
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.database.connection import SessionLocal
from app.models.document import Document
from app.models.extracted_question import ExtractedQuestion
from app.models.document_visual_asset import DocumentVisualAsset
from app.models.document_region import DocumentRegion
MODELS = [
    Document,
    ExtractedQuestion,
    DocumentVisualAsset,
    DocumentRegion,
]
db = SessionLocal()
try:
    engine = db.get_bind()
    db_inspector = sqlalchemy_inspect(engine)
    print("\nDOCUMENT PROCESSING SCHEMA AUDIT")
    print("=" * 75)
    for model in MODELS:
        mapper = sqlalchemy_inspect(model)
        table = model.__table__
        print(f"\nMODEL: {model.__name__}")
        print("TABLE:", table.name)
        print("-" * 75)
        print("COLUMNS:")
        for column in table.columns:
            print(
                f"  {column.name:<25}"
                f"type={str(column.type):<18}"
                f"nullable={column.nullable}"
                f"primary_key={column.primary_key}"
                f"default={column.default}"
            )
        print("\nFOREIGN KEYS:")
        if table.foreign_keys:
            for fk in table.foreign_keys:
                print(
                    f"  {fk.parent.name} -> "
                    f"{fk.target_fullname}"
                    f" | ondelete={fk.ondelete}"
                )
        else:
            print("  None")
        print("\nORM RELATIONSHIPS:")
        if mapper.relationships:
            for relationship in mapper.relationships:
                print(
                    f"  {relationship.key} -> "
                    f"{relationship.mapper.class_.__name__}"
                    f" | direction={relationship.direction}"
                    f" | uselist={relationship.uselist}"
                )
        else:
            print("  None")
        print("\nDATABASE TABLE EXISTS:")
        print(table.name in db_inspector.get_table_names())
        if table.name in db_inspector.get_table_names():
            print("DATABASE FOREIGN KEYS:")
            for fk in db_inspector.get_foreign_keys(table.name):
                print(" ", fk)
            print("DATABASE INDEXES:")
            for index in db_inspector.get_indexes(table.name):
                print(" ", index)
    print("\nRELATED DOCUMENT TABLES")
    print("=" * 75)
    for name in db_inspector.get_table_names():
        if any(term in name.lower() for term in [
            "document", "question", "visual", "region", "page"
        ]):
            print("\nTABLE:", name)
            print("  Foreign keys:", db_inspector.get_foreign_keys(name))
    print("\nSCHEMA AUDIT COMPLETE — NO DATABASE CHANGES")
finally:
    db.close()
