import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.models.document import Document
from app.models.extracted_question import ExtractedQuestion
from app.models.document_visual_asset import DocumentVisualAsset
from app.models.document_region import DocumentRegion
models = [
    Document,
    ExtractedQuestion,
    DocumentVisualAsset,
    DocumentRegion
]
for model in models:
    print("\n" + "=" * 70)
    print("MODEL:", model.__name__)
    print("TABLE:", model.__tablename__)
    for column in model.__table__.columns:
        print(
            column.name,
            "|", column.type,
            "| nullable:", column.nullable,
            "| FK:", [str(fk.target_fullname) for fk in column.foreign_keys]
        )
    print("\nRELATIONSHIPS:")
    for name, relationship in model.__mapper__.relationships.items():
        print(name, "->", relationship.mapper.class_.__name__)
print("\nMODEL RELATIONSHIP INSPECTION COMPLETE")
