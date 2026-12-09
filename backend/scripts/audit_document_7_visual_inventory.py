import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select, func
from app.database.connection import SessionLocal
from app.models.document_visual_asset import DocumentVisualAsset
from app.models.document_region import DocumentRegion
db = SessionLocal()
def audit_model(model, title):
    table = model.__table__
    columns = set(table.columns.keys())
    print(f"\n===== {title} =====")
    print("Columns:", sorted(columns))
    conditions = [table.c.document_id == 7]
    if "processing_run_id" in columns:
        conditions.append(table.c.processing_run_id == 7)
    print("Total records:", db.scalar(
        select(func.count()).select_from(table).where(*conditions)
    ))
    for field in ("page_number", "region_type", "source_type"):
        if field not in columns:
            continue
        rows = db.execute(
            select(table.c[field], func.count())
            .where(*conditions)
            .group_by(table.c[field])
            .order_by(table.c[field])
        ).all()
        print(f"\nDistribution by {field}:")
        for value, count in rows:
            print(f"  {value}: {count}")
    if model is DocumentRegion:
        fields = [
            name for name in (
                "id", "page_number", "region_type", "source_type",
                "visual_asset_id", "x0", "y0", "x1", "y1",
                "extracted_text",
            )
            if name in columns
        ]
        rows = db.execute(
            select(*(table.c[name] for name in fields))
            .where(*conditions)
            .order_by(table.c.page_number, table.c.id)
            .limit(50)
        ).mappings().all()
        print("\nFirst 50 regions:")
        for row in rows:
            item = dict(row)
            if item.get("extracted_text"):
                item["extracted_text"] = item["extracted_text"][:130]
            print(item)
try:
    audit_model(DocumentVisualAsset, "DOCUMENT VISUAL ASSETS")
    audit_model(DocumentRegion, "DOCUMENT REGIONS")
finally:
    db.close()
print("\nVISUAL INVENTORY AUDIT COMPLETE — DATABASE UNCHANGED")
